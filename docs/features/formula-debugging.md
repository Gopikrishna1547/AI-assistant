# Deterministic Formula Debugging

## Objective

This phase adds conservative, formula-text-only diagnostics on top of the bounded
parser and semantic analyzer. It separates confirmed static findings from risks that
require workbook or cell-value context and never claims to have calculated a formula.

## Domain boundary

`backend/app/services/formula_debugging/` depends only on the parser and analysis
domains. It has no FastAPI, Pydantic, workbook-library, database, model-provider,
filesystem, network, subprocess, `eval`, or `exec` dependency.

The debugger catches safe parser errors and returns them as diagnostic results. Valid
formulas are parsed once and analyzed once. Diagnostics retain half-open source spans
and are ordered by source position and stable code.

## Confirmed diagnostics

- Formula syntax and unsupported-notation failures
- Invalid catalogued function argument counts
- Functions unavailable in the selected Excel profile
- Legacy-profile dynamic-array incompatibility
- Volatile function usage
- Inert external workbook references
- Explicit Excel error literals such as `#N/A`, `#VALUE!`, `#REF!`, `#DIV/0!`,
  `#NAME?`, `#NUM!`, `#NULL!`, `#SPILL!`, and `#CALC!`

Unknown functions are assumption-based because they may be workbook-defined `LAMBDA`
names or add-ins rather than misspellings.

## Workbook-context risks

- Possible division by zero or blank denominators
- Possible obstruction of a referenced spill range
- Structured references whose tables and columns cannot be verified
- Possible mismatched array dimensions when a binary operator combines two ranges

Each such result uses `confirmed: false`, sets `requires_workbook_context`, and states
the missing assumptions. Circular references, hidden characters, text-formatted
numbers, date serials, external-link availability, locale problems, and actual spill
obstructions cannot be established from formula text alone.

## Response contract

Every diagnostic returns a stable code, category, severity, confirmation flag, root
cause, evidence, diagnostic steps, correction and alternative fields, prevention,
performance impact, workbook assumptions, and source span.

Corrections and alternatives are currently `null`. Formula text alone does not make
the intended behavior sufficiently unambiguous, so this phase does not fabricate a
replacement formula. Later workbook-aware phases may add corrections only when they
can validate inputs and business intent.

## API

```http
POST /api/v1/formulas/debug
Content-Type: application/json
```

```json
{
  "formula": "=A1/B1",
  "target_version": "microsoft_365"
}
```

`target_version` defaults to `microsoft_365`. Successful responses use HTTP 200 and
include `X-Request-ID`. A formula syntax failure is a successful debug result with a
confirmed syntax diagnostic rather than the parser endpoint's HTTP 422 response.
Request-schema failures retain `request_validation_error`; unexpected failures retain
the sanitized HTTP 500 contract.

## Security

- Formula text remains bounded by existing parser resource limits.
- No diagnostic evaluates formulas, reads cells, opens workbooks, or resolves names.
- External workbook references remain inert and are never followed.
- Messages use fixed templates and safe parser or catalog metadata.
- Formula content is excluded from logs and sanitized error responses.

## Known limitations

- Diagnoses are syntactic and catalog-driven, not calculation-aware.
- Workbook structure, cell values, formats, locale, dependencies, and business intent
  are not available.
- Findings cannot confirm circular references, broken links, spill obstruction, hidden
  characters, non-breaking spaces, text numbers, date errors, or precision errors.
- Corrected and alternative formulas are intentionally omitted when intent is ambiguous.
- Compatibility profiles remain advisory and do not model platform or update channel.
