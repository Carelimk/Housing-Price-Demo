"""FastAPI application entry point."""

from __future__ import annotations

import logging
import math
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse

from app.api.routes import api_router, health_router
from app.core.config import Settings, get_settings
from app.core.constants import SERVICE_NAME
from app.core.model_loader import ModelStore

logger = logging.getLogger(__name__)


def _json_safe(value: Any) -> Any:
    """Keep validation details JSON-serializable even for inf/NaN inputs."""

    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def _configure_logging(level: str) -> None:
    safe_level = level.upper() if level.upper() in logging.getLevelNamesMapping() else "INFO"
    logging.basicConfig(
        level=getattr(logging, safe_level),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    """Application factory, also used by tests with isolated settings."""

    app_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        _configure_logging(app_settings.log_level)
        store = ModelStore(
            artifact_path=app_settings.model_artifact_path,
            metadata_path=app_settings.model_metadata_path,
        )
        store.load()
        app.state.model_store = store
        if store.is_loaded:
            logger.info(
                "%s %s ready with model %s",
                app_settings.app_name,
                app_settings.app_version,
                store.model_version,
            )
        else:
            logger.warning(
                "%s started without a usable model: %s",
                app_settings.app_name,
                store.load_error,
            )
        yield

    app = FastAPI(
        title=app_settings.app_name,
        version=app_settings.app_version,
        summary="Housing price regression inference API",
        description=(
            f"{SERVICE_NAME} serves a Scikit-learn regression model. "
            "Use `POST /api/v1/predict` for single or batch predictions, "
            "`GET /api/v1/model-info` for coefficients and held-out metrics, "
            "and `GET /health` for inference readiness."
        ),
        lifespan=lifespan,
    )
    app.state.settings = app_settings

    app.include_router(health_router)
    app.include_router(api_router, prefix="/api/v1")

    @app.get("/", include_in_schema=False)
    def root() -> RedirectResponse:
        return RedirectResponse(url="/docs", status_code=307)

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # Pydantic includes the offending input in its error details. For
        # non-finite JSON numbers (inf/NaN) the default handler cannot encode
        # the response, so sanitize the details before serializing.
        details = _json_safe(jsonable_encoder(exc.errors()))
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": details},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error while processing %s %s", request.method, request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    return app


app = create_app()
