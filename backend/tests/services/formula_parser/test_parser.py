"""Formula AST, precedence, and supported grammar tests."""

from collections.abc import Iterator

from backend.app.services.formula_parser.ast import (
    ArrayConstantNode,
    BinaryOperationNode,
    FormulaNode,
    FormulaParseResult,
    FunctionCallNode,
    LiteralKind,
    LiteralNode,
    MissingArgumentNode,
    PostfixOperationNode,
    ReferenceKind,
    ReferenceNode,
    UnaryOperationNode,
)
from backend.app.services.formula_parser.service import FormulaParserService


def parse(formula: str) -> FormulaParseResult:
    return FormulaParserService().parse(formula)


def test_operator_precedence_and_excel_exponent_associativity() -> None:
    root = parse("=1+2*3^2^2").ast
    assert isinstance(root, BinaryOperationNode)
    assert root.operator == "+"
    assert isinstance(root.right, BinaryOperationNode)
    assert root.right.operator == "*"
    exponent = root.right.right
    assert isinstance(exponent, BinaryOperationNode)
    assert exponent.operator == "^"
    assert isinstance(exponent.left, BinaryOperationNode)
    assert exponent.left.operator == "^"


def test_unary_precedes_exponent_and_postfix_binds_tightly() -> None:
    root = parse("=-1^2%+@A1#").ast
    assert isinstance(root, BinaryOperationNode)
    exponent = root.left
    assert isinstance(exponent, BinaryOperationNode)
    assert isinstance(exponent.left, UnaryOperationNode)
    assert isinstance(exponent.right, PostfixOperationNode)
    assert isinstance(root.right, UnaryOperationNode)
    assert isinstance(root.right.operand, PostfixOperationNode)


def test_nested_let_and_dynamic_array_formula() -> None:
    result = parse(
        "=LET(filtered,FILTER(Sales,(Region=H2)*(Date>=H3)*(Date<=H4)),"
        "sorted,SORTBY(filtered,INDEX(filtered,,5),-1),TAKE(sorted,10))"
    )
    assert isinstance(result.ast, FunctionCallNode)
    assert result.ast.name == "LET"
    assert result.functions == ("LET", "FILTER", "SORTBY", "INDEX", "TAKE")
    assert any(isinstance(argument, MissingArgumentNode) for argument in _walk(result.ast))
    assert {"H2", "H3", "H4"}.issubset(result.references)


def test_unknown_function_is_preserved_without_validation() -> None:
    result = parse("=MY_CUSTOM_LAMBDA(A1)")
    assert isinstance(result.ast, FunctionCallNode)
    assert result.ast.name == "MY_CUSTOM_LAMBDA"
    assert result.functions == ("MY_CUSTOM_LAMBDA",)


def test_literals_quoted_sheet_absolute_mixed_and_named_references() -> None:
    result = parse('=IF(TRUE,"A""B",\'Sales 2026\'!$A1+Local_Name+A$2)')
    assert result.references == ("'Sales 2026'!$A1", "Local_Name", "A$2")
    strings = [node for node in _walk(result.ast) if isinstance(node, LiteralNode)]
    assert any(node.kind is LiteralKind.STRING and node.value == 'A"B' for node in strings)


def test_structured_reference_is_inert_typed_reference() -> None:
    result = parse("=SUM(Sales[[#Headers],[Revenue]])")
    reference = next(node for node in _walk(result.ast) if isinstance(node, ReferenceNode))
    assert reference.kind is ReferenceKind.STRUCTURED
    assert reference.text == "Sales[[#Headers],[Revenue]]"


def test_unqualified_current_row_structured_reference_is_supported() -> None:
    result = parse("=[@Revenue]*2")
    reference = next(node for node in _walk(result.ast) if isinstance(node, ReferenceNode))
    assert reference.kind is ReferenceKind.STRUCTURED
    assert reference.text == "[@Revenue]"


def test_array_constant_has_rectangular_rows() -> None:
    result = parse('={1,2;TRUE,"x"}')
    assert isinstance(result.ast, ArrayConstantNode)
    assert tuple(len(row) for row in result.ast.rows) == (2, 2)


def test_error_literal_is_data() -> None:
    result = parse("=IFERROR(A1,#N/A)")
    error = next(
        node
        for node in _walk(result.ast)
        if isinstance(node, LiteralNode) and node.kind is LiteralKind.ERROR
    )
    assert error.value == "#N/A"


def test_external_reference_is_inert_and_warned() -> None:
    result = parse("=[Budget.xlsx]Plan!A1+'[Forecast.xlsm]Q 1'!$B$2")
    references = [node for node in _walk(result.ast) if isinstance(node, ReferenceNode)]
    assert all(reference.kind is ReferenceKind.EXTERNAL for reference in references)
    assert all(reference.external for reference in references)
    assert len(result.warnings) == 2
    assert all(warning.code == "external_reference_inert" for warning in result.warnings)


def test_entire_column_ranges_are_inert_typed_references() -> None:
    result = parse("=SUM(A:A)+SUM('Sales 2026'!$B:$D)")
    references = [node for node in _walk(result.ast) if isinstance(node, ReferenceNode)]
    assert [reference.text for reference in references] == ["A:A", "'Sales 2026'!$B:$D"]
    assert [reference.kind for reference in references] == [
        ReferenceKind.RANGE,
        ReferenceKind.SHEET,
    ]


def test_source_span_covers_original_function() -> None:
    result = parse("=SUM(A1:A10)")
    assert result.ast.span.start == 1
    assert result.ast.span.end == len("=SUM(A1:A10)")
    reference = next(node for node in _walk(result.ast) if isinstance(node, ReferenceNode))
    assert (reference.span.start, reference.span.end) == (5, 11)


def _walk(node: FormulaNode) -> Iterator[FormulaNode]:
    yield node
    if isinstance(node, FunctionCallNode):
        for argument in node.arguments:
            yield from _walk(argument)
    elif isinstance(node, BinaryOperationNode):
        yield from _walk(node.left)
        yield from _walk(node.right)
    elif isinstance(node, UnaryOperationNode | PostfixOperationNode):
        yield from _walk(node.operand)
    elif isinstance(node, ArrayConstantNode):
        for row in node.rows:
            for value in row:
                yield from _walk(value)
