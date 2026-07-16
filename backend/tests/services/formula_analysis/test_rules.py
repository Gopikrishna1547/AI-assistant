"""Declarative argument-rule behavior."""

import pytest

from backend.app.services.formula_analysis.models import ArgumentRule
from backend.app.services.formula_analysis.rules import between, exact, repeating


def test_exact_rule() -> None:
    rule = exact(2)
    assert rule.accepts(2)
    assert not rule.accepts(1)
    assert rule.description == "exactly 2"


def test_range_rule() -> None:
    rule = between(2, 4)
    assert [rule.accepts(value) for value in range(1, 6)] == [False, True, True, True, False]
    assert rule.description == "between 2 and 4"


def test_repeating_rule() -> None:
    rule = repeating(3, 2, 9)
    assert rule.accepts(3)
    assert rule.accepts(7)
    assert not rule.accepts(4)
    assert rule.description == "between 3 and 9 in steps of 2"


@pytest.mark.parametrize(
    ("minimum", "maximum", "step"),
    [(-1, 1, 1), (2, 1, 1), (1, 2, 0)],
)
def test_invalid_rules_are_rejected(minimum: int, maximum: int, step: int) -> None:
    with pytest.raises(ValueError, match="invalid argument rule"):
        ArgumentRule(minimum, maximum, step)
