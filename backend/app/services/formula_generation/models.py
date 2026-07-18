"""Typed models for bounded deterministic formula generation."""

from dataclasses import dataclass
from enum import StrEnum

from backend.app.services.formula_analysis.models import ExcelCompatibilityProfile
from backend.app.services.formula_explanation.models import FormulaExplanationResult


class FormulaGenerationIntent(StrEnum):
    LOOKUP = "lookup"
    CONDITIONAL_SUM = "conditional_sum"
    FILTER_ROWS = "filter_rows"
    UNIQUE_VALUES = "unique_values"
    TOP_N = "top_n"


@dataclass(frozen=True, slots=True)
class FormulaGenerationSpec:
    intent: FormulaGenerationIntent
    target_version: ExcelCompatibilityProfile
    lookup_value: str | None = None
    lookup_range: str | None = None
    return_range: str | None = None
    data_range: str | None = None
    criteria_range: str | None = None
    criteria_value: str | None = None
    sum_range: str | None = None
    sort_range: str | None = None
    count: int = 5


@dataclass(frozen=True, slots=True)
class GeneratedFormulaSolution:
    kind: str
    explanation: FormulaExplanationResult


@dataclass(frozen=True, slots=True)
class FormulaGenerationResult:
    intent: FormulaGenerationIntent
    target_version: ExcelCompatibilityProfile
    assumptions: tuple[str, ...]
    required_references: tuple[str, ...]
    primary: GeneratedFormulaSolution
    backward_compatible: GeneratedFormulaSolution | None
    reusable: GeneratedFormulaSolution | None
    performance_considerations: tuple[str, ...]
    warnings: tuple[str, ...]
    recommended_location: str
