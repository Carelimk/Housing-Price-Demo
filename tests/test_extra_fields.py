from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


def test_extra_house_fields_are_ignored(client: TestClient, valid_house: dict) -> None:
    baseline = client.post("/api/v1/predict", json={"houses": [valid_house]})
    assert baseline.status_code == 200

    with_extras = dict(valid_house)
    with_extras.update({"id": 101, "price": 999999, "notes": "ignore me"})
    response = client.post("/api/v1/predict", json={"houses": [with_extras]})
    assert response.status_code == 200
    assert response.json()["predictions"][0]["predicted_price"] == pytest.approx(
        baseline.json()["predictions"][0]["predicted_price"], abs=0.01
    )


def test_extra_top_level_field_is_ignored(client: TestClient, valid_house: dict) -> None:
    baseline = client.post("/api/v1/predict", json={"houses": [valid_house]})
    response = client.post(
        "/api/v1/predict",
        json={"houses": [valid_house], "request_source": "swagger-demo"},
    )
    assert response.status_code == 200
    assert response.json()["predictions"][0]["predicted_price"] == pytest.approx(
        baseline.json()["predictions"][0]["predicted_price"], abs=0.01
    )


def test_id_and_price_do_not_affect_prediction(client: TestClient, valid_house: dict) -> None:
    plain = client.post("/api/v1/predict", json={"houses": [valid_house]})
    altered = dict(valid_house, id=999, price=1)
    response = client.post("/api/v1/predict", json={"houses": [altered]})
    assert response.status_code == 200
    assert response.json()["predictions"][0]["predicted_price"] == pytest.approx(
        plain.json()["predictions"][0]["predicted_price"], abs=0.01
    )
