"""Model diagnostics that expose collinearity and coefficient-sign risks."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from app.core.constants import FEATURE_COLUMNS

EXPECTED_COEFFICIENT_SIGN = {
    "square_footage": 1,
    "bedrooms": 1,
    "bathrooms": 1,
    "year_built": 1,
    "lot_size": 1,
    "distance_to_city_center": -1,
    "school_rating": 1,
}


def _vif(frame: pd.DataFrame, feature: str) -> float:
    """Variance inflation factor; high values indicate collinearity."""

    others = [column for column in FEATURE_COLUMNS if column != feature]
    model = LinearRegression().fit(frame[others], frame[feature])
    r2 = model.score(frame[others], frame[feature])
    if r2 >= 1.0:
        return float("inf")
    return float(1.0 / (1.0 - r2))


def diagnostics(frame: pd.DataFrame, coefficients: dict[str, float]) -> dict[str, Any]:
    """Return concrete evidence for coefficient/interpretation warnings."""

    feature_frame = frame.loc[:, list(FEATURE_COLUMNS)].astype(float)
    correlation = feature_frame.corr().abs()
    upper = correlation.where(np.triu(np.ones(correlation.shape), k=1).astype(bool))
    max_pair = upper.stack().idxmax()
    max_value = float(upper.stack().max())
    vifs = {feature: _vif(feature_frame, feature) for feature in FEATURE_COLUMNS}
    sign_warnings = []
    for feature, expected in EXPECTED_COEFFICIENT_SIGN.items():
        coefficient = float(coefficients.get(feature, 0.0))
        if coefficient == 0:
            continue
        actual = 1 if coefficient > 0 else -1
        if actual != expected:
            sign_warnings.append(
                f"{feature} has coefficient {coefficient:.2f}, but the expected "
                f"direction is {'positive' if expected > 0 else 'negative'}; "
                "do not describe this as a causal effect"
            )

    max_vif = max(vifs.values())
    return {
        "max_abs_pairwise_correlation": {
            "features": list(max_pair),
            "value": round(max_value, 4),
        },
        "max_vif": {
            "feature": max(vifs, key=vifs.get),
            "value": None if np.isinf(max_vif) else round(float(max_vif), 3),
        },
        "coefficient_sign_warnings": sign_warnings,
    }
