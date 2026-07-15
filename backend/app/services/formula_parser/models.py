"""Domain models shared by the formula lexer and parser."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


@dataclass(frozen=True, slots=True)
class SourceSpan:
    """Half-open character offsets into the original formula."""

    start: int
    end: int

    def __post_init__(self) -> None:
        if self.start < 0 or self.end < self.start:
            raise ValueError("invalid source span")

    @classmethod
    def covering(cls, first: SourceSpan, last: SourceSpan) -> SourceSpan:
        """Return the smallest span containing both inputs."""
        return cls(start=first.start, end=last.end)


class TokenKind(StrEnum):
    """Lexical categories accepted by the Phase 2 grammar."""

    NUMBER = "number"
    STRING = "string"
    BOOLEAN = "boolean"
    ERROR = "error"
    IDENTIFIER = "identifier"
    REFERENCE = "reference"
    STRUCTURED_REFERENCE = "structured_reference"
    PLUS = "plus"
    MINUS = "minus"
    STAR = "star"
    SLASH = "slash"
    CARET = "caret"
    AMPERSAND = "ampersand"
    EQUAL = "equal"
    NOT_EQUAL = "not_equal"
    LESS = "less"
    LESS_EQUAL = "less_equal"
    GREATER = "greater"
    GREATER_EQUAL = "greater_equal"
    PERCENT = "percent"
    HASH = "hash"
    AT = "at"
    LEFT_PAREN = "left_paren"
    RIGHT_PAREN = "right_paren"
    LEFT_BRACE = "left_brace"
    RIGHT_BRACE = "right_brace"
    COMMA = "comma"
    SEMICOLON = "semicolon"
    EOF = "eof"


@dataclass(frozen=True, slots=True)
class Token:
    """One immutable lexical token."""

    kind: TokenKind
    lexeme: str
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class FormulaParserLimits:
    """Resource limits protecting the parser from abusive input."""

    max_formula_length: int = 8192
    max_tokens: int = 4096
    max_nesting_depth: int = 64
    max_function_arguments: int = 255

    def __post_init__(self) -> None:
        values = (
            self.max_formula_length,
            self.max_tokens,
            self.max_nesting_depth,
            self.max_function_arguments,
        )
        if any(value < 1 for value in values):
            raise ValueError("formula parser limits must be positive")
