from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


def test_single_prediction(client: TestClient, valid_house: dict) -> None:
    response = client.post("/api/v1/predict", json={"houses": [valid_house]})
    assert response.status_code == 200
    body = response.json()
    assert body["service_name"] == "housing-price-ML"
    assert len(body["predictions"]) == 1
    prediction = body["predictions"][0]
    assert prediction["house_index"] == 0
    assert prediction["predicted_price"] > 0
    assert isinstance(prediction["warnings"], list)


def test_fractional_bedrooms_are_accepted(client: TestClient, valid_house: dict) -> None:
    valid_house["bedrooms"] = 3.5
    response = client.post("/api/v1/predict", json={"houses": [valid_house]})
    assert response.status_code == 200
    assert response.json()["predictions"][0]["predicted_price"] > 0


def test_batch_preserves_order_and_matches_single_calls(
    client: TestClient, valid_house: dict
) -> None:
    second_house = {
        "square_footage": 2300,
        "bedrooms": 4,
        "bathrooms": 3,
        "year_built": 2013,
        "lot_size": 10300,
        "distance_to_city_center": 8.0,
        "school_rating": 9.2,
    }
    batch = client.post("/api/v1/predict", json={"houses": [valid_house, second_house]})
    assert batch.status_code == 200
    predictions = batch.json()["predictions"]
    assert [item["house_index"] for item in predictions] == [0, 1]

    first_single = client.post("/api/v1/predict", json={"houses": [valid_house]}).json()
    second_single = client.post("/api/v1/predict", json={"houses": [second_house]}).json()
    assert predictions[0]["predicted_price"] == pytest.approx(
        first_single["predictions"][0]["predicted_price"], abs=0.01
    )
    assert predictions[1]["predicted_price"] == pytest.approx(
        second_single["predictions"][0]["predicted_price"], abs=0.01
    )


def test_out_of_training_range_returns_warning(client: TestClient) -> None:
    house = {
        "square_footage": 1550,
        "bedrooms": 3,
        "bathrooms": 2,
        "year_built": 1997,
        "lot_size": 6800,
        "distance_to_city_center": 4.1,
        "school_rating": 9.8,
    }
    response = client.post("/api/v1/predict", json={"houses": [house]})
    assert response.status_code == 200
    warnings = response.json()["predictions"][0]["warnings"]
    assert any("school_rating" in warning and "training range" in warning for warning in warnings)


def test_empty_houses_is_rejected(client: TestClient) -> None:
    response = client.post("/api/v1/predict", json={"houses": []})
    assert response.status_code == 422


def test_missing_required_feature_is_rejected(client: TestClient, valid_house: dict) -> None:
    incomplete = dict(valid_house)
    del incomplete["school_rating"]
    response = client.post("/api/v1/predict", json={"houses": [incomplete]})
    assert response.status_code == 422


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("square_footage", 0),
        ("square_footage", -1),
        ("bedrooms", -1),
        ("bathrooms", -0.5),
        ("year_built", 1700),
        ("lot_size", 0),
        ("distance_to_city_center", -1),
        ("school_rating", 11),
    ],
)
def test_domain_validation(client: TestClient, valid_house: dict, field: str, value: float) -> None:
    house = dict(valid_house, **{field: value})
    response = client.post("/api/v1/predict", json={"houses": [house]})
    assert response.status_code == 422


def test_non_numeric_value_is_rejected(client: TestClient, valid_house: dict) -> None:
    house = dict(valid_house)
    house["bedrooms"] = "not-a-number"
    response = client.post("/api/v1/predict", json={"houses": [house]})
    assert response.status_code == 422


def test_non_finite_value_is_rejected(client: TestClient) -> None:
    body = (
        '{"houses": [{"square_footage": 1550, "bedrooms": 3, "bathrooms": 2, '
        '"year_built": 1997, "lot_size": 6800, "distance_to_city_center": 4.1, '
        '"school_rating": 1e999}]}'
    )
    response = client.post(
        "/api/v1/predict", content=body, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422


def test_batch_limit_is_configurable(
    limited_client: TestClient, valid_house: dict
) -> None:
    response = limited_client.post(
        "/api/v1/predict", json={"houses": [valid_house, valid_house, valid_house]}
    )
    assert response.status_code == 422
    assert "MAX_BATCH_SIZE=2" in response.text


def test_prediction_is_unavailable_without_model(
    unavailable_client: TestClient, valid_house: dict
) -> None:
    response = unavailable_client.post("/api/v1/predict", json={"houses": [valid_house]})
    assert response.status_code == 503
    assert response.json()["detail"] == "Model is not ready"
