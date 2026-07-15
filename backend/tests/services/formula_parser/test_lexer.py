"""Formula lexer behavior and source-position tests."""

import pytest

from backend.app.services.formula_parser.errors import FormulaErrorCode, FormulaParserError
from backend.app.services.formula_parser.lexer import FormulaLexer
from backend.app.services.formula_parser.models import FormulaParserLimits, TokenKind


def lex(formula: str) -> tuple[tuple[TokenKind, str, int, int], ...]:
    tokens = FormulaLexer(FormulaParserLimits()).tokenize(formula)
    return tuple((token.kind, token.lexeme, token.span.start, token.span.end) for token in tokens)


def test_lexer_preserves_token_spans_and_escaped_string() -> None:
    tokens = lex('=SUM($A1,A$2,"He said ""Hi""")')
    assert tokens[:5] == (
        (TokenKind.IDENTIFIER, "SUM", 1, 4),
        (TokenKind.LEFT_PAREN, "(", 4, 5),
        (TokenKind.REFERENCE, "$A1", 5, 8),
        (TokenKind.COMMA, ",", 8, 9),
        (TokenKind.REFERENCE, "A$2", 9, 12),
    )
    assert tokens[6] == (TokenKind.STRING, '"He said ""Hi"""', 13, 29)
    assert tokens[-1] == (TokenKind.EOF, "", 30, 30)


@pytest.mark.parametrize(
    ("formula", "kind", "lexeme"),
    [
        ("=1.25E-4", TokenKind.NUMBER, "1.25E-4"),
        ("=#SPILL!", TokenKind.ERROR, "#SPILL!"),
        ("='Sales 2026'!$B$7", TokenKind.REFERENCE, "'Sales 2026'!$B$7"),
        (
            "=Table1[[#Headers],[Revenue]]",
            TokenKind.STRUCTURED_REFERENCE,
            "Table1[[#Headers],[Revenue]]",
        ),
        ("=[@Revenue]", TokenKind.STRUCTURED_REFERENCE, "[@Revenue]"),
        ("=[Budget.xlsx]Plan!A1", TokenKind.REFERENCE, "[Budget.xlsx]Plan!A1"),
    ],
)
def test_lexer_recognizes_inert_excel_syntax(formula: str, kind: TokenKind, lexeme: str) -> None:
    first = FormulaLexer(FormulaParserLimits()).tokenize(formula)[0]
    assert first.kind is kind
    assert first.lexeme == lexeme


def test_lexer_rejects_unterminated_string_without_echoing_input() -> None:
    secret = "SENSITIVE_FORMULA_CONTENT"
    with pytest.raises(FormulaParserError) as captured:
        FormulaLexer(FormulaParserLimits()).tokenize(f'="{secret}')
    assert captured.value.code is FormulaErrorCode.FORMULA_SYNTAX_ERROR
    assert secret not in str(captured.value)


def test_lexer_rejects_r1c1_notation() -> None:
    with pytest.raises(FormulaParserError) as captured:
        FormulaLexer(FormulaParserLimits()).tokenize("=R1C1")
    assert captured.value.code is FormulaErrorCode.UNSUPPORTED_NOTATION


def test_lexer_rejects_whitespace_intersection() -> None:
    with pytest.raises(FormulaParserError) as captured:
        FormulaLexer(FormulaParserLimits()).tokenize("=A1 B1")
    assert captured.value.code is FormulaErrorCode.UNSUPPORTED_NOTATION


def test_lexer_rejects_three_dimensional_reference() -> None:
    with pytest.raises(FormulaParserError) as captured:
        FormulaLexer(FormulaParserLimits()).tokenize("=Sheet1:Sheet3!A1")
    assert captured.value.code is FormulaErrorCode.UNSUPPORTED_NOTATION
