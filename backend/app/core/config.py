from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "SENTINEL"
    app_version: str = "1.0.0"
    app_env: str = "development"
    database_url: str = "sqlite:///./sentinel.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174,http://localhost:3000"
    max_upload_size_mb: int = Field(default=10, ge=1, le=50)
    max_text_length: int = Field(default=100_000, ge=1000, le=500_000)
    external_verification_enabled: bool = True
    external_http_timeout_seconds: float = Field(default=6.0, ge=1.0, le=20.0)
    max_external_response_bytes: int = 512_000
    max_url_redirects: int = 4
    admin_api_key: str = "sentinel-admin-local-dev-key"
    log_level: str = "INFO"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
