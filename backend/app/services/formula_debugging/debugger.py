"""Conservative formula diagnostics without calculation or workbook access."""

from backend.app.services.formula_analysis.analyzer import FormulaAnalyzer
from backend.app.services.formula_analysis.models import (
    ExcelCompatibilityProfile,
    FormulaFinding,
    FormulaFindingCode,
)
from backend.app.services.formula_debugging.models import (
    FormulaDebuggingResult,
    FormulaDiagnostic,
    FormulaDiagnosticCategory,
    FormulaDiagnosticSeverity,
)
from backend.app.services.formula_parser.ast import (
    ArrayConstantNode,
    BinaryOperationNode,
    FormulaNode,
    FunctionCallNode,
    LiteralKind,
    LiteralNode,
    PostfixOperationNode,
    ReferenceKind,
    ReferenceNode,
    UnaryOperationNode,
)
from backend.app.services.formula_parser.errors import FormulaParserError
from backend.app.services.formula_parser.models import SourceSpan
from backend.app.services.formula_parser.service import FormulaParserService


class FormulaDebugger:
    """Diagnose only evidence available from bounded formula text."""

    def __init__(self, parser: FormulaParserService, analyzer: FormulaAnalyzer) -> None:
        self._parser = parser
        self._analyzer = analyzer

    def debug(self, formula: str, target: ExcelCompatibilityProfile) -> FormulaDebuggingResult:
        try:
            parsed = self._parser.parse(formula)
        except FormulaParserError as error:
            diagnostic = self._parser_diagnostic(error)
            return FormulaDebuggingResult(formula, target, (diagnostic,), True, False)

        analysis = self._analyzer.analyze(parsed, target)
        diagnostics = [self._analysis_diagnostic(finding) for finding in analysis.findings]
        collector = _RiskCollector()
        collector.visit(parsed.ast)
        diagnostics.extend(collector.diagnostics)
        ordered = tuple(sorted(diagnostics, key=lambda item: (item.span.start, item.code)))
        return FormulaDebuggingResult(
            formula=formula,
            target_version=target,
            diagnostics=ordered,
            has_confirmed_issues=any(item.confirmed for item in ordered),
            requires_workbook_context=any(not item.confirmed for item in ordered),
        )

    @staticmethod
    def _parser_diagnostic(error: FormulaParserError) -> FormulaDiagnostic:
        return FormulaDiagnostic(
            code=error.code.value,
            category=FormulaDiagnosticCategory.SYNTAX,
            severity=FormulaDiagnosticSeverity.ERROR,
            confirmed=True,
            root_cause=error.message,
            evidence="The bounded parser rejected the formula at the reported source span.",
            diagnostic_steps=(
                "Inspect the formula near the reported position.",
                "Correct the syntax and parse the formula again.",
            ),
            corrected_formula=None,
            alternative_solution=None,
            prevention="Validate formula syntax before saving or distributing the workbook.",
            performance_impact="No performance impact can be assessed until syntax is valid.",
            workbook_assumptions=(),
            span=error.span,
        )

    @staticmethod
    def _analysis_diagnostic(finding: FormulaFinding) -> FormulaDiagnostic:
        definitions = {
            FormulaFindingCode.UNKNOWN_FUNCTION: (
                FormulaDiagnosticCategory.COMPATIBILITY,
                FormulaDiagnosticSeverity.WARNING,
                False,
                "The function is not in the trusted function catalog.",
                "Confirm whether it is a defined LAMBDA, add-in, or misspelled function.",
                "Use only documented functions or document required add-ins and names.",
                "Unknown functions may prevent calculation on other installations.",
                ("Workbook-defined names and installed add-ins were not inspected.",),
            ),
            FormulaFindingCode.INVALID_ARGUMENT_COUNT: (
                FormulaDiagnosticCategory.LOGIC,
                FormulaDiagnosticSeverity.ERROR,
                True,
                finding.message,
                "Review the function signature and each supplied argument position.",
                "Use the documented argument count for the function.",
                "The formula cannot calculate as intended with an invalid signature.",
                (),
            ),
            FormulaFindingCode.FUNCTION_NOT_AVAILABLE: (
                FormulaDiagnosticCategory.COMPATIBILITY,
                FormulaDiagnosticSeverity.ERROR,
                True,
                finding.message,
                "Check the selected Excel version and choose a supported function.",
                "Set and test a minimum supported Excel version for the workbook.",
                "An unavailable function prevents calculation in the selected version.",
                (),
            ),
            FormulaFindingCode.DYNAMIC_ARRAY_COMPATIBILITY: (
                FormulaDiagnosticCategory.COMPATIBILITY,
                FormulaDiagnosticSeverity.WARNING,
                True,
                finding.message,
                "Test the formula in the selected Excel version without implicit spill behavior.",
                "Document the required dynamic-array Excel version.",
                "Legacy array alternatives may calculate more slowly.",
                (),
            ),
            FormulaFindingCode.VOLATILE_FUNCTION: (
                FormulaDiagnosticCategory.PERFORMANCE,
                FormulaDiagnosticSeverity.WARNING,
                True,
                finding.message,
                "Measure recalculation time and inspect how often the function is repeated.",
                "Prefer non-volatile references when workbook semantics allow it.",
                "Volatile functions recalculate whenever Excel recalculates.",
                ("Workbook size and recalculation frequency were not inspected.",),
            ),
            FormulaFindingCode.EXTERNAL_REFERENCE_INERT: (
                FormulaDiagnosticCategory.WORKBOOK_STRUCTURE,
                FormulaDiagnosticSeverity.WARNING,
                True,
                finding.message,
                "Verify the source workbook path, availability, and refresh policy in Excel.",
                "Avoid external links where stable local data can be used.",
                "External links can delay opening and recalculation.",
                ("The external workbook was not opened or resolved.",),
            ),
        }
        category, severity, confirmed, cause, step, prevention, impact, assumptions = definitions[
            finding.code
        ]
        return FormulaDiagnostic(
            code=finding.code.value,
            category=category,
            severity=severity,
            confirmed=confirmed,
            root_cause=cause,
            evidence=finding.message,
            diagnostic_steps=(step,),
            corrected_formula=None,
            alternative_solution=None,
            prevention=prevention,
            performance_impact=impact,
            workbook_assumptions=assumptions,
            span=finding.span,
        )


