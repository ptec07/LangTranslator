"""
Ollama API 클라이언트 모듈

로컬 Ollama 서버와 통신하여 텍스트 번역을 수행합니다.
동기 및 비동기 인터페이스를 모두 제공합니다.
"""

import logging
from dataclasses import dataclass
from typing import AsyncIterator, Iterator

import ollama
from ollama import ResponseError

from lang_translator.config.settings import Settings, get_settings

logger = logging.getLogger(__name__)


class OllamaError(Exception):
    """Ollama 관련 오류 기본 클래스"""

    pass


class OllamaConnectionError(OllamaError):
    """Ollama 서버 연결 실패"""

    pass


class OllamaModelError(OllamaError):
    """모델 관련 오류 (모델 없음, 로드 실패 등)"""

    pass


class OllamaTimeoutError(OllamaError):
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


class OllamaClient:
    """
    Ollama API 클라이언트

    로컬 Ollama 서버를 통해 LLM 기반 번역을 수행합니다.
    연결 상태 확인, 모델 검증, 번역 실행 기능을 제공합니다.

    Example:
        >>> client = OllamaClient()
        >>> if client.is_connected():
        ...     result = client.translate("Hello, world!")
        ...     print(result.translated_text)
    """

    def __init__(self, settings: Settings | None = None) -> None:
        """
        OllamaClient 초기화

        Args:
            settings: 설정 인스턴스. None이면 기본 설정 사용.
        """
        self._settings = settings or get_settings()
        self._client = ollama.Client(host=self._settings.ollama_host)
        self._async_client = ollama.AsyncClient(host=self._settings.ollama_host)
        self._model = self._settings.model_name

        logger.info(
            "OllamaClient 초기화 완료: host=%s, model=%s",
            self._settings.ollama_host,
            self._model,
        )

    @property
    def model(self) -> str:
        """현재 사용 중인 모델명"""
        return self._model

    @property
    def host(self) -> str:
        """Ollama 서버 호스트"""
        return self._settings.ollama_host

    def is_connected(self) -> bool:
        """
        Ollama 서버 연결 상태 확인

        Returns:
            bool: 연결 성공 시 True
        """
        try:
            self._client.list()
            return True
        except Exception as e:
            logger.warning("Ollama 서버 연결 실패: %s", e)
            return False

    def is_model_available(self) -> bool:
        """
        설정된 모델이 사용 가능한지 확인

        Returns:
            bool: 모델 사용 가능 시 True
        """
        try:
            models = self._client.list()
            model_names = [m.model for m in models.models]
            # 모델명의 태그 부분 제거하여 비교 (예: "qwen2.5:7b" -> "qwen2.5")
            base_model = self._model.split(":")[0]
            return any(base_model in name for name in model_names)
        except Exception as e:
            logger.warning("모델 목록 조회 실패: %s", e)
            return False

    def list_models(self) -> list[str]:
        """
        사용 가능한 모델 목록 반환

        Returns:
            list[str]: 설치된 모델명 목록

        Raises:
            OllamaConnectionError: 서버 연결 실패 시
        """
        try:
            models = self._client.list()
            return [m.model for m in models.models]
        except Exception as e:
            raise OllamaConnectionError(f"모델 목록 조회 실패: {e}") from e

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
            OllamaConnectionError: 서버 연결 실패 시
            OllamaModelError: 모델 오류 발생 시
            OllamaTimeoutError: 요청 타임아웃 시
        """
        if not text.strip():
            return TranslationResult(
                original_text=text,
                translated_text=text,
                model=self._model,
            )

        prompt = self._build_prompt(text)
        logger.debug("번역 요청: 길이=%d자", len(text))

        try:
            response = self._client.generate(
                model=self._model,
                prompt=prompt,
                options={
                    "temperature": self._settings.temperature,
                    "num_predict": len(text) * 3,  # 한국어는 영어보다 길어질 수 있음
                },
            )

            translated = response.response.strip()
            logger.debug("번역 완료: 원본=%d자 -> 번역=%d자", len(text), len(translated))

            return TranslationResult(
                original_text=text,
                translated_text=translated,
                model=self._model,
                tokens_used=response.eval_count if hasattr(response, "eval_count") else None,
            )

        except ResponseError as e:
            if "model" in str(e).lower():
                raise OllamaModelError(f"모델 오류: {e}") from e
            raise OllamaConnectionError(f"Ollama 오류: {e}") from e
        except TimeoutError as e:
            raise OllamaTimeoutError(f"요청 타임아웃: {e}") from e
        except Exception as e:
            raise OllamaConnectionError(f"번역 실패: {e}") from e

    async def translate_async(self, text: str) -> TranslationResult:
        """
        텍스트 번역 (비동기)

        Args:
            text: 번역할 영어 텍스트

        Returns:
            TranslationResult: 번역 결과

        Raises:
            OllamaConnectionError: 서버 연결 실패 시
            OllamaModelError: 모델 오류 발생 시
            OllamaTimeoutError: 요청 타임아웃 시
        """
        if not text.strip():
            return TranslationResult(
                original_text=text,
                translated_text=text,
                model=self._model,
            )

        prompt = self._build_prompt(text)
        logger.debug("비동기 번역 요청: 길이=%d자", len(text))

        try:
            response = await self._async_client.generate(
                model=self._model,
                prompt=prompt,
                options={
                    "temperature": self._settings.temperature,
                    "num_predict": len(text) * 3,
                },
            )

            translated = response.response.strip()
            logger.debug("비동기 번역 완료: 원본=%d자 -> 번역=%d자", len(text), len(translated))

            return TranslationResult(
                original_text=text,
                translated_text=translated,
                model=self._model,
                tokens_used=response.eval_count if hasattr(response, "eval_count") else None,
            )

        except ResponseError as e:
            if "model" in str(e).lower():
                raise OllamaModelError(f"모델 오류: {e}") from e
            raise OllamaConnectionError(f"Ollama 오류: {e}") from e
        except TimeoutError as e:
            raise OllamaTimeoutError(f"요청 타임아웃: {e}") from e
        except Exception as e:
            raise OllamaConnectionError(f"번역 실패: {e}") from e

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
            OllamaConnectionError: 서버 연결 실패 시
        """
        if not text.strip():
            yield text
            return

        prompt = self._build_prompt(text)

        try:
            stream = self._client.generate(
                model=self._model,
                prompt=prompt,
                options={"temperature": self._settings.temperature},
                stream=True,
            )

            for chunk in stream:
                if chunk.response:
                    yield chunk.response

        except Exception as e:
            raise OllamaConnectionError(f"스트리밍 번역 실패: {e}") from e

    async def translate_stream_async(self, text: str) -> AsyncIterator[str]:
        """
        스트리밍 번역 (비동기)

        Args:
            text: 번역할 영어 텍스트

        Yields:
            str: 번역된 텍스트 청크

        Raises:
            OllamaConnectionError: 서버 연결 실패 시
        """
        if not text.strip():
            yield text
            return

        prompt = self._build_prompt(text)

        try:
            stream = await self._async_client.generate(
                model=self._model,
                prompt=prompt,
                options={"temperature": self._settings.temperature},
                stream=True,
            )

            async for chunk in stream:
                if chunk.response:
                    yield chunk.response

        except Exception as e:
            raise OllamaConnectionError(f"비동기 스트리밍 번역 실패: {e}") from e

    def health_check(self) -> dict[str, bool | str]:
        """
        Ollama 서버 상태 종합 점검

        Returns:
            dict: 연결 상태, 모델 가용성 등 상태 정보
        """
        result = {
            "connected": False,
            "model_available": False,
            "model_name": self._model,
            "host": self._settings.ollama_host,
            "error": None,
        }

        try:
            result["connected"] = self.is_connected()
            if result["connected"]:
                result["model_available"] = self.is_model_available()
        except Exception as e:
            result["error"] = str(e)

        return result
