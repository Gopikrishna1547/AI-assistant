"""Formula optimization API."""

from typing import cast

from fastapi import APIRouter, Request

from backend.app.schemas.formula_optimization import (
    FormulaOptimizationRequest,
    FormulaOptimizationResponse,
)
from backend.app.services.formula_optimization.optimizer import FormulaOptimizer

router = APIRouter(prefix="/formulas", tags=["formulas"])


@router.post("/optimize", response_model=FormulaOptimizationResponse)
async def optimize_formula(
    request: Request, payload: FormulaOptimizationRequest
) -> FormulaOptimizationResponse:
    """Return bounded static optimization findings and a conservative rewrite."""
    optimizer = cast(FormulaOptimizer, request.app.state.formula_optimizer)
    return FormulaOptimizationResponse.from_result(
        optimizer.optimize(payload.formula, payload.target_version)
    )
