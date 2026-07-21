"""Typed models for deterministic formula optimization advice."""

from dataclasses import dataclass
from enum import StrEnum

from backend.app.services.formula_analysis.models import ExcelCompatibilityProfile
from backend.app.services.formula_parser.models import SourceSpan


class OptimizationIssueCode(StrEnum):
    FULL_COLUMN_REFERENCE = "full_column_reference"
    VOLATILE_FUNCTION = "volatile_function"
    EXCESSIVE_VOLATILE_FUNCTIONS = "excessive_volatile_functions"
    REPEATED_CALCULATION = "repeated_calculation"
    DEEPLY_NESTED_IF = "deeply_nested_if"
    REPEATED_LOOKUP = "repeated_lookup"
    LARGE_ARRAY_CALCULATION = "large_array_calculation"
    EXTERNAL_REFERENCE = "external_reference"
    REPEATED_INDIRECT_OR_OFFSET = "repeated_indirect_or_offset"
    INEFFICIENT_SUMPRODUCT = "inefficient_sumproduct"
    HELPER_COLUMN_CANDIDATE = "helper_column_candidate"
    POWER_QUERY_CANDIDATE = "power_query_candidate"


class OptimizationSeverity(StrEnum):
    INFO = "info"
    WARNING = "warning"


@dataclass(frozen=True, slots=True)
class OptimizationIssue:
    code: OptimizationIssueCode
    severity: OptimizationSeverity
    message: str
    improvement: str
    expected_benefit: str
    trade_off: str
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class FormulaOptimizationResult:
    original_formula: str
    target_version: ExcelCompatibilityProfile
    optimized_formula: str | None
    changed: bool
    issues: tuple[OptimizationIssue, ...]
    explanation: tuple[str, ...]
    expected_performance_benefit: str
    trade_offs: tuple[str, ...]
    requires_workbook_context: bool
