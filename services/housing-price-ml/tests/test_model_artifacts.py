from __future__ import annotations

import json
from pathlib import Path

import pytest

from ml.artifacts import (
    ArtifactError,
    list_versions,
    promote,
    read_current,
    rollback,
    verify_candidate,
)
from ml.retrain import RetrainRejected, run_retrain

DATASET = Path(__file__).resolve().parents[1] / "data" / "House Price Dataset.csv"


def candidate(tmp_path: Path) -> dict:
    report = run_retrain(csv_path=DATASET, artifact_dir=tmp_path)
    assert report["status"] == "candidate"
    assert (tmp_path / "versions" / report["model_version"] / "model.joblib").is_file()
    return report


def test_retrain_creates_candidate_without_promoting(tmp_path: Path) -> None:
    report = candidate(tmp_path)

    assert read_current(tmp_path) == {}
    assert not (tmp_path / "model.joblib").exists()
    assert len(list_versions(tmp_path)) == 1
    assert report["gate"]["passed"] is True
    assert report["training_samples"] == 40
    assert report["test_samples"] == 10
    assert any(
        "square_footage" in warning
        for warning in report["diagnostics"]["coefficient_sign_warnings"]
    )


def test_dry_run_writes_nothing(tmp_path: Path) -> None:
    report = run_retrain(csv_path=DATASET, artifact_dir=tmp_path, dry_run=True)

    assert report["status"] == "dry-run"
    assert list_versions(tmp_path) == []
    assert read_current(tmp_path) == {}


def test_gate_failure_writes_no_candidate(tmp_path: Path) -> None:
    with pytest.raises(RetrainRejected, match="below the gate"):
        run_retrain(csv_path=DATASET, artifact_dir=tmp_path, min_r2=1.1)

    assert list_versions(tmp_path) == []


def test_promote_copies_serving_files_and_rollback(tmp_path: Path) -> None:
    first = candidate(tmp_path)
    first_result = promote(first["model_version"], tmp_path)
    assert first_result["status"] == "promoted"
    assert read_current(tmp_path)["model_version"] == first["model_version"]
    assert (tmp_path / "model.joblib").is_file()
    assert (tmp_path / "model_metadata.json").is_file()

    second = candidate(tmp_path)
    while second["model_version"] == first["model_version"]:
        second = candidate(tmp_path)
    promote(second["model_version"], tmp_path)
    assert read_current(tmp_path)["model_version"] == second["model_version"]
    assert read_current(tmp_path)["previous_version"] == first["model_version"]

    result = rollback(tmp_path)
    assert result["status"] == "rolled-back"
    assert read_current(tmp_path)["model_version"] == first["model_version"]
    serving_metadata = json.loads((tmp_path / "model_metadata.json").read_text())
    assert serving_metadata["model_version"] == first["model_version"]


def test_promote_rejects_corrupted_candidate(tmp_path: Path) -> None:
    report = candidate(tmp_path)
    version_dir = tmp_path / "versions" / report["model_version"]
    model_path = version_dir / "model.joblib"
    model_path.write_bytes(model_path.read_bytes() + b"corrupt")

    with pytest.raises(ArtifactError, match="checksum mismatch"):
        verify_candidate(report["model_version"], tmp_path)
    with pytest.raises(ArtifactError, match="checksum mismatch"):
        promote(report["model_version"], tmp_path)


def test_promote_rejects_candidate_without_gate(tmp_path: Path) -> None:
    report = candidate(tmp_path)
    version_dir = tmp_path / "versions" / report["model_version"]
    metadata_path = version_dir / "model_metadata.json"
    metadata = json.loads(metadata_path.read_text())
    metadata["gate"] = {"passed": False, "min_r2": 0.8}
    metadata_path.write_text(json.dumps(metadata))

    with pytest.raises(ArtifactError, match="quality gate"):
        promote(report["model_version"], tmp_path)
