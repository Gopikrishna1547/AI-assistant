"""Deterministic formula explanation behavior."""

import pytest

from backend.app.services.formula_analysis.analyzer import FormulaAnalyzer
from backend.app.services.formula_analysis.models import ExcelCompatibilityProfile
from backend.app.services.formula_explanation.explainer import FormulaExplainer
from backend.app.services.formula_explanation.models import (
    FormulaExplanationResult,
    FormulaExplanationStepKind,
)
from backend.app.services.formula_parser.service import FormulaParserService


def explain(
    formula: str,
    target: ExcelCompatibilityProfile = ExcelCompatibilityProfile.MICROSOFT_365,
) -> FormulaExplanationResult:
    parsed = FormulaParserService().parse(formula)
    analysis = FormulaAnalyzer().analyze(parsed, target)
    return FormulaExplainer().explain(parsed, analysis)


def test_nested_function_steps_are_stable_and_source_ordered() -> None:
    result = explain("=IF(A1>0,SUM(B1:B3),0)")
    assert result.summary == "Formula calls IF with 3 arguments."
    assert [step.kind for step in result.steps] == [
        FormulaExplanationStepKind.FUNCTION,
        FormulaExplanationStepKind.OPERATION,
        FormulaExplanationStepKind.REFERENCE,
        FormulaExplanationStepKind.LITERAL,
        FormulaExplanationStepKind.FUNCTION,
        FormulaExplanationStepKind.REFERENCE,
        FormulaExplanationStepKind.LITERAL,
    ]
    assert [step.depth for step in result.steps] == [0, 1, 2, 2, 1, 2, 1]
    assert [step.span.start for step in result.steps] == sorted(
        step.span.start for step in result.steps
    )


def test_operations_literals_arrays_and_missing_arguments_are_explained() -> None:
    operation = explain("=-1^2%+@A1#")
    messages = " ".join(step.message for step in operation.steps)
    assert "raises" in messages
    assert "percentage" in messages
    assert "implicit intersection" in messages
    assert "spilled range" in messages

    array = explain('={1,"x";TRUE,#N/A}')
    assert array.summary == "Formula defines an array constant with 2 rows."
    assert array.steps[0].message == "Defines an array constant with 2 rows and 2 columns."

    missing = explain("=INDEX(A1:B2,,2)")
    assert any(step.kind is FormulaExplanationStepKind.MISSING_ARGUMENT for step in missing.steps)


def test_reference_kinds_remain_unresolved() -> None:
    result = explain("=Sales[[#Headers],[Revenue]]&[Budget.xlsx]Plan!A1")
    reference_steps = [
        step for step in result.steps if step.kind is FormulaExplanationStepKind.REFERENCE
    ]
    assert "structured reference" in reference_steps[0].message
    assert "external and inert" in reference_steps[1].message
    assert all("without resolving" in step.message for step in reference_steps)


def test_known_function_includes_catalog_and_analysis_context() -> None:
    result = explain("=OFFSET(A1,1,1)", ExcelCompatibilityProfile.EXCEL_2019)
    assert "lookup or reference selection" in result.steps[0].message
    assert "volatile" in result.steps[0].message

    dynamic = explain("=TAKE(A1:A10,5)", ExcelCompatibilityProfile.EXCEL_2019)
    assert "unavailable in the selected Excel profile" in dynamic.steps[0].message
    assert "dynamic array" in dynamic.steps[0].message


def test_unknown_function_behavior_is_not_inferred() -> None:
    result = explain("=MY_CUSTOM_LAMBDA(A1)")
    assert result.steps[0].message == (
        "Calls unknown function MY_CUSTOM_LAMBDA with 1 arguments; its behavior is not inferred."
    )


def test_parse_and_analysis_formula_must_match() -> None:
    parser = FormulaParserService()
    parsed = parser.parse("=SUM(A1)")
    other = parser.parse("=SUM(B1)")
    analysis = FormulaAnalyzer().analyze(other, ExcelCompatibilityProfile.MICROSOFT_365)
    with pytest.raises(ValueError, match="same formula"):
        FormulaExplainer().explain(parsed, analysis)
