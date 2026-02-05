"""
애플리케이션 설정 모듈

pydantic-settings를 사용하여 타입 안전한 설정 관리를 제공합니다.
환경 변수 또는 .env 파일을 통해 설정을 오버라이드할 수 있습니다.
"""

import logging
import os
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
        LANG_TRANSLATOR_GGUF_MODEL_PATH=C:/models/qwen2.5-7b-instruct-q4_k_m.gguf
        LANG_TRANSLATOR_N_CTX=4096
    """

    model_config = SettingsConfigDict(
        env_prefix="LANG_TRANSLATOR_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # GGUF 모델 설정
    gguf_model_path: Path | None = Field(
        default=None,
        description="GGUF 모델 파일 경로",
    )
    model_name: str = Field(
        default="gguf-model",
        description="모델 식별자 (로깅/표시용)",
    )
    n_ctx: int = Field(
        default=4096,
        ge=512,
        le=32768,
        description="컨텍스트 윈도우 크기",
    )
    n_threads: int = Field(
        default=0,
        ge=0,
        le=64,
        description="CPU 스레드 수 (0이면 자동 감지)",
    )
    request_timeout: float = Field(
        default=120.0,
        ge=10.0,
        le=600.0,
        description="모델 생성 타임아웃 (초)",
    )

    @field_validator("n_threads", mode="before")
    @classmethod
    def validate_n_threads(cls, v: int) -> int:
        """n_threads 검증 및 자동 감지"""
        if v == 0:
            # 자동 감지: CPU 코어 수의 절반 사용 (최소 1, 최대 8)
            cpu_count = os.cpu_count() or 4
            return max(1, min(cpu_count // 2, 8))
        return v

    @field_validator("gguf_model_path", mode="before")
    @classmethod
    def validate_model_path(cls, v: str | Path | None) -> Path | None:
        """모델 경로 검증"""
        if v is None:
            return None
        path = Path(v) if isinstance(v, str) else v
        return path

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
