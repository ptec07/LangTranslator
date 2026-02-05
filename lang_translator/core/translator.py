"""
번역 파이프라인 모듈

PDF 텍스트 추출부터 번역, 결과 병합까지 전체 워크플로우를 관리합니다.
진행 상태 콜백과 취소 기능을 지원합니다.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Callable

from lang_translator.config.settings import Settings, get_settings
from lang_translator.core.chunker import TextChunk, TextChunker
from lang_translator.llm.gguf_client import GGUFClient, GGUFError
from lang_translator.pdf.extractor import PDFExtractor, PageContent

logger = logging.getLogger(__name__)


class TranslationStatus(Enum):
    """번역 상태 열거형"""

    IDLE = "idle"
    EXTRACTING = "extracting"
    CHUNKING = "chunking"
    TRANSLATING = "translating"
    MERGING = "merging"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    ERROR = "error"


@dataclass
class TranslationProgress:
    """번역 진행 상태를 담는 데이터 클래스"""

    status: TranslationStatus
    current_page: int = 0
    total_pages: int = 0
    current_chunk: int = 0
    total_chunks: int = 0
    percentage: float = 0.0
    message: str = ""
    error: str | None = None

    def to_dict(self) -> dict:
        """딕셔너리로 변환"""
        return {
            "status": self.status.value,
            "current_page": self.current_page,
            "total_pages": self.total_pages,
            "current_chunk": self.current_chunk,
            "total_chunks": self.total_chunks,
            "percentage": self.percentage,
            "message": self.message,
            "error": self.error,
        }


class CancellationToken:
    """
    취소 토큰

    번역 작업의 취소 요청을 전달하는 데 사용됩니다.
    스레드 안전하게 설계되어 여러 스레드에서 사용 가능합니다.
    """

    def __init__(self) -> None:
        self._cancelled = False
        self._lock = asyncio.Lock()

    @property
    def is_cancelled(self) -> bool:
        """취소 요청 여부"""
        return self._cancelled

    def cancel(self) -> None:
        """취소 요청"""
        self._cancelled = True
        logger.info("취소 요청됨")

    def reset(self) -> None:
        """취소 상태 초기화"""
        self._cancelled = False


# 진행 상태 콜백 타입
ProgressCallback = Callable[[TranslationProgress], None]


@dataclass
class TranslationResult:
    """번역 결과를 담는 데이터 클래스"""

    success: bool
    translated_pages: list[str] = field(default_factory=list)
    error_message: str | None = None
    total_chars_original: int = 0
    total_chars_translated: int = 0
    pages_count: int = 0
    chunks_count: int = 0


class TranslationPipeline:
    """
    번역 파이프라인

    PDF 로드, 텍스트 추출, 청킹, 번역, 결과 병합의 전체 워크플로우를 관리합니다.
    비동기 처리를 지원하며 진행 상태 콜백과 취소 기능을 제공합니다.

    Example:
        >>> pipeline = TranslationPipeline()
        >>> token = CancellationToken()
        >>> result = await pipeline.translate_pdf(
        ...     "input.pdf",
        ...     progress_callback=lambda p: print(p.message),
        ...     cancellation_token=token,
        ... )
    """

    def __init__(
        self,
        settings: Settings | None = None,
        llm_client: GGUFClient | None = None,
        extractor: PDFExtractor | None = None,
        chunker: TextChunker | None = None,
    ) -> None:
        """
        TranslationPipeline 초기화

        Args:
            settings: 설정 인스턴스
            llm_client: GGUF LLM 클라이언트 (DI용)
            extractor: PDF 추출기 (DI용)
            chunker: 텍스트 청커 (DI용)
        """
        self._settings = settings or get_settings()
        self._client = llm_client or GGUFClient(self._settings)
        self._extractor = extractor or PDFExtractor(self._settings)
        self._chunker = chunker or TextChunker(settings=self._settings)

        logger.info("TranslationPipeline 초기화 완료")

    def _report_progress(
        self,
        callback: ProgressCallback | None,
        progress: TranslationProgress,
    ) -> None:
        """진행 상태 콜백 호출"""
        if callback:
            try:
                callback(progress)
            except Exception as e:
                logger.warning("진행 상태 콜백 오류: %s", e)

    async def translate_pdf(
        self,
        pdf_path: Path | str,
        progress_callback: ProgressCallback | None = None,
        cancellation_token: CancellationToken | None = None,
    ) -> TranslationResult:
        """
        PDF 번역 실행

        Args:
            pdf_path: 입력 PDF 파일 경로
            progress_callback: 진행 상태 콜백 함수
            cancellation_token: 취소 토큰

        Returns:
            TranslationResult: 번역 결과
        """
        path = Path(pdf_path)
        logger.info("PDF 번역 시작: %s", path.name)

        try:
            # Phase 1: PDF 텍스트 추출
            self._report_progress(
                progress_callback,
                TranslationProgress(
                    status=TranslationStatus.EXTRACTING,
                    message="PDF에서 텍스트 추출 중...",
                ),
            )

            pages: list[PageContent] = list(self._extractor.extract(path))
            total_pages = len(pages)

            if not pages:
                return TranslationResult(
                    success=False,
                    error_message="PDF에서 텍스트를 추출할 수 없습니다.",
                )

            logger.info("텍스트 추출 완료: %d 페이지", total_pages)

            # 취소 확인
            if cancellation_token and cancellation_token.is_cancelled:
                return self._cancelled_result()

            # Phase 2: 텍스트 청킹
            self._report_progress(
                progress_callback,
                TranslationProgress(
                    status=TranslationStatus.CHUNKING,
                    total_pages=total_pages,
                    message="텍스트 분할 중...",
                ),
            )

            page_tuples = [(p.page_number, p.text) for p in pages]
            chunks: list[TextChunk] = self._chunker.chunk_pages(page_tuples)
            total_chunks = len(chunks)

            logger.info("청킹 완료: %d 청크", total_chunks)

            # 취소 확인
            if cancellation_token and cancellation_token.is_cancelled:
                return self._cancelled_result()

            # Phase 3: 번역 실행
            translated_chunks: list[str] = []
            total_original_chars = 0
            total_translated_chars = 0

            for idx, chunk in enumerate(chunks):
                # 취소 확인
                if cancellation_token and cancellation_token.is_cancelled:
                    logger.info("번역 취소됨: %d/%d 청크 완료", idx, total_chunks)
                    return self._cancelled_result(partial_pages=translated_chunks)

                # 진행 상태 보고
                percentage = (idx / total_chunks) * 100
                self._report_progress(
                    progress_callback,
                    TranslationProgress(
                        status=TranslationStatus.TRANSLATING,
                        current_page=chunk.page_number or 0,
                        total_pages=total_pages,
                        current_chunk=idx + 1,
                        total_chunks=total_chunks,
                        percentage=percentage,
                        message=f"번역 중... ({idx + 1}/{total_chunks})",
                    ),
                )

                # 번역 실행 (재시도 포함)
                translated_text = await self._translate_with_retry(chunk.text)
                translated_chunks.append(translated_text)

                total_original_chars += chunk.char_count
                total_translated_chars += len(translated_text)

            # 취소 확인
            if cancellation_token and cancellation_token.is_cancelled:
                return self._cancelled_result(partial_pages=translated_chunks)

            # Phase 4: 결과 병합 (페이지 단위)
            self._report_progress(
                progress_callback,
                TranslationProgress(
                    status=TranslationStatus.MERGING,
                    total_pages=total_pages,
                    total_chunks=total_chunks,
                    percentage=100.0,
                    message="번역 결과 병합 중...",
                ),
            )

            merged_pages = self._merge_chunks_to_pages(chunks, translated_chunks, total_pages)

            # 완료
            self._report_progress(
                progress_callback,
                TranslationProgress(
                    status=TranslationStatus.COMPLETED,
                    current_page=total_pages,
                    total_pages=total_pages,
                    current_chunk=total_chunks,
                    total_chunks=total_chunks,
                    percentage=100.0,
                    message="번역 완료!",
                ),
            )

            logger.info(
                "번역 완료: %d 페이지, %d자 -> %d자",
                total_pages,
                total_original_chars,
                total_translated_chars,
            )

            return TranslationResult(
                success=True,
                translated_pages=merged_pages,
                total_chars_original=total_original_chars,
                total_chars_translated=total_translated_chars,
                pages_count=total_pages,
                chunks_count=total_chunks,
            )

        except GGUFError as e:
            logger.error("GGUF 모델 오류: %s", e)
            self._report_progress(
                progress_callback,
                TranslationProgress(
                    status=TranslationStatus.ERROR,
                    message="번역 오류 발생",
                    error=str(e),
                ),
            )
            return TranslationResult(success=False, error_message=str(e))

        except Exception as e:
            logger.exception("번역 파이프라인 오류: %s", e)
            self._report_progress(
                progress_callback,
                TranslationProgress(
                    status=TranslationStatus.ERROR,
                    message="예기치 않은 오류 발생",
                    error=str(e),
                ),
            )
            return TranslationResult(success=False, error_message=str(e))

    async def _translate_with_retry(self, text: str) -> str:
        """재시도 로직 포함 번역"""
        max_retries = self._settings.max_retries
        last_error: Exception | None = None

        for attempt in range(max_retries):
            try:
                result = await self._client.translate_async(text)
                return result.translated_text
            except GGUFError as e:
                last_error = e
                logger.warning(
                    "번역 실패 (시도 %d/%d): %s",
                    attempt + 1,
                    max_retries,
                    e,
                )
                if attempt < max_retries - 1:
                    await asyncio.sleep(1.0 * (attempt + 1))  # 백오프

        raise last_error or GGUFError("번역 실패")

    def _merge_chunks_to_pages(
        self,
        chunks: list[TextChunk],
        translated: list[str],
        total_pages: int,
    ) -> list[str]:
        """청크를 페이지 단위로 병합"""
        # 페이지별로 청크 그룹화
        page_chunks: dict[int, list[str]] = {i: [] for i in range(1, total_pages + 1)}

        for chunk, trans_text in zip(chunks, translated):
            page_num = chunk.page_number or 1
            if page_num in page_chunks:
                page_chunks[page_num].append(trans_text)

        # 각 페이지의 청크를 연결
        merged = []
        for page_num in range(1, total_pages + 1):
            page_text = "\n\n".join(page_chunks[page_num])
            merged.append(page_text)

        return merged

    def _cancelled_result(
        self,
        partial_pages: list[str] | None = None,
    ) -> TranslationResult:
        """취소된 결과 생성"""
        return TranslationResult(
            success=False,
            translated_pages=partial_pages or [],
            error_message="사용자가 번역을 취소했습니다.",
        )

    def check_llm_connection(self) -> bool:
        """LLM 모델 로드 상태 확인"""
        return self._client.is_connected()

    # 하위 호환성을 위한 별칭
    check_ollama_connection = check_llm_connection

    def check_model_available(self) -> bool:
        """번역 모델 사용 가능 여부 확인"""
        return self._client.is_model_available()
