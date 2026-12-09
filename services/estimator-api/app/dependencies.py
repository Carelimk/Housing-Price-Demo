"""FastAPI dependency providers."""

from __future__ import annotations

from functools import lru_cache

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db import get_db
from app.ml_client import MlClient
from app.repository import EstimateRepository


@lru_cache
def get_ml_client() -> MlClient:
    settings = get_settings()
    return MlClient(settings.ml_service_url, settings.ml_timeout_seconds)


def get_repository(db: Session = Depends(get_db)) -> EstimateRepository:
    return EstimateRepository(db)
