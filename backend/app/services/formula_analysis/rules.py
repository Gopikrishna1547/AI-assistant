"""Trusted declarative function argument rules."""

from backend.app.services.formula_analysis.models import ArgumentRule

MAX_EXCEL_ARGUMENTS = 255


def exact(count: int) -> ArgumentRule:
    return ArgumentRule(count, count)


def between(minimum: int, maximum: int = MAX_EXCEL_ARGUMENTS) -> ArgumentRule:
    return ArgumentRule(minimum, maximum)


def repeating(minimum: int, step: int, maximum: int = MAX_EXCEL_ARGUMENTS) -> ArgumentRule:
    return ArgumentRule(minimum, maximum, step)
