"""SQLAlchemy model for App 1 estimate history."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Estimate(Base):
    __tablename__ = "estimates"
    __table_args__ = (
        CheckConstraint("square_footage > 0", name="ck_estimates_square_footage"),
        CheckConstraint("bedrooms >= 0", name="ck_estimates_bedrooms"),
        CheckConstraint("bathrooms >= 0", name="ck_estimates_bathrooms"),
        CheckConstraint(
            "year_built BETWEEN 1800 AND 2100", name="ck_estimates_year_built"
        ),
        CheckConstraint("lot_size > 0", name="ck_estimates_lot_size"),
        CheckConstraint(
            "distance_to_city_center >= 0", name="ck_estimates_distance"
        ),
        CheckConstraint(
            "school_rating BETWEEN 0 AND 10", name="ck_estimates_school_rating"
        ),
        CheckConstraint("predicted_price > 0", name="ck_estimates_predicted_price"),
        {"schema": "estimator"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    label: Mapped[str | None] = mapped_column(String(80), nullable=True)
    square_footage: Mapped[int] = mapped_column(Integer, nullable=False)
    bedrooms: Mapped[Decimal] = mapped_column(Numeric(4, 1), nullable=False)
    bathrooms: Mapped[Decimal] = mapped_column(Numeric(4, 1), nullable=False)
    year_built: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    lot_size: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    distance_to_city_center: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False
    )
    school_rating: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    predicted_price: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    warnings: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    model_version: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
