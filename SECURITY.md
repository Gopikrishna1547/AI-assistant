# Security Policy

## Reporting a vulnerability

Do not open a public issue containing exploit details, credentials, private workbook
data, or personal information. Contact the repository owner privately through their
GitHub profile and include the affected version, impact, and reproduction guidance.

## Phase 1 controls

- Environment settings are validated before application startup.
- Wildcard CORS origins are rejected.
- API errors are sanitized and responses carry server-generated request IDs.
- Production API documentation is disabled.
- Containers run without root privileges where supported.
- Application containers use read-only filesystems and `no-new-privileges`.
- Service ports bind to localhost in the development Compose file.
- Secrets, uploaded workbooks, and temporary data are ignored by Git.

## Workbook safety requirements

Workbook handling is not implemented in Phase 1. Future workbook features must:

- Validate size, extension, MIME type, filename, and path before parsing.
- Use isolated temporary storage and deterministic deletion.
- Detect macros and external links without executing or refreshing them.
- Never execute VBA, Office Scripts, embedded objects, or unrestricted formulas.
- Never modify the original upload.
- Avoid logging cell values, formulas, workbook content, or sensitive filenames.

## Formula parser controls

- Formula text is untrusted and is never evaluated or logged.
- The parser uses a linear scanner and bounded Pratt parser without dynamic code
  execution, subprocesses, filesystem access, or network access.
- Configurable limits cover formula length, token count, nesting depth, and function
  argument count.
- External workbook references are returned as inert syntax and are never resolved.
- Errors contain stable categories and source positions without echoing complete
  formulas or token lexemes.
- Unsupported R1C1, 3-D, union, whitespace-intersection, and localized-separator
  notation is rejected explicitly.

## Formula analysis controls

- Analysis consumes the bounded typed AST and never reparses or evaluates formulas.
- The function catalog and argument rules are static trusted application data; user
  definitions and dynamic rule loading are not accepted.
- Unknown functions are reported but never resolved, imported, or executed.
- Compatibility checks perform no request-time filesystem or network access.
- External references remain inert and volatile functions are reported as warnings.
- Formula text is excluded from logs and all error responses, including unexpected
  HTTP 500 failures.

## Formula explanation controls

- Explanation consumes existing bounded parse and analysis results without reparsing.
- Messages come from fixed application templates and trusted catalog classifications.
- Explanations never calculate values, resolve references, or claim logical correctness.
- Unknown functions are identified conservatively and their behavior is not inferred.
- No formula, reference, workbook, network, filesystem, subprocess, or dynamic-code
  execution path is introduced.
- Formula text remains excluded from logs and sanitized failure responses.

## Formula debugging controls

- Diagnostics use only bounded parser output, static catalog metadata, and fixed rules.
- Parser failures are converted from content-safe exceptions without storing formula text.
- Workbook-dependent risks are labeled as assumptions rather than confirmed findings.
- No cells, workbooks, names, external links, macros, or formulas are resolved or executed.
- Formula content remains excluded from logs and sanitized error responses.

## Formula generation controls

- Generation is restricted to a closed enumeration of intents and trusted templates.
- User fields must parse as one non-external reference; functions, operators, literals,
  and external workbook references are rejected as generation inputs.
- Reference fields are length-bounded, and top-N count is limited to 1–1000.
- Every output is parsed and analyzed before return and is never calculated or executed.
- Formula and reference values remain excluded from logs and all error responses.

## Formula optimization controls

- Optimization consumes only bounded inert parser output and fixed local rules.
- Whole-column and external references are classified as syntax; no cells, links,
  names, or workbooks are opened, resolved, refreshed, or calculated.
- Automatic output is limited to one exactly repeated non-volatile expression in a
  compatibility-gated `LET` template.
- Generated output is reparsed under the same length, token, nesting, and argument
  limits before it is returned.
- `INDIRECT` and `OFFSET` are never cached or rewritten automatically because doing so
  can change intended recalculation behavior.
- Formula content remains excluded from logs and sanitized failure responses.

## Secrets

Never commit `.env`, API keys, tokens, passwords, connection strings, or model
credentials. `NEXT_PUBLIC_*` values are visible to every browser user and must never
contain secrets. `.env.example` is documentation only.

## Supported versions

Until the first release, security fixes are applied to the active `dev` integration
line and current feature branches. A version support table will be published with
the first stable release.
