"""Typed models for deterministic formula semantic analysis."""

from dataclasses import dataclass
from enum import StrEnum

from backend.app.services.formula_parser.models import SourceSpan


class ExcelCompatibilityProfile(StrEnum):
    """Supported advisory Excel compatibility targets."""

    EXCEL_2016 = "excel_2016"
    EXCEL_2019 = "excel_2019"
    EXCEL_2021 = "excel_2021"
    MICROSOFT_365 = "microsoft_365"


class FunctionCategory(StrEnum):
    LOOKUP_REFERENCE = "lookup_reference"
    DYNAMIC_ARRAY = "dynamic_array"
    TEXT = "text"
    FUNCTIONAL = "functional"
    AGGREGATION = "aggregation"
    LOGICAL = "logical"
    STATISTICAL = "statistical"


class FindingSeverity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class FormulaFindingCode(StrEnum):
    UNKNOWN_FUNCTION = "unknown_function"
    INVALID_ARGUMENT_COUNT = "invalid_argument_count"
    FUNCTION_NOT_AVAILABLE = "function_not_available"
    DYNAMIC_ARRAY_COMPATIBILITY = "dynamic_array_compatibility"
    VOLATILE_FUNCTION = "volatile_function"
    EXTERNAL_REFERENCE_INERT = "external_reference_inert"


@dataclass(frozen=True, slots=True)
class ArgumentRule:
    """Declarative accepted argument-count sequence."""

    minimum: int
    maximum: int
    step: int = 1

    def __post_init__(self) -> None:
        if self.minimum < 0 or self.maximum < self.minimum or self.step < 1:
            raise ValueError("invalid argument rule")

    def accepts(self, count: int) -> bool:
        return self.minimum <= count <= self.maximum and (count - self.minimum) % self.step == 0

    @property
    def description(self) -> str:
        if self.minimum == self.maximum:
            return f"exactly {self.minimum}"
        if self.step == 1:
            return f"between {self.minimum} and {self.maximum}"
        return f"between {self.minimum} and {self.maximum} in steps of {self.step}"


@dataclass(frozen=True, slots=True)
class FunctionDefinition:
    name: str
    category: FunctionCategory
    arguments: ArgumentRule
    available_in: frozenset[ExcelCompatibilityProfile]
    volatile: bool = False
    dynamic_array: bool = False

    def __post_init__(self) -> None:
        if self.name != self.name.upper() or not self.name:
            raise ValueError("function names must be non-empty uppercase identifiers")
        if not self.available_in:
            raise ValueError("function availability must not be empty")


@dataclass(frozen=True, slots=True)
class FunctionOccurrence:
    name: str
    normalized_name: str
    known: bool
    argument_count: int
    argument_count_valid: bool | None
    category: FunctionCategory | None
    volatile: bool | None
    dynamic_array: bool | None
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class FormulaFinding:
    code: FormulaFindingCode
    severity: FindingSeverity
    message: str
    span: SourceSpan
    function: str | None = None


@dataclass(frozen=True, slots=True)
class FormulaAnalysisResult:
    formula: str
    target_version: ExcelCompatibilityProfile
    compatible: bool
    functions: tuple[FunctionOccurrence, ...]
    findings: tuple[FormulaFinding, ...]
