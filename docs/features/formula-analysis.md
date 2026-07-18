# Formula Semantic Analysis and Compatibility

## Objective

Phase 3 adds deterministic semantic findings on top of the Phase 2 typed AST. It
classifies function usage, validates catalogued argument counts, reports advisory
Excel-profile compatibility, and identifies volatile functions and inert external
references. It never calculates a formula or resolves a reference.

## Domain boundary

`backend/app/services/formula_analysis/` depends only on the Python standard
library and the formula-parser domain. It has no FastAPI, Pydantic, database,
workbook-library, LLM-provider, filesystem, network, or subprocess dependency.

The analyzer accepts an existing `FormulaParseResult`; it does not tokenize or
parse the formula again. Function lookup is case-insensitive while the submitted
function spelling remains available in each occurrence.

## Function catalog

The immutable catalog contains 50 functions from the approved Advanced MVP subset:

- Lookup and reference: `VLOOKUP`, `XLOOKUP`, `XMATCH`, `INDEX`, `MATCH`,
  `OFFSET`, `INDIRECT`
- Dynamic arrays: `FILTER`, `SORT`, `SORTBY`, `UNIQUE`, `SEQUENCE`, `TAKE`,
  `DROP`, `CHOOSECOLS`, `CHOOSEROWS`, `HSTACK`, `VSTACK`, `TOCOL`, `TOROW`,
  `WRAPROWS`, `WRAPCOLS`
- Text arrays: `TEXTSPLIT`, `TEXTBEFORE`, `TEXTAFTER`
- Functional formulas: `LET`, `LAMBDA`, `MAP`, `REDUCE`, `SCAN`, `BYROW`,
  `BYCOL`, `MAKEARRAY`
- Aggregation: `SUM`, `SUMIFS`, `COUNTIFS`, `SUMPRODUCT`, `AGGREGATE`, `SUBTOTAL`
- Logic and statistics: `IF`, `IFS`, `AND`, `OR`, `NOT`, `IFERROR`, `COUNT`,
  `COUNTA`, `AVERAGE`, `MIN`, `MAX`

Metadata uses declarative exact, inclusive-range, or repeating argument-count
rules. No executable rules or user-supplied catalog entries are accepted.

Compatibility profiles are `excel_2016`, `excel_2019`, `excel_2021`, and
`microsoft_365`. Availability is advisory for these four profiles; platform,
update-channel, Excel 2024, and Excel for the web differences are outside this
phase. Metadata was checked against Microsoft's
[alphabetical function reference](https://support.microsoft.com/en-us/office/excel-functions-alphabetical-b3944572-255d-4efb-bb96-c6d90033e188),
[Excel 2021 feature summary](https://support.microsoft.com/en-us/office/what-s-new-in-excel-2021-for-windows-f953fe71-8f85-4423-bef9-8a195c7a1100), and individual function pages.

## Findings

Stable finding codes are:

- `unknown_function` (`info`)
- `invalid_argument_count` (`error`)
- `function_not_available` (`error`)
- `dynamic_array_compatibility` (`warning`)
- `volatile_function` (`warning`)
- `external_reference_inert` (`warning`)

Findings and function occurrences retain half-open source spans and are returned in
AST source order. A result is incompatible only when it contains an error finding.
Unknown functions remain valid syntax and are never resolved or loaded.

## API

```http
POST /api/v1/formulas/analyze
Content-Type: application/json
```

```json
{
  "formula": "=XLOOKUP(A2,B2:B100,C2:C100)",
  "target_version": "excel_2019"
}
```

`target_version` defaults to `microsoft_365`. Successful responses use HTTP 200,
include `X-Request-ID`, and return the formula, selected profile, compatibility
flag, ordered function occurrences, and ordered findings.

The endpoint parses exactly once with the Phase 2 parser and then analyzes its
typed result. Syntax, unsupported-notation, and parser-limit failures retain the
existing HTTP 422 codes. Invalid request profiles use `request_validation_error`.
Unexpected failures use the existing sanitized HTTP 500 response.

## Security

- Formula text is untrusted, bounded by the Phase 2 limits, and never logged.
- The analyzer performs no evaluation, calculation, name resolution, dynamic
  loading, macro execution, or external-link resolution.
- No filesystem, workbook, network, subprocess, `eval`, or `exec` access exists.
- External workbook references remain inert and receive a warning.
- Errors never contain the complete formula or token lexemes.
- Compatibility analysis performs no request-time network lookup.

## Known limitations

- Analysis is syntactic and catalog-driven rather than calculation-aware.
- Function argument types and array dimensions are not validated.
- `LET` and `LAMBDA` binding and parameter names are not semantically resolved.
- Unknown functions may be add-ins, defined names, or user-defined lambdas.
- Compatibility varies by platform and update channel; findings are advisory for
  the selected profile.
- Formula correction, optimization, generation, workbook analysis, and batch analysis
  remain future work. The separate debugging phase consumes these analysis findings.
