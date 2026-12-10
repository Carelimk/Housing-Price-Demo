"""Pydantic request and response contracts for App 1."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class HouseFeatures(BaseModel):
    model_config = ConfigDict(extra="ignore", allow_inf_nan=False)

    square_footage: int = Field(gt=0, examples=[1550])
    bedrooms: float = Field(ge=0, examples=[3.0])
    bathrooms: float = Field(ge=0, examples=[2.0])
    year_built: int = Field(ge=1800, le=2100, examples=[1997])
    lot_size: float = Field(gt=0, examples=[6800])
    distance_to_city_center: float = Field(ge=0, examples=[4.1])
    school_rating: float = Field(ge=0, le=10, examples=[7.6])


class EstimateCreate(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "example": {
                "label": "Oak Street house",
                "house": {
                    "square_footage": 1550,
                    "bedrooms": 3,
                    "bathrooms": 2.0,
                    "year_built": 1997,
                    "lot_size": 6800,
                    "distance_to_city_center": 4.1,
                    "school_rating": 7.6,
                },
            }
        },
    )

    label: str | None = Field(default=None, max_length=80)
    house: HouseFeatures


class EstimateRead(BaseModel):
    id: UUID
    label: str | None
    house: HouseFeatures
    predicted_price: float
    warnings: list[str]
    model_version: str
    created_at: datetime

    @classmethod
    def from_record(cls, record: Any) -> "EstimateRead":
        return cls(
            id=record.id,
            label=record.label,
            house=HouseFeatures(
                square_footage=record.square_footage,
                bedrooms=record.bedrooms,
                bathrooms=float(record.bathrooms),
                year_built=record.year_built,
                lot_size=float(record.lot_size),
                distance_to_city_center=float(record.distance_to_city_center),
                school_rating=float(record.school_rating),
            ),
            predicted_price=float(record.predicted_price),
            warnings=list(record.warnings or []),
            model_version=record.model_version,
            created_at=record.created_at,
        )


class HistoryResponse(BaseModel):
    items: list[EstimateRead]
    total: int
    limit: int
    offset: int


class CompareRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    ids: list[UUID] = Field(min_length=2, max_length=2)

    @model_validator(mode="after")
    def distinct_ids(self) -> "CompareRequest":
        if len(set(self.ids)) != 2:
            raise ValueError("ids must contain two distinct estimates")
        return self


class CompareResponse(BaseModel):
    estimates: list[EstimateRead]


class Metrics(BaseModel):
    mae: float
    rmse: float
    r2: float


class ModelInfoResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    service_name: str
    model_name: str
    model_version: str
    algorithm: str
    target: str
    features: list[str]
    intercept: float
    coefficients: dict[str, float]
    metrics: Metrics
    evaluation: dict[str, Any]
    feature_ranges: dict[str, dict[str, float]] | None = None


class HealthResponse(BaseModel):
    service_name: str
    status: str
    database: bool
    ml_service: bool
    model_version: str | None = None
