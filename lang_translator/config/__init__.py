"""
설정 관리 모듈

애플리케이션 설정을 pydantic-settings를 사용하여 관리합니다.
환경 변수 및 .env 파일을 통해 설정을 커스터마이징할 수 있습니다.
"""

from lang_translator.config.settings import Settings, get_settings

__all__ = ["Settings", "get_settings"]
