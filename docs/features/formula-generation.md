# Deterministic Formula Generation

## Objective

This phase adds safe formula generation for five explicitly modeled intents:
`lookup`, `conditional_sum`, `filter_rows`, `unique_values`, and `top_n`. It uses
fixed templates, validates every supplied reference with the bounded parser, and
returns parsed, compatibility-analyzed, fully explained solutions.

Arbitrary natural-language interpretation, LLM providers, formula debugging,
optimization, workbook inspection, and calculation remain outside this phase.

## Domain boundary

`backend/app/services/formula_generation/` composes the existing parser, analyzer,
and explainer. It has no FastAPI, Pydantic, database, workbook-library, model-provider,
filesystem, network, subprocess, `eval`, or `exec` dependency.

Every user-supplied formula fragment must parse as one non-external `ReferenceNode`.
Functions, operators, literals, external workbook references, and multiple expressions
cannot be injected through input fields. Generated output is parsed under the existing
length, token, nesting, and argument limits before it is returned.

## Supported intents

| Intent | Required references | Primary formula | Alternative |
| --- | --- | --- | --- |
| `lookup` | lookup value, lookup range, return range | `XLOOKUP` | `INDEX`/`MATCH` with `IFERROR` |
| `conditional_sum` | sum range, criteria range, criteria value | `SUMIFS` | Same cross-version formula |
| `filter_rows` | data range, criteria range, criteria value | `FILTER` | None |
| `unique_values` | data range | `UNIQUE` | None |
| `top_n` | data range, sort range | `TAKE` with `SORTBY` | None |

Lookup, filtered rows, and top-N results include a reusable `LET` form where it adds
value. `count` applies to `top_n`, defaults to 5, and is limited to 1–1000.

Each result states its assumptions, required references, performance considerations,
compatibility warnings, and recommended placement. Placement is currently always
`excel_formula`; Power Query, calculated-column, DAX-measure, and PivotTable decision
logic require workbook and data-model context that this phase does not collect.

## API

```http
POST /api/v1/formulas/generate
Content-Type: application/json
```

```json
{
  "intent": "lookup",
  "target_version": "excel_2019",
  "lookup_value": "A2",
  "lookup_range": "B2:B100",
  "return_range": "C2:C100"
}
```

`target_version` defaults to `microsoft_365`. Successful responses use HTTP 200 and
include `X-Request-ID`. The primary, backward-compatible, and reusable solutions each
contain the generated formula plus the complete explanation and semantic-analysis
contract from the previous phases.

Missing intent inputs or non-reference inputs return a sanitized HTTP 422
`formula_generation_error`. Request-schema and parser failures retain their existing
HTTP 422 contracts. Unexpected failures use the sanitized HTTP 500 response.

## Security

- Generation uses trusted templates and a closed intent enumeration.
- Reference inputs are bounded to 256 characters and cannot be external.
- Formula and reference content is excluded from logs and error responses.
- Generated formulas are never calculated, executed, opened, or written to workbooks.
- No macros, external links, names, files, networks, or dynamic code are resolved.

## Known limitations

- Requirements are structured fields rather than arbitrary natural language.
- References are syntax-checked but not verified against a workbook.
- Range sizes, shapes, data types, blank handling, and business intent are assumptions.
- Dynamic-array spill space and calculated results are not inspected.
- Compatibility profiles are advisory and do not model platform or update channel.
- Only lookup has a distinct legacy alternative; unsupported alternatives are omitted
  instead of guessed.
