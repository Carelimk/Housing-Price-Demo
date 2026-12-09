"""Prediction orchestration: model call, warnings, response shaping."""

from __future__ import annotations

from collections.abc import Sequence

from app.core.model_loader import ModelStore
from app.schemas.housing import HouseFeatures, PredictionItem


class PredictionService:
    def __init__(self, store: ModelStore) -> None:
        self._store = store

    def predict(self, houses: Sequence[HouseFeatures]) -> list[PredictionItem]:
        records = [house.model_dump() for house in houses]
        prices = self._store.predict(records)

        results: list[PredictionItem] = []
        for index, (record, price) in enumerate(zip(records, prices, strict=True)):
            warnings = self._store.warnings_for(record)
            if price <= 0:
                warnings.append(
                    "predicted price is non-positive; review the input values and model metadata"
                )
            results.append(
                PredictionItem(
                    house_index=index,
                    predicted_price=round(float(price), 2),
                    warnings=warnings,
                )
            )
        return results
