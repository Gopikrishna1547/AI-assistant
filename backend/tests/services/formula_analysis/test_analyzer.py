"""Formula semantic analysis behavior."""

from backend.app.services.formula_analysis.analyzer import FormulaAnalyzer
from backend.app.services.formula_analysis.models import (
    ExcelCompatibilityProfile as Profile,
)
from backend.app.services.formula_analysis.models import FormulaAnalysisResult, FormulaFindingCode
from backend.app.services.formula_parser.service import FormulaParserService


def analyze(formula: str, target: Profile = Profile.MICROSOFT_365) -> FormulaAnalysisResult:
    parsed = FormulaParserService().parse(formula)
    return FormulaAnalyzer().analyze(parsed, target)


def test_known_function_and_valid_argument_count() -> None:
    result = analyze("=SUM(A1:A3)")
    assert result.compatible
    assert result.functions[0].normalized_name == "SUM"
    assert result.functions[0].argument_count_valid is True
    assert result.findings == ()


def test_case_is_preserved_and_lookup_is_normalized() -> None:
    occurrence = analyze("=sum(A1)").functions[0]
    assert occurrence.name == "sum"
    assert occurrence.normalized_name == "SUM"


def test_unknown_function_is_informational_and_compatible() -> None:
    result = analyze("=CUSTOMFUNC(A1)")
    assert result.compatible
    assert result.functions[0].known is False
    assert result.functions[0].argument_count_valid is None
    assert result.findings[0].code is FormulaFindingCode.UNKNOWN_FUNCTION


def test_invalid_argument_count_is_an_error() -> None:
    result = analyze("=IF(A1)")
    assert not result.compatible
    assert result.functions[0].argument_count_valid is False
    assert result.findings[0].code is FormulaFindingCode.INVALID_ARGUMENT_COUNT


def test_let_repeating_argument_rule() -> None:
    assert analyze("=LET(x,1,x)").compatible
    result = analyze("=LET(x,1,y,2)")
    assert not result.compatible
    assert result.findings[0].code is FormulaFindingCode.INVALID_ARGUMENT_COUNT


def test_nested_functions_are_reported_in_source_order() -> None:
    result = analyze("=IF(A1,SUM(B1:B3),MAX(C1:C3))")
    assert [item.normalized_name for item in result.functions] == ["IF", "SUM", "MAX"]
    assert [item.span.start for item in result.functions] == sorted(
        item.span.start for item in result.functions
    )


def test_duplicate_function_occurrences_are_preserved() -> None:
    result = analyze("=SUM(A1)+SUM(B1)")
    assert [item.normalized_name for item in result.functions] == ["SUM", "SUM"]
    assert result.functions[0].span != result.functions[1].span


def test_version_incompatibility_and_dynamic_array_warning() -> None:
    result = analyze("=FILTER(A1:A3,A1:A3>0)", Profile.EXCEL_2019)
    assert not result.compatible
    assert [finding.code for finding in result.findings] == [
        FormulaFindingCode.FUNCTION_NOT_AVAILABLE,
        FormulaFindingCode.DYNAMIC_ARRAY_COMPATIBILITY,
    ]


def test_excel_2021_dynamic_array_function_is_compatible() -> None:
    result = analyze("=FILTER(A1:A3,A1:A3>0)", Profile.EXCEL_2021)
    assert result.compatible
    assert result.findings == ()


def test_sortby_accepts_optional_sort_order() -> None:
    assert analyze("=SORTBY(A1:A3,B1:B3)").compatible
    assert analyze("=SORTBY(A1:A3,B1:B3,-1)").compatible


def test_microsoft_365_only_function() -> None:
    result = analyze("=TAKE(A1:A10,5)", Profile.EXCEL_2021)
    assert not result.compatible
    assert result.findings[0].code is FormulaFindingCode.FUNCTION_NOT_AVAILABLE


def test_volatile_function_is_a_warning_not_an_error() -> None:
    result = analyze("=OFFSET(A1,1,1)")
    assert result.compatible
    assert result.findings[0].code is FormulaFindingCode.VOLATILE_FUNCTION


def test_external_reference_remains_inert() -> None:
    result = analyze("=[Budget.xlsx]Plan!A1")
    assert result.compatible
    finding = result.findings[0]
    assert finding.code is FormulaFindingCode.EXTERNAL_REFERENCE_INERT
    assert finding.span.start == 1


def test_findings_follow_ast_source_order() -> None:
    result = analyze("=OFFSET([Book.xlsx]S!A1,1,1)+UNKNOWN(A1)")
    assert [finding.code for finding in result.findings] == [
        FormulaFindingCode.VOLATILE_FUNCTION,
        FormulaFindingCode.EXTERNAL_REFERENCE_INERT,
        FormulaFindingCode.UNKNOWN_FUNCTION,
    ]
