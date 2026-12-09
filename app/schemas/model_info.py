"""Schemas for model metadata and service health."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Metrics(BaseModel):
    """Held-out evaluation metrics in the target price unit (except R²)."""

    mae: float = Field(description="Mean absolute error on the held-out test set.")
    rmse: float = Field(description="Root mean squared error on the held-out test set.")
    r2: float = Field(description="Coefficient of determination on the held-out test set.")


class EvaluationInfo(BaseModel):
    """How the reported metrics were produced."""

    method: str
    training_samples: int
    test_samples: int
    cv_folds: int | None = None
    random_state: int | None = None
    test_size: float | None = None


class CrossValidationResult(BaseModel):
    """Cross-validation summary for one candidate algorithm."""

    mae_mean: float
    mae_std: float
    rmse_mean: float
    rmse_std: float
    r2_mean: float
    r2_std: float


class FeatureRange(BaseModel):
    """Observed range of a feature in the labelled training data."""

    min: float
    max: float


class ModelInfoResponse(BaseModel):
    """Model identity, interpretable coefficients, and genuine metrics."""

    service_name: str
    model_name: str
    model_version: str
    algorithm: str
    target: str
    features: list[str]
    intercept: float
    coefficients: dict[str, float]
    metrics: Metrics
    evaluation: EvaluationInfo
    feature_ranges: dict[str, FeatureRange] | None = None
    cross_validation: dict[str, CrossValidationResult] | None = None


class HealthResponse(BaseModel):
    """Inference readiness. Database availability is intentionally excluded."""

    service_name: str
    status: Literal["healthy", "unhealthy"]
    model_loaded: bool
    model_version: str | None = None
