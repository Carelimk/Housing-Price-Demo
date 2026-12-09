"""Shared pytest fixtures."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"


@pytest.fixture(scope="session")
def artifacts_dir() -> Path:
    model_path = ARTIFACTS_DIR / "model.joblib"
    metadata_path = ARTIFACTS_DIR / "model_metadata.json"
    if not model_path.is_file() or not metadata_path.is_file():
        pytest.fail(
            "Model artifacts are missing. Run `python -m ml.train` (or the CSV "
            "fallback) before running the API tests."
        )
    return ARTIFACTS_DIR


def _settings(max_batch_size: int = 100) -> Settings:
    return Settings(
        model_artifact_path=ARTIFACTS_DIR / "model.joblib",
        model_metadata_path=ARTIFACTS_DIR / "model_metadata.json",
        max_batch_size=max_batch_size,
    )


@pytest.fixture()
def client(artifacts_dir: Path) -> Iterator[TestClient]:
    with TestClient(create_app(_settings())) as test_client:
        yield test_client


@pytest.fixture()
def limited_client(artifacts_dir: Path) -> Iterator[TestClient]:
    with TestClient(create_app(_settings(max_batch_size=2))) as test_client:
        yield test_client


@pytest.fixture()
def unavailable_client(tmp_path: Path) -> Iterator[TestClient]:
    settings = Settings(
        model_artifact_path=tmp_path / "missing.joblib",
        model_metadata_path=tmp_path / "missing.json",
    )
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture()
def valid_house() -> dict[str, float | int]:
    return {
        "square_footage": 1550,
        "bedrooms": 3,
        "bathrooms": 2,
        "year_built": 1997,
        "lot_size": 6800,
        "distance_to_city_center": 4.1,
        "school_rating": 7.6,
    }
