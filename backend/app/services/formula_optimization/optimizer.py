"""Conservative, source-ordered formula optimization analysis."""

import re
from collections import defaultdict

from backend.app.services.formula_analysis.models import ExcelCompatibilityProfile
from backend.app.services.formula_optimization.models import (
    FormulaOptimizationResult,
    OptimizationIssue,
    OptimizationIssueCode,
    OptimizationSeverity,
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
from backend.app.services.formula_parser.service import FormulaParserService

_FULL_COLUMN = re.compile(r"^\$?[A-Z]{1,3}:\$?[A-Z]{1,3}$", re.IGNORECASE)
_VOLATILE = frozenset({"INDIRECT", "OFFSET"})
_LOOKUPS = frozenset({"VLOOKUP", "XLOOKUP", "MATCH", "XMATCH"})
_ARRAY_FUNCTIONS = frozenset({"FILTER", "SORT", "SORTBY", "UNIQUE", "SUMPRODUCT"})
_LET_PROFILES = frozenset(
    {ExcelCompatibilityProfile.EXCEL_2021, ExcelCompatibilityProfile.MICROSOFT_365}
)


class FormulaOptimizer:
    """Detect formula-local optimization opportunities without evaluating Excel data."""

    def __init__(self, parser: FormulaParserService) -> None:
        self._parser = parser

    def optimize(
        self,
        formula: str,
        target: ExcelCompatibilityProfile = ExcelCompatibilityProfile.MICROSOFT_365,
    ) -> FormulaOptimizationResult:
        parsed = self._parser.parse(formula)
        collector = _OptimizationCollector(parsed, self._parser)
        collector.visit(parsed.ast)
        issues = collector.build_issues()
        optimized = collector.let_rewrite(target)
        explanation = tuple(dict.fromkeys(issue.improvement for issue in issues))
        trade_offs = tuple(dict.fromkeys(issue.trade_off for issue in issues))
        return FormulaOptimizationResult(
            original_formula=formula,
            target_version=target,
            optimized_formula=optimized,
            changed=optimized is not None and optimized != formula,
            issues=issues,
            explanation=explanation,
            expected_performance_benefit=self._benefit(issues),
            trade_offs=trade_offs,
            requires_workbook_context=bool(issues),
        )

    @staticmethod
    def _benefit(issues: tuple[OptimizationIssue, ...]) -> str:
        if not issues:
            return "No formula-local performance opportunity was detected."
        if any(issue.severity is OptimizationSeverity.WARNING for issue in issues):
            return "Potentially meaningful recalculation savings; measure in the real workbook."
        return "Potential maintainability improvement; runtime benefit depends on workbook size."


class _OptimizationCollector:
    def __init__(self, parsed: FormulaParseResult, parser: FormulaParserService) -> None:
        self.parsed = parsed
        self._parser = parser
        self.functions: list[FunctionCallNode] = []
        self.references: list[ReferenceNode] = []
        self.node_count = 0
        self.max_if_depth = 0
        self._function_texts: dict[str, list[FunctionCallNode]] = defaultdict(list)

    def visit(self, node: FormulaNode, if_depth: int = 0) -> None:
        self.node_count += 1
        if isinstance(node, FunctionCallNode):
            name = node.name.upper()
            depth = if_depth + 1 if name == "IF" else if_depth
            self.max_if_depth = max(self.max_if_depth, depth)
            self.functions.append(node)
            self._function_texts[self._text(node).casefold()].append(node)
            for argument in node.arguments:
                self.visit(argument, depth if name == "IF" else 0)
            return
        if isinstance(node, ReferenceNode):
            self.references.append(node)
            return
        if isinstance(node, UnaryOperationNode | PostfixOperationNode):
            self.visit(node.operand, if_depth)
        elif isinstance(node, BinaryOperationNode):
            self.visit(node.left, if_depth)
            self.visit(node.right, if_depth)
        elif isinstance(node, ArrayConstantNode):
            for row in node.rows:
                for value in row:
                    self.visit(value, if_depth)

    def build_issues(self) -> tuple[OptimizationIssue, ...]:
        issues: list[OptimizationIssue] = []
        full_columns = [
            node for node in self.references if _FULL_COLUMN.fullmatch(node.text.rsplit("!", 1)[-1])
        ]
        for reference in full_columns:
            issues.append(
                self._issue(
                    OptimizationIssueCode.FULL_COLUMN_REFERENCE,
                    "Entire-column reference may scan more cells than necessary.",
                    "Use a verified bounded range or an Excel Table column.",
                    "Can reduce cells visited during recalculation.",
                    "A bound chosen without workbook data could omit future rows.",
                    reference.span,
                )
            )

        names = [node.name.upper() for node in self.functions]
        volatile = [node for node in self.functions if node.name.upper() in _VOLATILE]
        for function in volatile:
            issues.append(
                self._issue(
                    OptimizationIssueCode.VOLATILE_FUNCTION,
                    f"{function.name.upper()} is volatile and recalculates frequently.",
                    "Prefer a non-volatile direct reference or INDEX-based design when "
                    "semantics allow.",
                    "May reduce recalculation frequency.",
                    "Replacement requires workbook reference semantics.",
                    function.span,
                )
            )
        if len(volatile) > 1:
            issues.append(
                self._issue(
                    OptimizationIssueCode.EXCESSIVE_VOLATILE_FUNCTIONS,
                    "The formula contains multiple volatile function calls.",
                    "Consolidate or remove volatile calculations after workbook-level "
                    "verification.",
                    "May materially reduce repeated recalculation work.",
                    "Caching volatile expressions can change intended recalculation behavior.",
                    volatile[0].span,
                )
            )

        repeated = self._repeated_candidates()
        if repeated:
            nodes = next(iter(repeated.values()))
            issues.append(
                self._issue(
                    OptimizationIssueCode.REPEATED_CALCULATION,
                    "An identical calculation is repeated in the formula.",
                    "Calculate the expression once with LET and reuse the bound name.",
                    "Avoids duplicate work within each formula recalculation.",
                    "LET requires Excel 2021 or Microsoft 365 and introduces a local name.",
                    nodes[0].span,
                )
            )
        repeated_lookups = [
            nodes for nodes in repeated.values() if nodes[0].name.upper() in _LOOKUPS
        ]
        if repeated_lookups:
            issues.append(
                self._issue(
                    OptimizationIssueCode.REPEATED_LOOKUP,
                    "The same lookup operation is performed more than once.",
                    "Bind the lookup result once with LET and reuse it.",
                    "Reduces duplicate range searches.",
                    "The cached result is suitable only when each occurrence is intended "
                    "to be identical.",
                    repeated_lookups[0][0].span,
                )
            )
        if self.max_if_depth >= 3:
            first_if = next(node for node in self.functions if node.name.upper() == "IF")
            issues.append(
                self._issue(
                    OptimizationIssueCode.DEEPLY_NESTED_IF,
                    f"IF nesting depth is {self.max_if_depth}.",
                    "Consider IFS, a lookup table, or helper columns for clearer decision logic.",
                    "Primarily improves maintainability and can avoid repeated conditions.",
                    "IFS and lookup rewrites can change fallback and evaluation behavior.",
                    first_if.span,
                    severity=OptimizationSeverity.INFO,
                )
            )
        repeated_volatile_names = [name for name in _VOLATILE if names.count(name) > 1]
        if repeated_volatile_names:
            repeated_volatile = next(
                function
                for function in volatile
                if function.name.upper() in repeated_volatile_names
            )
            issues.append(
                self._issue(
                    OptimizationIssueCode.REPEATED_INDIRECT_OR_OFFSET,
                    "INDIRECT or OFFSET is called repeatedly.",
                    "Replace dynamic references with direct, INDEX, or table references "
                    "where possible.",
                    "Can reduce volatility and repeated reference construction.",
                    "Dynamic reference behavior cannot be inferred from formula text alone.",
                    repeated_volatile.span,
                )
            )
        for function in self.functions:
            name = function.name.upper()
            if name == "SUMPRODUCT":
                issues.append(
                    self._issue(
                        OptimizationIssueCode.INEFFICIENT_SUMPRODUCT,
                        "SUMPRODUCT may process large arrays eagerly.",
                        "Prefer SUMIFS/COUNTIFS for simple criteria after checking "
                        "range alignment.",
                        "Specialized conditional aggregation can calculate less work.",
                        "SUMIFS cannot reproduce every SUMPRODUCT array expression.",
                        function.span,
                    )
                )
            if name in _ARRAY_FUNCTIONS and any(
                self._contains(function, ref) for ref in full_columns
            ):
                issues.append(
                    self._issue(
                        OptimizationIssueCode.LARGE_ARRAY_CALCULATION,
                        f"{name} operates on an entire-column reference.",
                        "Constrain the array to populated rows or use a table column.",
                        "Can substantially reduce array size.",
                        "A safe row boundary requires workbook context.",
                        function.span,
                    )
                )
        external = [node for node in self.references if node.external]
        for node in external:
            issues.append(
                self._issue(
                    OptimizationIssueCode.EXTERNAL_REFERENCE,
                    "External workbook reference adds a dependency and potential refresh cost.",
                    "Remove an unnecessary link or stage verified source data locally.",
                    "Can avoid link refresh and unavailable-source delays.",
                    "Removing a required link changes the data source.",
                    node.span,
                )
            )
        if self.node_count >= 25 or self.max_if_depth >= 3:
            issues.append(
                self._issue(
                    OptimizationIssueCode.HELPER_COLUMN_CANDIDATE,
                    "Formula complexity may make repeated row calculations hard to maintain.",
                    "Evaluate helper columns for reusable intermediate results.",
                    "Can improve auditability and reuse intermediate calculations.",
                    "Helper columns consume worksheet space and require workbook design changes.",
                    self.parsed.ast.span,
                    severity=OptimizationSeverity.INFO,
                )
            )
        if external and (full_columns or self.node_count >= 25):
            issues.append(
                self._issue(
                    OptimizationIssueCode.POWER_QUERY_CANDIDATE,
                    "External and large or complex transformation work may fit a refresh pipeline.",
                    "Evaluate Power Query after reviewing source size and refresh requirements.",
                    "May move repeated transformation work out of worksheet recalculation.",
                    "Power Query changes refresh timing and requires a workbook-level "
                    "design decision.",
                    self.parsed.ast.span,
                    severity=OptimizationSeverity.INFO,
                )
            )
        return tuple(sorted(issues, key=lambda issue: (issue.span.start, issue.code.value)))

    def let_rewrite(self, target: ExcelCompatibilityProfile) -> str | None:
        if target not in _LET_PROFILES:
            return None
        repeated = self._repeated_candidates()
        candidates = [
            nodes
            for nodes in repeated.values()
            if nodes[0].name.upper() not in _VOLATILE
            and not self._nested_in_other_candidate(nodes[0], repeated)
        ]
        if not candidates:
            return None
        nodes = max(candidates, key=lambda group: group[0].span.end - group[0].span.start)
        expression = self._text(nodes[0])
        name = self._available_name()
        body = self.parsed.formula[1:]
        for node in sorted(nodes, key=lambda item: item.span.start, reverse=True):
            start, end = node.span.start - 1, node.span.end - 1
            body = body[:start] + name + body[end:]
        optimized = f"=LET({name},{expression},{body})"
        self._parser.parse(optimized)
        return optimized

    def _repeated_candidates(self) -> dict[str, list[FunctionCallNode]]:
        return {
            text: nodes
            for text, nodes in self._function_texts.items()
            if len(nodes) > 1 and nodes[0].name.upper() != "LET"
        }

    @staticmethod
    def _nested_in_other_candidate(
        node: FunctionCallNode, repeated: dict[str, list[FunctionCallNode]]
    ) -> bool:
        return any(
            other.span.start < node.span.start and node.span.end < other.span.end
            for nodes in repeated.values()
            for other in nodes
        )

    def _available_name(self) -> str:
        folded = self.parsed.formula.casefold()
        number = 1
        while f"optvalue{number}" in folded:
            number += 1
        return f"optValue{number}"

    def _text(self, node: FormulaNode) -> str:
        return self.parsed.formula[node.span.start : node.span.end]

    @staticmethod
    def _contains(parent: FormulaNode, child: FormulaNode) -> bool:
        return parent.span.start <= child.span.start and child.span.end <= parent.span.end

    @staticmethod
    def _issue(
        code: OptimizationIssueCode,
        message: str,
        improvement: str,
        benefit: str,
        trade_off: str,
        span: object,
        *,
        severity: OptimizationSeverity = OptimizationSeverity.WARNING,
    ) -> OptimizationIssue:
        from backend.app.services.formula_parser.models import SourceSpan

        if not isinstance(span, SourceSpan):
            raise TypeError("optimization issue span must be a SourceSpan")
        return OptimizationIssue(code, severity, message, improvement, benefit, trade_off, span)
