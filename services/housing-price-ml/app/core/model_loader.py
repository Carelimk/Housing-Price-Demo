"""Load and validate the trained model artifact once per process."""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from app.core.constants import FEATURE_COLUMNS

logger = logging.getLogger(__name__)


class ModelLoadError(RuntimeError):
    """The artifact or metadata is missing, invalid, or inconsistent."""


class ModelNotReadyError(RuntimeError):
    """The service cannot serve predictions because no model is loaded."""


@dataclass(frozen=True)
class LoadedModel:
    """A validated model pipeline and its metadata."""

    pipeline: Any
    metadata: dict[str, Any]
    sha256: str

    @property
    def model_version(self) -> str:
        return str(self.metadata["model_version"])


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _require_number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ModelLoadError(f"Metadata field {field!r} must be numeric")
    number = float(value)
    if not np.isfinite(number):
        raise ModelLoadError(f"Metadata field {field!r} must be finite")
    return number


def validate_metadata(metadata: Any) -> dict[str, Any]:
    """Validate the metadata contract needed by the API."""

    if not isinstance(metadata, dict):
        raise ModelLoadError("Model metadata must be a JSON object")

    required = {
        "service_name",
        "model_name",
        "model_version",
        "algorithm",
        "target",
        "features",
        "intercept",
        "coefficients",
        "metrics",
        "evaluation",
        "feature_ranges",
        "model_sha256",
    }
    missing = sorted(required.difference(metadata))
    if missing:
        raise ModelLoadError(f"Model metadata is missing fields: {', '.join(missing)}")

    if list(metadata["features"]) != list(FEATURE_COLUMNS):
        raise ModelLoadError(
            "Model metadata feature order does not match the API feature contract"
        )

    coefficients = metadata["coefficients"]
    if not isinstance(coefficients, dict):
        raise ModelLoadError("Metadata field 'coefficients' must be an object")
    if set(coefficients) != set(FEATURE_COLUMNS):
        raise ModelLoadError("Metadata coefficients must contain exactly the seven features")
    for feature, value in coefficients.items():
        _require_number(value, f"coefficients.{feature}")
    _require_number(metadata["intercept"], "intercept")

    metrics = metadata["metrics"]
    if not isinstance(metrics, dict) or not {"mae", "rmse", "r2"}.issubset(metrics):
        raise ModelLoadError("Metadata metrics must contain mae, rmse, and r2")
    for metric in ("mae", "rmse", "r2"):
        _require_number(metrics[metric], f"metrics.{metric}")

    if not isinstance(metadata["evaluation"], dict):
        raise ModelLoadError("Metadata field 'evaluation' must be an object")

    ranges = metadata["feature_ranges"]
    if not isinstance(ranges, dict) or set(ranges) != set(FEATURE_COLUMNS):
        raise ModelLoadError("Metadata feature_ranges must contain exactly the seven features")
    for feature, interval in ranges.items():
        if not isinstance(interval, dict) or {"min", "max"}.difference(interval):
            raise ModelLoadError(f"Invalid feature range for {feature!r}")
        low = _require_number(interval["min"], f"feature_ranges.{feature}.min")
        high = _require_number(interval["max"], f"feature_ranges.{feature}.max")
        if low > high:
            raise ModelLoadError(f"Invalid feature range for {feature!r}: min > max")

    digest = metadata["model_sha256"]
    if not isinstance(digest, str) or len(digest) != 64:
        raise ModelLoadError("Metadata field 'model_sha256' must be a SHA-256 hex digest")

    return metadata


class ModelStore:
    """Holds the process-wide loaded model and exposes prediction helpers."""

    def __init__(self, artifact_path: Path, metadata_path: Path) -> None:
        self.artifact_path = Path(artifact_path)
        self.metadata_path = Path(metadata_path)
        self._loaded: LoadedModel | None = None
        self._load_error: str | None = None

    @property
    def is_loaded(self) -> bool:
        return self._loaded is not None

    @property
    def load_error(self) -> str | None:
        return self._load_error

    @property
    def model_version(self) -> str | None:
        return self._loaded.model_version if self._loaded else None

    @property
    def metadata(self) -> dict[str, Any]:
        if self._loaded is None:
            raise ModelNotReadyError("Model is not loaded")
        return self._loaded.metadata

    def load(self) -> None:
        """Load and validate the artifact.

        Failure is deliberately non-fatal for the HTTP process: ``/health`` can
        then accurately report an unhealthy state instead of the process
        disappearing. Prediction requests still return 503.
        """

        self._loaded = None
        self._load_error = None
        try:
            if not self.artifact_path.is_file():
                raise ModelLoadError(f"Model artifact not found: {self.artifact_path}")
            if not self.metadata_path.is_file():
                raise ModelLoadError(f"Model metadata not found: {self.metadata_path}")

            with self.metadata_path.open("r", encoding="utf-8") as handle:
                metadata = validate_metadata(json.load(handle))

            actual_digest = sha256_file(self.artifact_path)
            if actual_digest != metadata["model_sha256"]:
                raise ModelLoadError(
                    "Model artifact checksum does not match model metadata; "
                    "the artifact may be stale or partially written"
                )

            # Only load artifacts produced by this project's own trusted
            # training pipeline. Joblib/pickle can execute arbitrary code.
            pipeline = joblib.load(self.artifact_path)
            if not callable(getattr(pipeline, "predict", None)):
                raise ModelLoadError("Model artifact does not contain a predict-capable pipeline")
            if not hasattr(pipeline, "steps"):
                raise ModelLoadError("Model artifact is not a fitted Scikit-learn Pipeline")

            self._loaded = LoadedModel(
                pipeline=pipeline,
                metadata=metadata,
                sha256=actual_digest,
            )
            logger.info(
                "Loaded model version %s (%s) from %s",
                metadata["model_version"],
                metadata["algorithm"],
                self.artifact_path,
            )
        except Exception as exc:  # noqa: BLE001 - startup must not crash the health endpoint
            self._load_error = str(exc)
            logger.exception("Failed to load model artifact")

    def require(self) -> LoadedModel:
        if self._loaded is None:
            raise ModelNotReadyError(self._load_error or "Model is not loaded")
        return self._loaded

    def predict(self, records: list[dict[str, Any]]) -> list[float]:
        """Predict prices for validated feature dictionaries."""

        model = self.require()
        frame = pd.DataFrame(
            [{feature: record[feature] for feature in FEATURE_COLUMNS} for record in records],
            columns=list(FEATURE_COLUMNS),
        )
        try:
            predictions = np.asarray(model.pipeline.predict(frame), dtype=float).reshape(-1)
        except Exception as exc:  # noqa: BLE001 - converted to a safe 500 by the route
            raise RuntimeError("Model inference failed") from exc

        if predictions.shape[0] != len(records):
            raise RuntimeError("Model returned an unexpected number of predictions")
        if not np.isfinite(predictions).all():
            raise RuntimeError("Model returned a non-finite prediction")
        return [float(value) for value in predictions]

    def warnings_for(self, record: dict[str, Any]) -> list[str]:
        """Warn about feature values outside the observed training range."""

        model = self.require()
        warnings: list[str] = []
        for feature in FEATURE_COLUMNS:
            interval = model.metadata["feature_ranges"][feature]
            value = float(record[feature])
            low = float(interval["min"])
            high = float(interval["max"])
            if value < low or value > high:
                warnings.append(
                    f"{feature}={value:g} is outside the training range [{low:g}, {high:g}]"
                )
        return warnings
