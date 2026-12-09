"""Opt-in integration test for migrations + ingestion + database-backed training.

Run against a dedicated, migrated test database:
    $env:TEST_DATABASE_URL = "postgresql+psycopg://housing:housing@localhost:5432/housing_price_test"
    pytest -m integration
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from sqlalchemy import func, select

from ml.data_access import (
    as_records,
    create_db_engine,
    housing_training_data,
    load_training_frame,
)
from ml.ingest_training_data import read_and_validate_csv, upsert_records
from ml.train import train_from_frame

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET = PROJECT_ROOT / "data" / "House Price Dataset.csv"
TEST_URL = os.getenv("TEST_DATABASE_URL")

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not TEST_URL, reason="TEST_DATABASE_URL is not set"),
]


def test_ingest_is_idempotent_and_training_reads_database() -> None:
    engine = create_db_engine(TEST_URL)
    frame, errors, _ = read_and_validate_csv(DATASET)
    assert errors == []
    records = as_records(frame)

    with engine.begin() as connection:
        connection.execute(housing_training_data.delete())
        connection.execute(
            housing_training_data.insert(),
            records,
        )

    with engine.connect() as connection:
        count = connection.scalar(select(func.count()).select_from(housing_training_data))
    assert count == len(records)

    inserted, updated = upsert_records(engine, records)
    assert inserted == 0
    assert updated == len(records)

    loaded = load_training_frame(engine)
    assert len(loaded) == len(records)
    pipeline, metadata = train_from_frame(loaded, data_source="postgresql")
    assert pipeline is not None
    assert metadata["dataset_samples"] == len(records)
    assert metadata["training_samples"] == 40
    assert metadata["evaluation"]["training_samples"] == 40
    assert metadata["evaluation"]["test_samples"] == 10
