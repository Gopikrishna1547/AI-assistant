# Deterministic Formula Optimization

## Objective

This phase adds static performance and maintainability analysis for one Excel formula.
It reports the original formula, source-ordered problems, improvement guidance, expected
benefits, trade-offs, and—only when safe—a compatibility-gated optimized formula.

Workbook inspection, formula calculation, conditional-formatting analysis, arbitrary
natural-language optimization, and automatic workbook edits remain outside this phase.

## Detection scope

The optimizer detects formula-local evidence for:

- entire-column references and large arrays using them;
- volatile `INDIRECT` and `OFFSET` calls, including excessive or repeated use;
- exactly repeated function calculations and lookup operations;
- `IF` nesting at depth three or greater;
- external workbook dependencies;
- `SUMPRODUCT` candidates that may be better expressed with conditional aggregation;
- complex formulas that merit helper-column review; and
- external plus large/complex transformations that merit Power Query review.

Every issue includes a source span, severity, proposed improvement, expected benefit,
and trade-off. A finding is evidence of an optimization opportunity, not a measured
workbook performance result.

## Conservative rewrite

For Excel 2021 and Microsoft 365, one exactly repeated, non-volatile function expression
may be extracted into a generated `LET` binding. The service reparses the generated
formula before returning it. It does not cache `INDIRECT` or `OFFSET`, rewrite nested
`IF`, guess range bounds, remove external links, or convert `SUMPRODUCT` automatically.

Excel 2016 and Excel 2019 receive findings but no `LET` rewrite. When no safe rewrite is
available, `optimized_formula` is `null` and `changed` is `false`.

## API

```http
POST /api/v1/formulas/optimize
Content-Type: application/json
```

```json
{
  "formula": "=SUM(A1:A100)+SUM(A1:A100)",
  "target_version": "microsoft_365"
}
```

The response includes `original_formula`, `optimized_formula`, `changed`, `issues`,
`explanation`, `expected_performance_benefit`, `trade_offs`, and
`requires_workbook_context`. Parser and request failures retain the sanitized HTTP 422
contracts. Unexpected failures retain the sanitized HTTP 500 contract.

### Example response

```json
{
  "original_formula": "=SUM(A1:A100)+SUM(A1:A100)",
  "target_version": "microsoft_365",
  "optimized_formula": "=LET(optValue1,SUM(A1:A100),optValue1+optValue1)",
  "changed": true,
  "issues": [
    {
      "code": "repeated_calculation",
      "severity": "warning",
      "message": "An identical calculation is repeated in the formula.",
      "improvement": "Calculate the expression once with LET and reuse the bound name.",
      "expected_benefit": "Avoids duplicate work within each formula recalculation.",
      "trade_off": "LET requires Excel 2021 or Microsoft 365 and introduces a local name.",
      "span": {"start": 1, "end": 13}
    }
  ],
  "explanation": [
    "Calculate the expression once with LET and reuse the bound name."
  ],
  "expected_performance_benefit":
    "Potentially meaningful recalculation savings; measure in the real workbook.",
  "trade_offs": [
    "LET requires Excel 2021 or Microsoft 365 and introduces a local name."
  ],
  "requires_workbook_context": true
}
```

## Using the result

Review every issue and trade-off before replacing a production formula. A non-null
`optimized_formula` means the generated formula passed syntax validation; it does not
prove equal calculated results for every workbook state. Test the proposed formula on
a copy of the workbook, compare representative outputs, and measure recalculation time.

When `optimized_formula` is `null`, use the findings as review guidance. In particular,
choose range bounds from real data, verify external-link ownership, and assess helper
columns or Power Query in the context of refresh and maintenance requirements.

## Security

- Formula text is parsed under existing length, token, nesting, and argument limits.
- Formulas and references remain inert and are never calculated or resolved.
- No workbook, filesystem, network, subprocess, macro, link, `eval`, or `exec` operation
  is used by the optimization domain.
- Generated `LET` output is derived from parsed source spans and reparsed before return.
- Validation and unexpected-error responses do not echo private invalid values.

## Known limitations

- Performance benefit is qualitative; workbook size and recalculation time are unknown.
- Safe bounds for full-column references require workbook context.
- Conditional formatting is workbook metadata and cannot be inspected from formula text.
- Helper-column and Power Query guidance is advisory and requires design review.
- `SUMPRODUCT`, nested `IF`, volatile references, and external links are not rewritten.
- Repeated-expression matching requires identical source text apart from letter case.
- Only one repeated expression is extracted per request.
