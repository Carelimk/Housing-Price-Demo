"""Environment-driven configuration for the inference service and ML tooling."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.constants import MODEL_FILE_NAME, MODEL_VERSION, SERVICE_NAME

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Runtime settings.

    Environment variable names are case-insensitive, so ``MAX_BATCH_SIZE`` maps
    to ``max_batch_size`` and ``MODEL_ARTIFACT_PATH`` to
    ``model_artifact_path``.
    """

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = SERVICE_NAME
    app_version: str = MODEL_VERSION

    # Only the ingestion/training commands need a database. The inference
    # service deliberately does not open a database connection.
    database_url: str | None = None

    model_artifact_path: Path = PROJECT_ROOT / "artifacts" / MODEL_FILE_NAME
    model_metadata_path: Path = PROJECT_ROOT / "artifacts" / "model_metadata.json"

    max_batch_size: int = Field(default=100, gt=0)
    log_level: str = "INFO"

    @field_validator("model_artifact_path", "model_metadata_path", mode="after")
    @classmethod
    def _resolve_model_path(cls, value: Path) -> Path:
        """Treat relative .env paths as project-root-relative, not cwd-relative."""

        return value if value.is_absolute() else PROJECT_ROOT / value


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings object."""

    return Settings()
