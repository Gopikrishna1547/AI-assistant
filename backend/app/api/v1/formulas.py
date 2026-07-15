"""Formula parsing API."""

from typing import cast

from fastapi import APIRouter, Request

from backend.app.schemas.formulas import FormulaParseRequest, FormulaParseResponse
from backend.app.services.formula_parser.service import FormulaParserService

router = APIRouter(prefix="/formulas", tags=["formulas"])


@router.post("/parse", response_model=FormulaParseResponse)
async def parse_formula(request: Request, payload: FormulaParseRequest) -> FormulaParseResponse:
    """Parse formula syntax without calculation or external access."""
    service = cast(FormulaParserService, request.app.state.formula_parser)
    return FormulaParseResponse.from_result(service.parse(payload.formula))
