"""Database schema and data-access helpers for ingestion and training."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    Integer,
    MetaData,
    Numeric,
    SmallInteger,
    Table,
    create_engine,
    func,
    select,
)
from sqlalchemy.engine import Engine

from app.core.config import get_settings
from app.core.constants import FEATURE_COLUMNS, ID_COLUMN, TARGET_COLUMN, TRAINING_COLUMNS

metadata = MetaData()

# Keep this definition in sync with db/migrations/versions/0001_*.py.
housing_training_data = Table(
    "housing_training_data",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=False),
    Column("square_footage", Integer, nullable=False),
    Column("bedrooms", Numeric(4, 1), nullable=False),
    Column("bathrooms", Numeric(4, 1), nullable=False),
    Column("year_built", SmallInteger, nullable=False),
    Column("lot_size", Numeric(12, 2), nullable=False),
    Column("distance_to_city_center", Numeric(10, 2), nullable=False),
    Column("school_rating", Numeric(5, 2), nullable=False),
    Column("price", Numeric(14, 2), nullable=False),
    Column("ingested_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    CheckConstraint("square_footage > 0", name="ck_housing_square_footage_positive"),
    CheckConstraint("bedrooms >= 0", name="ck_housing_bedrooms_non_negative"),
    CheckConstraint("bathrooms >= 0", name="ck_housing_bathrooms_non_negative"),
    CheckConstraint("year_built BETWEEN 1800 AND 2100", name="ck_housing_year_built_range"),
    CheckConstraint("lot_size > 0", name="ck_housing_lot_size_positive"),
    CheckConstraint(
        "distance_to_city_center >= 0", name="ck_housing_distance_non_negative"
    ),
    CheckConstraint("school_rating BETWEEN 0 AND 10", name="ck_housing_school_rating_range"),
    CheckConstraint("price > 0", name="ck_housing_price_positive"),
    schema="training",
)


def normalize_database_url(database_url: str) -> str:
    """Use the installed Psycopg 3 driver for plain PostgreSQL URLs."""

    url = database_url.strip()
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql+psycopg2://"):
        return "postgresql+psycopg://" + url[len("postgresql+psycopg2://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


def create_db_engine(database_url: str | None = None) -> Engine:
    url = database_url or get_settings().database_url
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not configured. Copy .env.example to .env and set "
            "DATABASE_URL, or pass --database-url."
        )
    return create_engine(normalize_database_url(url), pool_pre_ping=True)


def load_training_frame(engine: Engine) -> pd.DataFrame:
    """Read all labelled rows in deterministic id order."""

    statement = select(housing_training_data).order_by(housing_training_data.c.id)
    with engine.connect() as connection:
        frame = pd.read_sql(statement, connection)
    # SQLAlchemy may return quoted_name column labels (a str subclass).
    # Scikit-learn only recognises exact str feature names, so normalise them.
    frame.columns = [str(column) for column in frame.columns]
    return validate_training_frame(frame)


def validate_training_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Validate a dataframe loaded from the database (or a CSV fallback)."""

    missing = [column for column in TRAINING_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError(f"Training data is missing required columns: {', '.join(missing)}")
    if frame.empty:
        raise ValueError("Training data is empty")

    result = frame.loc[:, list(TRAINING_COLUMNS)].copy()
    if result.isna().any().any():
        null_columns = [column for column in result.columns if result[column].isna().any()]
        raise ValueError(f"Training data contains nulls in: {', '.join(null_columns)}")

    for column in (*FEATURE_COLUMNS, TARGET_COLUMN):
        try:
            result[column] = pd.to_numeric(result[column], errors="raise").astype(float)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Training column {column!r} must be numeric") from exc
        if not np.isfinite(result[column].to_numpy()).all():
            raise ValueError(f"Training column {column!r} contains a non-finite value")

    try:
        result[ID_COLUMN] = pd.to_numeric(result[ID_COLUMN], errors="raise").astype(int)
    except (TypeError, ValueError) as exc:
        raise ValueError("Training column 'id' must be an integer") from exc

    if (result[ID_COLUMN] <= 0).any():
        raise ValueError("Training ids must be positive")
    if result[ID_COLUMN].duplicated().any():
        duplicates = sorted(result.loc[result[ID_COLUMN].duplicated(), ID_COLUMN].unique())
        raise ValueError(f"Training ids must be unique; duplicates: {duplicates}")

    checks = {
        "square_footage": result["square_footage"] > 0,
        "bedrooms": result["bedrooms"] >= 0,
        "bathrooms": result["bathrooms"] >= 0,
        "year_built": result["year_built"].between(1800, 2100),
        "lot_size": result["lot_size"] > 0,
        "distance_to_city_center": result["distance_to_city_center"] >= 0,
        "school_rating": result["school_rating"].between(0, 10),
        "price": result["price"] > 0,
    }
    for column, mask in checks.items():
        if not bool(mask.all()):
            bad_ids = result.loc[~mask, ID_COLUMN].head(5).tolist()
            raise ValueError(f"Training column {column!r} has out-of-range values (ids {bad_ids})")

    return result.sort_values(ID_COLUMN).reset_index(drop=True)


def table_columns() -> list[str]:
    """Column order used by the ingestion upsert."""

    return [column.name for column in housing_training_data.columns]


def as_records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    """Convert a validated frame to plain Python values for SQLAlchemy."""

    records: list[dict[str, Any]] = []
    for row in frame.loc[:, list(TRAINING_COLUMNS)].itertuples(index=False):
        records.append(
            {
                "id": int(row.id),
                "square_footage": int(row.square_footage),
                "bedrooms": float(row.bedrooms),
                "bathrooms": float(row.bathrooms),
                "year_built": int(row.year_built),
                "lot_size": float(row.lot_size),
                "distance_to_city_center": float(row.distance_to_city_center),
                "school_rating": float(row.school_rating),
                "price": float(row.price),
            }
        )
    return records
