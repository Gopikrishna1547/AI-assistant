"""Formula optimization API contracts and confidentiality tests."""

import logging

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient, Response


async def post(app: FastAPI, payload: object) -> Response:
    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://test",
    ) as client:
        return await client.post("/api/v1/formulas/optimize", json=payload)


class ExplodingOptimizer:
    def optimize(self, formula: str, target: object) -> None:
        raise RuntimeError(f"Unexpected optimization failure for {formula} and {target}")


@pytest.mark.anyio
async def test_optimize_contract_and_default_profile(app: FastAPI) -> None:
    response = await post(app, {"formula": "=SUM(A:A)"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"]
    body = response.json()
    assert body["target_version"] == "microsoft_365"
    assert body["original_formula"] == "=SUM(A:A)"
    assert body["optimized_formula"] is None
    assert body["changed"] is False
    assert body["issues"][0]["code"] == "full_column_reference"
    assert body["requires_workbook_context"] is True


@pytest.mark.anyio
async def test_repeated_expression_returns_let_rewrite(app: FastAPI) -> None:
    response = await post(app, {"formula": "=SUM(A1:A10)+SUM(A1:A10)"})
    assert response.status_code == 200
    assert response.json()["optimized_formula"] == (
        "=LET(optValue1,SUM(A1:A10),optValue1+optValue1)"
    )


@pytest.mark.anyio
async def test_endpoint_is_registered_in_openapi_and_request_is_strict(app: FastAPI) -> None:
    assert "/api/v1/formulas/optimize" in app.openapi()["paths"]

    response = await post(app, {"formula": "=SUM(A1:A10)", "unexpected": True})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "request_validation_error"
    assert response.json()["error"]["details"]["issues"][0]["location"] == ("body.unexpected")


@pytest.mark.anyio
async def test_parser_and_request_failures_keep_sanitized_contract(app: FastAPI) -> None:
    syntax = await post(app, {"formula": "=SUM("})
    assert syntax.status_code == 422
    assert syntax.json()["error"]["code"] == "formula_syntax_error"

    marker = "PRIVATE_OPTIMIZATION_PROFILE_MARKER"
    invalid = await post(app, {"formula": "=SUM(A1)", "target_version": marker})
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "request_validation_error"
    assert marker not in invalid.text


@pytest.mark.anyio
async def test_unexpected_error_does_not_expose_formula(
    app: FastAPI, caplog: pytest.LogCaptureFixture
) -> None:
    marker = "PRIVATE_OPTIMIZATION_FORMULA_MARKER"
    app.state.formula_optimizer = ExplodingOptimizer()
    with caplog.at_level(logging.DEBUG):
        response = await post(app, {"formula": f'="{marker}"'})
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert marker not in response.text
    assert marker not in caplog.text
