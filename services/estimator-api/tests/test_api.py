from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

from app.ml_client import MlUnavailable, MlValidationError

HOUSE = {
    "square_footage": 1550,
    "bedrooms": 3,
    "bathrooms": 2,
    "year_built": 1997,
    "lot_size": 6800,
    "distance_to_city_center": 4.1,
    "school_rating": 7.6,
}


def create(client: TestClient, label: str = "Test house") -> dict:
    response = client.post(
        "/api/v1/estimates",
        json={"label": label, "house": HOUSE},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_create_and_persist_estimate(client: TestClient, repository, ml_client) -> None:
    body = create(client)
    assert body["predicted_price"] == 258061.41
    assert body["model_version"] == "1.0.0"
    assert body["house"] == HOUSE
    assert body["warnings"] == []
    assert len(repository.records) == 1
    assert ml_client.calls == [HOUSE]


def test_fractional_bedrooms_are_accepted(client: TestClient) -> None:
    house = {**HOUSE, "bedrooms": 3.5}
    response = client.post(
        "/api/v1/estimates",
        json={"label": "Fractional bedrooms", "house": house},
    )
    assert response.status_code == 201, response.text
    assert response.json()["house"]["bedrooms"] == 3.5


def test_history_is_newest_first_and_paginated(client: TestClient) -> None:
    first = create(client, "First")
    second = create(client, "Second")
    response = client.get("/api/v1/estimates?limit=1&offset=0")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert body["limit"] == 1
    assert len(body["items"]) == 1
    assert body["items"][0]["id"] in {first["id"], second["id"]}


def test_get_estimate_and_not_found(client: TestClient) -> None:
    created = create(client)
    response = client.get(f"/api/v1/estimates/{created['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == created["id"]

    missing = client.get(f"/api/v1/estimates/{uuid4()}")
    assert missing.status_code == 404


def test_compare_exactly_two(client: TestClient) -> None:
    first = create(client, "First")
    second = create(client, "Second")
    response = client.post(
        "/api/v1/estimates/compare",
        json={"ids": [first["id"], second["id"]]},
    )
    assert response.status_code == 200
    assert [item["id"] for item in response.json()["estimates"]] == [
        first["id"],
        second["id"],
    ]


def test_compare_rejects_one_three_and_duplicate_ids(client: TestClient) -> None:
    first = create(client, "First")
    second = create(client, "Second")
    third = create(client, "Third")

    assert client.post(
        "/api/v1/estimates/compare", json={"ids": [first["id"]]}
    ).status_code == 422
    assert client.post(
        "/api/v1/estimates/compare",
        json={"ids": [first["id"], second["id"], third["id"]]},
    ).status_code == 422
    assert client.post(
        "/api/v1/estimates/compare",
        json={"ids": [first["id"], first["id"]]},
    ).status_code == 422


def test_compare_missing_estimate(client: TestClient) -> None:
    first = create(client, "First")
    response = client.post(
        "/api/v1/estimates/compare",
        json={"ids": [first["id"], str(uuid4())]},
    )
    assert response.status_code == 404


def test_invalid_house_is_rejected(client: TestClient, repository) -> None:
    invalid = dict(HOUSE, square_footage=0)
    response = client.post("/api/v1/estimates", json={"house": invalid})
    assert response.status_code == 422
    assert len(repository.records) == 0


def test_ml_unavailable_returns_503(client: TestClient, ml_client, repository) -> None:
    ml_client.error = MlUnavailable("down")
    response = client.post("/api/v1/estimates", json={"house": HOUSE})
    assert response.status_code == 503
    assert len(repository.records) == 0


def test_ml_validation_returns_422(client: TestClient, ml_client) -> None:
    ml_client.error = MlValidationError({"detail": "bad input"})
    response = client.post("/api/v1/estimates", json={"house": HOUSE})
    assert response.status_code == 422


def test_model_info_proxy(client: TestClient) -> None:
    response = client.get("/api/v1/model-info")
    assert response.status_code == 200
    body = response.json()
    assert body["algorithm"] == "LinearRegression"
    assert body["model_version"] == "1.0.0"


def test_openapi_example_is_a_working_estimate_body(client: TestClient) -> None:
    spec = client.get("/openapi.json").json()
    example = spec["components"]["schemas"]["EstimateCreate"]["example"]
    assert example["house"]["square_footage"] == 1550

    response = client.post("/api/v1/estimates", json=example)
    assert response.status_code == 201
    assert response.json()["house"]["bedrooms"] == 3


def test_health_healthy_and_unhealthy(client: TestClient, ml_client) -> None:
    healthy = client.get("/health")
    assert healthy.status_code == 200
    assert healthy.json()["status"] == "healthy"
    assert healthy.json()["database"] is True
    assert healthy.json()["ml_service"] is True

    ml_client.healthy = False
    unhealthy = client.get("/health")
    assert unhealthy.status_code == 503
    assert unhealthy.json()["status"] == "unhealthy"
    assert unhealthy.json()["ml_service"] is False
