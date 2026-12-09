from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_reports_loaded_model(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["service_name"] == "housing-price-ML"
    assert body["status"] == "healthy"
    assert body["model_loaded"] is True
    assert body["model_version"]


def test_health_reports_unhealthy_without_artifact(unavailable_client: TestClient) -> None:
    response = unavailable_client.get("/health")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "unhealthy"
    assert body["model_loaded"] is False
    assert body["model_version"] is None


def test_root_redirects_to_swagger(client: TestClient) -> None:
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/docs"


def test_openapi_title_and_paths(client: TestClient) -> None:
    document = client.get("/openapi.json").json()
    assert document["info"]["title"] == "housing-price-ML"
    assert "/api/v1/predict" in document["paths"]
    assert "/api/v1/model-info" in document["paths"]
    assert "/health" in document["paths"]
