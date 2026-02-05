"""
OllamaClient 모듈 테스트

Ollama API 클라이언트의 연결, 모델 확인, 번역 기능을 테스트합니다.
외부 의존성(Ollama 서버)은 모킹하여 테스트합니다.
"""

from unittest.mock import MagicMock, patch, AsyncMock

import pytest

from lang_translator.llm.ollama_client import (
    OllamaClient,
    OllamaConnectionError,
    OllamaError,
    TranslationResult,
    TRANSLATION_PROMPT_TEMPLATE,
)


class TestOllamaClient:
    """OllamaClient 테스트"""

    def test_init_default_settings(self):
        """기본 설정으로 초기화"""
        with patch("lang_translator.llm.ollama_client.ollama"):
            client = OllamaClient()
            assert client.model == "qwen2.5:7b-instruct-q4_K_M"
            assert "localhost" in client.host

    def test_init_custom_settings(self, test_settings):
        """커스텀 설정으로 초기화"""
        with patch("lang_translator.llm.ollama_client.ollama"):
            client = OllamaClient(settings=test_settings)
            assert client.model == "test-model"
            assert client.host == "http://localhost:11434"

    def test_is_connected_success(self, test_settings):
        """연결 성공 테스트"""
        with patch("lang_translator.llm.ollama_client.ollama") as mock_ollama:
            mock_client = MagicMock()
            mock_client.list.return_value = MagicMock(models=[])
            mock_ollama.Client.return_value = mock_client

            client = OllamaClient(settings=test_settings)
            assert client.is_connected() is True

    def test_is_connected_failure(self, test_settings):
        """연결 실패 테스트"""
        with patch("lang_translator.llm.ollama_client.ollama") as mock_ollama:
            mock_client = MagicMock()
            mock_client.list.side_effect = Exception("Connection refused")
            mock_ollama.Client.return_value = mock_client

            client = OllamaClient(settings=test_settings)
            assert client.is_connected() is False

    def test_is_model_available_true(self, test_settings):
        """모델 존재 확인 - 성공"""
        with patch("lang_translator.llm.ollama_client.ollama") as mock_ollama:
            mock_model = MagicMock()
            mock_model.model = "test-model:latest"

            mock_client = MagicMock()
            mock_client.list.return_value = MagicMock(models=[mock_model])
            mock_ollama.Client.return_value = mock_client

            client = OllamaClient(settings=test_settings)
            assert client.is_model_available() is True

    def test_is_model_available_false(self, test_settings):
        """모델 존재 확인 - 실패"""
        with patch("lang_translator.llm.ollama_client.ollama") as mock_ollama:
            mock_model = MagicMock()
            mock_model.model = "other-model:latest"

            mock_client = MagicMock()
            mock_client.list.return_value = MagicMock(models=[mock_model])
            mock_ollama.Client.return_value = mock_client

            client = OllamaClient(settings=test_settings)
            assert client.is_model_available() is False

    def test_list_models(self, test_settings):
        """모델 목록 조회"""
        with patch("lang_translator.llm.ollama_client.ollama") as mock_ollama:
            mock_models = [
                MagicMock(model="model1:latest"),
                MagicMock(model="model2:7b"),
            ]

            mock_client = MagicMock()
            mock_client.list.return_value = MagicMock(models=mock_models)
            mock_ollama.Client.return_value = mock_client

            client = OllamaClient(settings=test_settings)
            models = client.list_models()

            assert len(models) == 2
            assert "model1:latest" in models
            assert "model2:7b" in models

    def test_list_models_connection_error(self, test_settings):
        """모델 목록 조회 실패"""
        with patch("lang_translator.llm.ollama_client.ollama") as mock_ollama:
            mock_client = MagicMock()
            mock_client.list.side_effect = Exception("Connection error")
            mock_ollama.Client.return_value = mock_client

            client = OllamaClient(settings=test_settings)

            with pytest.raises(OllamaConnectionError):
                client.list_models()

    def test_translate_empty_text(self, test_settings):
        """빈 텍스트 번역"""
        with patch("lang_translator.llm.ollama_client.ollama"):
            client = OllamaClient(settings=test_settings)
            result = client.translate("")

            assert result.original_text == ""
            assert result.translated_text == ""

    def test_translate_whitespace_only(self, test_settings):
        """공백만 있는 텍스트 번역"""
        with patch("lang_translator.llm.ollama_client.ollama"):
            client = OllamaClient(settings=test_settings)
            result = client.translate("   ")

            assert result.original_text == "   "
            assert result.translated_text == "   "

    def test_translate_success(self, test_settings):
        """번역 성공"""
        with patch("lang_translator.llm.ollama_client.ollama") as mock_ollama:
            mock_response = MagicMock()
            mock_response.response = "안녕하세요"
            mock_response.eval_count = 10

            mock_client = MagicMock()
            mock_client.generate.return_value = mock_response
            mock_ollama.Client.return_value = mock_client

            client = OllamaClient(settings=test_settings)
            result = client.translate("Hello")

            assert result.original_text == "Hello"
            assert result.translated_text == "안녕하세요"
            assert result.model == "test-model"
            assert result.tokens_used == 10

    def test_translate_connection_error(self, test_settings):
        """번역 중 연결 오류"""
        with patch("lang_translator.llm.ollama_client.ollama") as mock_ollama:
            mock_client = MagicMock()
            mock_client.generate.side_effect = Exception("Connection failed")
            mock_ollama.Client.return_value = mock_client

            client = OllamaClient(settings=test_settings)

            with pytest.raises(OllamaConnectionError):
                client.translate("Hello")

    def test_build_prompt(self, test_settings):
        """프롬프트 생성 확인"""
        with patch("lang_translator.llm.ollama_client.ollama"):
            client = OllamaClient(settings=test_settings)
            prompt = client._build_prompt("Test text")

            assert "Test text" in prompt
            assert "Korean" in prompt
            assert "English" in prompt

    def test_health_check(self, test_settings):
        """헬스 체크"""
        with patch("lang_translator.llm.ollama_client.ollama") as mock_ollama:
            mock_model = MagicMock()
            mock_model.model = "test-model:latest"

            mock_client = MagicMock()
            mock_client.list.return_value = MagicMock(models=[mock_model])
            mock_ollama.Client.return_value = mock_client

            client = OllamaClient(settings=test_settings)
            health = client.health_check()

            assert health["connected"] is True
            assert health["model_available"] is True
            assert health["model_name"] == "test-model"
            assert health["error"] is None


