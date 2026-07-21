"""Linear-time lexer for the explicitly supported Excel formula syntax."""

import re

from backend.app.services.formula_parser.errors import FormulaErrorCode, FormulaParserError
from backend.app.services.formula_parser.models import (
    FormulaParserLimits,
    SourceSpan,
    Token,
    TokenKind,
)

_CELL = r"\$?[A-Za-z]{1,3}\$?[1-9][0-9]{0,6}"
_COLUMN = r"\$?[A-Za-z]{1,3}"
_QUALIFIER = r"(?:'(?:[^']|'')+'|(?:\[[^\]\r\n]+\])?[A-Za-z_][A-Za-z0-9_.]*)!"
_REFERENCE_PATTERN = re.compile(
    rf"(?:(?:{_QUALIFIER})?(?:{_COLUMN}:{_COLUMN}|{_CELL}(?::{_CELL})?))"
)
_QUALIFIED_NAME_PATTERN = re.compile(rf"(?:{_QUALIFIER})[A-Za-z_\\][A-Za-z0-9_.\\]*")
_NUMBER_PATTERN = re.compile(r"(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?")
_IDENTIFIER_PATTERN = re.compile(r"[A-Za-z_\\][A-Za-z0-9_.\\]*")
_R1C1_PATTERN = re.compile(r"R(?:\[?-?\d+\]?|\d*)C(?:\[?-?\d+\]?|\d*)", re.IGNORECASE)

_ERROR_LITERALS = (
    "#DIV/0!",
    "#VALUE!",
    "#NAME?",
    "#NULL!",
    "#SPILL!",
    "#CALC!",
    "#REF!",
    "#NUM!",
    "#N/A",
)

_SINGLE_TOKENS = {
    "+": TokenKind.PLUS,
    "-": TokenKind.MINUS,
    "*": TokenKind.STAR,
    "/": TokenKind.SLASH,
    "^": TokenKind.CARET,
    "&": TokenKind.AMPERSAND,
    "=": TokenKind.EQUAL,
    "<": TokenKind.LESS,
    ">": TokenKind.GREATER,
    "%": TokenKind.PERCENT,
    "#": TokenKind.HASH,
    "@": TokenKind.AT,
    "(": TokenKind.LEFT_PAREN,
    ")": TokenKind.RIGHT_PAREN,
    "{": TokenKind.LEFT_BRACE,
    "}": TokenKind.RIGHT_BRACE,
    ",": TokenKind.COMMA,
    ";": TokenKind.SEMICOLON,
}

_EXPRESSION_END_TOKENS = {
    TokenKind.NUMBER,
    TokenKind.STRING,
    TokenKind.BOOLEAN,
    TokenKind.ERROR,
    TokenKind.IDENTIFIER,
    TokenKind.REFERENCE,
    TokenKind.STRUCTURED_REFERENCE,
    TokenKind.RIGHT_PAREN,
    TokenKind.RIGHT_BRACE,
    TokenKind.PERCENT,
    TokenKind.HASH,
}


