"""Conservative AST-based formula explanations without calculation or I/O."""

from backend.app.services.formula_analysis.catalog import FUNCTION_CATALOG, FunctionCatalog
from backend.app.services.formula_analysis.models import FormulaAnalysisResult, FunctionCategory
from backend.app.services.formula_explanation.models import (
    FormulaExplanationResult,
    FormulaExplanationStep,
    FormulaExplanationStepKind,
)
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

_BINARY_OPERATORS = {
    "+": "adds the left and right expressions",
    "-": "subtracts the right expression from the left expression",
    "*": "multiplies the left and right expressions",
    "/": "divides the left expression by the right expression",
    "^": "raises the left expression to the power of the right expression",
    "&": "concatenates the left and right expressions",
    "=": "compares whether the two expressions are equal",
    "<>": "compares whether the two expressions are not equal",
    "<": "compares whether the left expression is less than the right expression",
    "<=": "compares whether the left expression is at most the right expression",
    ">": "compares whether the left expression is greater than the right expression",
    ">=": "compares whether the left expression is at least the right expression",
}

_CATEGORY_PURPOSES = {
    FunctionCategory.LOOKUP_REFERENCE: "lookup or reference selection",
    FunctionCategory.DYNAMIC_ARRAY: "dynamic-array transformation",
    FunctionCategory.TEXT: "text transformation",
    FunctionCategory.FUNCTIONAL: "functional formula composition",
    FunctionCategory.AGGREGATION: "aggregation",
    FunctionCategory.LOGICAL: "logical decision-making",
    FunctionCategory.STATISTICAL: "statistical summarization",
}


class FormulaExplainer:
    """Explain parsed syntax using only trusted, deterministic metadata."""

    def __init__(self, catalog: FunctionCatalog = FUNCTION_CATALOG) -> None:
        self._catalog = catalog

    def explain(
        self,
        parsed: FormulaParseResult,
        analysis: FormulaAnalysisResult,
    ) -> FormulaExplanationResult:
        if parsed.formula != analysis.formula:
            raise ValueError("parse and analysis results must describe the same formula")
        collector = _ExplanationCollector(self._catalog, analysis)
        collector.visit(parsed.ast, depth=0)
        return FormulaExplanationResult(
            formula=parsed.formula,
            summary=self._summary(parsed.ast),
            steps=tuple(collector.steps),
            analysis=analysis,
        )

    @staticmethod
    def _summary(node: FormulaNode) -> str:
        if isinstance(node, FunctionCallNode):
            return f"Formula calls {node.name} with {len(node.arguments)} arguments."
        if isinstance(node, BinaryOperationNode):
            return f"Formula {_BINARY_OPERATORS[node.operator]}."
        if isinstance(node, UnaryOperationNode | PostfixOperationNode):
            return f"Formula applies the {node.operator} operator to an expression."
        if isinstance(node, ReferenceNode):
            return "Formula returns or passes through a reference without resolving it."
        if isinstance(node, ArrayConstantNode):
            return f"Formula defines an array constant with {len(node.rows)} rows."
        return "Formula returns a literal value."


class _ExplanationCollector:
    def __init__(self, catalog: FunctionCatalog, analysis: FormulaAnalysisResult) -> None:
        self._catalog = catalog
        self._analysis = analysis
        self.steps: list[FormulaExplanationStep] = []

    def visit(self, node: FormulaNode, depth: int) -> None:
        if isinstance(node, FunctionCallNode):
            self._append(
                node, FormulaExplanationStepKind.FUNCTION, self._function_message(node), depth
            )
            for argument in node.arguments:
                self.visit(argument, depth + 1)
            return
        if isinstance(node, BinaryOperationNode):
            self._append(
                node,
                FormulaExplanationStepKind.OPERATION,
                f"Operator {node.operator} {_BINARY_OPERATORS[node.operator]}.",
                depth,
            )
            self.visit(node.left, depth + 1)
            self.visit(node.right, depth + 1)
            return
        if isinstance(node, UnaryOperationNode):
            actions = {
                "+": "keeps the sign of the expression",
                "-": "negates the expression",
                "@": "requests implicit intersection for the expression",
            }
            action = actions[node.operator]
            self._append(
                node,
                FormulaExplanationStepKind.OPERATION,
                f"Unary {node.operator} {action}.",
                depth,
            )
            self.visit(node.operand, depth + 1)
            return
        if isinstance(node, PostfixOperationNode):
            actions = {
                "%": "converts the expression to a percentage",
                "#": "requests its spilled range",
            }
            self._append(
                node,
                FormulaExplanationStepKind.OPERATION,
                f"Postfix {node.operator} {actions[node.operator]}.",
                depth,
            )
            self.visit(node.operand, depth + 1)
            return
        if isinstance(node, ReferenceNode):
            qualifier = "external and inert " if node.external else ""
            self._append(
                node,
                FormulaExplanationStepKind.REFERENCE,
                f"Uses {qualifier}{node.kind.value} reference {node.text} without resolving it.",
                depth,
            )
            return
        if isinstance(node, LiteralNode):
            self._append(
                node,
                FormulaExplanationStepKind.LITERAL,
                f"Uses a {node.kind.value} literal.",
                depth,
            )
            return
        if isinstance(node, MissingArgumentNode):
            self._append(
                node,
                FormulaExplanationStepKind.MISSING_ARGUMENT,
                "Leaves this optional argument position empty.",
                depth,
            )
            return
        if isinstance(node, ArrayConstantNode):
            columns = len(node.rows[0]) if node.rows else 0
            self._append(
                node,
                FormulaExplanationStepKind.ARRAY,
                f"Defines an array constant with {len(node.rows)} rows and {columns} columns.",
                depth,
            )
            for row in node.rows:
                for value in row:
                    self.visit(value, depth + 1)

    def _function_message(self, node: FunctionCallNode) -> str:
        definition = self._catalog.find(node.name)
        if definition is None:
            return (
                f"Calls unknown function {node.name} with {len(node.arguments)} arguments; "
                "its behavior is not inferred."
            )
        message = (
            f"Calls {node.name} for {_CATEGORY_PURPOSES[definition.category]} with "
            f"{len(node.arguments)} arguments."
        )
        if self._analysis.target_version not in definition.available_in:
            message += " It is unavailable in the selected Excel profile."
        if definition.volatile:
            message += " It is volatile and may increase recalculation cost."
        if definition.dynamic_array:
            message += " It can return a dynamic array."
        return message

    def _append(
        self,
        node: FormulaNode,
        kind: FormulaExplanationStepKind,
        message: str,
        depth: int,
    ) -> None:
        self.steps.append(FormulaExplanationStep(kind, message, depth, node.span))
