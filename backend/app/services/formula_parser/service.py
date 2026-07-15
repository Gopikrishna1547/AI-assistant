"""Public formula parser service and syntax inventory collection."""

from backend.app.services.formula_parser.ast import (
    ArrayConstantNode,
    BinaryOperationNode,
    FormulaNode,
    FormulaParseResult,
    FormulaWarning,
    FunctionCallNode,
    PostfixOperationNode,
    ReferenceNode,
    UnaryOperationNode,
)
from backend.app.services.formula_parser.lexer import FormulaLexer
from backend.app.services.formula_parser.models import FormulaParserLimits
from backend.app.services.formula_parser.parser import FormulaParser


class FormulaParserService:
    """Parse formulas without performing calculation or external access."""

    def __init__(self, limits: FormulaParserLimits | None = None) -> None:
        self.limits = limits or FormulaParserLimits()

    def parse(self, formula: str) -> FormulaParseResult:
        """Tokenize, parse, and summarize one formula deterministically."""
        tokens = FormulaLexer(self.limits).tokenize(formula)
        ast = FormulaParser(tokens, self.limits).parse()
        collector = _SyntaxCollector()
        collector.visit(ast)
        return FormulaParseResult(
            formula=formula,
            ast=ast,
            tokens=tokens[:-1],
            functions=tuple(collector.functions),
            references=tuple(collector.references),
            operators=tuple(collector.operators),
            warnings=tuple(collector.warnings),
        )


class _SyntaxCollector:
    def __init__(self) -> None:
        self.functions: list[str] = []
        self.references: list[str] = []
        self.operators: list[str] = []
        self.warnings: list[FormulaWarning] = []

    def visit(self, node: FormulaNode) -> None:
        if isinstance(node, ReferenceNode):
            self._append_unique(self.references, node.text)
            if node.external:
                self.warnings.append(
                    FormulaWarning(
                        code="external_reference_inert",
                        message="External workbook reference was parsed as inert data.",
                        span=node.span,
                    )
                )
            return
        if isinstance(node, FunctionCallNode):
            self._append_unique(self.functions, node.name)
            for argument in node.arguments:
                self.visit(argument)
            return
        if isinstance(node, UnaryOperationNode | PostfixOperationNode):
            self._append_unique(self.operators, node.operator)
            self.visit(node.operand)
            return
        if isinstance(node, BinaryOperationNode):
            self._append_unique(self.operators, node.operator)
            self.visit(node.left)
            self.visit(node.right)
            return
        if isinstance(node, ArrayConstantNode):
            for row in node.rows:
                for value in row:
                    self.visit(value)

    @staticmethod
    def _append_unique(items: list[str], value: str) -> None:
        if value not in items:
            items.append(value)
