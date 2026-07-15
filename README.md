# Advanced AI Excel Expert Assistant

A secure, professional conversational assistant for advanced Microsoft Excel work.
The planned product covers formula engineering, workbook analysis, auditing, data
quality, and retrieval-backed expert guidance. Phase 1 establishes only the
application and engineering foundations; Excel and AI features are not yet present.

## Current capabilities

- FastAPI service with versioned liveness and readiness endpoints
- Next.js application shell with an explicit development-status page
- Typed environment configuration with safe defaults
- Structured API errors and request correlation IDs
- Backend and frontend automated checks
- Docker Compose foundation for the applications, PostgreSQL, and Redis
- GitHub Actions continuous integration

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

## Documentation

- [Architecture](ARCHITECTURE.md)
- [Local setup](SETUP.md)
- [Testing](TESTING.md)
- [Security](SECURITY.md)
- [Project requirements](docs/project-plan.md)
- [Development workflow](docs/codex-workflow.md)
- [Phase 1 feature record](docs/features/project-scaffold.md)

## Development workflow

- `main`: stable releases
- `dev`: integration branch
- `gopi/*`: feature branches created from `dev`

Use Conventional Commits. Each feature requires tests, validation, a security
review, and documentation under `docs/features/`.

## Safety status

This phase accepts no workbook uploads and executes no formulas, macros, or
external workbook links. Never commit credentials, uploaded workbooks, personal
datasets, or generated temporary files.
