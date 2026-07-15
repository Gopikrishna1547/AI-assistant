"""Malformed and explicitly unsupported formula tests."""

import pytest

from backend.app.services.formula_parser.errors import FormulaErrorCode, FormulaParserError
from backend.app.services.formula_parser.service import FormulaParserService


@pytest.mark.parametrize(
    "formula",
    ["", "SUM(A1)", "=", "=SUM(", "=1+", "={}", "={1,2;3}", "=Table1[Revenue"],
)
def test_malformed_formulas_return_syntax_errors(formula: str) -> None:
    with pytest.raises(FormulaParserError) as captured:
        FormulaParserService().parse(formula)
    assert captured.value.code is FormulaErrorCode.FORMULA_SYNTAX_ERROR


@pytest.mark.parametrize("formula", ["=R1C1", "=A1 B1", "=SUM(1;2)", "=A1,B1"])
def test_unsupported_notation_is_not_silently_interpreted(formula: str) -> None:
    with pytest.raises(FormulaParserError) as captured:
        FormulaParserService().parse(formula)
    assert captured.value.code is FormulaErrorCode.UNSUPPORTED_NOTATION


def test_safe_error_details_contain_no_lexeme() -> None:
    marker = "TOP_SECRET_MARKER"
    with pytest.raises(FormulaParserError) as captured:
        FormulaParserService().parse(f'="{marker}')
    details = captured.value.safe_details()
    assert marker not in str(details)
    assert marker not in captured.value.message
