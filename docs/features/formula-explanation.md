# Deterministic Formula Explanation

## Objective

This phase adds structural, human-readable explanations for the supported formula
subset. It consumes the existing typed parse and semantic-analysis results and never
calculates a value, resolves a reference, or uses a generative model.

## Domain boundary

`backend/app/services/formula_explanation/` depends on the parser and analysis
domains. It has no FastAPI, Pydantic, database, workbook-library, model-provider,
filesystem, network, or subprocess dependency.

The explainer requires matching parse and analysis results. The API parses once,
analyzes once, and passes both immutable results to the explainer.

## Output

Each explanation contains:

- a deterministic root summary;
- typed steps for functions, operations, references, literals, arrays, and missing
  arguments;
- a nesting depth and half-open source span for every step; and
- the complete existing semantic-analysis result for the selected Excel profile.

Function explanations use trusted catalog classifications. Availability, volatility,
and dynamic-array context is included when applicable. Unknown functions are named,
but their behavior is explicitly not inferred.

## API

```http
POST /api/v1/formulas/explain
Content-Type: application/json
```

```json
{
  "formula": "=XLOOKUP(A2,B2:B100,C2:C100)",
  "target_version": "excel_2019"
}
```

`target_version` defaults to `microsoft_365`. Successful responses use HTTP 200 and
include `X-Request-ID`, the submitted formula, root summary, ordered explanation
steps, and the matching semantic-analysis result.

Parser and request-validation failures retain the existing structured HTTP 422
contracts. Unexpected failures use the existing sanitized HTTP 500 response.

## Security

- Formula input remains bounded by parser resource limits.
- Explanation uses fixed templates and trusted catalog metadata only.
- References, including external workbook references, remain inert and unresolved.
- No calculation, correctness judgment, dynamic loading, macro execution, external
  link resolution, filesystem access, network access, subprocess, `eval`, or `exec`
  is available.
- Formula content is excluded from logs and sanitized failure responses.

## Known limitations

- Explanations describe structure, not calculated results or business intent.
- Function purpose is category-level trusted metadata rather than full Excel help.
- Argument types, array shapes, names, `LET` bindings, and `LAMBDA` parameters are
  not resolved.
- Unknown functions may be add-ins, defined names, or user-defined lambdas.
- Formula correction, optimization, generation, workbook analysis, and batch explanation
  remain future work. The separate debugging phase consumes parser and analysis results.
