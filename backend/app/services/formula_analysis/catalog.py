"""Static trusted function catalog for the approved Advanced MVP subset."""

from collections.abc import Iterable

from backend.app.services.formula_analysis.models import (
    ExcelCompatibilityProfile as Profile,
)
from backend.app.services.formula_analysis.models import FunctionCategory as Category
from backend.app.services.formula_analysis.models import FunctionDefinition
from backend.app.services.formula_analysis.rules import between, exact, repeating

ALL = frozenset(Profile)
EXCEL_2021_AND_365 = frozenset({Profile.EXCEL_2021, Profile.MICROSOFT_365})
MICROSOFT_365_ONLY = frozenset({Profile.MICROSOFT_365})


def _function(
    name: str,
    category: Category,
    arguments: object,
    available_in: frozenset[Profile] = ALL,
    *,
    volatile: bool = False,
    dynamic_array: bool = False,
) -> FunctionDefinition:
    from backend.app.services.formula_analysis.models import ArgumentRule

    if not isinstance(arguments, ArgumentRule):
        raise TypeError("arguments must be an ArgumentRule")
    return FunctionDefinition(
        name=name,
        category=category,
        arguments=arguments,
        available_in=available_in,
        volatile=volatile,
        dynamic_array=dynamic_array,
    )


_FUNCTIONS = (
    _function("VLOOKUP", Category.LOOKUP_REFERENCE, between(3, 4)),
    _function("XLOOKUP", Category.LOOKUP_REFERENCE, between(3, 6), EXCEL_2021_AND_365),
    _function("XMATCH", Category.LOOKUP_REFERENCE, between(2, 4), EXCEL_2021_AND_365),
    _function("INDEX", Category.LOOKUP_REFERENCE, between(2, 4)),
    _function("MATCH", Category.LOOKUP_REFERENCE, between(2, 3)),
    _function("OFFSET", Category.LOOKUP_REFERENCE, between(3, 5), volatile=True),
    _function("INDIRECT", Category.LOOKUP_REFERENCE, between(1, 2), volatile=True),
    _function(
        "FILTER", Category.DYNAMIC_ARRAY, between(2, 3), EXCEL_2021_AND_365, dynamic_array=True
    ),
    _function(
        "SORT", Category.DYNAMIC_ARRAY, between(1, 4), EXCEL_2021_AND_365, dynamic_array=True
    ),
    _function("SORTBY", Category.DYNAMIC_ARRAY, between(2), EXCEL_2021_AND_365, dynamic_array=True),
    _function(
        "UNIQUE", Category.DYNAMIC_ARRAY, between(1, 3), EXCEL_2021_AND_365, dynamic_array=True
    ),
    _function(
        "SEQUENCE", Category.DYNAMIC_ARRAY, between(1, 4), EXCEL_2021_AND_365, dynamic_array=True
    ),
    _function(
        "TAKE", Category.DYNAMIC_ARRAY, between(2, 3), MICROSOFT_365_ONLY, dynamic_array=True
    ),
    _function(
        "DROP", Category.DYNAMIC_ARRAY, between(2, 3), MICROSOFT_365_ONLY, dynamic_array=True
    ),
    _function(
        "CHOOSECOLS", Category.DYNAMIC_ARRAY, between(2), MICROSOFT_365_ONLY, dynamic_array=True
    ),
    _function(
        "CHOOSEROWS", Category.DYNAMIC_ARRAY, between(2), MICROSOFT_365_ONLY, dynamic_array=True
    ),
    _function("HSTACK", Category.DYNAMIC_ARRAY, between(1), MICROSOFT_365_ONLY, dynamic_array=True),
    _function("VSTACK", Category.DYNAMIC_ARRAY, between(1), MICROSOFT_365_ONLY, dynamic_array=True),
    _function(
        "TOCOL", Category.DYNAMIC_ARRAY, between(1, 3), MICROSOFT_365_ONLY, dynamic_array=True
    ),
    _function(
        "TOROW", Category.DYNAMIC_ARRAY, between(1, 3), MICROSOFT_365_ONLY, dynamic_array=True
    ),
    _function(
        "WRAPROWS", Category.DYNAMIC_ARRAY, between(2, 3), MICROSOFT_365_ONLY, dynamic_array=True
    ),
    _function(
        "WRAPCOLS", Category.DYNAMIC_ARRAY, between(2, 3), MICROSOFT_365_ONLY, dynamic_array=True
    ),
    _function("TEXTSPLIT", Category.TEXT, between(2, 6), MICROSOFT_365_ONLY, dynamic_array=True),
    _function("TEXTBEFORE", Category.TEXT, between(2, 6), MICROSOFT_365_ONLY),
    _function("TEXTAFTER", Category.TEXT, between(2, 6), MICROSOFT_365_ONLY),
    _function("LET", Category.FUNCTIONAL, repeating(3, 2), EXCEL_2021_AND_365),
    _function("LAMBDA", Category.FUNCTIONAL, between(1, 254), MICROSOFT_365_ONLY),
    _function("MAP", Category.FUNCTIONAL, between(2), MICROSOFT_365_ONLY, dynamic_array=True),
    _function("REDUCE", Category.FUNCTIONAL, exact(3), MICROSOFT_365_ONLY),
    _function("SCAN", Category.FUNCTIONAL, exact(3), MICROSOFT_365_ONLY, dynamic_array=True),
    _function("BYROW", Category.FUNCTIONAL, exact(2), MICROSOFT_365_ONLY, dynamic_array=True),
    _function("BYCOL", Category.FUNCTIONAL, exact(2), MICROSOFT_365_ONLY, dynamic_array=True),
    _function("MAKEARRAY", Category.FUNCTIONAL, exact(3), MICROSOFT_365_ONLY, dynamic_array=True),
    _function("SUM", Category.AGGREGATION, between(1)),
    _function("SUMIFS", Category.AGGREGATION, repeating(3, 2)),
    _function("COUNTIFS", Category.AGGREGATION, repeating(2, 2)),
    _function("SUMPRODUCT", Category.AGGREGATION, between(1)),
    _function("AGGREGATE", Category.AGGREGATION, between(3, 5)),
    _function("SUBTOTAL", Category.AGGREGATION, between(2)),
    _function("IF", Category.LOGICAL, between(2, 3)),
    _function("IFS", Category.LOGICAL, repeating(2, 2)),
    _function("AND", Category.LOGICAL, between(1)),
    _function("OR", Category.LOGICAL, between(1)),
    _function("NOT", Category.LOGICAL, exact(1)),
    _function("IFERROR", Category.LOGICAL, exact(2)),
    _function("COUNT", Category.STATISTICAL, between(1)),
    _function("COUNTA", Category.STATISTICAL, between(1)),
    _function("AVERAGE", Category.STATISTICAL, between(1)),
    _function("MIN", Category.STATISTICAL, between(1)),
    _function("MAX", Category.STATISTICAL, between(1)),
)


class FunctionCatalog:
    """Immutable case-insensitive lookup over trusted definitions."""

    def __init__(self, definitions: Iterable[FunctionDefinition]) -> None:
        items = tuple(definitions)
        by_name = {definition.name: definition for definition in items}
        if len(by_name) != len(items):
            raise ValueError("function catalog contains duplicate names")
        self._definitions = items
        self._by_name = by_name

    @property
    def definitions(self) -> tuple[FunctionDefinition, ...]:
        return self._definitions

    def find(self, name: str) -> FunctionDefinition | None:
        return self._by_name.get(name.upper())


FUNCTION_CATALOG = FunctionCatalog(_FUNCTIONS)
