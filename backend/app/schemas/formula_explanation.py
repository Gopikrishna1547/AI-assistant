"""Public request and response contracts for deterministic formula explanations."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from backend.app.schemas.formula_analysis import FormulaAnalysisResponse
from backend.app.schemas.formulas import SourceSpanResponse
from backend.app.services.formula_analysis.models import ExcelCompatibilityProfile
from backend.app.services.formula_explanation.models import FormulaExplanationResult


class FormulaExplanationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    formula: str
    target_version: ExcelCompatibilityProfile = ExcelCompatibilityProfile.MICROSOFT_365


class FormulaExplanationStepResponse(BaseModel):
    kind: str
    message: str
    depth: int
    span: SourceSpanResponse


class FormulaExplanationResponse(BaseModel):
    formula: str
    summary: str
    steps: tuple[FormulaExplanationStepResponse, ...]
    analysis: FormulaAnalysisResponse

    @classmethod
    def from_result(cls, result: FormulaExplanationResult) -> FormulaExplanationResponse:
        return cls(
            formula=result.formula,
            summary=result.summary,
            steps=tuple(
                FormulaExplanationStepResponse(
                    kind=step.kind.value,
                    message=step.message,
                    depth=step.depth,
                    span=SourceSpanResponse(start=step.span.start, end=step.span.end),
                )
                for step in result.steps
            ),
            analysis=FormulaAnalysisResponse.from_result(result.analysis),
        )
