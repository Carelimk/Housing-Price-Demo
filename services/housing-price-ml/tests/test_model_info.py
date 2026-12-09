from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.core.constants import FEATURE_COLUMNS


def test_model_info_contract(client: TestClient) -> None:
    response = client.get("/api/v1/model-info")
    assert response.status_code == 200
    body = response.json()

    assert body["service_name"] == "housing-price-ML"
    assert body["target"] == "price"
    assert body["features"] == list(FEATURE_COLUMNS)
    assert set(body["coefficients"]) == set(FEATURE_COLUMNS)
    assert body["model_version"]
    assert body["algorithm"] == "LinearRegression"
    assert "cross_validation" not in body
    assert {"mae", "rmse", "r2"} == set(body["metrics"])
    assert body["metrics"]["mae"] >= 0
    assert body["metrics"]["rmse"] >= 0
    assert body["evaluation"]["training_samples"] > 0
    assert body["evaluation"]["test_samples"] > 0
    assert "cv_folds" not in body["evaluation"]
    assert (
        body["evaluation"]["training_samples"] + body["evaluation"]["test_samples"]
        == 50
    )
    assert set(body["feature_ranges"]) == set(FEATURE_COLUMNS)


def test_coefficients_reproduce_predictions(
    client: TestClient, valid_house: dict
) -> None:
    info = client.get("/api/v1/model-info").json()
    expected = info["intercept"] + sum(
        info["coefficients"][feature] * float(valid_house[feature])
        for feature in FEATURE_COLUMNS
    )
    response = client.post("/api/v1/predict", json={"houses": [valid_house]})
    assert response.status_code == 200
    assert response.json()["predictions"][0]["predicted_price"] == pytest.approx(
        expected, abs=0.05
    )


def test_model_info_unavailable_without_model(unavailable_client: TestClient) -> None:
    response = unavailable_client.get("/api/v1/model-info")
    assert response.status_code == 503
    assert response.json()["detail"] == "Model is not ready"
