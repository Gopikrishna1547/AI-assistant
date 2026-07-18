"""Typed models for deterministic formula diagnostics."""

from dataclasses import dataclass
from enum import StrEnum

from backend.app.services.formula_analysis.models import ExcelCompatibilityProfile
from backend.app.services.formula_parser.models import SourceSpan


class FormulaDiagnosticCategory(StrEnum):
    SYNTAX = "syntax"
    COMPATIBILITY = "compatibility"
    DATA_QUALITY = "data_quality"
    LOGIC = "logic"
    WORKBOOK_STRUCTURE = "workbook_structure"
    PERFORMANCE = "performance"


class FormulaDiagnosticSeverity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class FormulaDiagnostic:
    code: str
    category: FormulaDiagnosticCategory
    severity: FormulaDiagnosticSeverity
    confirmed: bool
    root_cause: str
    evidence: str
    diagnostic_steps: tuple[str, ...]
    corrected_formula: str | None
    alternative_solution: str | None
    prevention: str
    performance_impact: str
    workbook_assumptions: tuple[str, ...]
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class FormulaDebuggingResult:
    formula: str
    target_version: ExcelCompatibilityProfile
    diagnostics: tuple[FormulaDiagnostic, ...]
    has_confirmed_issues: bool
    requires_workbook_context: bool
