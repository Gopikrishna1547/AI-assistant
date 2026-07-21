# Excel Formula Parser

## Objective

Provide a deterministic, safe syntax foundation for later formula explanation,
debugging, optimization, generation validation, and workbook auditing. The parser
converts an explicitly bounded Excel formula subset into a typed abstract syntax
tree without calculating the formula or accessing external resources.

## Domain boundary

The implementation under `backend/app/services/formula_parser/` depends only on the
Python standard library and its own domain models. It does not import or access:

- FastAPI or Pydantic
- Databases or caches
- Workbook libraries or formula engines
- LLM or embedding providers
- Filesystems or networks
- Subprocess, macro, script, `eval`, or `exec` execution

FastAPI and Pydantic exist only in the API and schema adapters outside the parser
domain.

## Supported grammar

The Phase 2 parser supports invariant English Excel formula syntax beginning with
`=` and containing:

- Numbers, decimals, and scientific notation
- Double-quoted strings and escaped double quotes
- `TRUE` and `FALSE`
- Common Excel error literals, including dynamic-array errors
- A1 cell, mixed, absolute, contiguous range, whole-column range, and quoted-sheet
  references
- Workbook-qualified references as inert data
- Named ranges and unknown function identifiers
- Table-qualified and unqualified structured references
- Function calls, nested functions, and omitted function arguments
- Parentheses and rectangular array constants
- Arithmetic, comparison, concatenation, unary, percent, spill, and implicit-
  intersection-prefix operators

Repeated exponentiation follows Excel's left-to-right associativity. Unary operators
bind before exponentiation, and postfix percent and spill operators bind most tightly.

Unknown function names are preserved in the AST. Parsing does not determine whether
a name is built in, a named `LAMBDA`, an add-in function, or version-compatible.

## Explicitly unsupported

The parser rejects rather than guesses:

- R1C1 references
- 3-D references
- Union references
- Whitespace-intersection references
- Localized function names or semicolon argument separators
- Standalone range operators and spaced range expressions
- Formula semantics, function arity rules, and Excel-version availability
- Formula calculation, correction, generation, explanation, or optimization

Semicolons remain supported inside array constants as row separators.

## Typed models

Domain models include:

- Half-open `SourceSpan` offsets into the original formula
- Immutable `Token` values and `TokenKind` categories
- Literal, reference, missing-argument, unary, binary, postfix, function-call, and
  array-constant AST nodes
- `FormulaParseResult` syntax inventories and warnings
- Stable `FormulaParserError` categories and safe position details
- Configurable `FormulaParserLimits`

Reference nodes distinguish cell, range, sheet, external, named, and structured
syntax. External nodes carry an `external` flag and generate an
`external_reference_inert` warning.

## API

### Request

```http
POST /api/v1/formulas/parse
Content-Type: application/json
```

```json
{
  "formula": "=SUM(A1:A10)"
}
```

### Successful response

```json
{
  "formula": "=SUM(A1:A10)",
  "ast": {
    "type": "function_call",
    "span": {"start": 1, "end": 12},
    "literal_kind": null,
    "value": null,
    "reference_kind": null,
    "text": null,
    "external": null,
    "operator": null,
    "name": "SUM",
    "children": [
      {
        "type": "reference",
        "span": {"start": 5, "end": 11},
        "literal_kind": null,
        "value": null,
        "reference_kind": "range",
        "text": "A1:A10",
        "external": false,
        "operator": null,
        "name": null,
        "children": [],
        "rows": []
      }
    ],
    "rows": []
  },
  "functions": ["SUM"],
  "references": ["A1:A10"],
  "operators": [],
  "warnings": []
}
```

Successful responses use HTTP 200 and include `X-Request-ID`.

## Structured errors

Request and parser failures use HTTP 422 with a stable envelope:

```json
{
  "error": {
    "code": "formula_syntax_error",
    "message": "Formula contains an incomplete expression.",
    "request_id": "server-generated UUID",
    "details": {
      "position": 5,
      "end_position": 5,
      "token_kind": "eof",
      "expected": "a closing parenthesis"
    }
  }
}
```

Stable error codes are:

- `request_validation_error`
- `formula_syntax_error`
- `unsupported_notation`
- `formula_limit_exceeded`

Unexpected failures use a sanitized HTTP 500 response. Errors never include the
complete formula or token lexeme.

## Security limits

Defaults are:

| Limit | Default |
| --- | ---: |
| Formula length | 8,192 characters |
| Tokens | 4,096 |
| Nesting depth | 64 |
| Function arguments | 255 |

Callers can construct `FormulaParserLimits` with lower or higher positive values.
The public API uses the safe defaults.

## Validation coverage

Tests cover token spans, operator precedence, Excel exponent associativity, unary
and postfix operators, nested `LET` and dynamic-array formulas, escaped strings,
quoted sheets, absolute and mixed references, structured references, named ranges,
whole-column ranges, arrays, errors, unknown functions, inert external references, malformed input,
unsupported notation, every limit, API contracts, request IDs, and absence of
formula content in errors and logs.

## Known limitations

- Parsing is syntactic rather than semantic.
- LET and LAMBDA-local identifiers appear in the named-reference inventory because
  binding analysis requires a later semantic phase.
- Function versions and argument signatures are not validated.
- Localized syntax and R1C1 formulas require later compatibility work.
- Workbook names, sheets, tables, and names are not verified because no workbook is
  opened.
