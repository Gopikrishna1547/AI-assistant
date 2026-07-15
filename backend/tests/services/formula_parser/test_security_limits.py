"""Formula parser denial-of-service limits and inertness tests."""

import logging

import pytest

from backend.app.services.formula_parser.errors import FormulaErrorCode, FormulaParserError
from backend.app.services.formula_parser.models import FormulaParserLimits
from backend.app.services.formula_parser.service import FormulaParserService


@pytest.mark.parametrize(
    ("formula", "limits"),
    [
        ("=123456", FormulaParserLimits(max_formula_length=4)),
        ("=1+2", FormulaParserLimits(max_tokens=2)),
        ("=(((1)))", FormulaParserLimits(max_nesting_depth=2)),
        ("=F(1,2)", FormulaParserLimits(max_function_arguments=1)),
    ],
)
def test_configurable_limits_are_enforced(formula: str, limits: FormulaParserLimits) -> None:
    with pytest.raises(FormulaParserError) as captured:
        FormulaParserService(limits).parse(formula)
    assert captured.value.code is FormulaErrorCode.FORMULA_LIMIT_EXCEEDED


def test_parser_does_not_log_formula_contents(caplog: pytest.LogCaptureFixture) -> None:
    marker = "SENSITIVE_NAMED_RANGE"
    with caplog.at_level(logging.DEBUG):
        FormulaParserService().parse(f"=SUM({marker})")
    assert marker not in caplog.text


def test_limits_must_be_positive() -> None:
    with pytest.raises(ValueError, match="must be positive"):
        FormulaParserLimits(max_tokens=0)
