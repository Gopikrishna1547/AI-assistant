# System Architecture

## Current implementation

The project is a modular monorepo with an HTTP API, web application, validated
configuration, automated checks, local infrastructure definitions, and isolated
Excel formula-parser, semantic-analysis, deterministic-explanation, formula-text
debugging, bounded template-generation, and static formula-optimization domains. It does
not yet contain formula calculation, natural-language interpretation, workbook handling,
AI, authentication, persistence, or retrieval functionality.

## Target architecture

```mermaid
flowchart LR
    User[Browser] --> Web[Next.js web application]
    Web --> API[FastAPI API]
    API --> Domain[Excel domain services]
    API --> Security[File-security gateway]
    API --> Chat[Conversation orchestration]
    Chat --> Providers[Replaceable LLM and embedding providers]
    Chat --> Retrieval[RAG retrieval]
    Retrieval --> Vector[(PostgreSQL and pgvector)]
    API --> Queue[Redis-backed task queue]
    Queue --> Workers[Background workers]
    API --> Database[(PostgreSQL)]
```

The target starts as a modular monolith. Domain code will remain independent of
FastAPI, storage, and model-provider adapters so components can be tested and
replaced without splitting the deployment prematurely.

## Current components

### Backend

- `backend/app/main.py` owns application construction.
- `backend/app/api/` owns versioned HTTP routing.
- `backend/app/core/` owns configuration, middleware, and sanitized errors.
- `backend/app/schemas/` owns public response contracts.
- `backend/app/services/formula_parser/` owns the dependency-free lexer, typed AST,
  bounded Pratt parser, structured parser errors, and syntax inventories.
- `backend/app/services/formula_analysis/` owns the immutable function catalog,
  declarative argument rules, compatibility profiles, and source-ordered findings.
- `backend/app/services/formula_explanation/` owns deterministic AST summaries and
  typed, source-ordered explanation steps.
- `backend/app/services/formula_debugging/` owns confirmed static diagnostics and
  explicitly assumption-based workbook-context risks.
- `backend/app/services/formula_generation/` owns the closed intent catalog, trusted
  templates, reference validation, and generated-solution composition.
- `backend/app/services/formula_optimization/` owns formula-local performance and
  maintainability rules plus conservative compatibility-gated `LET` rewriting.

The formula-parser domain has no dependency on FastAPI, databases, workbook
libraries, LLM providers, filesystem access, or network access. The API translates
domain results into Pydantic response schemas and safe HTTP 422 errors. Health
readiness contains no database or cache checks because those clients do not exist.

The formula-analysis domain consumes the parser's typed result without reparsing.
It performs catalog-based checks only and has no evaluation, reference-resolution,
filesystem, network, or infrastructure access. The HTTP adapter composes the two
services for `POST /api/v1/formulas/analyze`.

The formula-explanation domain consumes the same parse result and its matching
analysis result. The HTTP adapter parses once, analyzes once, and then explains for
`POST /api/v1/formulas/explain`. Explanation is structural and catalog-backed; it
does not calculate results or infer workbook-specific intent.

The formula-debugging domain catches parser failures as diagnostic results and consumes
semantic analysis for valid formulas. It adds conservative AST risk rules without
reading workbook state. The HTTP adapter exposes `POST /api/v1/formulas/debug`.

The formula-generation domain accepts structured intents and single non-external
references. It emits trusted templates, then parses, analyzes, and explains each
solution for `POST /api/v1/formulas/generate`. It does not interpret free text or
access a workbook.

The formula-optimization domain parses inert formula text and exposes source-ordered
findings through `POST /api/v1/formulas/optimize`. It can extract one exactly repeated,
non-volatile function expression into `LET` for compatible targets. Suggestions that
need data size, dependency, or workbook-layout evidence remain advisory.

### Frontend

The Next.js application renders a truthful project-status page. It has no upload,
chat, formula, or authentication controls because those capabilities do not exist.

### Local infrastructure

Docker Compose defines the backend, frontend, PostgreSQL with pgvector, and Redis.
PostgreSQL and Redis are foundations only; application code does not connect to them
in this phase.

## Architectural rules

- Provider-specific SDKs stay behind interfaces.
- HTTP schemas do not become domain models by default.
- Formula syntax is parsed deterministically and never evaluated.
- Formula input is bounded by length, token, nesting, and argument limits.
- Unsupported formula notation is rejected instead of guessed.
- Uploaded files are untrusted and must pass a security gateway before parsing.
- Workbook inspection is read-only; original files are never modified.
- Macros, external links, and unrestricted formulas are never executed.
- Logs must not contain secrets or workbook contents.
- Expensive work moves to background jobs after a real job use case exists.
