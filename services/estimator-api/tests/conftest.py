from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.db import get_db
from app.dependencies import get_ml_client, get_repository
from app.main import create_app
from app.ml_client import MlError, PredictResult


class FakeSession:
    def execute(self, *args, **kwargs):  # noqa: ANN002, ANN003
        return None


class FakeRepository:
    def __init__(self) -> None:
        self.records: dict = {}

    def create(self, **values):
        record = SimpleNamespace(
            id=uuid4(),
            created_at=datetime.now(timezone.utc),
            **values,
        )
        self.records[record.id] = record
        return record

    def list(self, *, limit: int, offset: int):
        records = sorted(
            self.records.values(),
            key=lambda record: record.created_at,
            reverse=True,
        )
        return records[offset : offset + limit], len(records)

    def get(self, estimate_id):
        return self.records.get(estimate_id)

    def get_many(self, ids):
        return [self.records[item] for item in ids if item in self.records]


class FakeMlClient:
    def __init__(self) -> None:
        self.healthy = True
        self.error: Exception | None = None
        self.calls: list[dict] = []

    def predict(self, house):
        self.calls.append(house)
        if self.error is not None:
            raise self.error
        return PredictResult(
            predicted_price=258061.41,
            warnings=[],
            model_version="1.0.0",
        )

    def model_info(self):
        if self.error is not None:
            raise self.error
        return {
            "service_name": "housing-price-ML",
            "model_name": "Housing Price Prediction",
            "model_version": "1.0.0",
            "algorithm": "LinearRegression",
            "target": "price",
            "features": [
                "square_footage",
                "bedrooms",
                "bathrooms",
                "year_built",
                "lot_size",
                "distance_to_city_center",
                "school_rating",
            ],
            "intercept": -4442157.37,
            "coefficients": {
                "square_footage": -174.73,
                "bedrooms": -7844.28,
                "bathrooms": 1068.8,
                "year_built": 2220.81,
                "lot_size": 41.84,
                "distance_to_city_center": 19602.87,
                "school_rating": 25338.6,
            },
            "metrics": {"mae": 7916.2, "rmse": 10277.05, "r2": 0.981124},
            "evaluation": {
                "method": "80/20 hold-out test",
                "training_samples": 40,
                "test_samples": 10,
            },
            "feature_ranges": {
                "square_footage": {"min": 980.0, "max": 2400.0},
                "bedrooms": {"min": 2.0, "max": 4.0},
                "bathrooms": {"min": 1.0, "max": 3.0},
                "year_built": {"min": 1978.0, "max": 2012.0},
                "lot_size": {"min": 4400.0, "max": 10500.0},
                "distance_to_city_center": {"min": 2.1, "max": 8.2},
                "school_rating": {"min": 6.5, "max": 9.1},
            },
        }

    def health(self):
        return self.healthy


@pytest.fixture()
def repository():
    return FakeRepository()


@pytest.fixture()
def ml_client():
    return FakeMlClient()


@pytest.fixture()
def client(repository, ml_client):
    app = create_app(
        Settings(
            database_url="postgresql+psycopg://housing:housing@localhost:5432/unused",
            ml_service_url="http://unused",
            max_history_limit=50,
        )
    )
    app.dependency_overrides[get_repository] = lambda: repository
    app.dependency_overrides[get_ml_client] = lambda: ml_client
    app.dependency_overrides[get_db] = lambda: FakeSession()
    with TestClient(app) as test_client:
        yield test_client
