"""Train, evaluate, and persist the housing-price regression pipeline.

Canonical workflow (reads PostgreSQL):
    python -m ml.train

Development fallback (no database; same validation and training code):
    python -m ml.train --csv "data/House Price Dataset.csv"
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.constants import (
    FEATURE_COLUMNS,
    METADATA_FILE_NAME,
    MODEL_FILE_NAME,
    MODEL_NAME,
    MODEL_VERSION,
    SERVICE_NAME,
    TARGET_COLUMN,
)
from ml.data_access import create_db_engine, load_training_frame, validate_training_frame
from ml.evaluate import (
    build_pipeline,
    candidate_estimators,
    cross_validate_candidates,
    extract_original_coefficients,
    model_parameters,
    regression_metrics,
    select_candidate,
)
from ml.ingest_training_data import read_and_validate_csv

DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "artifacts"


def _round(value: float, places: int) -> float:
    return float(round(float(value), places))


def train_from_frame(
    frame: pd.DataFrame,
    *,
    model_version: str = MODEL_VERSION,
    test_size: float = 0.2,
    random_state: int = 42,
    cv_folds: int = 5,
    data_source: str = "postgresql",
    trained_at: str | None = None,
) -> tuple[Pipeline, dict[str, Any]]:
    """Train and evaluate the model from a validated labelled dataframe.

    The fitted pipeline returned here is refitted on all rows for serving. The
    metrics in the metadata come from the untouched hold-out split only.
    """

    if not 0 < test_size < 1:
        raise ValueError("test_size must be between 0 and 1")
    if cv_folds < 2:
        raise ValueError("cv_folds must be at least 2")

    data = validate_training_frame(frame)
    if len(data) < 10:
        raise ValueError("At least 10 labelled rows are required to train and evaluate")

    features = data.loc[:, list(FEATURE_COLUMNS)].to_numpy(dtype=float)
    target = data.loc[:, TARGET_COLUMN].to_numpy(dtype=float)

    x_train, x_test, y_train, y_test = train_test_split(
        features,
        target,
        test_size=test_size,
        random_state=random_state,
        shuffle=True,
    )
    if len(x_test) < 2:
        raise ValueError("The hold-out test split must contain at least two rows")

    cv_results = cross_validate_candidates(
        x_train,
        y_train,
        cv_folds=cv_folds,
        random_state=random_state,
    )
    selected = select_candidate(cv_results)

    holdout_pipeline = build_pipeline(candidate_estimators()[selected]).fit(x_train, y_train)
    holdout_metrics = regression_metrics(y_test, holdout_pipeline.predict(x_test))

    # Refit the selected configuration on all labelled rows for the serving
    # artifact. Reported metrics remain hold-out metrics from the model above.
    # Fitting on a named DataFrame preserves feature names for the inference
    # path and avoids Scikit-learn's "fitted without feature names" warning.
    final_pipeline = build_pipeline(candidate_estimators()[selected]).fit(
        data.loc[:, list(FEATURE_COLUMNS)],
        data.loc[:, TARGET_COLUMN],
    )
    coefficients, intercept = extract_original_coefficients(final_pipeline)

    feature_ranges = {
        feature: {
            "min": float(data[feature].min()),
            "max": float(data[feature].max()),
        }
        for feature in FEATURE_COLUMNS
    }

    evaluation_method = (
        f"{round((1 - test_size) * 100):g}/{round(test_size * 100):g} hold-out test; "
        f"{cv_folds}-fold cross-validation on training data"
    )
    metadata: dict[str, Any] = {
        "service_name": SERVICE_NAME,
        "model_name": MODEL_NAME,
        "model_version": model_version,
        "algorithm": selected,
        "algorithm_parameters": model_parameters(selected),
        "target": TARGET_COLUMN,
        "features": list(FEATURE_COLUMNS),
        "training_samples": int(len(data)),
        "data_source": data_source,
        "evaluation": {
            "method": evaluation_method,
            "training_samples": int(len(x_train)),
            "test_samples": int(len(x_test)),
            "cv_folds": int(cv_folds),
            "random_state": int(random_state),
            "test_size": float(test_size),
        },
        "metrics": {
            "mae": _round(holdout_metrics["mae"], 2),
            "rmse": _round(holdout_metrics["rmse"], 2),
            "r2": _round(holdout_metrics["r2"], 6),
        },
        "cross_validation": {
            name: {
                "mae_mean": _round(scores["mae_mean"], 2),
                "mae_std": _round(scores["mae_std"], 2),
                "rmse_mean": _round(scores["rmse_mean"], 2),
                "rmse_std": _round(scores["rmse_std"], 2),
                "r2_mean": _round(scores["r2_mean"], 6),
                "r2_std": _round(scores["r2_std"], 6),
            }
            for name, scores in cv_results.items()
        },
        "coefficients": {feature: _round(value, 6) for feature, value in coefficients.items()},
        "intercept": _round(intercept, 6),
        "feature_ranges": feature_ranges,
        "trained_at": trained_at
        or datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
    }
    return final_pipeline, metadata


def _flush_to_disk(path: Path) -> None:
    # Windows requires a writable handle for os.fsync/_commit.
    with path.open("rb+") as handle:
        handle.flush()
        os.fsync(handle.fileno())


def save_artifacts(
    output_dir: Path,
    pipeline: Pipeline,
    metadata: dict[str, Any],
) -> tuple[Path, Path]:
    """Atomically write model.joblib and model_metadata.json.

    The metadata is written last and contains the model checksum. If a run is
    interrupted between the two renames, the loader detects the stale checksum
    and refuses to serve the artifact.
    """

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    model_path = output_dir / MODEL_FILE_NAME
    metadata_path = output_dir / METADATA_FILE_NAME

    model_fd, model_tmp_name = tempfile.mkstemp(
        prefix=".model-", suffix=".joblib.tmp", dir=output_dir
    )
    os.close(model_fd)
    model_tmp = Path(model_tmp_name)
    metadata_fd, metadata_tmp_name = tempfile.mkstemp(
        prefix=".metadata-", suffix=".json.tmp", dir=output_dir
    )
    os.close(metadata_fd)
    metadata_tmp = Path(metadata_tmp_name)

    try:
        joblib.dump(pipeline, model_tmp, compress=3)
        _flush_to_disk(model_tmp)
        digest = hashlib.sha256(model_tmp.read_bytes()).hexdigest()

        payload = dict(metadata)
        payload["model_sha256"] = digest
        with metadata_tmp.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=False, allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())

        os.replace(model_tmp, model_path)
        os.replace(metadata_tmp, metadata_path)
        return model_path, metadata_path
    finally:
        for temporary in (model_tmp, metadata_tmp):
            temporary.unlink(missing_ok=True)


def _load_source_frame(args: argparse.Namespace) -> tuple[pd.DataFrame, str]:
    if args.csv is not None:
        frame, errors, warnings = read_and_validate_csv(args.csv)
        for warning in warnings:
            print(f"WARNING: {warning}", file=sys.stderr)
        if errors:
            details = "\n  - ".join(errors[:20])
            raise ValueError(f"CSV validation failed:\n  - {details}")
        return validate_training_frame(frame), "csv"

    engine = create_db_engine(args.database_url)
    return load_training_frame(engine), "postgresql"


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Train and evaluate the housing-price model.")
    parser.add_argument(
        "--csv",
        type=Path,
        default=None,
        help=(
            "Development fallback: read a validated CSV instead of PostgreSQL. "
            "Canonical training reads DATABASE_URL."
        ),
    )
    parser.add_argument(
        "--database-url",
        default=None,
        help="PostgreSQL URL. Defaults to DATABASE_URL from the environment/.env.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help=f"Artifact directory (default: {DEFAULT_OUTPUT_DIR}).",
    )
    parser.add_argument(
        "--model-version",
        default=MODEL_VERSION,
        help=f"Explicit model version stored in metadata (default: {MODEL_VERSION}).",
    )
    parser.add_argument("--test-size", type=float, default=0.2)
    parser.add_argument("--random-state", type=int, default=42)
    parser.add_argument("--cv-folds", type=int, default=5)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        frame, data_source = _load_source_frame(args)
        pipeline, metadata = train_from_frame(
            frame,
            model_version=args.model_version,
            test_size=args.test_size,
            random_state=args.random_state,
            cv_folds=args.cv_folds,
            data_source=data_source,
        )
        model_path, metadata_path = save_artifacts(args.output_dir, pipeline, metadata)
    except Exception as exc:  # noqa: BLE001 - CLI should report, not traceback
        print(f"ERROR: training failed: {exc}", file=sys.stderr)
        print(
            "Hint: start PostgreSQL, apply migrations with `alembic upgrade head`, "
            "and import data with `python -m ml.ingest_training_data`.",
            file=sys.stderr,
        )
        return 1

    print(f"Training rows: {metadata['training_samples']} (source: {data_source})")
    print(
        "Hold-out split: "
        f"{metadata['evaluation']['training_samples']} train / "
        f"{metadata['evaluation']['test_samples']} test"
    )
    print("Cross-validation (5-fold on the training split):")
    for name, scores in metadata["cross_validation"].items():
        marker = "  <-- selected" if name == metadata["algorithm"] else ""
        print(
            f"  {name:<18} MAE {scores['mae_mean']:>12,.2f} "
            f"(+/-{scores['mae_std']:,.2f})  R2 {scores['r2_mean']:.4f}{marker}"
        )
    print(
        "Hold-out metrics: "
        f"MAE {metadata['metrics']['mae']:,.2f}, "
        f"RMSE {metadata['metrics']['rmse']:,.2f}, "
        f"R2 {metadata['metrics']['r2']:.4f}"
    )
    print(f"Selected algorithm: {metadata['algorithm']}")
    print(f"Artifacts written: {model_path} and {metadata_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
