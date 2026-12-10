"""Retrain, validate, gate, and atomically promote the serving artifact.

This is intentionally separate from the inference API: training is a batch job,
not a request path. The serving process keeps using the last promoted artifact
until the Task 1 container is rebuilt/restarted with the new files.

Usage:
    python -m ml.retrain_pipeline
    python -m ml.retrain_pipeline --csv "data/House Price Dataset.csv" --dry-run
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.constants import FEATURE_COLUMNS, MODEL_VERSION, TARGET_COLUMN
from ml.data_access import (
    create_db_engine,
    load_training_frame,
    validate_training_frame,
)
from ml.ingest_training_data import read_and_validate_csv
from ml.train import DEFAULT_OUTPUT_DIR, save_artifacts, train_from_frame

EXPECTED_COEFFICIENT_SIGN = {
    "square_footage": 1,
    "bedrooms": 1,
    "bathrooms": 1,
    "year_built": 1,
    "lot_size": 1,
    "distance_to_city_center": -1,
    "school_rating": 1,
}


class RetrainRejected(RuntimeError):
    """The candidate model failed the quality gate."""


def _load_frame(
    *,
    csv_path: Path | None,
    database_url: str | None,
) -> tuple[pd.DataFrame, list[str], str]:
    warnings: list[str] = []
    if csv_path is not None:
        frame, errors, warnings = read_and_validate_csv(csv_path)
        if errors:
            raise ValueError("CSV validation failed:\n  - " + "\n  - ".join(errors))
        return validate_training_frame(frame), warnings, "csv"

    engine = create_db_engine(database_url)
    return load_training_frame(engine), warnings, "postgresql"


def _vif(frame: pd.DataFrame, feature: str) -> float:
    """Variance inflation factor; high values indicate collinearity."""

    others = [column for column in FEATURE_COLUMNS if column != feature]
    model = LinearRegression().fit(frame[others], frame[feature])
    r2 = model.score(frame[others], frame[feature])
    if r2 >= 1.0:
        return float("inf")
    return float(1.0 / (1.0 - r2))


def diagnostics(frame: pd.DataFrame, coefficients: dict[str, float]) -> dict[str, Any]:
    """Return concrete evidence for coefficient/interpretation warnings."""

    feature_frame = frame.loc[:, list(FEATURE_COLUMNS)].astype(float)
    correlation = feature_frame.corr().abs()
    upper = correlation.where(np.triu(np.ones(correlation.shape), k=1).astype(bool))
    max_pair = upper.stack().idxmax()
    max_value = float(upper.stack().max())
    vifs = {feature: _vif(feature_frame, feature) for feature in FEATURE_COLUMNS}
    sign_warnings = []
    for feature, expected in EXPECTED_COEFFICIENT_SIGN.items():
        coefficient = float(coefficients.get(feature, 0.0))
        if coefficient == 0:
            continue
        actual = 1 if coefficient > 0 else -1
        if actual != expected:
            sign_warnings.append(
                f"{feature} has coefficient {coefficient:.2f}, but the expected "
                f"direction is {'positive' if expected > 0 else 'negative'}; "
                "do not describe this as a causal effect"
            )

    return {
        "max_abs_pairwise_correlation": {
            "features": list(max_pair),
            "value": round(max_value, 4),
        },
        "max_vif": {
            "feature": max(vifs, key=vifs.get),
            "value": None if np.isinf(max(vifs.values())) else round(max(vifs.values()), 3),
        },
        "coefficient_sign_warnings": sign_warnings,
    }


def run_retrain(
    *,
    csv_path: Path | None = None,
    database_url: str | None = None,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    model_version: str = MODEL_VERSION,
    min_samples: int = 10,
    min_r2: float = 0.80,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Train, evaluate, gate, and optionally promote a candidate artifact."""

    frame, import_warnings, source = _load_frame(
        csv_path=csv_path,
        database_url=database_url,
    )
    if len(frame) < min_samples:
        raise RetrainRejected(
            f"only {len(frame)} labelled rows available; minimum is {min_samples}"
        )

    pipeline, metadata = train_from_frame(
        frame,
        model_version=model_version,
        data_source=source,
    )
    metrics = metadata["metrics"]
    if not all(np.isfinite(float(metrics[name])) for name in ("mae", "rmse", "r2")):
        raise RetrainRejected("candidate metrics are not finite")
    if float(metrics["r2"]) < min_r2:
        raise RetrainRejected(
            f"candidate R²={metrics['r2']:.4f} is below the gate of {min_r2:.2f}"
        )

    model_diagnostics = diagnostics(frame, metadata["coefficients"])
    metadata["diagnostics"] = model_diagnostics
    report: dict[str, Any] = {
        "status": "promoted" if not dry_run else "dry-run",
        "source": source,
        "dataset_samples": len(frame),
        "training_samples": metadata["training_samples"],
        "test_samples": metadata["evaluation"]["test_samples"],
        "metrics": metrics,
        "import_warnings": import_warnings,
        "diagnostics": model_diagnostics,
        "generated_at": datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z"),
    }

    if not dry_run:
        model_path, metadata_path = save_artifacts(Path(output_dir), pipeline, metadata)
        report_path = Path(output_dir) / "retrain-report.json"
        persisted = json.loads(metadata_path.read_text(encoding="utf-8"))
        report["model_sha256"] = persisted["model_sha256"]
        report["artifact_paths"] = {
            "model": str(model_path),
            "metadata": str(metadata_path),
        }
        report_path.write_text(
            json.dumps(report, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )

    return report


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Retrain and quality-gate the housing-price model."
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=None,
        help="Development fallback CSV; canonical source is PostgreSQL.",
    )
    parser.add_argument(
        "--database-url",
        default=None,
        help="PostgreSQL URL. Defaults to DATABASE_URL.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help=f"Artifact directory (default: {DEFAULT_OUTPUT_DIR}).",
    )
    parser.add_argument("--model-version", default=MODEL_VERSION)
    parser.add_argument("--min-samples", type=int, default=10)
    parser.add_argument("--min-r2", type=float, default=0.80)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Train and evaluate without writing artifacts.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        report = run_retrain(
            csv_path=args.csv,
            database_url=args.database_url,
            output_dir=args.output_dir,
            model_version=args.model_version,
            min_samples=args.min_samples,
            min_r2=args.min_r2,
            dry_run=args.dry_run,
        )
    except RetrainRejected as exc:
        print(f"REJECTED: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001 - CLI should report, not traceback
        print(f"ERROR: retrain failed: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(report, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
