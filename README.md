# Advanced AI Excel Expert Assistant

A secure, professional conversational assistant for advanced Microsoft Excel work.
The planned product covers formula engineering, workbook analysis, auditing, data
quality, and retrieval-backed expert guidance. The current implementation includes
the application foundation, a safe syntax parser, deterministic semantic analysis,
structured formula explanations, conservative formula-text diagnostics, and
deterministic generation for five bounded formula intents, plus conservative static
formula optimization; formula evaluation and AI features are not yet present.

## Current capabilities

- FastAPI service with versioned liveness and readiness endpoints
- Next.js application shell with an explicit development-status page
- Typed environment configuration with safe defaults
- Structured API errors and request correlation IDs
- Backend and frontend automated checks
- Docker Compose foundation for the applications, PostgreSQL, and Redis
- GitHub Actions continuous integration
- Deterministic Excel formula lexer, typed AST parser, and formula parsing API
- Structured formula syntax, unsupported-notation, and resource-limit errors
- Deterministic function, argument, compatibility, volatility, and external-reference analysis
- Deterministic AST-based formula summaries and source-ordered explanation steps
- Confirmed and assumption-labeled formula diagnostics with workbook-context boundaries
- Safe template-based lookup, conditional-sum, filtering, unique-value, and top-N generation
- Generated primary, compatibility, and reusable solutions with analysis and explanation
- Static performance and maintainability findings with conservative `LET` rewrites

## Quick start

Prerequisites: Python 3.12+, Node.js 20+, npm, and optionally Docker.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e '.[dev]'
cp .env.example .env
npm --prefix frontend ci
```

Run the backend:

```bash
.venv/bin/uvicorn backend.app.main:app --reload
```

Run the frontend in a second terminal:

```bash
npm --prefix frontend run dev
```

The API is available at `http://localhost:8000`, and the web application at
`http://localhost:3000`.

Analyze a formula for optimization opportunities:

```bash
curl -X POST http://localhost:8000/api/v1/formulas/optimize \
  -H 'Content-Type: application/json' \
  -d '{"formula":"=SUM(A1:A100)+SUM(A1:A100)","target_version":"microsoft_365"}'
```

The optimizer returns evidence and trade-offs even when an automatic rewrite would
be unsafe. Treat performance benefits as estimates until measured in the real workbook.

## Documentation

- [Architecture](ARCHITECTURE.md)
- [Local setup](SETUP.md)
- [Testing](TESTING.md)
- [Security](SECURITY.md)
- [Project requirements](docs/project-plan.md)
- [Development workflow](docs/codex-workflow.md)
- [Phase 1 feature record](docs/features/project-scaffold.md)
- [Formula parser](docs/features/formula-parser.md)
- [Formula semantic analysis](docs/features/formula-analysis.md)
- [Formula explanation](docs/features/formula-explanation.md)
- [Formula debugging](docs/features/formula-debugging.md)
- [Formula generation](docs/features/formula-generation.md)
- [Formula optimization](docs/features/formula-optimization.md)

## Development workflow

- `main`: stable releases
- `dev`: integration branch
- `gopi/*`: feature branches created from `dev`

Use Conventional Commits. Each feature requires tests, validation, a security
review, and documentation under `docs/features/`.

## Safety status

The parser, analyzer, explainer, debugger, generator, and optimizer treat formulas and
references as inert text. They do not calculate formulas, open workbooks, execute macros,
or resolve external links. Debugging and optimization results distinguish static evidence
from workbook-context decisions, and generator inputs accept only single non-external
references.
Never commit credentials, uploaded workbooks, personal datasets, or generated
temporary files.
