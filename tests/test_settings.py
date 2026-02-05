"""
Settings 모듈 테스트

설정 로드, 유효성 검증, 기본값 테스트를 수행합니다.
"""

from pathlib import Path

import pytest

from lang_translator.config.settings import Settings, get_settings


class TestSettings:
    """Settings 클래스 테스트"""

    def test_default_values(self):
        """기본값이 올바르게 설정되는지 확인"""
        settings = Settings()

        assert settings.gguf_model_path is None
        assert settings.model_name == "gguf-model"
        assert settings.n_ctx == 4096
        # n_threads는 자동 감지되므로 값이 0이 아닌 양수
        assert settings.n_threads >= 1
        assert settings.chunk_size == 2000
        assert settings.temperature == 0.3
        assert settings.max_retries == 3
        assert settings.max_file_size_mb == 100
        assert settings.max_pages == 500
        assert settings.log_level == "INFO"

    def test_custom_values(self, temp_dir):
        """커스텀 값이 올바르게 설정되는지 확인"""
        model_path = temp_dir / "custom.gguf"
        settings = Settings(
            gguf_model_path=model_path,
            model_name="custom-model",
            n_ctx=8192,
            n_threads=4,
            chunk_size=1000,
        )

        assert settings.gguf_model_path == model_path
        assert settings.model_name == "custom-model"
        assert settings.n_ctx == 8192
        assert settings.n_threads == 4
        assert settings.chunk_size == 1000

    def test_n_ctx_minimum(self):
        """컨텍스트 크기 최소값 검증"""
        with pytest.raises(ValueError):
            Settings(n_ctx=256)  # 최소 512

    def test_n_ctx_maximum(self):
        """컨텍스트 크기 최대값 검증"""
        with pytest.raises(ValueError):
            Settings(n_ctx=65536)  # 최대 32768

    def test_n_threads_auto_detect(self):
        """n_threads 자동 감지 테스트"""
        settings = Settings(n_threads=0)
        # 자동 감지된 값은 1 이상 8 이하
        assert 1 <= settings.n_threads <= 8

    def test_n_threads_custom(self):
        """n_threads 커스텀 값 테스트"""
        settings = Settings(n_threads=6)
        assert settings.n_threads == 6

    def test_model_path_string_conversion(self, temp_dir):
        """문자열 경로가 Path로 변환되는지 확인"""
        path_str = str(temp_dir / "model.gguf")
        settings = Settings(gguf_model_path=path_str)
        assert isinstance(settings.gguf_model_path, Path)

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
