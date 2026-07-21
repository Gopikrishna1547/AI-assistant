"""Deterministic formula optimization behavior."""

from backend.app.services.formula_analysis.models import ExcelCompatibilityProfile
from backend.app.services.formula_optimization.models import (
    FormulaOptimizationResult,
    OptimizationIssueCode,
)
from backend.app.services.formula_optimization.optimizer import FormulaOptimizer
from backend.app.services.formula_parser.service import FormulaParserService


def optimize(
    formula: str,
    target: ExcelCompatibilityProfile = ExcelCompatibilityProfile.MICROSOFT_365,
) -> FormulaOptimizationResult:
    return FormulaOptimizer(FormulaParserService()).optimize(formula, target)


def codes(formula: str) -> list[OptimizationIssueCode]:
    return [issue.code for issue in optimize(formula).issues]


def test_clean_bounded_formula_has_no_speculative_rewrite() -> None:
    result = optimize("=SUM(A1:A100)")
    assert result.issues == ()
    assert result.optimized_formula is None
    assert result.changed is False
    assert result.requires_workbook_context is False


def test_full_columns_and_large_array_calculation_are_detected() -> None:
    result_codes = codes("=SUMPRODUCT(A:A,B:B)")
    assert result_codes.count(OptimizationIssueCode.FULL_COLUMN_REFERENCE) == 2
    assert OptimizationIssueCode.INEFFICIENT_SUMPRODUCT in result_codes
    assert OptimizationIssueCode.LARGE_ARRAY_CALCULATION in result_codes


def test_volatile_external_and_power_query_opportunities_are_conservative() -> None:
    result_codes = codes('=OFFSET([Budget.xlsx]Plan!A:A,1,0)+INDIRECT("B:B")')
    assert OptimizationIssueCode.VOLATILE_FUNCTION in result_codes
    assert OptimizationIssueCode.EXCESSIVE_VOLATILE_FUNCTIONS in result_codes
    assert OptimizationIssueCode.REPEATED_INDIRECT_OR_OFFSET not in result_codes
    assert OptimizationIssueCode.EXTERNAL_REFERENCE in result_codes
    assert OptimizationIssueCode.POWER_QUERY_CANDIDATE in result_codes


def test_repeated_lookup_gets_valid_let_rewrite() -> None:
    formula = "=XLOOKUP(A1,B1:B100,C1:C100)+XLOOKUP(A1,B1:B100,C1:C100)"
    result = optimize(formula)
    assert OptimizationIssueCode.REPEATED_CALCULATION in [i.code for i in result.issues]
    assert OptimizationIssueCode.REPEATED_LOOKUP in [i.code for i in result.issues]
    assert result.optimized_formula == (
        "=LET(optValue1,XLOOKUP(A1,B1:B100,C1:C100),optValue1+optValue1)"
    )
    assert result.changed is True
    FormulaParserService().parse(result.optimized_formula)


def test_let_rewrite_respects_compatibility_and_avoids_volatile_caching() -> None:
    legacy = optimize("=SUM(A1:A10)+SUM(A1:A10)", ExcelCompatibilityProfile.EXCEL_2019)
    assert legacy.optimized_formula is None
    assert legacy.changed is False

    volatile = optimize("=OFFSET(A1,1,0)+OFFSET(A1,1,0)")
    assert volatile.optimized_formula is None
    assert OptimizationIssueCode.REPEATED_INDIRECT_OR_OFFSET in [
        issue.code for issue in volatile.issues
    ]


def test_nested_if_and_complexity_recommend_maintainability_review() -> None:
    result = optimize('=IF(A1=1,"a",IF(A1=2,"b",IF(A1=3,"c","d")))')
    result_codes = [issue.code for issue in result.issues]
    assert OptimizationIssueCode.DEEPLY_NESTED_IF in result_codes
    assert OptimizationIssueCode.HELPER_COLUMN_CANDIDATE in result_codes
    assert result.optimized_formula is None
