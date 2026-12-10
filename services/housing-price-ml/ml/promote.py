"""Inspect, promote, and roll back versioned model artifacts.

Promotion changes the artifact files that the next Task 1 image build copies.
It does not restart or hot-reload a running service.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.artifacts import (
    DEFAULT_ARTIFACT_DIR,
    ArtifactError,
    list_versions,
    promote,
    read_current,
    rollback,
)


def _list_versions() -> int:
    versions = list_versions()
    current = read_current().get("model_version", "")
    if not versions:
        print("No candidate versions. Run `python -m ml.retrain` first.")
        return 0

    print(f"{'VERSION':<34} {'R2':>9} {'MAE':>12} {'CREATED':<22} CURRENT")
    for item in versions:
        metadata = item["metadata"]
        metrics = metadata.get("metrics", {})
        marker = "*" if item["version"] == current else ""
        print(
            f"{item['version']:<34} "
            f"{float(metrics.get('r2', 0)):>9.6f} "
            f"{float(metrics.get('mae', 0)):>12.2f} "
            f"{str(metadata.get('trained_at', '')):<22} "
            f"{marker}"
        )
    print("\n* = current serving artifact")
    return 0


def _print_result(result: dict, verb: str) -> None:
    if result["status"] == "already-current":
        print(f"{result['version']} is already current; nothing changed.")
        return
    if result["status"].endswith("dry-run"):
        print(f"Would promote {result['version']}; no files changed.")
        return

    print(f"{verb} {result['version']}")
    if result.get("previous_version"):
        print(f"Previous: {result['previous_version']}")
    print(f"Serving artifact: {DEFAULT_ARTIFACT_DIR / 'model.joblib'}")
    print("Rebuild and deploy the image to use it:")
    print("  docker compose build housing-price-ml")
    print("  docker compose up -d housing-price-ml")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="List or promote a candidate model artifact."
    )
    parser.add_argument(
        "version",
        nargs="?",
        help="Candidate version to promote; omit to list candidates.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List candidate versions.",
    )
    parser.add_argument(
        "--rollback",
        action="store_true",
        help="Roll back to the previous promoted version.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate only; do not change serving files.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the promotion result as JSON.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.list or (args.version is None and not args.rollback):
        return _list_versions()
    if args.version and args.rollback:
        print("ERROR: choose a version or --rollback, not both", file=sys.stderr)
        return 1

    try:
        if args.rollback:
            result = rollback(dry_run=args.dry_run)
            verb = "Rolled back to"
        else:
            result = promote(args.version, dry_run=args.dry_run)
            verb = "Promoted"
    except ArtifactError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001 - CLI should report, not traceback
        print(f"ERROR: promotion failed: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result, indent=2, default=str))
    else:
        _print_result(result, verb)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
