"""Formula semantic analysis API."""

from typing import cast

from fastapi import APIRouter, Request

from backend.app.schemas.formula_analysis import FormulaAnalysisRequest, FormulaAnalysisResponse
from backend.app.services.formula_analysis.analyzer import FormulaAnalyzer
from backend.app.services.formula_parser.service import FormulaParserService

router = APIRouter(prefix="/formulas", tags=["formulas"])


@router.post("/analyze", response_model=FormulaAnalysisResponse)
async def analyze_formula(
    request: Request, payload: FormulaAnalysisRequest
) -> FormulaAnalysisResponse:
    """Parse once, then perform deterministic semantic analysis."""
    parser = cast(FormulaParserService, request.app.state.formula_parser)
    analyzer = cast(FormulaAnalyzer, request.app.state.formula_analyzer)
    parsed = parser.parse(payload.formula)
    return FormulaAnalysisResponse.from_result(analyzer.analyze(parsed, payload.target_version))
