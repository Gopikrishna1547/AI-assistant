"""Formula analysis API contracts and confidentiality tests."""

import logging

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient, Response

from backend.app.services.formula_analysis.models import (
    ExcelCompatibilityProfile,
    FormulaAnalysisResult,
)
from backend.app.services.formula_parser.ast import FormulaParseResult
from backend.app.services.formula_parser.service import FormulaParserService


async def post(app: FastAPI, payload: object) -> Response:
    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://test",
    ) as client:
        return await client.post("/api/v1/formulas/analyze", json=payload)


class CountingParserService(FormulaParserService):
    def __init__(self) -> None:
        super().__init__()
        self.calls = 0

    def parse(self, formula: str) -> FormulaParseResult:
        self.calls += 1
        return super().parse(formula)


class ExplodingAnalyzer:
    def analyze(
        self, parsed: FormulaParseResult, target: ExcelCompatibilityProfile
    ) -> FormulaAnalysisResult:
        raise RuntimeError(f"Unexpected analysis failure for {parsed.formula} on {target}")


@pytest.mark.anyio
async def test_analysis_contract_request_id_and_parse_once(app: FastAPI) -> None:
    parser = CountingParserService()
    app.state.formula_parser = parser
    response = await post(
        app,
        {"formula": "=XLOOKUP(A1,B1:B3,C1:C3)", "target_version": "excel_2019"},
    )
    assert response.status_code == 200
    assert response.headers["X-Request-ID"]
    assert parser.calls == 1
    body = response.json()
    assert body["compatible"] is False
    assert body["functions"][0]["normalized_name"] == "XLOOKUP"
    assert body["findings"][0]["code"] == "function_not_available"


@pytest.mark.anyio
async def test_target_defaults_to_microsoft_365(app: FastAPI) -> None:
    response = await post(app, {"formula": "=TAKE(A1:A10,5)"})
    assert response.status_code == 200
    assert response.json()["target_version"] == "microsoft_365"
    assert response.json()["compatible"] is True


@pytest.mark.anyio
async def test_invalid_profile_returns_sanitized_request_error(app: FastAPI) -> None:
    marker = "PRIVATE_PROFILE_MARKER"
    response = await post(app, {"formula": "=SUM(A1)", "target_version": marker})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "request_validation_error"
    assert marker not in response.text


@pytest.mark.anyio
async def test_parser_errors_are_reused(app: FastAPI) -> None:
    response = await post(app, {"formula": "=SUM("})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "formula_syntax_error"


@pytest.mark.anyio
async def test_external_reference_is_inert(app: FastAPI) -> None:
    response = await post(app, {"formula": "=[Budget.xlsx]Plan!A1"})
    assert response.status_code == 200
    assert response.json()["findings"][0]["code"] == "external_reference_inert"


@pytest.mark.anyio
async def test_unexpected_error_does_not_log_or_echo_formula(
    app: FastAPI, caplog: pytest.LogCaptureFixture
) -> None:
    marker = "PRIVATE_ANALYSIS_FORMULA_MARKER"
    app.state.formula_analyzer = ExplodingAnalyzer()
    with caplog.at_level(logging.DEBUG):
        response = await post(app, {"formula": f'="{marker}"'})
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert marker not in response.text
    assert marker not in caplog.text
