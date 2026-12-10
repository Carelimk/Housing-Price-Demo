"""Versioned model artifacts and explicit promotion.

A retrain writes an immutable candidate under ``versions/<version>``. Promotion
copies the selected candidate to the serving files that the Docker build copies
into the Task 1 image. No process reload or volume mount is involved.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SERVICE_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ARTIFACT_DIR = Path(
    os.getenv("MODEL_ARTIFACT_DIR", str(SERVICE_ROOT / "artifacts"))
).resolve()

MODEL_FILE = "model.joblib"
METADATA_FILE = "model_metadata.json"
REPORT_FILE = "retrain-report.json"
CURRENT_FILE = "current.json"
VERSION_PATTERN = re.compile(r"^[A-Za-z0-9._-]+$")


class ArtifactError(RuntimeError):
    """Invalid artifact or promotion request."""


def artifact_paths(root: Path | None = None) -> tuple[Path, Path]:
    base = (root or DEFAULT_ARTIFACT_DIR).resolve()
    return base, base / "versions"


def list_versions(root: Path | None = None) -> list[dict[str, Any]]:
    base, versions_dir = artifact_paths(root)
    if not versions_dir.is_dir():
        return []
    versions: list[dict[str, Any]] = []
    for path in sorted(versions_dir.iterdir(), reverse=True):
        if not path.is_dir() or not VERSION_PATTERN.fullmatch(path.name):
            continue
        metadata_path = path / METADATA_FILE
        if not metadata_path.is_file():
            continue
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        versions.append(
            {
                "version": path.name,
                "path": path,
                "metadata": metadata,
            }
        )
    return versions


def read_current(root: Path | None = None) -> dict[str, Any]:
    base, _ = artifact_paths(root)
    path = base / CURRENT_FILE
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ArtifactError(f"could not read {path}: {exc}") from exc


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, allow_nan=False)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def verify_candidate(version: str, root: Path | None = None) -> tuple[Path, dict[str, Any]]:
    if (
        not VERSION_PATTERN.fullmatch(version)
        or version in {".", ".."}
        or ".." in version
    ):
        raise ArtifactError(f"invalid version: {version!r}")

    base, versions_dir = artifact_paths(root)
    candidate = versions_dir / version
    model_path = candidate / MODEL_FILE
    metadata_path = candidate / METADATA_FILE
    if not model_path.is_file() or not metadata_path.is_file():
        raise ArtifactError(f"candidate {version} has no complete model artifact")

    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ArtifactError(f"could not read candidate metadata: {exc}") from exc

    if metadata.get("model_version") != version:
        raise ArtifactError(
            f"metadata model_version={metadata.get('model_version')!r} "
            f"does not match candidate {version!r}"
        )

    gate = metadata.get("gate")
    if not isinstance(gate, dict) or gate.get("passed") is not True:
        raise ArtifactError(f"candidate {version} did not pass the quality gate")

    expected = metadata.get("model_sha256")
    actual = hashlib.sha256(model_path.read_bytes()).hexdigest()
    if expected != actual:
        raise ArtifactError(
            f"candidate {version} checksum mismatch: metadata={expected}, actual={actual}"
        )
    return candidate, metadata


def copy_serving(version: str, root: Path | None = None) -> dict[str, Any]:
    """Copy a candidate to the files Docker bakes into the serving image."""

    base, _ = artifact_paths(root)
    candidate, metadata = verify_candidate(version, base)
    base.mkdir(parents=True, exist_ok=True)

    model_tmp = base / (MODEL_FILE + ".tmp")
    metadata_tmp = base / (METADATA_FILE + ".tmp")
    shutil.copyfile(candidate / MODEL_FILE, model_tmp)
    _write_json_atomic(metadata_tmp, metadata)
    os.replace(model_tmp, base / MODEL_FILE)
    os.replace(metadata_tmp, base / METADATA_FILE)
    return metadata


def promote(version: str, root: Path | None = None, *, dry_run: bool = False) -> dict[str, Any]:
    base, _ = artifact_paths(root)
    current = read_current(base)
    if current.get("model_version") == version:
        return {
            "status": "already-current",
            "version": version,
            "current": current,
        }

    _, metadata = verify_candidate(version, base)
    if dry_run:
        return {"status": "dry-run", "version": version, "metadata": metadata}

    copy_serving(version, base)
    payload = {
        "model_version": version,
        "model_sha256": metadata["model_sha256"],
        "promoted_at": datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z"),
        "previous_version": current.get("model_version"),
    }
    _write_json_atomic(base / CURRENT_FILE, payload)
    return {
        "status": "promoted",
        "version": version,
        "previous_version": payload["previous_version"],
        "artifact_dir": str(base),
    }


def rollback(root: Path | None = None, *, dry_run: bool = False) -> dict[str, Any]:
    base, _ = artifact_paths(root)
    current = read_current(base)
    previous = current.get("previous_version")
    if not previous:
        raise ArtifactError("no previous version is recorded; cannot roll back")
    result = promote(previous, base, dry_run=dry_run)
    result["status"] = "rolled-back" if not dry_run else "rollback-dry-run"
    return result
