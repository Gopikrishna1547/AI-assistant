# Project Scaffold

## Objective

Establish production-oriented engineering foundations without implementing Excel,
AI, authentication, retrieval, persistence, or workbook features.

## Included

- A typed FastAPI application factory and versioned health API.
- Validated environment configuration, restrictive CORS, request IDs, and sanitized
  unexpected-error responses.
- A tested Next.js application shell that clearly reports the current product status.
- Python and Node.js dependency and quality-tool configuration.
- Docker foundations for the applications, PostgreSQL with pgvector, and Redis.
- GitHub Actions checks and professional project documentation.

## Explicitly excluded

- Formula generation, explanation, parsing, debugging, or optimization.
- Workbook upload, parsing, analysis, auditing, editing, or recalculation.
- Authentication, authorization, database models, and migrations.
- LLM calls, embeddings, knowledge ingestion, RAG, and citations.
- Background jobs and fake implementations of later services.

## API contracts

`GET /api/v1/health/live` returns the application name, version, and `ok` status.
`GET /api/v1/health/ready` returns only `{"status": "ready"}` while the application
has no external runtime dependencies. Responses include `X-Request-ID`.

## Security review

This phase introduces no file or formula execution paths. Configuration rejects
wildcard origins, errors are sanitized, example credentials are explicitly local,
and container restrictions reduce accidental privilege. Database and Redis are not
connected to application code and are not evidence of implemented persistence.

## Validation

The authoritative commands and requirements are documented in `TESTING.md`. A phase
report must record the exact results, including any check that could not run.

## Known limitations

- Health readiness does not check PostgreSQL or Redis because no clients exist yet.
- The frontend is a status page, not a chat interface.
- Infrastructure settings are development foundations, not production deployment
  manifests.
