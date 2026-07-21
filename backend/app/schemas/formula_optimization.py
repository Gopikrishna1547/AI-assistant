"""Public request and response contracts for formula optimization."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from backend.app.schemas.formulas import SourceSpanResponse
from backend.app.services.formula_analysis.models import ExcelCompatibilityProfile
from backend.app.services.formula_optimization.models import FormulaOptimizationResult


class FormulaOptimizationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    formula: str
    target_version: ExcelCompatibilityProfile = ExcelCompatibilityProfile.MICROSOFT_365


class OptimizationIssueResponse(BaseModel):
    code: str
    severity: str
    message: str
    improvement: str
    expected_benefit: str
    trade_off: str
    span: SourceSpanResponse


class FormulaOptimizationResponse(BaseModel):
    original_formula: str
    target_version: ExcelCompatibilityProfile
    optimized_formula: str | None
    changed: bool
    issues: tuple[OptimizationIssueResponse, ...]
    explanation: tuple[str, ...]
    expected_performance_benefit: str
    trade_offs: tuple[str, ...]
    requires_workbook_context: bool

    @classmethod
    def from_result(cls, result: FormulaOptimizationResult) -> FormulaOptimizationResponse:
        return cls(
            original_formula=result.original_formula,
            target_version=result.target_version,
            optimized_formula=result.optimized_formula,
            changed=result.changed,
            issues=tuple(
                OptimizationIssueResponse(
                    code=issue.code.value,
                    severity=issue.severity.value,
                    message=issue.message,
                    improvement=issue.improvement,
                    expected_benefit=issue.expected_benefit,
                    trade_off=issue.trade_off,
                    span=SourceSpanResponse(start=issue.span.start, end=issue.span.end),
                )
                for issue in result.issues
            ),
            explanation=result.explanation,
            expected_performance_benefit=result.expected_performance_benefit,
            trade_offs=result.trade_offs,
            requires_workbook_context=result.requires_workbook_context,
        )
