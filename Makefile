.PHONY: install test lint format-check typecheck frontend-check docker-check

install:
	python3 -m venv .venv
	.venv/bin/python -m pip install -e '.[dev]'
	npm --prefix frontend ci

test:
	.venv/bin/pytest backend/tests --cov=backend.app --cov-report=term-missing

lint:
	.venv/bin/ruff check .
	npm --prefix frontend run lint

format-check:
	.venv/bin/ruff format --check .

typecheck:
	.venv/bin/mypy backend
	npm --prefix frontend run typecheck

frontend-check:
	npm --prefix frontend run test
	npm --prefix frontend run build

docker-check:
	docker compose config --quiet
