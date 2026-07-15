"""Health endpoint contract tests."""

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient, Response


async def get(app: FastAPI, path: str) -> Response:
    """Issue an in-process HTTP request through the current HTTPX ASGI transport."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        return await client.get(path)


@pytest.mark.anyio
async def test_liveness_contract(app: FastAPI) -> None:
    response = await get(app, "/api/v1/health/live")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "Test Excel Assistant",
        "version": "test",
    }
    assert response.headers["X-Request-ID"]


@pytest.mark.anyio
async def test_readiness_contract_contains_no_configuration(app: FastAPI) -> None:
    response = await get(app, "/api/v1/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}
    assert "database" not in response.text.lower()
    assert "password" not in response.text.lower()


@pytest.mark.anyio
async def test_unknown_route_returns_not_found(app: FastAPI) -> None:
    response = await get(app, "/api/v1/not-present")
    assert response.status_code == 404
