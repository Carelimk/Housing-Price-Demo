from __future__ import annotations

import json
from pathlib import Path

import pytest

from ml.retrain_pipeline import RetrainRejected, run_retrain

DATASET = Path(__file__).resolve().parents[1] / "data" / "House Price Dataset.csv"


def test_retrain_promotes_artifact_and_writes_report(tmp_path: Path) -> None:
    report = run_retrain(csv_path=DATASET, output_dir=tmp_path)

    assert report["status"] == "promoted"
    assert report["source"] == "csv"
    assert report["training_samples"] == 40
    assert report["test_samples"] == 10
    assert report["metrics"]["r2"] >= 0.80
    assert (tmp_path / "model.joblib").is_file()
    assert (tmp_path / "model_metadata.json").is_file()
    persisted = json.loads((tmp_path / "retrain-report.json").read_text())
    assert persisted["model_sha256"] == report["model_sha256"]
    assert persisted["diagnostics"]["max_vif"]["value"] is not None
    assert any(
        "square_footage" in warning
        for warning in persisted["diagnostics"]["coefficient_sign_warnings"]
    )


def test_dry_run_does_not_write_artifacts(tmp_path: Path) -> None:
    report = run_retrain(csv_path=DATASET, output_dir=tmp_path, dry_run=True)

    assert report["status"] == "dry-run"
    assert not (tmp_path / "model.joblib").exists()
    assert not (tmp_path / "retrain-report.json").exists()


def test_quality_gate_rejects_low_r2(tmp_path: Path) -> None:
    with pytest.raises(RetrainRejected, match="below the gate"):
        run_retrain(csv_path=DATASET, output_dir=tmp_path, min_r2=1.1)

    assert not (tmp_path / "model.joblib").exists()