class FormulaLexer:
    """Tokenize formula text without evaluation, I/O, or recursive matching."""

    def __init__(self, limits: FormulaParserLimits) -> None:
        self._limits = limits

    def tokenize(self, formula: str) -> tuple[Token, ...]:
        """Return immutable tokens or raise a safe structured parser error."""
        self._validate_formula(formula)
        tokens: list[Token] = []
        position = 1

        while position < len(formula):
            character = formula[position]
            if character.isspace():
                position = self._consume_whitespace(formula, position, tokens)
                continue

            token, position = self._next_token(formula, position)
            tokens.append(token)
            if len(tokens) > self._limits.max_tokens:
                raise FormulaParserError(
                    FormulaErrorCode.FORMULA_LIMIT_EXCEEDED,
                    "Formula exceeds the configured token limit.",
                    token.span,
                    token_kind=token.kind,
                    expected=f"at most {self._limits.max_tokens} tokens",
                )

        eof_span = SourceSpan(len(formula), len(formula))
        tokens.append(Token(TokenKind.EOF, "", eof_span))
        return tuple(tokens)

    def _validate_formula(self, formula: str) -> None:
        if len(formula) > self._limits.max_formula_length:
            raise FormulaParserError(
                FormulaErrorCode.FORMULA_LIMIT_EXCEEDED,
                "Formula exceeds the configured length limit.",
                SourceSpan(self._limits.max_formula_length, len(formula)),
                expected=f"at most {self._limits.max_formula_length} characters",
            )
        if not formula:
            raise FormulaParserError(
                FormulaErrorCode.FORMULA_SYNTAX_ERROR,
                "Formula must not be empty.",
                SourceSpan(0, 0),
                expected="a formula beginning with '='",
            )
        if formula[0] != "=":
            raise FormulaParserError(
                FormulaErrorCode.FORMULA_SYNTAX_ERROR,
                "Formula must begin with '='.",
                SourceSpan(0, min(1, len(formula))),
                expected="'='",
            )
        if not formula[1:].strip():
            raise FormulaParserError(
                FormulaErrorCode.FORMULA_SYNTAX_ERROR,
                "Formula expression must not be empty.",
                SourceSpan(1, len(formula)),
                expected="an expression",
            )

    def _consume_whitespace(self, formula: str, position: int, tokens: list[Token]) -> int:
        end = position
        while end < len(formula) and formula[end].isspace():
            end += 1
        if (
            tokens
            and tokens[-1].kind in _EXPRESSION_END_TOKENS
            and end < len(formula)
            and formula[end] in "$'[ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_\\["
        ):
            raise FormulaParserError(
                FormulaErrorCode.UNSUPPORTED_NOTATION,
                "Whitespace intersection notation is not supported.",
                SourceSpan(position, end),
                expected="an explicit supported operator",
            )
        return end

    def _next_token(self, formula: str, position: int) -> tuple[Token, int]:
        for literal in _ERROR_LITERALS:
            if formula.startswith(literal, position):
                end = position + len(literal)
                return Token(TokenKind.ERROR, literal, SourceSpan(position, end)), end

        if formula[position] == '"':
            return self._scan_string(formula, position)

        reference_match = _REFERENCE_PATTERN.match(formula, position)
        if reference_match is not None and self._is_boundary(formula, reference_match.end()):
            end = reference_match.end()
            if self._looks_like_function(formula, end):
                return self._scan_identifier(formula, position)
            return Token(
                TokenKind.REFERENCE,
                formula[position:end],
                SourceSpan(position, end),
            ), end

        qualified_name_match = _QUALIFIED_NAME_PATTERN.match(formula, position)
        if qualified_name_match is not None and self._is_boundary(
            formula, qualified_name_match.end()
        ):
            end = qualified_name_match.end()
            return Token(
                TokenKind.REFERENCE,
                formula[position:end],
                SourceSpan(position, end),
            ), end

        number_match = _NUMBER_PATTERN.match(formula, position)
        if number_match is not None:
            end = number_match.end()
            return Token(TokenKind.NUMBER, formula[position:end], SourceSpan(position, end)), end

        identifier_match = _IDENTIFIER_PATTERN.match(formula, position)
        if identifier_match is not None:
            return self._scan_identifier(formula, position)

        two_character = formula[position : position + 2]
        combined = {
            "<>": TokenKind.NOT_EQUAL,
            "<=": TokenKind.LESS_EQUAL,
            ">=": TokenKind.GREATER_EQUAL,
        }.get(two_character)
        if combined is not None:
            end = position + 2
            return Token(combined, two_character, SourceSpan(position, end)), end

        single = _SINGLE_TOKENS.get(formula[position])
        if single is not None:
            end = position + 1
            return Token(single, formula[position], SourceSpan(position, end)), end

        if formula[position] == "[":
            return self._scan_structured_reference(formula, position, position)

        if formula[position] == ":":
            raise FormulaParserError(
                FormulaErrorCode.UNSUPPORTED_NOTATION,
                "Standalone range and 3-D reference notation is not supported.",
                SourceSpan(position, position + 1),
                expected="a contiguous A1 range without spaces or 3-D qualifiers",
            )

        raise FormulaParserError(
            FormulaErrorCode.FORMULA_SYNTAX_ERROR,
            "Formula contains an unrecognized character.",
            SourceSpan(position, position + 1),
            expected="a supported token",
        )

    def _scan_string(self, formula: str, position: int) -> tuple[Token, int]:
        end = position + 1
        while end < len(formula):
            if formula[end] == '"':
                if end + 1 < len(formula) and formula[end + 1] == '"':
                    end += 2
                    continue
                end += 1
                return Token(
                    TokenKind.STRING,
                    formula[position:end],
                    SourceSpan(position, end),
                ), end
            end += 1
        raise FormulaParserError(
            FormulaErrorCode.FORMULA_SYNTAX_ERROR,
            "String literal is not terminated.",
            SourceSpan(position, len(formula)),
            expected="a closing double quote",
        )

    def _scan_identifier(self, formula: str, position: int) -> tuple[Token, int]:
        match = _IDENTIFIER_PATTERN.match(formula, position)
        assert match is not None
        end = match.end()
        lexeme = formula[position:end]

        if _R1C1_PATTERN.fullmatch(lexeme):
            raise FormulaParserError(
                FormulaErrorCode.UNSUPPORTED_NOTATION,
                "R1C1 reference notation is not supported.",
                SourceSpan(position, end),
                expected="A1 reference notation",
            )

        if end < len(formula) and formula[end] == "[":
            return self._scan_structured_reference(formula, position, end)

        kind = TokenKind.BOOLEAN if lexeme.upper() in {"TRUE", "FALSE"} else TokenKind.IDENTIFIER
        return Token(kind, lexeme, SourceSpan(position, end)), end

    def _scan_structured_reference(
        self, formula: str, position: int, bracket_position: int
    ) -> tuple[Token, int]:
        depth = 0
        end = bracket_position
        while end < len(formula):
            if formula[end] == "[":
                depth += 1
            elif formula[end] == "]":
                depth -= 1
                if depth == 0:
                    end += 1
                    return Token(
                        TokenKind.STRUCTURED_REFERENCE,
                        formula[position:end],
                        SourceSpan(position, end),
                    ), end
            end += 1
        raise FormulaParserError(
            FormulaErrorCode.FORMULA_SYNTAX_ERROR,
            "Structured reference is not terminated.",
            SourceSpan(bracket_position, len(formula)),
            expected="a closing bracket",
        )

    @staticmethod
    def _looks_like_function(formula: str, position: int) -> bool:
        while position < len(formula) and formula[position].isspace():
            position += 1
        return position < len(formula) and formula[position] == "("

    @staticmethod
    def _is_boundary(formula: str, position: int) -> bool:
        if position >= len(formula):
            return True
        return not (formula[position].isalnum() or formula[position] in "_.\\$")
