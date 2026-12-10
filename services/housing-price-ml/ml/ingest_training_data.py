"""Validate and upsert the labelled housing CSV into PostgreSQL.

Usage:
    python -m ml.ingest_training_data
    python -m ml.ingest_training_data --csv "data/House Price Dataset.csv" --dry-run

The import is all-or-nothing: if any row is invalid, nothing is written and the
row-level problems are printed. Re-running the import is safe because the
upsert is keyed by the source ``id``.
"""

from __future__ import annotations

import argparse
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.engine import Engine

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.constants import FEATURE_COLUMNS, ID_COLUMN, TARGET_COLUMN, TRAINING_COLUMNS
from ml.data_access import (
    as_records,
    create_db_engine,
    housing_training_data,
    table_columns,
)

DEFAULT_CSV = PROJECT_ROOT / "data" / "House Price Dataset.csv"

INTEGER_COLUMNS = ("id", "square_footage", "year_built")
DECIMAL_PLACES = {
    "bedrooms": 1,
    "bathrooms": 1,
    "lot_size": 2,
    "distance_to_city_center": 2,
    "school_rating": 2,
    "price": 2,
}


def _read_csv(path: Path) -> pd.DataFrame:
    try:
        frame = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    except FileNotFoundError as exc:
        raise ValueError(f"CSV file not found: {path}") from exc
    except Exception as exc:  # noqa: BLE001 - report a clear ingestion error
        raise ValueError(f"Could not read CSV {path}: {exc}") from exc

    frame.columns = [str(column).strip() for column in frame.columns]
    if frame.columns.duplicated().any():
        duplicates = frame.columns[frame.columns.duplicated()].tolist()
        raise ValueError(f"CSV has duplicate column names: {duplicates}")

    missing = [column for column in TRAINING_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError(f"CSV is missing required columns: {', '.join(missing)}")
    if frame.empty:
        raise ValueError("CSV contains no data rows")
    return frame


def _parse_decimal(raw: object, column: str, line: int, errors: list[str]) -> Decimal | None:
    text = str(raw).strip()
    if text == "":
        errors.append(f"line {line}: {column} is missing")
        return None
    try:
        value = Decimal(text)
    except (InvalidOperation, ValueError):
        errors.append(f"line {line}: {column}={text!r} is not numeric")
        return None
    if not value.is_finite():
        errors.append(f"line {line}: {column}={text!r} is not finite")
        return None
    return value


def _check_scale(value: Decimal, column: str, line: int, errors: list[str]) -> bool:
    places = DECIMAL_PLACES.get(column)
    if places is None:
        return True
    quantum = Decimal(1).scaleb(-places)
    try:
        fits = value == value.quantize(quantum)
    except InvalidOperation:
        fits = False
    if not fits:
        errors.append(
            f"line {line}: {column}={value} has more than {places} decimal place(s)"
        )
    return fits


def read_and_validate_csv(path: Path) -> tuple[pd.DataFrame, list[str], list[str]]:
    """Return ``(validated_frame, errors, warnings)``.

    ``errors`` is non-empty for any invalid row; callers must not import in that
    case. The returned frame is empty if validation failed.
    """

    frame = _read_csv(path)
    errors: list[str] = []
    warnings: list[str] = []
    records: list[dict[str, float | int]] = []
    seen_ids: dict[int, int] = {}

    for offset, row in enumerate(frame.to_dict(orient="records"), start=2):
        values: dict[str, Decimal] = {}
        for column in TRAINING_COLUMNS:
            parsed = _parse_decimal(row[column], column, offset, errors)
            if parsed is not None:
                values[column] = parsed

        if len(values) != len(TRAINING_COLUMNS):
            continue

        row_errors_before = len(errors)
        for column in INTEGER_COLUMNS:
            value = values[column]
            if value != value.to_integral_value():
                errors.append(f"line {offset}: {column}={value} must be an integer")
            elif column == "id" and value <= 0:
                errors.append(f"line {offset}: id must be positive")
            elif column == "square_footage" and value <= 0:
                errors.append(f"line {offset}: square_footage must be greater than zero")
            elif column == "bedrooms" and value < 0:
                errors.append(f"line {offset}: bedrooms must be zero or greater")
            elif column == "year_built" and not (1800 <= value <= 2100):
                errors.append(f"line {offset}: year_built must be between 1800 and 2100")

        for column in DECIMAL_PLACES:
            if not _check_scale(values[column], column, offset, errors):
                continue
            value = values[column]
            if column == "bedrooms":
                if value < 0:
                    errors.append(f"line {offset}: bedrooms must be zero or greater")
                elif value != value.to_integral_value():
                    warnings.append(
                        f"line {offset}: bedrooms={value} is not an integer; "
                        "accepted, but review whether fractional bedrooms have business meaning"
                    )
            elif column == "bathrooms" and value < 0:
                errors.append(f"line {offset}: bathrooms must be zero or greater")
            elif column == "lot_size" and value <= 0:
                errors.append(f"line {offset}: lot_size must be greater than zero")
            elif column == "distance_to_city_center" and value < 0:
                errors.append(
                    f"line {offset}: distance_to_city_center must be zero or greater"
                )
            elif column == "school_rating" and not (0 <= value <= 10):
                errors.append(f"line {offset}: school_rating must be between 0 and 10")
            elif column == "price" and value <= 0:
                errors.append(f"line {offset}: price must be greater than zero")

        if len(errors) != row_errors_before:
            continue

        source_id = int(values["id"])
        if source_id in seen_ids:
            errors.append(
                f"line {offset}: duplicate id {source_id} "
                f"(first seen on line {seen_ids[source_id]})"
            )
            continue
        seen_ids[source_id] = offset

        records.append(
            {
                "id": source_id,
                "square_footage": int(values["square_footage"]),
                "bedrooms": float(values["bedrooms"]),
                "bathrooms": float(values["bathrooms"]),
                "year_built": int(values["year_built"]),
                "lot_size": float(values["lot_size"]),
                "distance_to_city_center": float(values["distance_to_city_center"]),
                "school_rating": float(values["school_rating"]),
                "price": float(values["price"]),
            }
        )

    if errors:
        return pd.DataFrame(columns=list(TRAINING_COLUMNS)), errors, warnings

    validated = pd.DataFrame.from_records(records)
    validated = validated.loc[:, list(TRAINING_COLUMNS)]

    duplicate_features = validated.duplicated(
        subset=[*FEATURE_COLUMNS, TARGET_COLUMN], keep=False
    )
    if duplicate_features.any():
        groups = (
            validated.loc[duplicate_features]
            .groupby(list(FEATURE_COLUMNS) + [TARGET_COLUMN], dropna=False)[ID_COLUMN]
            .apply(list)
        )
        for ids in groups:
            warnings.append(f"duplicate feature/target rows with ids {ids}")

    return validated, errors, warnings


def upsert_records(engine: Engine, records: list[dict[str, object]]) -> tuple[int, int]:
    """Upsert records by source id; return ``(inserted, updated)`` counts."""

    if not records:
        return 0, 0

    ids = [int(record["id"]) for record in records]
    with engine.begin() as connection:
        existing = set(
            connection.execute(
                select(housing_training_data.c.id).where(housing_training_data.c.id.in_(ids))
            ).scalars()
        )
        statement = pg_insert(housing_training_data).values(records)
        update_values = {
            column: getattr(statement.excluded, column)
            for column in table_columns()
            if column not in {"id", "ingested_at"}
        }
        update_values["ingested_at"] = func.now()
        statement = statement.on_conflict_do_update(
            index_elements=[housing_training_data.c.id],
            set_=update_values,
        )
        connection.execute(statement)

    inserted = len(set(ids) - existing)
    updated = len(set(ids) & existing)
    return inserted, updated


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate and import House Price Dataset.csv into PostgreSQL."
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=DEFAULT_CSV,
        help=f"Path to the labelled CSV (default: {DEFAULT_CSV}).",
    )
    parser.add_argument(
        "--database-url",
        default=None,
        help="PostgreSQL URL. Defaults to DATABASE_URL from the environment/.env.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and report counts without writing to the database.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        frame, errors, warnings = read_and_validate_csv(args.csv)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)

    if errors:
        print(f"Validation failed with {len(errors)} error(s):", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        print("No rows were written.", file=sys.stderr)
        return 1

    print(f"Validated {len(frame)} rows from {args.csv}")

    if args.dry_run:
        print("Dry run: no database changes were made.")
        return 0

    try:
        engine = create_db_engine(args.database_url)
        inserted, updated = upsert_records(engine, as_records(frame))
    except Exception as exc:  # noqa: BLE001 - CLI should report, not traceback
        print(f"ERROR: database import failed: {exc}", file=sys.stderr)
        print(
            "Hint: start PostgreSQL, apply migrations with `alembic upgrade head`, "
            "and check DATABASE_URL.",
            file=sys.stderr,
        )
        return 1

    print(f"Import complete: {inserted} inserted, {updated} updated, {len(frame)} total.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
