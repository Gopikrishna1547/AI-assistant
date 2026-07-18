"""Deterministic formula-debugging behavior."""

from backend.app.services.formula_analysis.analyzer import FormulaAnalyzer
from backend.app.services.formula_analysis.models import ExcelCompatibilityProfile
from backend.app.services.formula_debugging.debugger import FormulaDebugger
from backend.app.services.formula_debugging.models import (
    FormulaDebuggingResult,
    FormulaDiagnosticCategory,
)
from backend.app.services.formula_parser.service import FormulaParserService


def debug(
    formula: str,
    target: ExcelCompatibilityProfile = ExcelCompatibilityProfile.MICROSOFT_365,
) -> FormulaDebuggingResult:
    return FormulaDebugger(FormulaParserService(), FormulaAnalyzer()).debug(formula, target)


def test_syntax_failure_becomes_confirmed_diagnostic() -> None:
    result = debug("=SUM(")
    assert result.has_confirmed_issues is True
    assert result.requires_workbook_context is False
    assert result.diagnostics[0].code == "formula_syntax_error"
    assert result.diagnostics[0].category is FormulaDiagnosticCategory.SYNTAX
    assert result.diagnostics[0].corrected_formula is None


def test_catalog_findings_are_classified_conservatively() -> None:
    unknown = debug("=CUSTOM(A1)")
    assert unknown.diagnostics[0].code == "unknown_function"
    assert unknown.diagnostics[0].confirmed is False

    invalid = debug("=SUM()")
    assert invalid.diagnostics[0].code == "invalid_argument_count"
    assert invalid.diagnostics[0].confirmed is True

    compatibility = debug("=FILTER(A1:A10,B1:B10)", ExcelCompatibilityProfile.EXCEL_2019)
    codes = [item.code for item in compatibility.diagnostics]
    assert codes == ["dynamic_array_compatibility", "function_not_available"]
    assert all(
        item.category is FormulaDiagnosticCategory.COMPATIBILITY
        for item in compatibility.diagnostics
    )


def test_volatility_and_external_links_have_confirmed_findings() -> None:
    result = debug("=OFFSET([Budget.xlsx]Plan!A1,1,1)")
    codes = [item.code for item in result.diagnostics]
    assert codes == ["volatile_function", "external_reference_inert"]
    assert result.diagnostics[0].category is FormulaDiagnosticCategory.PERFORMANCE
    assert result.diagnostics[1].category is FormulaDiagnosticCategory.WORKBOOK_STRUCTURE
    assert all(item.confirmed for item in result.diagnostics)


def test_error_literals_and_context_dependent_risks_are_distinguished() -> None:
    error = debug("=#DIV/0!")
    assert error.diagnostics[0].code == "explicit_div_0"
    assert error.diagnostics[0].confirmed is True

    risks = debug("=Sales[Amount]#/B1")
    codes = [item.code for item in risks.diagnostics]
    assert codes == [
        "possible_division_by_zero",
        "possible_spill_obstruction",
        "structured_reference_requires_workbook",
    ]
    assert all(not item.confirmed for item in risks.diagnostics)
    assert risks.requires_workbook_context is True


def test_range_operations_report_shape_assumption_and_clean_formula_is_empty() -> None:
    mismatch = debug("=A1:A10+B1:B9")
    assert mismatch.diagnostics[0].code == "possible_mismatched_arrays"
    assert mismatch.diagnostics[0].confirmed is False

    clean = debug("=SUM(A1:A10)")
    assert clean.diagnostics == ()
    assert clean.has_confirmed_issues is False
    assert clean.requires_workbook_context is False
