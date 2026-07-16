"""Typed results for deterministic formula explanations."""

from dataclasses import dataclass
from enum import StrEnum

from backend.app.services.formula_analysis.models import FormulaAnalysisResult
from backend.app.services.formula_parser.models import SourceSpan


class FormulaExplanationStepKind(StrEnum):
    FUNCTION = "function"
    OPERATION = "operation"
    REFERENCE = "reference"
    LITERAL = "literal"
    ARRAY = "array"
    MISSING_ARGUMENT = "missing_argument"


@dataclass(frozen=True, slots=True)
class FormulaExplanationStep:
    kind: FormulaExplanationStepKind
    message: str
    depth: int
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class FormulaExplanationResult:
    formula: str
    summary: str
    steps: tuple[FormulaExplanationStep, ...]
    analysis: FormulaAnalysisResult
