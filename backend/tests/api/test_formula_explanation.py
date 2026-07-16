"""Formula explanation API contracts and confidentiality tests."""

import logging

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient, Response

from backend.app.services.formula_analysis.analyzer import FormulaAnalyzer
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
        return await client.post("/api/v1/formulas/explain", json=payload)


class CountingParserService(FormulaParserService):
    def __init__(self) -> None:
        super().__init__()
        self.calls = 0

    def parse(self, formula: str) -> FormulaParseResult:
        self.calls += 1
        return super().parse(formula)


class CountingAnalyzer(FormulaAnalyzer):
    def __init__(self) -> None:
        super().__init__()
        self.calls = 0

    def analyze(
        self, parsed: FormulaParseResult, target: ExcelCompatibilityProfile
    ) -> FormulaAnalysisResult:
        self.calls += 1
        return super().analyze(parsed, target)


class ExplodingExplainer:
    def explain(self, parsed: FormulaParseResult, analysis: FormulaAnalysisResult) -> None:
        raise RuntimeError(f"Unexpected explanation failure for {parsed.formula} and {analysis}")


@pytest.mark.anyio
async def test_explanation_contract_parses_and_analyzes_once(app: FastAPI) -> None:
    parser = CountingParserService()
    analyzer = CountingAnalyzer()
    app.state.formula_parser = parser
    app.state.formula_analyzer = analyzer
    response = await post(
        app,
        {"formula": "=XLOOKUP(A1,B1:B3,C1:C3)", "target_version": "excel_2019"},
    )
    assert response.status_code == 200
    assert response.headers["X-Request-ID"]
    assert parser.calls == analyzer.calls == 1
    body = response.json()
    assert body["summary"] == "Formula calls XLOOKUP with 3 arguments."
    assert body["steps"][0]["kind"] == "function"
    assert body["analysis"]["compatible"] is False
    assert body["analysis"]["findings"][0]["code"] == "function_not_available"


@pytest.mark.anyio
async def test_target_defaults_to_microsoft_365(app: FastAPI) -> None:
    response = await post(app, {"formula": "=TAKE(A1:A10,5)"})
    assert response.status_code == 200
    assert response.json()["analysis"]["target_version"] == "microsoft_365"


@pytest.mark.anyio
async def test_parser_and_request_errors_are_reused(app: FastAPI) -> None:
    parser_error = await post(app, {"formula": "=SUM("})
    assert parser_error.status_code == 422
    assert parser_error.json()["error"]["code"] == "formula_syntax_error"

    marker = "PRIVATE_PROFILE_MARKER"
    request_error = await post(app, {"formula": "=SUM(A1)", "target_version": marker})
    assert request_error.status_code == 422
    assert request_error.json()["error"]["code"] == "request_validation_error"
    assert marker not in request_error.text


@pytest.mark.anyio
async def test_external_reference_is_inert(app: FastAPI) -> None:
    response = await post(app, {"formula": "=[Budget.xlsx]Plan!A1"})
    assert response.status_code == 200
    assert "external and inert" in response.json()["steps"][0]["message"]
    assert response.json()["analysis"]["findings"][0]["code"] == "external_reference_inert"


@pytest.mark.anyio
async def test_unexpected_error_does_not_log_or_echo_formula(
    app: FastAPI, caplog: pytest.LogCaptureFixture
) -> None:
    marker = "PRIVATE_EXPLANATION_FORMULA_MARKER"
    app.state.formula_explainer = ExplodingExplainer()
    with caplog.at_level(logging.DEBUG):
        response = await post(app, {"formula": f'="{marker}"'})
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert marker not in response.text
    assert marker not in caplog.text
