"""
GGUF 모델 클라이언트 모듈

llama-cpp-python을 사용하여 로컬 GGUF 모델로 텍스트 번역을 수행합니다.
동기 및 비동기 인터페이스를 모두 제공합니다.
"""

import asyncio
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import AsyncIterator, Iterator

from llama_cpp import Llama

from lang_translator.config.settings import Settings, get_settings

logger = logging.getLogger(__name__)


class GGUFError(Exception):
    """GGUF 관련 오류 기본 클래스"""

    pass


class GGUFConnectionError(GGUFError):
    """모델 로드 실패 (호환성을 위해 이름 유지)"""

    pass


class GGUFModelError(GGUFError):
    """모델 관련 오류 (파일 없음, 로드 실패 등)"""

    pass


class GGUFTimeoutError(GGUFError):
    """요청 타임아웃"""

    pass


@dataclass
class TranslationResult:
    """번역 결과를 담는 데이터 클래스"""

    original_text: str
    translated_text: str
    model: str
    tokens_used: int | None = None


# 번역 프롬프트 템플릿
TRANSLATION_PROMPT_TEMPLATE = """You are a professional English to Korean translator.
Translate the following English text to Korean accurately and naturally.
Preserve the original formatting, paragraphs, and structure.
Only output the translated Korean text without any explanations or notes.

English text to translate:
{text}

Korean translation:"""


