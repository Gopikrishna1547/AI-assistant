"""Formula parsing API contracts and sanitized error tests."""

import logging

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient, Response

from backend.app.services.formula_parser.ast import FormulaParseResult
from backend.app.services.formula_parser.models import FormulaParserLimits
from backend.app.services.formula_parser.service import FormulaParserService


async def post(app: FastAPI, payload: object) -> Response:
    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://test",
    ) as client:
        return await client.post("/api/v1/formulas/parse", json=payload)


class ExplodingFormulaParserService:
    """Test double that simulates an exception containing sensitive input."""

    def parse(self, formula: str) -> FormulaParseResult:
        raise RuntimeError(f"Unexpected parser failure for {formula}")


@pytest.mark.anyio
async def test_parse_formula_contract_and_request_id(app: FastAPI) -> None:
    response = await post(app, {"formula": "=SUM(A1:A10)"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"]
    body = response.json()
    assert body["functions"] == ["SUM"]
    assert body["references"] == ["A1:A10"]
    assert body["ast"]["type"] == "function_call"


@pytest.mark.anyio
async def test_request_validation_error_is_sanitized(app: FastAPI) -> None:
    marker = "SENSITIVE_REQUEST_VALUE"
    response = await post(app, {"formula": [marker]})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "request_validation_error"
    assert response.json()["error"]["request_id"] == response.headers["X-Request-ID"]
    assert marker not in response.text


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("formula", "code"),
    [
        ("=SUM(", "formula_syntax_error"),
        ("=R1C1", "unsupported_notation"),
    ],
)
async def test_parser_error_categories(app: FastAPI, formula: str, code: str) -> None:
    response = await post(app, {"formula": formula})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == code
    assert response.json()["error"]["request_id"] == response.headers["X-Request-ID"]


@pytest.mark.anyio
async def test_formula_limit_error(app: FastAPI) -> None:
    app.state.formula_parser = FormulaParserService(FormulaParserLimits(max_formula_length=8))
    response = await post(app, {"formula": "=123456789"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "formula_limit_exceeded"


@pytest.mark.anyio
async def test_api_does_not_log_or_echo_malformed_formula(
    app: FastAPI, caplog: pytest.LogCaptureFixture
) -> None:
    marker = "PRIVATE_FORMULA_MARKER"
    with caplog.at_level(logging.DEBUG):
        response = await post(app, {"formula": f'="{marker}'})
    assert response.status_code == 422
    assert marker not in response.text
    assert marker not in caplog.text


@pytest.mark.anyio
async def test_unexpected_error_does_not_log_or_echo_formula(
    app: FastAPI, caplog: pytest.LogCaptureFixture
) -> None:
    marker = "PRIVATE_UNEXPECTED_FORMULA_MARKER"
    app.state.formula_parser = ExplodingFormulaParserService()
    with caplog.at_level(logging.DEBUG):
        response = await post(app, {"formula": f'="{marker}"'})
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert marker not in response.text
    assert marker not in caplog.text


@pytest.mark.anyio
async def test_external_reference_is_returned_as_inert_data(app: FastAPI) -> None:
    response = await post(app, {"formula": "=[Budget.xlsx]Plan!A1"})
    assert response.status_code == 200
    body = response.json()
    assert body["ast"]["reference_kind"] == "external"
    assert body["ast"]["external"] is True
    assert body["warnings"][0]["code"] == "external_reference_inert"
