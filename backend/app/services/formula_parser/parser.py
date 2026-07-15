"""Bounded Pratt parser for the approved Excel formula subset."""

from backend.app.services.formula_parser.ast import (
    ArrayConstantNode,
    BinaryOperationNode,
    FormulaNode,
    FunctionCallNode,
    LiteralKind,
    LiteralNode,
    MissingArgumentNode,
    PostfixOperationNode,
    ReferenceKind,
    ReferenceNode,
    UnaryOperationNode,
)
from backend.app.services.formula_parser.errors import FormulaErrorCode, FormulaParserError
from backend.app.services.formula_parser.models import (
    FormulaParserLimits,
    SourceSpan,
    Token,
    TokenKind,
)

_INFIX_BINDING_POWER: dict[TokenKind, tuple[int, int]] = {
    TokenKind.EQUAL: (10, 11),
    TokenKind.NOT_EQUAL: (10, 11),
    TokenKind.LESS: (10, 11),
    TokenKind.LESS_EQUAL: (10, 11),
    TokenKind.GREATER: (10, 11),
    TokenKind.GREATER_EQUAL: (10, 11),
    TokenKind.AMPERSAND: (20, 21),
    TokenKind.PLUS: (30, 31),
    TokenKind.MINUS: (30, 31),
    TokenKind.STAR: (40, 41),
    TokenKind.SLASH: (40, 41),
    # Excel evaluates repeated exponentiation left-to-right.
    TokenKind.CARET: (50, 51),
}

_UNARY_BINDING_POWER = 60
_POSTFIX_BINDING_POWER = 70


