"""Persistence operations for estimate history."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Estimate


class EstimateRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(
        self,
        *,
        label: str | None,
        square_footage: int,
        bedrooms: int,
        bathrooms: float,
        year_built: int,
        lot_size: float,
        distance_to_city_center: float,
        school_rating: float,
        predicted_price: float,
        warnings: list[str],
        model_version: str,
    ) -> Estimate:
        record = Estimate(
            label=label,
            square_footage=square_footage,
            bedrooms=bedrooms,
            bathrooms=bathrooms,
            year_built=year_built,
            lot_size=lot_size,
            distance_to_city_center=distance_to_city_center,
            school_rating=school_rating,
            predicted_price=predicted_price,
            warnings=warnings,
            model_version=model_version,
        )
        self.session.add(record)
        self.session.commit()
        self.session.refresh(record)
        return record

    def list(self, *, limit: int, offset: int) -> tuple[list[Estimate], int]:
        total = self.session.scalar(select(func.count()).select_from(Estimate)) or 0
        records = self.session.scalars(
            select(Estimate)
            .order_by(Estimate.created_at.desc(), Estimate.id.desc())
            .offset(offset)
            .limit(limit)
        ).all()
        return list(records), int(total)

    def get(self, estimate_id: UUID) -> Estimate | None:
        return self.session.get(Estimate, estimate_id)

    def get_many(self, ids: list[UUID]) -> list[Estimate]:
        records = self.session.scalars(
            select(Estimate).where(Estimate.id.in_(ids))
        ).all()
        by_id = {record.id: record for record in records}
        return [by_id[estimate_id] for estimate_id in ids if estimate_id in by_id]
