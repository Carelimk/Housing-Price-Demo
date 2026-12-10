"""Request and response schemas for the prediction endpoint."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

_HOUSE_EXAMPLE = {
    "square_footage": 1550,
    "bedrooms": 3,
    "bathrooms": 2,
    "year_built": 1997,
    "lot_size": 6800,
    "distance_to_city_center": 4.1,
    "school_rating": 7.6,
}


class HouseFeatures(BaseModel):
    """The seven required model features for one house.

    Unknown fields are ignored by design. They are not passed to the model and
    cannot influence a prediction.
    """

    model_config = ConfigDict(
        extra="ignore",
        allow_inf_nan=False,
        json_schema_extra={"example": _HOUSE_EXAMPLE},
    )

    square_footage: int = Field(
        gt=0,
        description="Property floor area in square feet. Must be a positive integer.",
        examples=[1550],
    )
    bedrooms: float = Field(
        ge=0,
        description=(
            "Number of bedrooms. Fractional values are accepted; imports warn "
            "when a value is not an integer."
        ),
        examples=[3.0],
    )
    bathrooms: float = Field(
        ge=0,
        description="Number of bathrooms; fractional values such as 2.5 are allowed.",
        examples=[2.0],
    )
    year_built: int = Field(
        ge=1800,
        le=2100,
        description="Year the property was built (1800-2100).",
        examples=[1997],
    )
    lot_size: float = Field(
        gt=0,
        description="Land/lot area. Must be greater than zero.",
        examples=[6800.0],
    )
    distance_to_city_center: float = Field(
        ge=0,
        description="Distance to the city centre. Must be zero or greater.",
        examples=[4.1],
    )
    school_rating: float = Field(
        ge=0,
        le=10,
        description="School rating on the observed 0-10 scale.",
        examples=[7.6],
    )


class PredictRequest(BaseModel):
    """One or more houses to score.

    A one-element ``houses`` array is a single prediction; a larger array is a
    batch prediction. Unknown top-level fields are ignored.
    """

    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "examples": [
                {"houses": [_HOUSE_EXAMPLE]},
                {
                    "houses": [
                        _HOUSE_EXAMPLE,
                        {
                            "square_footage": 2200,
                            "bedrooms": 4,
                            "bathrooms": 2.5,
                            "year_built": 2008,
                            "lot_size": 9600,
                            "distance_to_city_center": 7.0,
                            "school_rating": 8.8,
                        },
                    ]
                },
            ]
        },
    )

    houses: list[HouseFeatures] = Field(
        min_length=1,
        description="Houses to score. Order is preserved in the response.",
    )


class PredictionItem(BaseModel):
    """Prediction for one input house."""

    house_index: int = Field(
        ge=0,
        description="Zero-based index of the corresponding item in the request.",
    )
    predicted_price: float = Field(description="Predicted price in the dataset's price unit.")
    warnings: list[str] = Field(
        default_factory=list,
        description="Non-fatal input warnings, such as values outside the training range.",
    )


class PredictResponse(BaseModel):
    """Prediction response envelope."""

    service_name: str
    model_version: str
    predictions: list[PredictionItem]
