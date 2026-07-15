# Testing and Validation

Phase 1 uses deterministic backend unit/API tests, a frontend component test, static
analysis, production build validation, and Docker configuration validation.

## Backend

```bash
.venv/bin/ruff format --check .
.venv/bin/ruff check .
.venv/bin/mypy backend
.venv/bin/pytest backend/tests --cov=backend.app --cov-report=term-missing
```

Coverage must remain at or above 90 percent for the current backend application.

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

Docker image builds require network access to retrieve base images and dependencies.
If a Docker daemon is unavailable, configuration validation remains mandatory and
the missing daemon must be reported rather than describing the build as successful.
