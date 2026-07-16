"""Public request and response contracts for formula semantic analysis."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from backend.app.schemas.formulas import SourceSpanResponse
from backend.app.services.formula_analysis.models import (
    ExcelCompatibilityProfile,
    FormulaAnalysisResult,
)


class FormulaAnalysisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    formula: str
    target_version: ExcelCompatibilityProfile = ExcelCompatibilityProfile.MICROSOFT_365


class FunctionOccurrenceResponse(BaseModel):
    name: str
    normalized_name: str
    known: bool
    argument_count: int
    argument_count_valid: bool | None
    category: str | None
    volatile: bool | None
    dynamic_array: bool | None
    span: SourceSpanResponse


class FormulaFindingResponse(BaseModel):
    code: str
    severity: str
    message: str
    span: SourceSpanResponse
    function: str | None = None


class FormulaAnalysisResponse(BaseModel):
    formula: str
    target_version: ExcelCompatibilityProfile
    compatible: bool
    functions: tuple[FunctionOccurrenceResponse, ...]
    findings: tuple[FormulaFindingResponse, ...]

    @classmethod
    def from_result(cls, result: FormulaAnalysisResult) -> FormulaAnalysisResponse:
        return cls(
            formula=result.formula,
            target_version=result.target_version,
            compatible=result.compatible,
            functions=tuple(
                FunctionOccurrenceResponse(
                    name=item.name,
                    normalized_name=item.normalized_name,
                    known=item.known,
                    argument_count=item.argument_count,
                    argument_count_valid=item.argument_count_valid,
                    category=item.category.value if item.category is not None else None,
                    volatile=item.volatile,
                    dynamic_array=item.dynamic_array,
                    span=SourceSpanResponse(start=item.span.start, end=item.span.end),
                )
                for item in result.functions
            ),
            findings=tuple(
                FormulaFindingResponse(
                    code=item.code.value,
                    severity=item.severity.value,
                    message=item.message,
                    span=SourceSpanResponse(start=item.span.start, end=item.span.end),
                    function=item.function,
                )
                for item in result.findings
            ),
        )
