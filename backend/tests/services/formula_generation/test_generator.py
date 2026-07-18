"""Deterministic formula generation behavior and safety."""

import pytest

from backend.app.services.formula_analysis.analyzer import FormulaAnalyzer
from backend.app.services.formula_analysis.models import ExcelCompatibilityProfile
from backend.app.services.formula_explanation.explainer import FormulaExplainer
from backend.app.services.formula_generation.errors import FormulaGenerationError
from backend.app.services.formula_generation.generator import FormulaGenerator
from backend.app.services.formula_generation.models import (
    FormulaGenerationIntent,
    FormulaGenerationSpec,
)
from backend.app.services.formula_parser.service import FormulaParserService


def generator() -> FormulaGenerator:
    return FormulaGenerator(FormulaParserService(), FormulaAnalyzer(), FormulaExplainer())


@pytest.mark.parametrize(
    ("spec", "formula"),
    [
        (
            FormulaGenerationSpec(
                FormulaGenerationIntent.LOOKUP,
                ExcelCompatibilityProfile.MICROSOFT_365,
                lookup_value="A2",
                lookup_range="B2:B100",
                return_range="C2:C100",
            ),
            '=XLOOKUP(A2,B2:B100,C2:C100,"Not found")',
        ),
        (
            FormulaGenerationSpec(
                FormulaGenerationIntent.CONDITIONAL_SUM,
                ExcelCompatibilityProfile.EXCEL_2016,
                sum_range="C2:C100",
                criteria_range="A2:A100",
                criteria_value="E2",
            ),
            "=SUMIFS(C2:C100,A2:A100,E2)",
        ),
        (
            FormulaGenerationSpec(
                FormulaGenerationIntent.FILTER_ROWS,
                ExcelCompatibilityProfile.MICROSOFT_365,
                data_range="A2:D100",
                criteria_range="B2:B100",
                criteria_value="F2",
            ),
            '=FILTER(A2:D100,B2:B100=F2,"No matches")',
        ),
        (
            FormulaGenerationSpec(
                FormulaGenerationIntent.UNIQUE_VALUES,
                ExcelCompatibilityProfile.EXCEL_2021,
                data_range="A2:A100",
            ),
            "=UNIQUE(A2:A100)",
        ),
        (
            FormulaGenerationSpec(
                FormulaGenerationIntent.TOP_N,
                ExcelCompatibilityProfile.MICROSOFT_365,
                data_range="A2:D100",
                sort_range="D2:D100",
                count=3,
            ),
            "=TAKE(SORTBY(A2:D100,D2:D100,-1),3)",
        ),
    ],
)
def test_supported_intents_generate_valid_explained_formulas(
    spec: FormulaGenerationSpec, formula: str
) -> None:
    result = generator().generate(spec)
    assert result.primary.explanation.formula == formula
    assert result.primary.explanation.steps
    assert result.recommended_location == "excel_formula"
    assert result.required_references


def test_lookup_includes_legacy_and_reusable_solutions() -> None:
    result = generator().generate(
        FormulaGenerationSpec(
            FormulaGenerationIntent.LOOKUP,
            ExcelCompatibilityProfile.EXCEL_2019,
            lookup_value="A2",
            lookup_range="B2:B10",
            return_range="C2:C10",
        )
    )
    assert result.primary.explanation.analysis.compatible is False
    assert result.backward_compatible is not None
    assert result.backward_compatible.explanation.analysis.compatible is True
    assert result.reusable is not None
    assert any("not available" in warning for warning in result.warnings)


def test_missing_and_unsafe_references_are_rejected() -> None:
    with pytest.raises(FormulaGenerationError, match="missing"):
        generator().generate(
            FormulaGenerationSpec(
                FormulaGenerationIntent.UNIQUE_VALUES,
                ExcelCompatibilityProfile.MICROSOFT_365,
            )
        )
    with pytest.raises(FormulaGenerationError, match="single, non-external"):
        generator().generate(
            FormulaGenerationSpec(
                FormulaGenerationIntent.UNIQUE_VALUES,
                ExcelCompatibilityProfile.MICROSOFT_365,
                data_range="SUM(A1:A2)",
            )
        )
    with pytest.raises(FormulaGenerationError, match="single, non-external"):
        generator().generate(
            FormulaGenerationSpec(
                FormulaGenerationIntent.UNIQUE_VALUES,
                ExcelCompatibilityProfile.MICROSOFT_365,
                data_range="[Private.xlsx]Sheet1!A1:A2",
            )
        )
