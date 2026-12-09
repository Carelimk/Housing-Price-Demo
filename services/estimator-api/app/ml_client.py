"""HTTP client for the Task 1 housing-price-ML service."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx


class MlError(RuntimeError):
    """Base class for ML integration failures."""


class MlUnavailable(MlError):
    """The ML service is down or returned 5xx."""


class MlTimeout(MlError):
    """The ML service did not respond in time."""


class MlValidationError(MlError):
    """The ML service rejected the input."""

    def __init__(self, detail: Any) -> None:
        super().__init__("The prediction service rejected the request")
        self.detail = detail


@dataclass(frozen=True)
class PredictResult:
    predicted_price: float
    warnings: list[str]
    model_version: str


class MlClient:
    def __init__(self, base_url: str, timeout_seconds: float = 10.0) -> None:
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"),
            timeout=timeout_seconds,
        )

    def predict(self, house: dict[str, Any]) -> PredictResult:
        try:
            response = self._client.post(
                "/api/v1/predict",
                json={"houses": [house]},
            )
        except httpx.TimeoutException as exc:
            raise MlTimeout("Prediction service timed out") from exc
        except httpx.HTTPError as exc:
            raise MlUnavailable("Prediction service is unavailable") from exc

        if response.status_code == 422:
            raise MlValidationError(self._safe_detail(response))
        if response.status_code >= 500:
            raise MlUnavailable("Prediction service is unavailable")
        if response.status_code != 200:
            raise MlError(f"Unexpected prediction status: {response.status_code}")

        body = response.json()
        prediction = body["predictions"][0]
        return PredictResult(
            predicted_price=float(prediction["predicted_price"]),
            warnings=list(prediction.get("warnings", [])),
            model_version=str(body["model_version"]),
        )

    def model_info(self) -> dict[str, Any]:
        try:
            response = self._client.get("/api/v1/model-info")
        except httpx.TimeoutException as exc:
            raise MlTimeout("Model info request timed out") from exc
        except httpx.HTTPError as exc:
            raise MlUnavailable("Prediction service is unavailable") from exc

        if response.status_code >= 500:
            raise MlUnavailable("Prediction service is unavailable")
        if response.status_code != 200:
            raise MlError(f"Unexpected model-info status: {response.status_code}")
        return response.json()

    def health(self) -> bool:
        try:
            response = self._client.get("/health")
        except httpx.HTTPError:
            return False
        return response.status_code == 200

    @staticmethod
    def _safe_detail(response: httpx.Response) -> Any:
        try:
            return response.json().get("detail")
        except ValueError:
            return "The prediction service rejected the request"
