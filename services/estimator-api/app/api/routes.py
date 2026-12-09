"""App 1 business and health endpoints."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import get_db
from app.dependencies import get_ml_client, get_repository
from app.ml_client import MlError, MlTimeout, MlUnavailable, MlValidationError, MlClient
from app.repository import EstimateRepository
from app.schemas import (
    CompareRequest,
    CompareResponse,
    EstimateCreate,
    EstimateRead,
    HealthResponse,
    HistoryResponse,
    ModelInfoResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter()
health_router = APIRouter()


@router.post(
    "/estimates",
    response_model=EstimateRead,
    status_code=status.HTTP_201_CREATED,
    summary="Estimate a property value and save it to global history",
)
def create_estimate(
    payload: EstimateCreate,
    repository: EstimateRepository = Depends(get_repository),
    ml: MlClient = Depends(get_ml_client),
) -> EstimateRead:
    try:
        prediction = ml.predict(payload.house.model_dump())
    except MlValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=exc.detail,
        ) from exc
    except MlTimeout as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Prediction service timed out",
        ) from exc
    except MlUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Prediction service is unavailable",
        ) from exc
    except MlError as exc:
        logger.exception("Unexpected ML integration error")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Prediction failed",
        ) from exc

    house = payload.house
    try:
        record = repository.create(
            label=payload.label,
            square_footage=house.square_footage,
            bedrooms=house.bedrooms,
            bathrooms=house.bathrooms,
            year_built=house.year_built,
            lot_size=house.lot_size,
            distance_to_city_center=house.distance_to_city_center,
            school_rating=house.school_rating,
            predicted_price=prediction.predicted_price,
            warnings=prediction.warnings,
            model_version=prediction.model_version,
        )
    except Exception as exc:  # noqa: BLE001 - safe API error
        logger.exception("Failed to persist estimate")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save estimate",
        ) from exc

    return EstimateRead.from_record(record)


@router.get(
    "/estimates",
    response_model=HistoryResponse,
    summary="List global estimate history",
)
def list_estimates(
    request: Request,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    repository: EstimateRepository = Depends(get_repository),
) -> HistoryResponse:
    max_limit = request.app.state.settings.max_history_limit
    effective_limit = min(limit, max_limit)
    records, total = repository.list(limit=effective_limit, offset=offset)
    return HistoryResponse(
        items=[EstimateRead.from_record(record) for record in records],
        total=total,
        limit=effective_limit,
        offset=offset,
    )


@router.get(
    "/estimates/{estimate_id}",
    response_model=EstimateRead,
    summary="Get one global estimate",
)
def get_estimate(
    estimate_id: str,
    repository: EstimateRepository = Depends(get_repository),
) -> EstimateRead:
    from uuid import UUID

    try:
        identifier = UUID(estimate_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Estimate not found") from exc
    record = repository.get(identifier)
    if record is None:
        raise HTTPException(status_code=404, detail="Estimate not found")
    return EstimateRead.from_record(record)


@router.post(
    "/estimates/compare",
    response_model=CompareResponse,
    summary="Fetch exactly two estimates for comparison",
)
def compare_estimates(
    payload: CompareRequest,
    repository: EstimateRepository = Depends(get_repository),
) -> CompareResponse:
    records = repository.get_many(payload.ids)
    if len(records) != 2:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or both estimates were not found",
        )
    return CompareResponse(estimates=[EstimateRead.from_record(record) for record in records])


@router.get(
    "/model-info",
    response_model=ModelInfoResponse,
    summary="Proxy Task 1 model metadata",
)
def model_info(ml: MlClient = Depends(get_ml_client)) -> ModelInfoResponse:
    try:
        info = ml.model_info()
    except MlTimeout as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Model info request timed out",
        ) from exc
    except MlUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Prediction service is unavailable",
        ) from exc
    except MlError as exc:
        logger.exception("Unexpected model-info error")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not load model information",
        ) from exc
    return ModelInfoResponse.model_validate(info)


@health_router.get(
    "/health",
    response_model=HealthResponse,
    responses={503: {"description": "A required dependency is unavailable."}},
)
def health(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    ml: MlClient = Depends(get_ml_client),
) -> HealthResponse:
    database_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001 - health must report, not raise
        database_ok = False

    ml_ok = ml.health()
    healthy = database_ok and ml_ok
    if not healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return HealthResponse(
        service_name=request.app.state.settings.app_name,
        status="healthy" if healthy else "unhealthy",
        database=database_ok,
        ml_service=ml_ok,
        model_version=None,
    )
