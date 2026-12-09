"""Business and health endpoints."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from app.core.model_loader import ModelNotReadyError, ModelStore
from app.dependencies.model import get_model_store
from app.schemas.housing import PredictRequest, PredictResponse
from app.schemas.model_info import (
    EvaluationInfo,
    HealthResponse,
    Metrics,
    ModelInfoResponse,
)
from app.services.prediction_service import PredictionService

logger = logging.getLogger(__name__)

api_router = APIRouter()
health_router = APIRouter()


@api_router.post(
    "/predict",
    response_model=PredictResponse,
    summary="Predict one or more house prices",
    description=(
        "Predict prices for one house or a batch. The request uses a `houses` "
        "array; the response preserves input order. Unknown fields are ignored."
    ),
    responses={
        422: {"description": "Invalid input, missing feature, or batch too large."},
        503: {"description": "Model is not loaded or cannot be used."},
        500: {"description": "Unexpected inference failure."},
    },
)
def predict(
    payload: PredictRequest,
    request: Request,
    store: ModelStore = Depends(get_model_store),
) -> PredictResponse:
    settings = request.app.state.settings
    if len(payload.houses) > settings.max_batch_size:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=(
                f"Batch contains {len(payload.houses)} houses, which exceeds "
                f"MAX_BATCH_SIZE={settings.max_batch_size}"
            ),
        )

    service = PredictionService(store)
    try:
        predictions = service.predict(payload.houses)
    except ModelNotReadyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model is not ready",
        ) from exc
    except Exception as exc:  # noqa: BLE001 - never leak stack traces to clients
        logger.exception("Unexpected prediction failure")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Prediction failed",
        ) from exc

    return PredictResponse(
        service_name=settings.app_name,
        model_version=store.model_version or "unknown",
        predictions=predictions,
    )


@api_router.get(
    "/model-info",
    response_model=ModelInfoResponse,
    summary="Get model identity, coefficients, and metrics",
    responses={503: {"description": "Model is not loaded or cannot be used."}},
)
def model_info(
    request: Request,
    store: ModelStore = Depends(get_model_store),
) -> ModelInfoResponse:
    settings = request.app.state.settings
    metadata = store.metadata
    return ModelInfoResponse(
        service_name=metadata.get("service_name", settings.app_name),
        model_name=metadata["model_name"],
        model_version=metadata["model_version"],
        algorithm=metadata["algorithm"],
        target=metadata["target"],
        features=list(metadata["features"]),
        intercept=metadata["intercept"],
        coefficients=metadata["coefficients"],
        metrics=Metrics(**metadata["metrics"]),
        evaluation=EvaluationInfo(**metadata["evaluation"]),
        feature_ranges=metadata.get("feature_ranges"),
        cross_validation=metadata.get("cross_validation"),
    )


@health_router.get(
    "/health",
    response_model=HealthResponse,
    summary="Inference readiness check",
    description=(
        "Reports whether the process is running and the model artifact has "
        "loaded successfully. PostgreSQL is not part of inference readiness."
    ),
    responses={503: {"description": "Model artifact is not loaded or is invalid."}},
)
def health(request: Request, response: Response) -> HealthResponse:
    settings = request.app.state.settings
    store: ModelStore | None = getattr(request.app.state, "model_store", None)
    loaded = bool(store and store.is_loaded)
    if not loaded:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return HealthResponse(
        service_name=settings.app_name,
        status="healthy" if loaded else "unhealthy",
        model_loaded=loaded,
        model_version=store.model_version if loaded and store else None,
    )