class _RiskCollector:
    def __init__(self) -> None:
        self.diagnostics: list[FormulaDiagnostic] = []

    def visit(self, node: FormulaNode) -> None:
        if isinstance(node, LiteralNode):
            if node.kind is LiteralKind.ERROR:
                self._error_literal(node)
            return
        if isinstance(node, ReferenceNode):
            if node.kind is ReferenceKind.STRUCTURED:
                self._structured_reference(node)
            return
        if isinstance(node, FunctionCallNode):
            for argument in node.arguments:
                self.visit(argument)
            return
        if isinstance(node, UnaryOperationNode | PostfixOperationNode):
            if isinstance(node, PostfixOperationNode) and node.operator == "#":
                self._spill_risk(node)
            self.visit(node.operand)
            return
        if isinstance(node, BinaryOperationNode):
            if node.operator == "/":
                self._division_risk(node)
            if self._range_pair(node):
                self._array_shape_risk(node)
            self.visit(node.left)
            self.visit(node.right)
            return
        if isinstance(node, ArrayConstantNode):
            for row in node.rows:
                for value in row:
                    self.visit(value)

    def _error_literal(self, node: LiteralNode) -> None:
        self.diagnostics.append(
            self._diagnostic(
                f"explicit_{str(node.value).strip('#').replace('/', '_').replace('!', '').lower()}",
                FormulaDiagnosticCategory.LOGIC,
                FormulaDiagnosticSeverity.ERROR,
                True,
                "The formula contains an explicit Excel error literal.",
                "The error token is present directly in the parsed formula.",
                ("Trace the expression or reference that introduced the error literal.",),
                "Prevent error values from being pasted or embedded into formulas.",
                "Error values can propagate through dependent formulas.",
                (),
                node.span,
            )
        )

    def _division_risk(self, node: BinaryOperationNode) -> None:
        self.diagnostics.append(
            self._diagnostic(
                "possible_division_by_zero",
                FormulaDiagnosticCategory.DATA_QUALITY,
                FormulaDiagnosticSeverity.WARNING,
                False,
                "The denominator may evaluate to zero or blank.",
                "A division operator is present, but cell values were not inspected.",
                ("Evaluate the denominator independently and check blank and zero cases.",),
                "Validate denominator data and define the intended zero-value behavior.",
                "Additional error handling may add a small recalculation cost.",
                ("The denominator value and business handling of zero are unknown.",),
                node.span,
            )
        )

    def _spill_risk(self, node: PostfixOperationNode) -> None:
        self.diagnostics.append(
            self._diagnostic(
                "possible_spill_obstruction",
                FormulaDiagnosticCategory.WORKBOOK_STRUCTURE,
                FormulaDiagnosticSeverity.WARNING,
                False,
                "The referenced spill range may be unavailable or obstructed.",
                "The formula uses the spill operator, but surrounding cells were not inspected.",
                ("Inspect the source spill formula and clear unintended cells in its spill area.",),
                "Reserve unobstructed output areas for dynamic-array formulas.",
                "Large spilled arrays can increase recalculation and memory use.",
                ("Spill dimensions and neighboring cell contents are unknown.",),
                node.span,
            )
        )

    def _structured_reference(self, node: ReferenceNode) -> None:
        self.diagnostics.append(
            self._diagnostic(
                "structured_reference_requires_workbook",
                FormulaDiagnosticCategory.WORKBOOK_STRUCTURE,
                FormulaDiagnosticSeverity.INFO,
                False,
                "The table or column name may not exist in the workbook.",
                "Structured-reference syntax is valid, but table metadata was not inspected.",
                ("Confirm the table and column names in Excel's Name Manager and table headers.",),
                "Use stable table and column names and review formulas after renaming headers.",
                "Structured references are normally efficient when tables remain bounded.",
                ("Table names, headers, and row context are unknown.",),
                node.span,
            )
        )

    def _array_shape_risk(self, node: BinaryOperationNode) -> None:
        self.diagnostics.append(
            self._diagnostic(
                "possible_mismatched_arrays",
                FormulaDiagnosticCategory.LOGIC,
                FormulaDiagnosticSeverity.WARNING,
                False,
                "The two range operands may have different dimensions.",
                "A binary operation combines two ranges without workbook shape validation.",
                ("Compare the row and column counts of both ranges.",),
                "Keep paired calculation ranges aligned and document their expected dimensions.",
                "Mismatched or oversized arrays can increase calculation cost.",
                ("Actual range dimensions and dynamic behavior are unknown.",),
                node.span,
            )
        )

    @staticmethod
    def _range_pair(node: BinaryOperationNode) -> bool:
        return (
            isinstance(node.left, ReferenceNode)
            and node.left.kind is ReferenceKind.RANGE
            and isinstance(node.right, ReferenceNode)
            and node.right.kind is ReferenceKind.RANGE
        )

    @staticmethod
    def _diagnostic(
        code: str,
        category: FormulaDiagnosticCategory,
        severity: FormulaDiagnosticSeverity,
        confirmed: bool,
        root_cause: str,
        evidence: str,
        steps: tuple[str, ...],
        prevention: str,
        impact: str,
        assumptions: tuple[str, ...],
        span: SourceSpan,
    ) -> FormulaDiagnostic:
        return FormulaDiagnostic(
            code=code,
            category=category,
            severity=severity,
            confirmed=confirmed,
            root_cause=root_cause,
            evidence=evidence,
            diagnostic_steps=steps,
            corrected_formula=None,
            alternative_solution=None,
            prevention=prevention,
            performance_impact=impact,
            workbook_assumptions=assumptions,
            span=span,
        )
