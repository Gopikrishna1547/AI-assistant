"""Source-ordered semantic analysis over the Phase 2 typed AST."""

from backend.app.services.formula_analysis.catalog import FUNCTION_CATALOG, FunctionCatalog
from backend.app.services.formula_analysis.models import (
    ExcelCompatibilityProfile,
    FindingSeverity,
    FormulaAnalysisResult,
    FormulaFinding,
    FormulaFindingCode,
    FunctionOccurrence,
)
from backend.app.services.formula_parser.ast import (
    ArrayConstantNode,
    BinaryOperationNode,
    FormulaNode,
    FormulaParseResult,
    FunctionCallNode,
    PostfixOperationNode,
    ReferenceNode,
    UnaryOperationNode,
)


class FormulaAnalyzer:
    """Analyze parsed syntax without evaluation, resolution, or I/O."""

    def __init__(self, catalog: FunctionCatalog = FUNCTION_CATALOG) -> None:
        self._catalog = catalog

    def analyze(
        self,
        parsed: FormulaParseResult,
        target: ExcelCompatibilityProfile,
    ) -> FormulaAnalysisResult:
        collector = _AnalysisCollector(self._catalog, target)
        collector.visit(parsed.ast)
        findings = tuple(collector.findings)
        return FormulaAnalysisResult(
            formula=parsed.formula,
            target_version=target,
            compatible=not any(item.severity is FindingSeverity.ERROR for item in findings),
            functions=tuple(collector.functions),
            findings=findings,
        )


class _AnalysisCollector:
    def __init__(self, catalog: FunctionCatalog, target: ExcelCompatibilityProfile) -> None:
        self._catalog = catalog
        self._target = target
        self.functions: list[FunctionOccurrence] = []
        self.findings: list[FormulaFinding] = []

    def visit(self, node: FormulaNode) -> None:
        if isinstance(node, FunctionCallNode):
            self._visit_function(node)
            for argument in node.arguments:
                self.visit(argument)
            return
        if isinstance(node, ReferenceNode):
            if node.external:
                self.findings.append(
                    FormulaFinding(
                        FormulaFindingCode.EXTERNAL_REFERENCE_INERT,
                        FindingSeverity.WARNING,
                        "External workbook reference remains inert and was not resolved.",
                        node.span,
                    )
                )
            return
        if isinstance(node, UnaryOperationNode | PostfixOperationNode):
            self.visit(node.operand)
            return
        if isinstance(node, BinaryOperationNode):
            self.visit(node.left)
            self.visit(node.right)
            return
        if isinstance(node, ArrayConstantNode):
            for row in node.rows:
                for value in row:
                    self.visit(value)

    def _visit_function(self, node: FunctionCallNode) -> None:
        normalized_name = node.name.upper()
        definition = self._catalog.find(normalized_name)
        if definition is None:
            self.functions.append(
                FunctionOccurrence(
                    name=node.name,
                    normalized_name=normalized_name,
                    known=False,
                    argument_count=len(node.arguments),
                    argument_count_valid=None,
                    category=None,
                    volatile=None,
                    dynamic_array=None,
                    span=node.span,
                )
            )
            self.findings.append(
                FormulaFinding(
                    FormulaFindingCode.UNKNOWN_FUNCTION,
                    FindingSeverity.INFO,
                    "Function is not present in the Phase 3 catalog.",
                    node.span,
                    normalized_name,
                )
            )
            return

        argument_count = len(node.arguments)
        argument_count_valid = definition.arguments.accepts(argument_count)
        self.functions.append(
            FunctionOccurrence(
                name=node.name,
                normalized_name=definition.name,
                known=True,
                argument_count=argument_count,
                argument_count_valid=argument_count_valid,
                category=definition.category,
                volatile=definition.volatile,
                dynamic_array=definition.dynamic_array,
                span=node.span,
            )
        )
        if not argument_count_valid:
            self.findings.append(
                FormulaFinding(
                    FormulaFindingCode.INVALID_ARGUMENT_COUNT,
                    FindingSeverity.ERROR,
                    f"Function expects {definition.arguments.description} arguments.",
                    node.span,
                    definition.name,
                )
            )
        if self._target not in definition.available_in:
            self.findings.append(
                FormulaFinding(
                    FormulaFindingCode.FUNCTION_NOT_AVAILABLE,
                    FindingSeverity.ERROR,
                    "Function is not available in the selected Excel profile.",
                    node.span,
                    definition.name,
                )
            )
        if definition.dynamic_array and self._target in {
            ExcelCompatibilityProfile.EXCEL_2016,
            ExcelCompatibilityProfile.EXCEL_2019,
        }:
            self.findings.append(
                FormulaFinding(
                    FormulaFindingCode.DYNAMIC_ARRAY_COMPATIBILITY,
                    FindingSeverity.WARNING,
                    "Dynamic-array behavior is not supported by the selected Excel profile.",
                    node.span,
                    definition.name,
                )
            )
        if definition.volatile:
            self.findings.append(
                FormulaFinding(
                    FormulaFindingCode.VOLATILE_FUNCTION,
                    FindingSeverity.WARNING,
                    "Volatile function may increase recalculation cost.",
                    node.span,
                    definition.name,
                )
            )
