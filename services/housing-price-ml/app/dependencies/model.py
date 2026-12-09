"""Dependency that refuses inference when the model is not ready."""

from __future__ import annotations

from fastapi import HTTPException, Request, status

from app.core.model_loader import ModelStore


def get_model_store(request: Request) -> ModelStore:
    store: ModelStore | None = getattr(request.app.state, "model_store", None)
    if store is None or not store.is_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model is not ready",
        )
    return store
