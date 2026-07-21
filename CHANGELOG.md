# Changelog

All notable changes to this project will be documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and releases will use
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- FastAPI application foundation with liveness and readiness endpoints.
- Next.js project-status application shell.
- Typed environment configuration and structured API error handling.
- Backend and frontend test, lint, type-check, and build configuration.
- Docker Compose and GitHub Actions foundations.
- Architecture, setup, testing, security, and feature documentation.
- Dependency-free Excel formula lexer and bounded Pratt parser with typed AST nodes.
- `POST /api/v1/formulas/parse` with structured validation and parser errors.
- Formula length, token, nesting, and argument-count security limits.
- Immutable 50-function semantic catalog with declarative argument validation.
- Formula compatibility, dynamic-array, volatility, and inert-reference findings.
- `POST /api/v1/formulas/analyze` with four advisory Excel compatibility profiles.
- Deterministic formula summaries and typed source-ordered explanation steps.
- `POST /api/v1/formulas/explain` with embedded semantic-analysis context.
- Conservative formula diagnostics with confirmed and workbook-context risk labels.
- `POST /api/v1/formulas/debug` with structured root-cause and prevention guidance.
- Closed-catalog deterministic generation for five formula intents with safe reference inputs.
- `POST /api/v1/formulas/generate` with explained primary, legacy, and reusable solutions.
- Formula-local performance and maintainability detection with conservative `LET` extraction.
- `POST /api/v1/formulas/optimize` with benefits, trade-offs, and workbook-context labels.
