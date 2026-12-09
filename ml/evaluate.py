"""Model candidates, cross-validation, metrics, and coefficient conversion."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.base import BaseEstimator
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.core.constants import FEATURE_COLUMNS


def candidate_estimators() -> dict[str, BaseEstimator]:
    """The intentionally small, interpretable candidate set for ~50 rows.

    Ridge uses a fixed, modest alpha rather than an inner tuning loop so the
    comparison against plain Linear Regression remains simple and explainable.
    """

    return {
        "LinearRegression": LinearRegression(),
        "Ridge": Ridge(alpha=1.0),
    }


def build_pipeline(estimator: BaseEstimator) -> Pipeline:
    """Scaling lives inside the pipeline so it is fitted per training fold."""

    return Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            ("regressor", estimator),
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


def cross_validate_candidates(
    features: np.ndarray,
    target: np.ndarray,
    *,
    cv_folds: int,
    random_state: int,
) -> dict[str, dict[str, float]]:
    """Run K-fold CV for every candidate on the training portion only."""

    if cv_folds < 2:
        raise ValueError("cv_folds must be at least 2")
    if len(features) < cv_folds:
        raise ValueError("Training data has fewer rows than cross-validation folds")

    splitter = KFold(n_splits=cv_folds, shuffle=True, random_state=random_state)
    scoring = {
        "mae": "neg_mean_absolute_error",
        "rmse": "neg_root_mean_squared_error",
        "r2": "r2",
    }

    results: dict[str, dict[str, float]] = {}
    for name, estimator in candidate_estimators().items():
        scores = cross_validate(
            build_pipeline(estimator),
            features,
            target,
            cv=splitter,
            scoring=scoring,
            return_train_score=False,
            n_jobs=1,
            error_score="raise",
        )
        results[name] = {
            "mae_mean": float(-scores["test_mae"].mean()),
            "mae_std": float(scores["test_mae"].std(ddof=0)),
            "rmse_mean": float(-scores["test_rmse"].mean()),
            "rmse_std": float(scores["test_rmse"].std(ddof=0)),
            "r2_mean": float(scores["test_r2"].mean()),
            "r2_std": float(scores["test_r2"].std(ddof=0)),
        }
    return results


def select_candidate(results: dict[str, dict[str, float]]) -> str:
    """Select by mean CV MAE; plain Linear Regression wins exact ties."""

    if not results:
        raise ValueError("No candidate results to select from")

    def sort_key(name: str) -> tuple[float, int]:
        return (results[name]["mae_mean"], 0 if name == "LinearRegression" else 1)

    selected = min(results, key=sort_key)
    if not np.isfinite(results[selected]["mae_mean"]):
        raise ValueError("All candidates produced non-finite cross-validation MAE")
    return selected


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


def model_parameters(name: str) -> dict[str, Any]:
    """Parameters worth recording in the model metadata."""

    if name == "Ridge":
        return {"alpha": 1.0}
    return {}
