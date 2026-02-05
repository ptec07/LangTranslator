"""
GGUFClient 모듈 테스트

GGUF 모델 클라이언트의 모델 로드, 확인, 번역 기능을 테스트합니다.
외부 의존성(llama-cpp-python)은 모킹하여 테스트합니다.
"""

from pathlib import Path
from unittest.mock import MagicMock, patch, AsyncMock

import pytest

from lang_translator.llm.gguf_client import (
    GGUFClient,
    GGUFConnectionError,
    GGUFError,
    GGUFModelError,
    TranslationResult,
    TRANSLATION_PROMPT_TEMPLATE,
)


class TestGGUFClient:
    """GGUFClient 테스트"""

    def test_init_default_settings(self):
        """기본 설정으로 초기화"""
        with patch("lang_translator.llm.gguf_client.Llama"):
            client = GGUFClient()
            assert client.model == "gguf-model"
            assert client.model_path is None

    def test_init_custom_settings(self, test_settings, temp_dir):
        """커스텀 설정으로 초기화"""
        # 더미 모델 파일 생성
        dummy_model = temp_dir / "test.gguf"
        dummy_model.touch()
        test_settings.gguf_model_path = dummy_model

        with patch("lang_translator.llm.gguf_client.Llama"):
            client = GGUFClient(settings=test_settings)
            assert client.model == "test-model"
            assert client.model_path == dummy_model

    def test_is_connected_success(self, test_settings, temp_dir):
        """연결 성공 테스트 (모델 로드 성공)"""
        # 더미 모델 파일 생성
        dummy_model = temp_dir / "test.gguf"
        dummy_model.touch()
        test_settings.gguf_model_path = dummy_model

        with patch("lang_translator.llm.gguf_client.Llama") as mock_llama:
            mock_llama.return_value = MagicMock()

            client = GGUFClient(settings=test_settings)
            assert client.is_connected() is True

    def test_is_connected_failure_no_path(self, test_settings):
        """연결 실패 테스트 - 모델 경로 없음"""
        test_settings.gguf_model_path = None

        with patch("lang_translator.llm.gguf_client.Llama"):
            client = GGUFClient(settings=test_settings)
            assert client.is_connected() is False

    def test_is_connected_failure_file_not_found(self, test_settings, temp_dir):
        """연결 실패 테스트 - 파일 없음"""
        test_settings.gguf_model_path = temp_dir / "nonexistent.gguf"

        with patch("lang_translator.llm.gguf_client.Llama"):
            client = GGUFClient(settings=test_settings)
            assert client.is_connected() is False

    def test_is_model_available_true(self, test_settings, temp_dir):
        """모델 존재 확인 - 성공"""
        dummy_model = temp_dir / "test.gguf"
        dummy_model.touch()
        test_settings.gguf_model_path = dummy_model

        with patch("lang_translator.llm.gguf_client.Llama"):
            client = GGUFClient(settings=test_settings)
            assert client.is_model_available() is True

    def test_is_model_available_false(self, test_settings, temp_dir):
        """모델 존재 확인 - 실패"""
        test_settings.gguf_model_path = temp_dir / "nonexistent.gguf"

        with patch("lang_translator.llm.gguf_client.Llama"):
            client = GGUFClient(settings=test_settings)
            assert client.is_model_available() is False

    def test_list_models(self, test_settings, temp_dir):
        """모델 목록 조회"""
        dummy_model = temp_dir / "test.gguf"
        dummy_model.touch()
        test_settings.gguf_model_path = dummy_model

        with patch("lang_translator.llm.gguf_client.Llama"):
            client = GGUFClient(settings=test_settings)
            models = client.list_models()

            assert len(models) == 1
            assert "test-model" in models

    def test_list_models_connection_error(self, test_settings):
        """모델 목록 조회 실패 - 경로 미설정"""
        test_settings.gguf_model_path = None

        with patch("lang_translator.llm.gguf_client.Llama"):
            client = GGUFClient(settings=test_settings)

            with pytest.raises(GGUFConnectionError):
                client.list_models()

    def test_translate_empty_text(self, test_settings, temp_dir):
        """빈 텍스트 번역"""
        dummy_model = temp_dir / "test.gguf"
        dummy_model.touch()
        test_settings.gguf_model_path = dummy_model

        with patch("lang_translator.llm.gguf_client.Llama"):
            client = GGUFClient(settings=test_settings)
            result = client.translate("")

            assert result.original_text == ""
            assert result.translated_text == ""

    def test_translate_whitespace_only(self, test_settings, temp_dir):
        """공백만 있는 텍스트 번역"""
        dummy_model = temp_dir / "test.gguf"
        dummy_model.touch()
        test_settings.gguf_model_path = dummy_model

        with patch("lang_translator.llm.gguf_client.Llama"):
            client = GGUFClient(settings=test_settings)
            result = client.translate("   ")

            assert result.original_text == "   "
            assert result.translated_text == "   "

    def test_translate_success(self, test_settings, temp_dir):
        """번역 성공"""
        dummy_model = temp_dir / "test.gguf"
        dummy_model.touch()
        test_settings.gguf_model_path = dummy_model

        with patch("lang_translator.llm.gguf_client.Llama") as mock_llama:
            mock_instance = MagicMock()
            mock_instance.return_value = {
                "choices": [{"text": "안녕하세요"}],
                "usage": {"completion_tokens": 10},
            }
            mock_llama.return_value = mock_instance

            client = GGUFClient(settings=test_settings)
            result = client.translate("Hello")

            assert result.original_text == "Hello"
            assert result.translated_text == "안녕하세요"
            assert result.model == "test-model"
            assert result.tokens_used == 10

    def test_translate_model_error(self, test_settings):
        """번역 중 모델 오류 - 경로 미설정"""
        test_settings.gguf_model_path = None

        with patch("lang_translator.llm.gguf_client.Llama"):
            client = GGUFClient(settings=test_settings)

            with pytest.raises(GGUFModelError):
                client.translate("Hello")

    def test_build_prompt(self, test_settings, temp_dir):
        """프롬프트 생성 확인"""
        dummy_model = temp_dir / "test.gguf"
        dummy_model.touch()
        test_settings.gguf_model_path = dummy_model

        with patch("lang_translator.llm.gguf_client.Llama"):
            client = GGUFClient(settings=test_settings)
            prompt = client._build_prompt("Test text")

            assert "Test text" in prompt
            assert "Korean" in prompt
            assert "English" in prompt

    def test_health_check(self, test_settings, temp_dir):
        """헬스 체크"""
        dummy_model = temp_dir / "test.gguf"
        dummy_model.touch()
        test_settings.gguf_model_path = dummy_model

        with patch("lang_translator.llm.gguf_client.Llama") as mock_llama:
            mock_llama.return_value = MagicMock()

            client = GGUFClient(settings=test_settings)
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
class TestGGUFClientAsync:
    """GGUFClient 비동기 메서드 테스트"""

    async def test_translate_async_empty(self, test_settings, temp_dir):
        """비동기 빈 텍스트 번역"""
        dummy_model = temp_dir / "test.gguf"
        dummy_model.touch()
        test_settings.gguf_model_path = dummy_model

        with patch("lang_translator.llm.gguf_client.Llama"):
            client = GGUFClient(settings=test_settings)
            result = await client.translate_async("")

            assert result.translated_text == ""

    async def test_translate_async_success(self, test_settings, temp_dir):
        """비동기 번역 성공"""
        dummy_model = temp_dir / "test.gguf"
        dummy_model.touch()
        test_settings.gguf_model_path = dummy_model

        with patch("lang_translator.llm.gguf_client.Llama") as mock_llama:
            mock_instance = MagicMock()
            mock_instance.return_value = {
                "choices": [{"text": "안녕하세요"}],
                "usage": {"completion_tokens": 10},
            }
            mock_llama.return_value = mock_instance

            client = GGUFClient(settings=test_settings)
            result = await client.translate_async("Hello")

            assert result.translated_text == "안녕하세요"