class FormulaParser:
    """Parse immutable tokens with explicit recursion and argument limits."""

    def __init__(self, tokens: tuple[Token, ...], limits: FormulaParserLimits) -> None:
        self._tokens = tokens
        self._limits = limits
        self._position = 0

    def parse(self) -> FormulaNode:
        """Parse one complete expression and reject unsupported trailing syntax."""
        expression = self._parse_expression(0, 1)
        current = self._current
        if current.kind is TokenKind.SEMICOLON:
            raise self._error(
                FormulaErrorCode.UNSUPPORTED_NOTATION,
                "Localized argument separators are not supported.",
                current,
                expected="a comma argument separator",
            )
        if current.kind is TokenKind.COMMA:
            raise self._error(
                FormulaErrorCode.UNSUPPORTED_NOTATION,
                "Union reference notation is not supported.",
                current,
                expected="a single expression",
            )
        if current.kind is not TokenKind.EOF:
            raise self._error(
                FormulaErrorCode.FORMULA_SYNTAX_ERROR,
                "Unexpected token after formula expression.",
                current,
                expected="the end of the formula",
            )
        return expression

    def _parse_expression(self, minimum_binding_power: int, depth: int) -> FormulaNode:
        self._check_depth(depth)
        token = self._advance()
        left = self._parse_prefix(token, depth)

        while True:
            current = self._current
            if current.kind in {TokenKind.PERCENT, TokenKind.HASH}:
                if minimum_binding_power > _POSTFIX_BINDING_POWER:
                    break
                operator = self._advance()
                left = PostfixOperationNode(
                    operator=operator.lexeme,
                    operand=left,
                    span=SourceSpan.covering(left.span, operator.span),
                )
                continue

            binding = _INFIX_BINDING_POWER.get(current.kind)
            if binding is None or binding[0] < minimum_binding_power:
                break
            operator = self._advance()
            right = self._parse_expression(binding[1], depth + 1)
            left = BinaryOperationNode(
                operator=operator.lexeme,
                left=left,
                right=right,
                span=SourceSpan.covering(left.span, right.span),
            )
        return left

    def _parse_prefix(self, token: Token, depth: int) -> FormulaNode:
        if token.kind is TokenKind.NUMBER:
            return LiteralNode(LiteralKind.NUMBER, token.lexeme, token.span)
        if token.kind is TokenKind.STRING:
            value = token.lexeme[1:-1].replace('""', '"')
            return LiteralNode(LiteralKind.STRING, value, token.span)
        if token.kind is TokenKind.BOOLEAN:
            return LiteralNode(LiteralKind.BOOLEAN, token.lexeme.upper() == "TRUE", token.span)
        if token.kind is TokenKind.ERROR:
            return LiteralNode(LiteralKind.ERROR, token.lexeme.upper(), token.span)
        if token.kind is TokenKind.REFERENCE:
            return self._reference_node(token)
        if token.kind is TokenKind.STRUCTURED_REFERENCE:
            return ReferenceNode(ReferenceKind.STRUCTURED, token.lexeme, token.span)
        if token.kind is TokenKind.IDENTIFIER:
            if self._current.kind is TokenKind.LEFT_PAREN:
                return self._parse_function(token, depth + 1)
            return ReferenceNode(ReferenceKind.NAMED, token.lexeme, token.span)
        if token.kind in {TokenKind.PLUS, TokenKind.MINUS, TokenKind.AT}:
            operand = self._parse_expression(_UNARY_BINDING_POWER, depth + 1)
            return UnaryOperationNode(
                operator=token.lexeme,
                operand=operand,
                span=SourceSpan.covering(token.span, operand.span),
            )
        if token.kind is TokenKind.LEFT_PAREN:
            expression = self._parse_expression(0, depth + 1)
            closing = self._expect(TokenKind.RIGHT_PAREN, "a closing parenthesis")
            return self._replace_span(expression, SourceSpan.covering(token.span, closing.span))
        if token.kind is TokenKind.LEFT_BRACE:
            return self._parse_array(token, depth + 1)
        if token.kind is TokenKind.SEMICOLON:
            raise self._error(
                FormulaErrorCode.UNSUPPORTED_NOTATION,
                "Localized argument separators are not supported.",
                token,
                expected="a comma argument separator",
            )
        raise self._error(
            FormulaErrorCode.FORMULA_SYNTAX_ERROR,
            "Expected a formula expression.",
            token,
            expected="a literal, reference, name, function, unary operator, or parenthesis",
        )

    def _parse_function(self, name: Token, depth: int) -> FunctionCallNode:
        self._check_depth(depth)
        self._expect(TokenKind.LEFT_PAREN, "an opening parenthesis")
        arguments: list[FormulaNode] = []

        initial = self._current
        if initial.kind is TokenKind.RIGHT_PAREN:
            closing = self._advance()
            return FunctionCallNode(
                name=name.lexeme.upper(),
                arguments=(),
                span=SourceSpan.covering(name.span, closing.span),
            )

        expecting_argument = True
        while True:
            current = self._current
            if current.kind is TokenKind.COMMA:
                if expecting_argument:
                    arguments.append(MissingArgumentNode(current.span))
                self._check_argument_count(arguments, current)
                self._advance()
                expecting_argument = True
                continue
            if current.kind is TokenKind.RIGHT_PAREN:
                if expecting_argument and arguments:
                    arguments.append(MissingArgumentNode(current.span))
                    self._check_argument_count(arguments, current)
                closing = self._advance()
                return FunctionCallNode(
                    name=name.lexeme.upper(),
                    arguments=tuple(arguments),
                    span=SourceSpan.covering(name.span, closing.span),
                )
            if current.kind is TokenKind.SEMICOLON:
                raise self._error(
                    FormulaErrorCode.UNSUPPORTED_NOTATION,
                    "Localized argument separators are not supported.",
                    current,
                    expected="a comma argument separator",
                )
            if not expecting_argument:
                raise self._error(
                    FormulaErrorCode.FORMULA_SYNTAX_ERROR,
                    "Function arguments must be separated by commas.",
                    self._current,
                    expected="a comma or closing parenthesis",
                )
            arguments.append(self._parse_expression(0, depth + 1))
            self._check_argument_count(arguments, self._current)
            expecting_argument = False

    def _parse_array(self, opening: Token, depth: int) -> ArrayConstantNode:
        self._check_depth(depth)
        if self._current.kind is TokenKind.RIGHT_BRACE:
            raise self._error(
                FormulaErrorCode.FORMULA_SYNTAX_ERROR,
                "Array constant must contain at least one value.",
                self._current,
                expected="an array value",
            )

        rows: list[tuple[FormulaNode, ...]] = []
        current_row: list[FormulaNode] = []
        while True:
            if self._current.kind in {TokenKind.COMMA, TokenKind.SEMICOLON, TokenKind.RIGHT_BRACE}:
                raise self._error(
                    FormulaErrorCode.FORMULA_SYNTAX_ERROR,
                    "Array constants cannot contain missing values.",
                    self._current,
                    expected="an array value",
                )
            current_row.append(self._parse_expression(0, depth + 1))
            separator = self._current
            if separator.kind is TokenKind.COMMA:
                self._advance()
                continue
            if separator.kind is TokenKind.SEMICOLON:
                self._advance()
                rows.append(tuple(current_row))
                current_row = []
                continue
            if separator.kind is TokenKind.RIGHT_BRACE:
                closing = self._advance()
                rows.append(tuple(current_row))
                width = len(rows[0])
                if any(len(row) != width for row in rows):
                    raise FormulaParserError(
                        FormulaErrorCode.FORMULA_SYNTAX_ERROR,
                        "Array constant rows must have equal length.",
                        SourceSpan.covering(opening.span, closing.span),
                        expected=f"{width} values in each row",
                    )
                return ArrayConstantNode(
                    rows=tuple(rows),
                    span=SourceSpan.covering(opening.span, closing.span),
                )
            raise self._error(
                FormulaErrorCode.FORMULA_SYNTAX_ERROR,
                "Array values must be separated by commas or semicolons.",
                separator,
                expected="a comma, semicolon, or closing brace",
            )

    def _reference_node(self, token: Token) -> ReferenceNode:
        text = token.lexeme
        external = text.startswith("[") or text.startswith("'[")
        if external:
            kind = ReferenceKind.EXTERNAL
        elif "!" in text:
            kind = ReferenceKind.SHEET
        elif ":" in text:
            kind = ReferenceKind.RANGE
        else:
            kind = ReferenceKind.CELL
        return ReferenceNode(kind, text, token.span, external=external)

    def _check_depth(self, depth: int) -> None:
        if depth > self._limits.max_nesting_depth:
            token = self._current
            raise self._error(
                FormulaErrorCode.FORMULA_LIMIT_EXCEEDED,
                "Formula exceeds the configured nesting limit.",
                token,
                expected=f"nesting depth at most {self._limits.max_nesting_depth}",
            )

    def _check_argument_count(self, arguments: list[FormulaNode], token: Token) -> None:
        if len(arguments) > self._limits.max_function_arguments:
            raise self._error(
                FormulaErrorCode.FORMULA_LIMIT_EXCEEDED,
                "Function exceeds the configured argument limit.",
                token,
                expected=f"at most {self._limits.max_function_arguments} arguments",
            )

    def _expect(self, kind: TokenKind, expected: str) -> Token:
        token = self._current
        if token.kind is not kind:
            raise self._error(
                FormulaErrorCode.FORMULA_SYNTAX_ERROR,
                "Formula contains an incomplete expression.",
                token,
                expected=expected,
            )
        return self._advance()

    @staticmethod
    def _replace_span(node: FormulaNode, span: SourceSpan) -> FormulaNode:
        if isinstance(node, LiteralNode):
            return LiteralNode(node.kind, node.value, span)
        if isinstance(node, ReferenceNode):
            return ReferenceNode(node.kind, node.text, span, node.external)
        if isinstance(node, MissingArgumentNode):
            return MissingArgumentNode(span)
        if isinstance(node, UnaryOperationNode):
            return UnaryOperationNode(node.operator, node.operand, span)
        if isinstance(node, BinaryOperationNode):
            return BinaryOperationNode(node.operator, node.left, node.right, span)
        if isinstance(node, PostfixOperationNode):
            return PostfixOperationNode(node.operator, node.operand, span)
        if isinstance(node, FunctionCallNode):
            return FunctionCallNode(node.name, node.arguments, span)
        return ArrayConstantNode(node.rows, span)

    @property
    def _current(self) -> Token:
        return self._tokens[self._position]

    def _advance(self) -> Token:
        token = self._current
        if token.kind is not TokenKind.EOF:
            self._position += 1
        return token

    @staticmethod
    def _error(
        code: FormulaErrorCode,
        message: str,
        token: Token,
        *,
        expected: str | None = None,
    ) -> FormulaParserError:
        return FormulaParserError(
            code,
            message,
            token.span,
            token_kind=token.kind,
            expected=expected,
        )
