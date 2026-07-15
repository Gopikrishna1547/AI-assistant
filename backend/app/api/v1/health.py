"""Liveness and readiness endpoints."""

from typing import cast

from fastapi import APIRouter, Request

from backend.app.core.config import Settings
from backend.app.schemas.health import HealthResponse, ReadinessResponse

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live", response_model=HealthResponse)
async def liveness(request: Request) -> HealthResponse:
    """Report that the API process is running."""
    settings = cast(Settings, request.app.state.settings)
    return HealthResponse(status="ok", service=settings.app_name, version=settings.app_version)


@router.get("/ready", response_model=ReadinessResponse)
async def readiness() -> ReadinessResponse:
    """Report readiness for the current dependency-free scaffold."""
    return ReadinessResponse(status="ready")