class TestTranslationResult:
    """TranslationResult 데이터클래스 테스트"""

    def test_creation(self):
        """결과 객체 생성"""
        result = TranslationResult(
            original_text="Hello",
            translated_text="안녕하세요",
            model="test-model",
            tokens_used=10,
        )

        assert result.original_text == "Hello"
        assert result.translated_text == "안녕하세요"
        assert result.model == "test-model"
        assert result.tokens_used == 10

    def test_optional_tokens(self):
        """tokens_used 선택 필드"""
        result = TranslationResult(
            original_text="Hi",
            translated_text="안녕",
            model="test",
        )

        assert result.tokens_used is None


@pytest.mark.asyncio
class TestOllamaClientAsync:
    """OllamaClient 비동기 메서드 테스트"""

    async def test_translate_async_empty(self, test_settings):
        """비동기 빈 텍스트 번역"""
        with patch("lang_translator.llm.ollama_client.ollama"):
            client = OllamaClient(settings=test_settings)
            result = await client.translate_async("")

            assert result.translated_text == ""

    async def test_translate_async_success(self, test_settings):
        """비동기 번역 성공"""
        with patch("lang_translator.llm.ollama_client.ollama") as mock_ollama:
            mock_response = MagicMock()
            mock_response.response = "안녕하세요"
            mock_response.eval_count = 10

            mock_async_client = MagicMock()
            mock_async_client.generate = AsyncMock(return_value=mock_response)
            mock_ollama.AsyncClient.return_value = mock_async_client

            client = OllamaClient(settings=test_settings)
            result = await client.translate_async("Hello")

            assert result.translated_text == "안녕하세요"
