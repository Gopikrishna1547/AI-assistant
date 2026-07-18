"""Safe template-based formula generation without calculation or I/O."""

from collections.abc import Mapping

from backend.app.services.formula_analysis.analyzer import FormulaAnalyzer
from backend.app.services.formula_analysis.models import ExcelCompatibilityProfile
from backend.app.services.formula_explanation.explainer import FormulaExplainer
from backend.app.services.formula_generation.errors import FormulaGenerationError
from backend.app.services.formula_generation.models import (
    FormulaGenerationIntent,
    FormulaGenerationResult,
    FormulaGenerationSpec,
    GeneratedFormulaSolution,
)
from backend.app.services.formula_parser.ast import ReferenceNode
from backend.app.services.formula_parser.service import FormulaParserService


class FormulaGenerator:
    """Generate formulas from a small, explicitly supported intent catalog."""

    def __init__(
        self,
        parser: FormulaParserService,
        analyzer: FormulaAnalyzer,
        explainer: FormulaExplainer,
    ) -> None:
        self._parser = parser
        self._analyzer = analyzer
        self._explainer = explainer

    def generate(self, spec: FormulaGenerationSpec) -> FormulaGenerationResult:
        references = self._references(spec)
        for reference in references.values():
            self._validate_reference(reference)
        formulas = self._formulas(spec, references)
        primary = self._solution("primary", formulas[0], spec.target_version)
        legacy = (
            self._solution("backward_compatible", formulas[1], spec.target_version)
            if formulas[1]
            else None
        )
        reusable = (
            self._solution("reusable", formulas[2], spec.target_version) if formulas[2] else None
        )
        warnings = self._warnings(primary, legacy, reusable)
        return FormulaGenerationResult(
            intent=spec.intent,
            target_version=spec.target_version,
            assumptions=self._assumptions(spec.intent),
            required_references=tuple(references.values()),
            primary=primary,
            backward_compatible=legacy,
            reusable=reusable,
            performance_considerations=self._performance(spec.intent),
            warnings=warnings,
            recommended_location="excel_formula",
        )

    def _solution(
        self, kind: str, formula: str, target: ExcelCompatibilityProfile
    ) -> GeneratedFormulaSolution:
        parsed = self._parser.parse(formula)
        analysis = self._analyzer.analyze(parsed, target)
        return GeneratedFormulaSolution(kind, self._explainer.explain(parsed, analysis))

    def _validate_reference(self, reference: str) -> None:
        parsed = self._parser.parse(f"={reference}")
        if not isinstance(parsed.ast, ReferenceNode) or parsed.ast.external:
            raise FormulaGenerationError(
                "Generation inputs must be single, non-external Excel references."
            )

    @staticmethod
    def _references(spec: FormulaGenerationSpec) -> dict[str, str]:
        fields: dict[FormulaGenerationIntent, tuple[str, ...]] = {
            FormulaGenerationIntent.LOOKUP: ("lookup_value", "lookup_range", "return_range"),
            FormulaGenerationIntent.CONDITIONAL_SUM: (
                "sum_range",
                "criteria_range",
                "criteria_value",
            ),
            FormulaGenerationIntent.FILTER_ROWS: (
                "data_range",
                "criteria_range",
                "criteria_value",
            ),
            FormulaGenerationIntent.UNIQUE_VALUES: ("data_range",),
            FormulaGenerationIntent.TOP_N: ("data_range", "sort_range"),
        }
        result: dict[str, str] = {}
        for name in fields[spec.intent]:
            value = getattr(spec, name)
            if value is None:
                raise FormulaGenerationError(
                    "The selected generation intent is missing a required reference."
                )
            result[name] = value
        return result

    @staticmethod
    def _formulas(
        spec: FormulaGenerationSpec, refs: Mapping[str, str]
    ) -> tuple[str, str | None, str | None]:
        if spec.intent is FormulaGenerationIntent.LOOKUP:
            primary = (
                f"=XLOOKUP({refs['lookup_value']},{refs['lookup_range']},"
                f'{refs["return_range"]},"Not found")'
            )
            legacy = (
                f"=IFERROR(INDEX({refs['return_range']},MATCH({refs['lookup_value']},"
                f'{refs["lookup_range"]},0)),"Not found")'
            )
            reusable = (
                f"=LET(result,XLOOKUP({refs['lookup_value']},{refs['lookup_range']},"
                f'{refs["return_range"]},"Not found"),result)'
            )
            return primary, legacy, reusable
        if spec.intent is FormulaGenerationIntent.CONDITIONAL_SUM:
            primary = (
                f"=SUMIFS({refs['sum_range']},{refs['criteria_range']},{refs['criteria_value']})"
            )
            return primary, primary, None
        if spec.intent is FormulaGenerationIntent.FILTER_ROWS:
            primary = (
                f"=FILTER({refs['data_range']},{refs['criteria_range']}="
                f'{refs["criteria_value"]},"No matches")'
            )
            reusable = (
                f"=LET(rows,{refs['data_range']},include,{refs['criteria_range']}="
                f'{refs["criteria_value"]},FILTER(rows,include,"No matches"))'
            )
            return primary, None, reusable
        if spec.intent is FormulaGenerationIntent.UNIQUE_VALUES:
            primary = f"=UNIQUE({refs['data_range']})"
            return primary, None, None
        primary = f"=TAKE(SORTBY({refs['data_range']},{refs['sort_range']},-1),{spec.count})"
        reusable = (
            f"=LET(rows,{refs['data_range']},scores,{refs['sort_range']},"
            f"TAKE(SORTBY(rows,scores,-1),{spec.count}))"
        )
        return primary, None, reusable

    @staticmethod
    def _assumptions(intent: FormulaGenerationIntent) -> tuple[str, ...]:
        common = (
            "References use invariant English Excel syntax and point to existing cells or ranges."
        )
        details = {
            FormulaGenerationIntent.LOOKUP: (
                "Lookup and return ranges are aligned and equally sized."
            ),
            FormulaGenerationIntent.CONDITIONAL_SUM: "Sum and criteria ranges are equally sized.",
            FormulaGenerationIntent.FILTER_ROWS: "The criteria range has one row per data row.",
            FormulaGenerationIntent.UNIQUE_VALUES: (
                "Blank values are retained by the generated formula."
            ),
            FormulaGenerationIntent.TOP_N: "The sort range has one score per data row.",
        }
        return common, details[intent]

    @staticmethod
    def _performance(intent: FormulaGenerationIntent) -> tuple[str, ...]:
        notes = ["Prefer bounded ranges or Excel Tables instead of entire-column references."]
        if intent in {
            FormulaGenerationIntent.FILTER_ROWS,
            FormulaGenerationIntent.UNIQUE_VALUES,
            FormulaGenerationIntent.TOP_N,
        }:
            notes.append("Dynamic-array output needs an unobstructed spill range.")
        if intent is FormulaGenerationIntent.TOP_N:
            notes.append("Sorting large arrays recalculates the complete supplied ranges.")
        return tuple(notes)

    @staticmethod
    def _warnings(
        *solutions: GeneratedFormulaSolution | None,
    ) -> tuple[str, ...]:
        messages: list[str] = []
        for solution in solutions:
            if solution is None:
                continue
            for finding in solution.explanation.analysis.findings:
                if finding.message not in messages:
                    messages.append(finding.message)
        return tuple(messages)
