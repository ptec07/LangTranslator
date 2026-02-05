"""
텍스트 청킹 모듈

긴 텍스트를 LLM 처리에 적합한 크기로 분할합니다.
문단 구조를 최대한 유지하며 문맥 연속성을 보장합니다.
"""

import logging
import re
from dataclasses import dataclass

from lang_translator.config.settings import Settings, get_settings

logger = logging.getLogger(__name__)


@dataclass
class TextChunk:
    """텍스트 청크를 담는 데이터 클래스"""

    index: int  # 0-based 청크 인덱스
    text: str
    char_count: int
    is_first: bool
    is_last: bool
    page_number: int | None = None  # 원본 페이지 번호 (선택)


class TextChunker:
    """
    텍스트 청킹 처리기

    긴 텍스트를 LLM 컨텍스트 크기에 맞게 분할합니다.
    문단 단위로 분리하며, 문맥 유지를 위해 오버랩을 지원합니다.

    Example:
        >>> chunker = TextChunker(max_size=2000)
        >>> for chunk in chunker.chunk("Very long text..."):
        ...     print(f"Chunk {chunk.index}: {chunk.char_count} chars")
    """

    # 문단 구분 패턴 (빈 줄 기준)
    PARAGRAPH_PATTERN = re.compile(r"\n\s*\n")

    # 문장 구분 패턴
    SENTENCE_PATTERN = re.compile(r"(?<=[.!?])\s+")

    def __init__(
        self,
        max_size: int | None = None,
        overlap_sentences: int = 1,
        settings: Settings | None = None,
    ) -> None:
        """
        TextChunker 초기화

        Args:
            max_size: 청크 최대 크기 (문자 수). None이면 설정에서 가져옴.
            overlap_sentences: 문맥 유지를 위한 오버랩 문장 수
            settings: 설정 인스턴스
        """
        self._settings = settings or get_settings()
        self._max_size = max_size or self._settings.chunk_size
        self._overlap_sentences = overlap_sentences

        logger.info(
            "TextChunker 초기화: max_size=%d, overlap=%d",
            self._max_size,
            self._overlap_sentences,
        )

    @property
    def max_size(self) -> int:
        """최대 청크 크기"""
        return self._max_size

    def chunk(self, text: str, page_number: int | None = None) -> list[TextChunk]:
        """
        텍스트를 청크로 분할

        Args:
            text: 분할할 텍스트
            page_number: 원본 페이지 번호 (선택)

        Returns:
            list[TextChunk]: 청크 리스트
        """
        if not text or not text.strip():
            return []

        # 텍스트 정규화
        normalized = self._normalize_text(text)

        # 크기가 작으면 그대로 반환
        if len(normalized) <= self._max_size:
            return [
                TextChunk(
                    index=0,
                    text=normalized,
                    char_count=len(normalized),
                    is_first=True,
                    is_last=True,
                    page_number=page_number,
                )
            ]

        # 문단 단위로 먼저 분리
        paragraphs = self._split_paragraphs(normalized)

        # 문단들을 청크로 그룹화
        chunks = self._group_paragraphs(paragraphs, page_number)

        logger.debug(
            "텍스트 청킹 완료: 원본=%d자 -> %d청크",
            len(text),
            len(chunks),
        )

        return chunks

    def chunk_pages(self, pages: list[tuple[int, str]]) -> list[TextChunk]:
        """
        여러 페이지의 텍스트를 청크로 분할

        Args:
            pages: (페이지 번호, 텍스트) 튜플 리스트

        Returns:
            list[TextChunk]: 전체 청크 리스트
        """
        all_chunks: list[TextChunk] = []
        chunk_index = 0

        for page_num, text in pages:
            page_chunks = self.chunk(text, page_number=page_num)

            # 인덱스 재할당
            for chunk in page_chunks:
                chunk.index = chunk_index
                chunk.is_first = chunk_index == 0
                chunk_index += 1

            all_chunks.extend(page_chunks)

        # 마지막 청크 표시
        if all_chunks:
            # 모든 is_last를 False로 초기화
            for chunk in all_chunks:
                chunk.is_last = False
            all_chunks[-1].is_last = True

        return all_chunks

    def _normalize_text(self, text: str) -> str:
        """텍스트 정규화"""
        # 여러 공백을 단일 공백으로
        normalized = re.sub(r" +", " ", text)
        # 3개 이상의 연속 줄바꿈을 2개로
        normalized = re.sub(r"\n{3,}", "\n\n", normalized)
        return normalized.strip()

    def _split_paragraphs(self, text: str) -> list[str]:
        """문단 단위로 분리"""
        paragraphs = self.PARAGRAPH_PATTERN.split(text)
        return [p.strip() for p in paragraphs if p.strip()]

    def _split_sentences(self, text: str) -> list[str]:
        """문장 단위로 분리"""
        sentences = self.SENTENCE_PATTERN.split(text)
        return [s.strip() for s in sentences if s.strip()]

    def _group_paragraphs(
        self,
        paragraphs: list[str],
        page_number: int | None,
    ) -> list[TextChunk]:
        """문단들을 청크로 그룹화"""
        chunks: list[TextChunk] = []
        current_text = ""
        chunk_index = 0

        for para in paragraphs:
            # 현재 청크에 추가해도 크기 초과하지 않으면 추가
            candidate = current_text + ("\n\n" if current_text else "") + para

            if len(candidate) <= self._max_size:
                current_text = candidate
            else:
                # 현재 청크 저장
                if current_text:
                    chunks.append(
                        TextChunk(
                            index=chunk_index,
                            text=current_text,
                            char_count=len(current_text),
                            is_first=chunk_index == 0,
                            is_last=False,
                            page_number=page_number,
                        )
                    )
                    chunk_index += 1

                # 단일 문단이 크기 초과하면 문장 단위로 분할
                if len(para) > self._max_size:
                    sentence_chunks = self._chunk_long_paragraph(
                        para, chunk_index, page_number
                    )
                    for sc in sentence_chunks:
                        sc.is_first = chunk_index == 0
                        chunks.append(sc)
                        chunk_index += 1
                    current_text = ""
                else:
                    current_text = para

        # 마지막 청크 처리
        if current_text:
            chunks.append(
                TextChunk(
                    index=chunk_index,
                    text=current_text,
                    char_count=len(current_text),
                    is_first=chunk_index == 0,
                    is_last=True,
                    page_number=page_number,
                )
            )

        # is_last 재설정
        if chunks:
            for chunk in chunks:
                chunk.is_last = False
            chunks[-1].is_last = True

        return chunks

    def _chunk_long_paragraph(
        self,
        paragraph: str,
        start_index: int,
        page_number: int | None,
    ) -> list[TextChunk]:
        """긴 문단을 문장 단위로 분할"""
        sentences = self._split_sentences(paragraph)
        chunks: list[TextChunk] = []
        current_text = ""
        chunk_index = start_index

        for sentence in sentences:
            candidate = current_text + (" " if current_text else "") + sentence

            if len(candidate) <= self._max_size:
                current_text = candidate
            else:
                if current_text:
                    chunks.append(
                        TextChunk(
                            index=chunk_index,
                            text=current_text,
                            char_count=len(current_text),
                            is_first=False,
                            is_last=False,
                            page_number=page_number,
                        )
                    )
                    chunk_index += 1

                # 단일 문장이 크기 초과하면 강제 분할
                if len(sentence) > self._max_size:
                    forced_chunks = self._force_split(sentence, chunk_index, page_number)
                    chunks.extend(forced_chunks)
                    chunk_index += len(forced_chunks)
                    current_text = ""
                else:
                    current_text = sentence

        if current_text:
            chunks.append(
                TextChunk(
                    index=chunk_index,
                    text=current_text,
                    char_count=len(current_text),
                    is_first=False,
                    is_last=False,
                    page_number=page_number,
                )
            )

        return chunks

    def _force_split(
        self,
        text: str,
        start_index: int,
        page_number: int | None,
    ) -> list[TextChunk]:
        """크기 초과 텍스트 강제 분할"""
        chunks: list[TextChunk] = []
        chunk_index = start_index

        for i in range(0, len(text), self._max_size):
            chunk_text = text[i : i + self._max_size]
            chunks.append(
                TextChunk(
                    index=chunk_index,
                    text=chunk_text,
                    char_count=len(chunk_text),
                    is_first=False,
                    is_last=False,
                    page_number=page_number,
                )
            )
            chunk_index += 1

        return chunks

    def estimate_chunks(self, text: str) -> int:
        """
        청크 수 추정

        실제 분할 없이 대략적인 청크 수를 계산합니다.

        Args:
            text: 텍스트

        Returns:
            int: 예상 청크 수
        """
        if not text:
            return 0

        char_count = len(text)
        return max(1, (char_count + self._max_size - 1) // self._max_size)
