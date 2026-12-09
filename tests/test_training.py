from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from app.core.constants import FEATURE_COLUMNS, TARGET_COLUMN, TRAINING_COLUMNS
from app.core.model_loader import ModelStore
from ml.train import save_artifacts, train_from_frame


def synthetic_linear_frame(rows: int = 80) -> tuple[pd.DataFrame, dict[str, float], float]:
    rng = np.random.default_rng(2026)
    frame = pd.DataFrame(
        {
            "id": np.arange(1, rows + 1),
            "square_footage": rng.integers(900, 3000, rows),
            "bedrooms": rng.integers(1, 5, rows),
            "bathrooms": rng.choice([1.0, 1.5, 2.0, 2.5, 3.0], rows),
            "year_built": rng.integers(1975, 2015, rows),
            "lot_size": rng.integers(4000, 11000, rows).astype(float),
            "distance_to_city_center": np.round(rng.uniform(1.0, 9.0, rows), 1),
            "school_rating": np.round(rng.uniform(6.0, 9.5, rows), 1),
        }
    )
    coefficients = {
        "square_footage": 110.0,
        "bedrooms": 9000.0,
        "bathrooms": 15000.0,
        "year_built": 500.0,
        "lot_size": 3.0,
        "distance_to_city_center": -7000.0,
        "school_rating": 12000.0,
    }
    intercept = 20000.0
    frame[TARGET_COLUMN] = intercept + sum(
        frame[feature] * coefficient for feature, coefficient in coefficients.items()
    )
    return frame.loc[:, list(TRAINING_COLUMNS)], coefficients, intercept


def test_training_selects_linear_model_and_recovers_coefficients() -> None:
    frame, expected_coefficients, expected_intercept = synthetic_linear_frame()
    pipeline, metadata = train_from_frame(frame, random_state=42)

    assert metadata["algorithm"] == "LinearRegression"
    assert "cross_validation" not in metadata
    assert "cv_folds" not in metadata["evaluation"]
    assert metadata["dataset_samples"] == len(frame)
    assert metadata["training_samples"] == 64
    assert metadata["evaluation"]["training_samples"] == 64
    assert metadata["evaluation"]["test_samples"] == 16
    assert metadata["metrics"]["r2"] == pytest.approx(1.0, abs=1e-9)
    assert metadata["metrics"]["mae"] == pytest.approx(0.0, abs=1e-6)

    for feature, expected in expected_coefficients.items():
        assert metadata["coefficients"][feature] == pytest.approx(expected, abs=1e-4)
    assert metadata["intercept"] == pytest.approx(expected_intercept, abs=1e-4)
    assert pipeline.predict(frame.loc[:, list(FEATURE_COLUMNS)].head(2)).shape == (2,)


def test_artifacts_roundtrip_and_checksum_validation(tmp_path: Path) -> None:
    frame, _, _ = synthetic_linear_frame()
    pipeline, metadata = train_from_frame(frame)
    model_path, metadata_path = save_artifacts(tmp_path, pipeline, metadata)

    assert model_path.is_file()
    assert metadata_path.is_file()
    saved_metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    assert saved_metadata["model_sha256"]

    store = ModelStore(model_path, metadata_path)
    store.load()
    assert store.is_loaded
    records = frame.loc[:, list(FEATURE_COLUMNS)].head(3).to_dict(orient="records")
    store_predictions = store.predict(records)
    direct_predictions = pipeline.predict(frame.loc[:, list(FEATURE_COLUMNS)].head(3))
    assert store_predictions == pytest.approx(direct_predictions.tolist())

    # A stale/mismatched metadata checksum must prevent serving the artifact.
    saved_metadata["model_sha256"] = "0" * 64
    metadata_path.write_text(json.dumps(saved_metadata), encoding="utf-8")
    stale_store = ModelStore(model_path, metadata_path)
    stale_store.load()
    assert not stale_store.is_loaded
    assert "checksum" in (stale_store.load_error or "")
