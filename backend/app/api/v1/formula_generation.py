"""Deterministic formula generation API."""

from typing import cast

from fastapi import APIRouter, Request

from backend.app.schemas.formula_generation import (
    FormulaGenerationRequest,
    FormulaGenerationResponse,
)
from backend.app.services.formula_generation.generator import FormulaGenerator

router = APIRouter(prefix="/formulas", tags=["formulas"])


@router.post("/generate", response_model=FormulaGenerationResponse)
async def generate_formula(
    request: Request, payload: FormulaGenerationRequest
) -> FormulaGenerationResponse:
    generator = cast(FormulaGenerator, request.app.state.formula_generator)
    return FormulaGenerationResponse.from_result(generator.generate(payload.to_spec()))
