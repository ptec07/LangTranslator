"""
Settings 모듈 테스트

설정 로드, 유효성 검증, 기본값 테스트를 수행합니다.
"""

import pytest

from lang_translator.config.settings import Settings, get_settings


class TestSettings:
    """Settings 클래스 테스트"""

    def test_default_values(self):
        """기본값이 올바르게 설정되는지 확인"""
        settings = Settings()

        assert settings.ollama_host == "http://localhost:11434"
        assert settings.model_name == "qwen2.5:7b-instruct-q4_K_M"
        assert settings.chunk_size == 2000
        assert settings.temperature == 0.3
        assert settings.max_retries == 3
        assert settings.max_file_size_mb == 100
        assert settings.max_pages == 500
        assert settings.log_level == "INFO"

    def test_custom_values(self):
        """커스텀 값이 올바르게 설정되는지 확인"""
        settings = Settings(
            ollama_host="http://custom:8080",
            model_name="custom-model",
            chunk_size=1000,
        )

        assert settings.ollama_host == "http://custom:8080"
        assert settings.model_name == "custom-model"
        assert settings.chunk_size == 1000

    def test_ollama_host_validation_http(self):
        """Ollama 호스트 URL 검증 - http"""
        settings = Settings(ollama_host="http://localhost:11434")
        assert settings.ollama_host == "http://localhost:11434"

    def test_ollama_host_validation_https(self):
        """Ollama 호스트 URL 검증 - https"""
        settings = Settings(ollama_host="https://secure.ollama.local")
        assert settings.ollama_host == "https://secure.ollama.local"

    def test_ollama_host_validation_invalid(self):
        """잘못된 Ollama 호스트 URL은 오류 발생"""
        with pytest.raises(ValueError, match="http://"):
            Settings(ollama_host="invalid-url")

    def test_ollama_host_trailing_slash_removed(self):
        """Ollama 호스트 URL 끝의 슬래시 제거"""
        settings = Settings(ollama_host="http://localhost:11434/")
        assert settings.ollama_host == "http://localhost:11434"

    def test_chunk_size_minimum(self):
        """청크 크기 최소값 검증"""
        with pytest.raises(ValueError):
            Settings(chunk_size=100)  # 최소 500

    def test_chunk_size_maximum(self):
        """청크 크기 최대값 검증"""
        with pytest.raises(ValueError):
            Settings(chunk_size=10000)  # 최대 5000

    def test_temperature_range(self):
        """온도 범위 검증"""
        # 유효 범위
        settings = Settings(temperature=0.0)
        assert settings.temperature == 0.0

        settings = Settings(temperature=2.0)
        assert settings.temperature == 2.0

        # 범위 초과
        with pytest.raises(ValueError):
            Settings(temperature=-0.1)

        with pytest.raises(ValueError):
            Settings(temperature=2.1)

    def test_get_max_file_size_bytes(self):
        """바이트 단위 파일 크기 계산"""
        settings = Settings(max_file_size_mb=10)
        assert settings.get_max_file_size_bytes() == 10 * 1024 * 1024

    def test_get_settings_singleton(self):
        """get_settings가 싱글톤 패턴인지 확인"""
        settings1 = get_settings()
        settings2 = get_settings()
        assert settings1 is settings2

    def test_log_level_valid_values(self):
        """유효한 로그 레벨 값"""
        for level in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
            settings = Settings(log_level=level)
            assert settings.log_level == level

    def test_log_level_invalid(self):
        """잘못된 로그 레벨은 오류 발생"""
        with pytest.raises(ValueError):
            Settings(log_level="INVALID")
