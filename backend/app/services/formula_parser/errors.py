"""Structured, formula-content-safe parser errors."""

from enum import StrEnum

from backend.app.services.formula_parser.models import SourceSpan, TokenKind


class FormulaErrorCode(StrEnum):
    """Stable machine-readable formula error categories."""

    FORMULA_SYNTAX_ERROR = "formula_syntax_error"
    UNSUPPORTED_NOTATION = "unsupported_notation"
    FORMULA_LIMIT_EXCEEDED = "formula_limit_exceeded"


class FormulaParserError(Exception):
    """A safe parser failure that never stores the complete formula."""

    def __init__(
        self,
        code: FormulaErrorCode,
        message: str,
        span: SourceSpan,
        *,
        token_kind: TokenKind | None = None,
        expected: str | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.span = span
        self.token_kind = token_kind
        self.expected = expected

    def safe_details(self) -> dict[str, int | str]:
        """Return position metadata without formula content or token lexemes."""
        details: dict[str, int | str] = {
            "position": self.span.start,
            "end_position": self.span.end,
        }
        if self.token_kind is not None:
            details["token_kind"] = self.token_kind.value
        if self.expected is not None:
            details["expected"] = self.expected
        return details
