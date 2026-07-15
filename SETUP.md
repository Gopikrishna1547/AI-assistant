# Local Setup

## Prerequisites

- Python 3.12 or later
- Node.js 20 or later
- npm
- Docker with Compose, if using containers

## Native development

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e '.[dev]'
cp .env.example .env
npm --prefix frontend ci
```

The example environment contains local-only credentials. Replace them before using
any shared or production environment, and never commit `.env`.

Start the API:

```bash
.venv/bin/uvicorn backend.app.main:app --reload
```

Start the frontend separately:

```bash
npm --prefix frontend run dev
```

Verify the API:

```bash
curl --fail http://localhost:8000/api/v1/health/live
curl --fail http://localhost:8000/api/v1/health/ready
```

## Docker development

```bash
cp .env.example .env
docker compose config --quiet
docker compose up --build
```

All published ports bind to localhost. Stop services with `docker compose down`.
Use `docker compose down --volumes` only when intentionally deleting local database
and cache data.
