"""Constants shared by the training pipeline and the inference service."""

SERVICE_NAME = "housing-price-ML"
MODEL_NAME = "Housing Price Prediction"
MODEL_VERSION = "1.0.0"

TARGET_COLUMN = "price"
ID_COLUMN = "id"

# Order is part of the model contract. Never reorder without retraining.
FEATURE_COLUMNS: tuple[str, ...] = (
    "square_footage",
    "bedrooms",
    "bathrooms",
    "year_built",
    "lot_size",
    "distance_to_city_center",
    "school_rating",
)

TRAINING_COLUMNS: tuple[str, ...] = (ID_COLUMN, *FEATURE_COLUMNS, TARGET_COLUMN)

MODEL_FILE_NAME = "model.joblib"
METADATA_FILE_NAME = "model_metadata.json"
