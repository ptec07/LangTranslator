"""
애플리케이션 설정 모듈

pydantic-settings를 사용하여 타입 안전한 설정 관리를 제공합니다.
환경 변수 또는 .env 파일을 통해 설정을 오버라이드할 수 있습니다.
"""

import logging
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    애플리케이션 전역 설정

    환경 변수 또는 .env 파일을 통해 설정을 변경할 수 있습니다.
    모든 설정은 LANG_TRANSLATOR_ 접두사를 사용합니다.

    예시:
        LANG_TRANSLATOR_OLLAMA_HOST=http://localhost:11434
        LANG_TRANSLATOR_MODEL_NAME=qwen2.5:7b-instruct-q4_K_M
    """

    model_config = SettingsConfigDict(
        env_prefix="LANG_TRANSLATOR_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Ollama 서버 설정
    ollama_host: str = Field(
        default="http://localhost:11434",
        description="Ollama 서버 주소",
    )
    model_name: str = Field(
        default="qwen2.5:7b-instruct-q4_K_M",
        description="번역에 사용할 LLM 모델명",
    )
    request_timeout: float = Field(
        default=120.0,
        ge=10.0,
        le=600.0,
        description="Ollama API 요청 타임아웃 (초)",
    )

    # 번역 설정
    chunk_size: int = Field(
        default=2000,
        ge=500,
        le=5000,
        description="텍스트 청크 최대 크기 (문자 수)",
    )
    temperature: float = Field(
        default=0.3,
        ge=0.0,
        le=2.0,
        description="LLM 생성 온도 (낮을수록 일관성 높음)",
    )
    max_retries: int = Field(
        default=3,
        ge=1,
        le=10,
        description="번역 실패 시 최대 재시도 횟수",
    )

    # PDF 처리 설정
    max_file_size_mb: int = Field(
        default=100,
        ge=1,
        le=500,
        description="처리 가능한 최대 PDF 파일 크기 (MB)",
    )
    max_pages: int = Field(
        default=500,
        ge=1,
        le=2000,
        description="처리 가능한 최대 페이지 수",
    )

    # UI 설정
    window_width: int = Field(
        default=1400,
        ge=800,
        description="메인 윈도우 기본 너비",
    )
    window_height: int = Field(
        default=900,
        ge=600,
        description="메인 윈도우 기본 높이",
    )

    # 로깅 설정
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="로깅 레벨",
    )
    log_file: Path | None = Field(
        default=None,
        description="로그 파일 경로 (None이면 콘솔만 출력)",
    )

    @field_validator("ollama_host")
    @classmethod
    def validate_ollama_host(cls, v: str) -> str:
        """Ollama 호스트 URL 검증"""
        if not v.startswith(("http://", "https://")):
            raise ValueError("ollama_host는 http:// 또는 https://로 시작해야 합니다")
        return v.rstrip("/")

    def get_max_file_size_bytes(self) -> int:
        """최대 파일 크기를 바이트 단위로 반환"""
        return self.max_file_size_mb * 1024 * 1024

    def setup_logging(self) -> None:
        """로깅 설정 초기화"""
        handlers: list[logging.Handler] = [logging.StreamHandler()]

        if self.log_file:
            self.log_file.parent.mkdir(parents=True, exist_ok=True)
            handlers.append(logging.FileHandler(self.log_file, encoding="utf-8"))

        logging.basicConfig(
            level=getattr(logging, self.log_level),
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
            handlers=handlers,
            force=True,
        )


@lru_cache
def get_settings() -> Settings:
    """
    캐시된 Settings 인스턴스 반환

    싱글톤 패턴으로 애플리케이션 전체에서 동일한 설정 인스턴스를 공유합니다.

    Returns:
        Settings: 애플리케이션 설정 인스턴스
    """
    return Settings()
