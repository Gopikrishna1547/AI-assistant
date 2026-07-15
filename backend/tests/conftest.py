"""Shared backend test fixtures."""

import pytest
from fastapi import FastAPI

from backend.app.core.config import Settings
from backend.app.main import create_app


@pytest.fixture
def app() -> FastAPI:
    """Return an isolated application with deterministic configuration."""
    settings = Settings(app_env="test", app_name="Test Excel Assistant", app_version="test")
    return create_app(settings)


@pytest.fixture
def anyio_backend() -> str:
    """Run asynchronous API tests on the standard-library event loop."""
    return "asyncio"
