# Testing and Validation

The current implementation uses deterministic backend unit/API tests, a frontend
component test, static
analysis, production build validation, and Docker configuration validation.

## Backend

```bash
.venv/bin/ruff format --check .
.venv/bin/ruff check .
.venv/bin/mypy backend
.venv/bin/pytest backend/tests --cov=backend.app --cov-report=term-missing
```

Coverage must remain at or above 90 percent for the current backend application.

Formula-parser coverage includes lexical spans, typed AST construction, precedence,
Excel exponent associativity, nested and dynamic-array functions, structured and
external references, arrays, malformed syntax, unsupported notation, API contracts,
sanitized errors, and every configured resource limit.

Formula-analysis coverage includes catalog invariants, argument-rule forms, known
and unknown functions, nested and duplicate occurrences, source order, profile
compatibility, dynamic arrays, volatility, inert external references, parse-once
API composition, request IDs, parser-error reuse, and formula confidentiality.

Formula-explanation coverage includes root summaries, nested source order, depth,
operators, literals, arrays, missing arguments, known and unknown functions,
unresolved reference kinds, compatibility context, parse-once and analyze-once API
composition, request IDs, error reuse, and formula confidentiality.

Formula-debugging coverage includes parser failures as results, catalog diagnostics,
Excel-profile compatibility, volatility, inert external links, explicit error literals,
division-by-zero assumptions, spill and structured-reference risks, range-shape risks,
clean formulas, stable source ordering, API request IDs, and formula confidentiality.

Formula-generation coverage includes every supported intent, default target and top-N
count behavior, primary and reusable forms, lookup legacy compatibility, assumptions,
performance notes, missing inputs, non-reference and external-reference rejection,
API request IDs, sanitized domain errors, and request-data confidentiality.

Formula-optimization coverage includes whole-column and large-array findings,
volatility, external dependencies, repeated calculations and lookups, compatibility-
gated `LET` rewriting, nested `IF` and helper-column guidance, Power Query candidates,
clean formulas, source spans, strict API requests, OpenAPI registration, parser-error
reuse, request IDs, and formula confidentiality.

Backend service tests are the unit suite. Tests under `backend/tests/api/` exercise the
assembled FastAPI application and serve as in-process integration tests.

## Frontend

```bash
npm --prefix frontend run lint
npm --prefix frontend run typecheck
npm --prefix frontend run test
npm --prefix frontend run build
```

## Docker and repository

```bash
docker compose config --quiet
git diff --check
git status --short
```

Dependency and repository security checks used for feature validation are:

```bash
.venv/bin/python -m pip check
npm --prefix frontend audit --audit-level=high
git grep -nE '(BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY|AKIA[0-9A-Z]{16})' -- ':!TESTING.md'
```

The final command is expected to return no matches. Dependency audits require access
to their package registries; report a registry or network failure explicitly.

Docker image builds require network access to retrieve base images and dependencies.
If a Docker daemon is unavailable, configuration validation remains mandatory and
the missing daemon must be reported rather than describing the build as successful.
