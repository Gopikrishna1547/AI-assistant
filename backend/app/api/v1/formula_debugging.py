"""Deterministic formula debugging API."""

from typing import cast

from fastapi import APIRouter, Request

from backend.app.schemas.formula_debugging import (
    FormulaDebuggingRequest,
    FormulaDebuggingResponse,
)
from backend.app.services.formula_debugging.debugger import FormulaDebugger

router = APIRouter(prefix="/formulas", tags=["formulas"])


@router.post("/debug", response_model=FormulaDebuggingResponse)
async def debug_formula(
    request: Request, payload: FormulaDebuggingRequest
) -> FormulaDebuggingResponse:
    debugger = cast(FormulaDebugger, request.app.state.formula_debugger)
    return FormulaDebuggingResponse.from_result(
        debugger.debug(payload.formula, payload.target_version)
    )
