"""Function catalog invariants and lookup behavior."""

import pytest

from backend.app.services.formula_analysis.catalog import FUNCTION_CATALOG, FunctionCatalog
from backend.app.services.formula_analysis.models import (
    ArgumentRule,
    ExcelCompatibilityProfile,
    FunctionCategory,
    FunctionDefinition,
)


def test_catalog_contains_unique_normalized_names() -> None:
    names = [definition.name for definition in FUNCTION_CATALOG.definitions]
    assert len(names) == len(set(names))
    assert len(names) == 50
    assert all(name == name.upper() for name in names)


def test_catalog_lookup_is_case_insensitive() -> None:
    definition = FUNCTION_CATALOG.find("xlookup")
    assert definition is not None
    assert definition.name == "XLOOKUP"


def test_catalog_contains_approved_function_families() -> None:
    names = {definition.name for definition in FUNCTION_CATALOG.definitions}
    assert {"VLOOKUP", "XLOOKUP", "FILTER", "LET", "LAMBDA", "SUMIFS"} <= names


def test_catalog_rejects_duplicate_names() -> None:
    definition = FunctionDefinition(
        name="TEST",
        category=FunctionCategory.LOGICAL,
        arguments=ArgumentRule(1, 1),
        available_in=frozenset({ExcelCompatibilityProfile.MICROSOFT_365}),
    )
    with pytest.raises(ValueError, match="duplicate"):
        FunctionCatalog((definition, definition))


@pytest.mark.parametrize("name", ["", "lowercase"])
def test_function_definition_requires_uppercase_name(name: str) -> None:
    with pytest.raises(ValueError, match="uppercase"):
        FunctionDefinition(
            name=name,
            category=FunctionCategory.LOGICAL,
            arguments=ArgumentRule(1, 1),
            available_in=frozenset({ExcelCompatibilityProfile.MICROSOFT_365}),
        )


def test_function_definition_requires_availability() -> None:
    with pytest.raises(ValueError, match="availability"):
        FunctionDefinition(
            name="TEST",
            category=FunctionCategory.LOGICAL,
            arguments=ArgumentRule(1, 1),
            available_in=frozenset(),
        )
