"""Typed abstract syntax tree for the supported Excel formula subset."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from backend.app.services.formula_parser.models import SourceSpan, Token


class LiteralKind(StrEnum):
    NUMBER = "number"
    STRING = "string"
    BOOLEAN = "boolean"
    ERROR = "error"


class ReferenceKind(StrEnum):
    CELL = "cell"
    RANGE = "range"
    SHEET = "sheet"
    EXTERNAL = "external"
    NAMED = "named"
    STRUCTURED = "structured"


@dataclass(frozen=True, slots=True)
class LiteralNode:
    kind: LiteralKind
    value: str | bool
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class ReferenceNode:
    kind: ReferenceKind
    text: str
    span: SourceSpan
    external: bool = False


@dataclass(frozen=True, slots=True)
class MissingArgumentNode:
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class UnaryOperationNode:
    operator: str
    operand: FormulaNode
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class BinaryOperationNode:
    operator: str
    left: FormulaNode
    right: FormulaNode
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class PostfixOperationNode:
    operator: str
    operand: FormulaNode
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class FunctionCallNode:
    name: str
    arguments: tuple[FormulaNode, ...]
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class ArrayConstantNode:
    rows: tuple[tuple[FormulaNode, ...], ...]
    span: SourceSpan


FormulaNode = (
    LiteralNode
    | ReferenceNode
    | MissingArgumentNode
    | UnaryOperationNode
    | BinaryOperationNode
    | PostfixOperationNode
    | FunctionCallNode
    | ArrayConstantNode
)


@dataclass(frozen=True, slots=True)
class FormulaWarning:
    code: str
    message: str
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class FormulaParseResult:
    """Deterministic parser output and derived syntax inventories."""

    formula: str
    ast: FormulaNode
    tokens: tuple[Token, ...]
    functions: tuple[str, ...]
    references: tuple[str, ...]
    operators: tuple[str, ...]
    warnings: tuple[FormulaWarning, ...]
