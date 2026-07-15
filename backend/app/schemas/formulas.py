"""Public request and response schemas for formula parsing."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from backend.app.services.formula_parser.ast import (
    ArrayConstantNode,
    BinaryOperationNode,
    FormulaNode,
    FormulaParseResult,
    FunctionCallNode,
    LiteralNode,
    MissingArgumentNode,
    PostfixOperationNode,
    ReferenceNode,
    UnaryOperationNode,
)


class FormulaParseRequest(BaseModel):
    """One untrusted formula submitted for syntactic parsing."""

    model_config = ConfigDict(extra="forbid")

    formula: str


class SourceSpanResponse(BaseModel):
    start: int
    end: int


class AstNodeResponse(BaseModel):
    """Stable recursive representation of a typed domain AST node."""

    type: Literal[
        "literal",
        "reference",
        "missing_argument",
        "unary_operation",
        "binary_operation",
        "postfix_operation",
        "function_call",
        "array_constant",
    ]
    span: SourceSpanResponse
    literal_kind: str | None = None
    value: str | bool | None = None
    reference_kind: str | None = None
    text: str | None = None
    external: bool | None = None
    operator: str | None = None
    name: str | None = None
    children: tuple[AstNodeResponse, ...] = ()
    rows: tuple[tuple[AstNodeResponse, ...], ...] = ()


class FormulaWarningResponse(BaseModel):
    code: str
    message: str
    span: SourceSpanResponse


class FormulaParseResponse(BaseModel):
    formula: str
    ast: AstNodeResponse
    functions: tuple[str, ...]
    references: tuple[str, ...]
    operators: tuple[str, ...]
    warnings: tuple[FormulaWarningResponse, ...]

    @classmethod
    def from_result(cls, result: FormulaParseResult) -> FormulaParseResponse:
        """Convert domain models without coupling the parser to Pydantic."""
        return cls(
            formula=result.formula,
            ast=_ast_response(result.ast),
            functions=result.functions,
            references=result.references,
            operators=result.operators,
            warnings=tuple(
                FormulaWarningResponse(
                    code=warning.code,
                    message=warning.message,
                    span=_span_response(warning.span.start, warning.span.end),
                )
                for warning in result.warnings
            ),
        )


def _span_response(start: int, end: int) -> SourceSpanResponse:
    return SourceSpanResponse(start=start, end=end)


def _ast_response(node: FormulaNode) -> AstNodeResponse:
    span = _span_response(node.span.start, node.span.end)
    if isinstance(node, LiteralNode):
        return AstNodeResponse(
            type="literal",
            span=span,
            literal_kind=node.kind.value,
            value=node.value,
        )
    if isinstance(node, ReferenceNode):
        return AstNodeResponse(
            type="reference",
            span=span,
            reference_kind=node.kind.value,
            text=node.text,
            external=node.external,
        )
    if isinstance(node, MissingArgumentNode):
        return AstNodeResponse(type="missing_argument", span=span)
    if isinstance(node, UnaryOperationNode):
        return AstNodeResponse(
            type="unary_operation",
            span=span,
            operator=node.operator,
            children=(_ast_response(node.operand),),
        )
    if isinstance(node, BinaryOperationNode):
        return AstNodeResponse(
            type="binary_operation",
            span=span,
            operator=node.operator,
            children=(_ast_response(node.left), _ast_response(node.right)),
        )
    if isinstance(node, PostfixOperationNode):
        return AstNodeResponse(
            type="postfix_operation",
            span=span,
            operator=node.operator,
            children=(_ast_response(node.operand),),
        )
    if isinstance(node, FunctionCallNode):
        return AstNodeResponse(
            type="function_call",
            span=span,
            name=node.name,
            children=tuple(_ast_response(argument) for argument in node.arguments),
        )
    if isinstance(node, ArrayConstantNode):
        return AstNodeResponse(
            type="array_constant",
            span=span,
            rows=tuple(tuple(_ast_response(value) for value in row) for row in node.rows),
        )
    raise TypeError(f"Unsupported AST node type: {type(node).__name__}")
