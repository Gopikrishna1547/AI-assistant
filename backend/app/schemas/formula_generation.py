"""Public contracts for deterministic formula generation."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from backend.app.schemas.formula_explanation import FormulaExplanationResponse
from backend.app.services.formula_analysis.models import ExcelCompatibilityProfile
from backend.app.services.formula_generation.models import (
    FormulaGenerationIntent,
    FormulaGenerationResult,
    FormulaGenerationSpec,
    GeneratedFormulaSolution,
)


class FormulaGenerationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    intent: FormulaGenerationIntent
    target_version: ExcelCompatibilityProfile = ExcelCompatibilityProfile.MICROSOFT_365
    lookup_value: str | None = Field(default=None, min_length=1, max_length=256)
    lookup_range: str | None = Field(default=None, min_length=1, max_length=256)
    return_range: str | None = Field(default=None, min_length=1, max_length=256)
    data_range: str | None = Field(default=None, min_length=1, max_length=256)
    criteria_range: str | None = Field(default=None, min_length=1, max_length=256)
    criteria_value: str | None = Field(default=None, min_length=1, max_length=256)
    sum_range: str | None = Field(default=None, min_length=1, max_length=256)
    sort_range: str | None = Field(default=None, min_length=1, max_length=256)
    count: int = Field(default=5, ge=1, le=1000)

    def to_spec(self) -> FormulaGenerationSpec:
        return FormulaGenerationSpec(**self.model_dump())


class GeneratedFormulaSolutionResponse(BaseModel):
    kind: str
    formula: str
    explanation: FormulaExplanationResponse

    @classmethod
    def from_result(cls, result: GeneratedFormulaSolution) -> GeneratedFormulaSolutionResponse:
        return cls(
            kind=result.kind,
            formula=result.explanation.formula,
            explanation=FormulaExplanationResponse.from_result(result.explanation),
        )


class FormulaGenerationResponse(BaseModel):
    intent: FormulaGenerationIntent
    target_version: ExcelCompatibilityProfile
    assumptions: tuple[str, ...]
    required_references: tuple[str, ...]
    primary: GeneratedFormulaSolutionResponse
    backward_compatible: GeneratedFormulaSolutionResponse | None
    reusable: GeneratedFormulaSolutionResponse | None
    performance_considerations: tuple[str, ...]
    warnings: tuple[str, ...]
    recommended_location: str

    @classmethod
    def from_result(cls, result: FormulaGenerationResult) -> FormulaGenerationResponse:
        return cls(
            intent=result.intent,
            target_version=result.target_version,
            assumptions=result.assumptions,
            required_references=result.required_references,
            primary=GeneratedFormulaSolutionResponse.from_result(result.primary),
            backward_compatible=(
                GeneratedFormulaSolutionResponse.from_result(result.backward_compatible)
                if result.backward_compatible
                else None
            ),
            reusable=(
                GeneratedFormulaSolutionResponse.from_result(result.reusable)
                if result.reusable
                else None
            ),
            performance_considerations=result.performance_considerations,
            warnings=result.warnings,
            recommended_location=result.recommended_location,
        )
