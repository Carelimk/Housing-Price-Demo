"""Create an immutable candidate model artifact.

This module never changes the serving model. Promotion is a separate explicit
step in ``ml.promote``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.constants import FEATURE_COLUMNS
from ml.artifacts import (
    DEFAULT_ARTIFACT_DIR,
    REPORT_FILE,
    artifact_paths,
)
from ml.data_access import (
    create_db_engine,
    load_training_frame,
    validate_training_frame,
)
from ml.diagnostics import diagnostics
from ml.ingest_training_data import read_and_validate_csv
from ml.train import save_artifacts, train_from_frame


class RetrainRejected(RuntimeError):
    """The candidate did not pass the configured quality gate."""


def _env_number(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be numeric, got {raw!r}") from exc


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


def _dataset_fingerprint(frame: pd.DataFrame) -> str:
    canonical = frame.loc[:, list(FEATURE_COLUMNS) + ["price"]].to_csv(index=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _next_version(root: Path, fingerprint: str) -> str:
    _, versions_dir = artifact_paths(root)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    base = f"{stamp}-{fingerprint[:8]}"
    candidate = base
    suffix = 1
    while (versions_dir / candidate).exists():
        suffix += 1
        candidate = f"{base}-{suffix}"
    return candidate


def run_retrain(
    *,
    csv_path: Path | None = None,
    database_url: str | None = None,
    artifact_dir: Path = DEFAULT_ARTIFACT_DIR,
    min_samples: int | None = None,
    min_r2: float | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Train a candidate, apply the gate, and write a version directory."""

    min_samples = (
        int(_env_number("RETRAIN_MIN_SAMPLES", 10))
        if min_samples is None
        else min_samples
    )
    min_r2 = (
        _env_number("RETRAIN_MIN_R2", 0.80) if min_r2 is None else min_r2
    )

    frame, import_warnings, source = _load_frame(
        csv_path=csv_path,
        database_url=database_url,
    )
    if len(frame) < min_samples:
        raise RetrainRejected(
            f"only {len(frame)} labelled rows available; minimum is {min_samples}"
        )

    fingerprint = _dataset_fingerprint(frame)
    version = _next_version(Path(artifact_dir), fingerprint)
    pipeline, metadata = train_from_frame(
        frame,
        model_version=version,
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
    metadata["dataset_fingerprint"] = fingerprint
    metadata["gate"] = {
        "passed": True,
        "min_samples": min_samples,
        "min_r2": min_r2,
        "actual_samples": len(frame),
        "actual_r2": float(metrics["r2"]),
    }

    _, versions_dir = artifact_paths(Path(artifact_dir))
    version_dir = versions_dir / version
    report: dict[str, Any] = {
        "status": "candidate" if not dry_run else "dry-run",
        "model_version": version,
        "source": source,
        "dataset_samples": len(frame),
        "training_samples": metadata["training_samples"],
        "test_samples": metadata["evaluation"]["test_samples"],
        "metrics": metrics,
        "gate": metadata["gate"],
        "import_warnings": import_warnings,
        "diagnostics": model_diagnostics,
        "generated_at": metadata["trained_at"],
    }

    if dry_run:
        return report

    model_path, metadata_path = save_artifacts(version_dir, pipeline, metadata)
    persisted = json.loads(metadata_path.read_text(encoding="utf-8"))
    report["model_sha256"] = persisted["model_sha256"]
    report["artifact_dir"] = str(version_dir)
    report["artifact_paths"] = {
        "model": str(model_path),
        "metadata": str(metadata_path),
    }
    (version_dir / REPORT_FILE).write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return report


def _summary(report: dict[str, Any]) -> str:
    metrics = report["metrics"]
    gate = report["gate"]
    warnings = report["diagnostics"]["coefficient_sign_warnings"]
    lines = [
        f"Candidate: {report['model_version']}",
        f"Dataset:   {report['dataset_samples']} rows "
        f"({report['training_samples']} train / {report['test_samples']} hold-out)",
        f"Metrics:   MAE {metrics['mae']:.2f} | RMSE {metrics['rmse']:.2f} "
        f"| R2 {metrics['r2']:.6f}",
        f"Gate:      {'PASS' if gate['passed'] else 'FAIL'} "
        f"(min samples {gate['min_samples']}, min R2 {gate['min_r2']})",
        f"Diagnostics: max VIF {report['diagnostics']['max_vif']['value']}; "
        f"{len(warnings)} coefficient-sign warning(s)",
    ]
    if report["import_warnings"]:
        lines.append("Import warnings:")
        lines.extend(f"  - {warning}" for warning in report["import_warnings"])
    if report["status"] == "dry-run":
        lines.append("Dry run: no files were written.")
    else:
        lines.extend(
            [
                f"Artifact:  {report['artifact_dir']}",
                f"Serving:   unchanged (promotion is explicit)",
                f"Promote:   python -m ml.promote {report['model_version']}",
            ]
        )
    return "\n".join(lines)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Create a candidate housing-price model; does not promote it."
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
        "--dry-run",
        action="store_true",
        help="Train and evaluate without writing a candidate.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the candidate report as JSON.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        report = run_retrain(
            csv_path=args.csv,
            database_url=args.database_url,
            dry_run=args.dry_run,
        )
    except RetrainRejected as exc:
        print(f"REJECTED: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001 - CLI should report, not traceback
        print(f"ERROR: retrain failed: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(report, indent=2, allow_nan=False))
    else:
        print(_summary(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
