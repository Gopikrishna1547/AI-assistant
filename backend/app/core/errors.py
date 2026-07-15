"""Structured API error handling."""

from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class ErrorDetail(BaseModel):
    """Stable public error shape."""

    code: str
    message: str
    request_id: str


class ErrorResponse(BaseModel):
    """Envelope for public API errors."""

    error: ErrorDetail


async def unexpected_error_handler(request: Request, _error: Exception) -> JSONResponse:
    """Return a sanitized response without exposing stack traces or configuration."""
    request_id = getattr(request.state, "request_id", "unavailable")
    payload: dict[str, Any] = ErrorResponse(
        error=ErrorDetail(
            code="internal_error",
            message="An unexpected error occurred.",
            request_id=request_id,
        )
    ).model_dump()
    return JSONResponse(status_code=500, content=payload)
