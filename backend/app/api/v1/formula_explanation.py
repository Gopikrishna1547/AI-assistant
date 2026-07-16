"""Deterministic formula explanation API."""

from typing import cast

from fastapi import APIRouter, Request

from backend.app.schemas.formula_explanation import (
    FormulaExplanationRequest,
    FormulaExplanationResponse,
)
from backend.app.services.formula_analysis.analyzer import FormulaAnalyzer
from backend.app.services.formula_explanation.explainer import FormulaExplainer
from backend.app.services.formula_parser.service import FormulaParserService

router = APIRouter(prefix="/formulas", tags=["formulas"])


@router.post("/explain", response_model=FormulaExplanationResponse)
async def explain_formula(
    request: Request, payload: FormulaExplanationRequest
) -> FormulaExplanationResponse:
    """Parse and analyze once, then create a deterministic explanation."""
    parser = cast(FormulaParserService, request.app.state.formula_parser)
    analyzer = cast(FormulaAnalyzer, request.app.state.formula_analyzer)
    explainer = cast(FormulaExplainer, request.app.state.formula_explainer)
    parsed = parser.parse(payload.formula)
    analysis = analyzer.analyze(parsed, payload.target_version)
    return FormulaExplanationResponse.from_result(explainer.explain(parsed, analysis))
