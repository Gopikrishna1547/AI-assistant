"""Structured API error handling."""

from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from backend.app.services.formula_generation.errors import FormulaGenerationError
from backend.app.services.formula_parser.errors import FormulaParserError


class ErrorDetail(BaseModel):
    """Stable public error shape."""

    code: str
    message: str
    request_id: str
    details: dict[str, Any] | None = None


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
    ).model_dump(exclude_none=True)
    return JSONResponse(status_code=500, content=payload)


async def formula_parser_error_handler(request: Request, exception: Exception) -> JSONResponse:
    """Translate a safe domain parser error into a stable HTTP 422 response."""
    if not isinstance(exception, FormulaParserError):
        return await unexpected_error_handler(request, exception)
    error = exception
    request_id = getattr(request.state, "request_id", "unavailable")
    payload = ErrorResponse(
        error=ErrorDetail(
            code=error.code.value,
            message=error.message,
            request_id=request_id,
            details=error.safe_details(),
        )
    ).model_dump(exclude_none=True)
    return JSONResponse(status_code=422, content=payload)


async def formula_generation_error_handler(request: Request, exception: Exception) -> JSONResponse:
    """Translate a safe generation-domain error into HTTP 422."""
    if not isinstance(exception, FormulaGenerationError):
        return await unexpected_error_handler(request, exception)
    request_id = getattr(request.state, "request_id", "unavailable")
    payload = ErrorResponse(
        error=ErrorDetail(
            code="formula_generation_error",
            message=exception.message,
            request_id=request_id,
        )
    ).model_dump(exclude_none=True)
    return JSONResponse(status_code=422, content=payload)


async def request_validation_error_handler(request: Request, exception: Exception) -> JSONResponse:
    """Return sanitized validation metadata without echoing request values."""
    if not isinstance(exception, RequestValidationError):
        return await unexpected_error_handler(request, exception)
    error = exception
    request_id = getattr(request.state, "request_id", "unavailable")
    issues = [
        {
            "location": ".".join(str(part) for part in issue["loc"]),
            "type": issue["type"],
        }
        for issue in error.errors()
    ]
    payload = ErrorResponse(
        error=ErrorDetail(
            code="request_validation_error",
            message="Request validation failed.",
            request_id=request_id,
            details={"issues": issues},
        )
    ).model_dump(exclude_none=True)
    return JSONResponse(status_code=422, content=payload)