class GGUFClient:
    """
    GGUF 모델 클라이언트

    로컬 GGUF 모델 파일을 직접 로드하여 LLM 기반 번역을 수행합니다.
    연결 상태 확인, 모델 검증, 번역 실행 기능을 제공합니다.

    Example:
        >>> client = GGUFClient()
        >>> if client.is_connected():
        ...     result = client.translate("Hello, world!")
        ...     print(result.translated_text)
    """

    def __init__(self, settings: Settings | None = None) -> None:
        """
        GGUFClient 초기화

        Args:
            settings: 설정 인스턴스. None이면 기본 설정 사용.
        """
        self._settings = settings or get_settings()
        self._model_path = self._settings.gguf_model_path
        self._model_name = self._settings.model_name
        self._llm: Llama | None = None
        self._loaded = False

        logger.info(
            "GGUFClient 초기화: model_path=%s, n_ctx=%d, n_threads=%d",
            self._model_path,
            self._settings.n_ctx,
            self._settings.n_threads,
        )

    def _ensure_model_loaded(self) -> None:
        """모델이 로드되었는지 확인하고, 필요시 로드"""
        if self._llm is not None:
            return

        if self._model_path is None:
            raise GGUFModelError(
                "GGUF 모델 경로가 설정되지 않았습니다. "
                "LANG_TRANSLATOR_GGUF_MODEL_PATH 환경 변수를 설정하세요."
            )

        if not self._model_path.exists():
            raise GGUFModelError(f"GGUF 모델 파일을 찾을 수 없습니다: {self._model_path}")

        try:
            logger.info("GGUF 모델 로딩 시작: %s", self._model_path)
            self._llm = Llama(
                model_path=str(self._model_path),
                n_ctx=self._settings.n_ctx,
                n_threads=self._settings.n_threads,
                verbose=False,
            )
            self._loaded = True
            logger.info("GGUF 모델 로딩 완료")
        except Exception as e:
            raise GGUFModelError(f"GGUF 모델 로드 실패: {e}") from e

    @property
    def model(self) -> str:
        """현재 사용 중인 모델명"""
        return self._model_name

    @property
    def model_path(self) -> Path | None:
        """GGUF 모델 파일 경로"""
        return self._model_path

    def is_connected(self) -> bool:
        """
        모델 로드 가능 상태 확인

        Returns:
            bool: 모델 로드 가능 시 True
        """
        try:
            self._ensure_model_loaded()
            return True
        except GGUFError as e:
            logger.warning("GGUF 모델 로드 불가: %s", e)
            return False

    def is_model_available(self) -> bool:
        """
        설정된 모델이 사용 가능한지 확인

        Returns:
            bool: 모델 파일 존재 시 True
        """
        if self._model_path is None:
            return False
        return self._model_path.exists()

    def list_models(self) -> list[str]:
        """
        사용 가능한 모델 목록 반환 (단일 모델만 지원)

        Returns:
            list[str]: 현재 설정된 모델명 목록

        Raises:
            GGUFConnectionError: 모델 경로 미설정 시
        """
        if self._model_path is None:
            raise GGUFConnectionError("GGUF 모델 경로가 설정되지 않았습니다.")

        if self._model_path.exists():
            return [self._model_name]
        return []

    def _build_prompt(self, text: str) -> str:
        """번역 프롬프트 생성"""
        return TRANSLATION_PROMPT_TEMPLATE.format(text=text)

    def translate(self, text: str) -> TranslationResult:
        """
        텍스트 번역 (동기)

        Args:
            text: 번역할 영어 텍스트

        Returns:
            TranslationResult: 번역 결과

        Raises:
            GGUFConnectionError: 모델 로드 실패 시
            GGUFModelError: 모델 오류 발생 시
            GGUFTimeoutError: 요청 타임아웃 시
        """
        if not text.strip():
            return TranslationResult(
                original_text=text,
                translated_text=text,
                model=self._model_name,
            )

        self._ensure_model_loaded()
        prompt = self._build_prompt(text)
        logger.debug("번역 요청: 길이=%d자", len(text))

        try:
            # 한국어는 영어보다 길어질 수 있음
            max_tokens = min(len(text) * 3, self._settings.n_ctx // 2)

            output = self._llm(
                prompt,
                max_tokens=max_tokens,
                temperature=self._settings.temperature,
                stop=["</s>", "\n\n\n"],
                echo=False,
            )

            translated = output["choices"][0]["text"].strip()
            tokens_used = output.get("usage", {}).get("completion_tokens")

            logger.debug("번역 완료: 원본=%d자 -> 번역=%d자", len(text), len(translated))

            return TranslationResult(
                original_text=text,
                translated_text=translated,
                model=self._model_name,
                tokens_used=tokens_used,
            )

        except TimeoutError as e:
            raise GGUFTimeoutError(f"요청 타임아웃: {e}") from e
        except Exception as e:
            raise GGUFConnectionError(f"번역 실패: {e}") from e

    async def translate_async(self, text: str) -> TranslationResult:
        """
        텍스트 번역 (비동기)

        llama-cpp-python은 동기 API만 제공하므로,
        스레드 풀에서 동기 메서드를 실행합니다.

        Args:
            text: 번역할 영어 텍스트

        Returns:
            TranslationResult: 번역 결과

        Raises:
            GGUFConnectionError: 모델 로드 실패 시
            GGUFModelError: 모델 오류 발생 시
            GGUFTimeoutError: 요청 타임아웃 시
        """
        # 스레드 풀에서 동기 translate 실행
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self.translate, text)

    def translate_stream(self, text: str) -> Iterator[str]:
        """
        스트리밍 번역 (동기)

        번역 결과를 토큰 단위로 스트리밍합니다.
        UI에서 실시간 번역 진행 상황을 표시하는 데 유용합니다.

        Args:
            text: 번역할 영어 텍스트

        Yields:
            str: 번역된 텍스트 청크

        Raises:
            GGUFConnectionError: 모델 로드 실패 시
        """
        if not text.strip():
            yield text
            return

        self._ensure_model_loaded()
        prompt = self._build_prompt(text)
        max_tokens = min(len(text) * 3, self._settings.n_ctx // 2)

        try:
            stream = self._llm(
                prompt,
                max_tokens=max_tokens,
                temperature=self._settings.temperature,
                stop=["</s>", "\n\n\n"],
                echo=False,
                stream=True,
            )

            for chunk in stream:
                token = chunk["choices"][0]["text"]
                if token:
                    yield token

        except Exception as e:
            raise GGUFConnectionError(f"스트리밍 번역 실패: {e}") from e

    async def translate_stream_async(self, text: str) -> AsyncIterator[str]:
        """
        스트리밍 번역 (비동기)

        Args:
            text: 번역할 영어 텍스트

        Yields:
            str: 번역된 텍스트 청크

        Raises:
            GGUFConnectionError: 모델 로드 실패 시
        """
        if not text.strip():
            yield text
            return

        # 동기 스트림을 비동기로 래핑
        loop = asyncio.get_event_loop()

        def stream_generator() -> Iterator[str]:
            yield from self.translate_stream(text)

        # 스레드 풀에서 스트림 실행
        stream = await loop.run_in_executor(
            None, lambda: list(stream_generator())
        )

        for chunk in stream:
            yield chunk

    def health_check(self) -> dict[str, bool | str | None]:
        """
        GGUF 모델 상태 종합 점검

        Returns:
            dict: 모델 로드 상태, 파일 가용성 등 상태 정보
        """
        result: dict[str, bool | str | None] = {
            "connected": False,
            "model_available": False,
            "model_name": self._model_name,
            "model_path": str(self._model_path) if self._model_path else None,
            "error": None,
        }

        try:
            result["model_available"] = self.is_model_available()
            result["connected"] = self.is_connected()
        except Exception as e:
            result["error"] = str(e)

        return result

    def __del__(self) -> None:
        """리소스 정리"""
        if self._llm is not None:
            # llama-cpp-python은 명시적 해제 불필요
            # Llama 객체가 가비지 컬렉션 시 자동 정리됨
            self._llm = None
            logger.debug("GGUFClient 리소스 정리 완료")
