"""Public contracts for deterministic formula debugging."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from backend.app.schemas.formulas import SourceSpanResponse
from backend.app.services.formula_analysis.models import ExcelCompatibilityProfile
from backend.app.services.formula_debugging.models import FormulaDebuggingResult


class FormulaDebuggingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    formula: str
    target_version: ExcelCompatibilityProfile = ExcelCompatibilityProfile.MICROSOFT_365


class FormulaDiagnosticResponse(BaseModel):
    code: str
    category: str
    severity: str
    confirmed: bool
    root_cause: str
    evidence: str
    diagnostic_steps: tuple[str, ...]
    corrected_formula: str | None
    alternative_solution: str | None
    prevention: str
    performance_impact: str
    workbook_assumptions: tuple[str, ...]
    span: SourceSpanResponse


class FormulaDebuggingResponse(BaseModel):
    formula: str
    target_version: ExcelCompatibilityProfile
    diagnostics: tuple[FormulaDiagnosticResponse, ...]
    has_confirmed_issues: bool
    requires_workbook_context: bool

    @classmethod
    def from_result(cls, result: FormulaDebuggingResult) -> FormulaDebuggingResponse:
        return cls(
            formula=result.formula,
            target_version=result.target_version,
            diagnostics=tuple(
                FormulaDiagnosticResponse(
                    code=item.code,
                    category=item.category.value,
                    severity=item.severity.value,
                    confirmed=item.confirmed,
                    root_cause=item.root_cause,
                    evidence=item.evidence,
                    diagnostic_steps=item.diagnostic_steps,
                    corrected_formula=item.corrected_formula,
                    alternative_solution=item.alternative_solution,
                    prevention=item.prevention,
                    performance_impact=item.performance_impact,
                    workbook_assumptions=item.workbook_assumptions,
                    span=SourceSpanResponse(start=item.span.start, end=item.span.end),
                )
                for item in result.diagnostics
            ),
            has_confirmed_issues=result.has_confirmed_issues,
            requires_workbook_context=result.requires_workbook_context,
        )
