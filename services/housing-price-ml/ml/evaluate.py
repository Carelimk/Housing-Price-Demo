"""Metrics and coefficient conversion for the fixed linear model."""

from __future__ import annotations

import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.core.constants import FEATURE_COLUMNS


def build_pipeline() -> Pipeline:
    """Build the linear pipeline.

    Scaling is part of the pipeline so it is fitted only on the data passed to
    ``fit`` and cannot leak into evaluation.
    """

    return Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            ("regressor", LinearRegression()),
        ]
    )


def regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    actual = np.asarray(y_true, dtype=float).reshape(-1)
    predicted = np.asarray(y_pred, dtype=float).reshape(-1)
    if actual.shape != predicted.shape:
        raise ValueError("y_true and y_pred must have the same shape")
    return {
        "mae": float(mean_absolute_error(actual, predicted)),
        "rmse": float(np.sqrt(mean_squared_error(actual, predicted))),
        "r2": float(r2_score(actual, predicted)),
    }


def extract_original_coefficients(pipeline: Pipeline) -> tuple[dict[str, float], float]:
    """Convert fitted scaled coefficients back to the original feature units.

    For a scaled model:
        y = b + sum(w_i * (x_i - mean_i) / scale_i)
    becomes
        y = (b - sum(w_orig_i * mean_i)) + sum(w_orig_i * x_i)
    with ``w_orig_i = w_i / scale_i``.
    """

    estimator = pipeline.named_steps["regressor"]
    coefficients = np.asarray(estimator.coef_, dtype=float).reshape(-1)
    if coefficients.shape[0] != len(FEATURE_COLUMNS):
        raise ValueError("Unexpected number of model coefficients")
    intercept = float(estimator.intercept_)

    if "scaler" in pipeline.named_steps:
        scaler = pipeline.named_steps["scaler"]
        scale = np.asarray(scaler.scale_, dtype=float)
        mean = np.asarray(scaler.mean_, dtype=float)
        if scale.shape != coefficients.shape or mean.shape != coefficients.shape:
            raise ValueError("Scaler statistics do not match the model coefficients")
        if np.any(scale <= 0) or not np.isfinite(scale).all():
            raise ValueError("Scaler has invalid scale values")
        coefficients = coefficients / scale
        intercept = intercept - float(np.dot(coefficients, mean))

    if not np.isfinite(coefficients).all() or not np.isfinite(intercept):
        raise ValueError("Model coefficients are not finite")

    return (
        {feature: float(value) for feature, value in zip(FEATURE_COLUMNS, coefficients, strict=True)},
        intercept,
    )
