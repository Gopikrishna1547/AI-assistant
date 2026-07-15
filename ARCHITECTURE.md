# System Architecture

## Current phase

Phase 1 is a modular monorepo scaffold. It contains an HTTP API, a web application,
validated configuration, automated checks, and local infrastructure definitions. It
does not contain Excel, AI, authentication, persistence, or retrieval functionality.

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

The health endpoints contain no dependency checks because database and cache clients
do not yet exist. Readiness will be extended only when real dependencies are added.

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
- Uploaded files are untrusted and must pass a security gateway before parsing.
- Workbook inspection is read-only; original files are never modified.
- Macros, external links, and unrestricted formulas are never executed.
- Logs must not contain secrets or workbook contents.
- Expensive work moves to background jobs after a real job use case exists.
