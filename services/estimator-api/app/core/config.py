"""Environment-driven configuration for App 1."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "housing-estimator-api"
    app_version: str = "1.0.0"
    database_url: str = (
        "postgresql+psycopg://housing:housing@localhost:5432/housing_estimator_db"
    )
    ml_service_url: str = "http://localhost:8000"
    ml_timeout_seconds: float = Field(default=10.0, gt=0)
    max_history_limit: int = Field(default=50, ge=1)
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
