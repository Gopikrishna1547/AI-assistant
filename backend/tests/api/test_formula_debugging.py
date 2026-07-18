"""Formula debugging API contracts and confidentiality tests."""

import logging

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient, Response


async def post(app: FastAPI, payload: object) -> Response:
    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://test",
    ) as client:
        return await client.post("/api/v1/formulas/debug", json=payload)


class ExplodingDebugger:
    def debug(self, formula: str, target: object) -> None:
        raise RuntimeError(f"Unexpected debug failure for {formula} and {target}")


@pytest.mark.anyio
async def test_debug_contract_and_default_profile(app: FastAPI) -> None:
    response = await post(app, {"formula": "=A1/B1"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"]
    body = response.json()
    assert body["target_version"] == "microsoft_365"
    assert body["has_confirmed_issues"] is False
    assert body["requires_workbook_context"] is True
    assert body["diagnostics"][0]["code"] == "possible_division_by_zero"
    assert body["diagnostics"][0]["corrected_formula"] is None


@pytest.mark.anyio
async def test_parser_failure_is_a_debug_result_not_transport_error(app: FastAPI) -> None:
    response = await post(app, {"formula": "=SUM("})
    assert response.status_code == 200
    assert response.json()["diagnostics"][0]["category"] == "syntax"
    assert response.json()["has_confirmed_issues"] is True


@pytest.mark.anyio
async def test_selected_version_drives_compatibility_diagnostics(app: FastAPI) -> None:
    response = await post(
        app, {"formula": "=XLOOKUP(A1,B1:B10,C1:C10)", "target_version": "excel_2016"}
    )
    assert response.status_code == 200
    assert response.json()["diagnostics"][0]["code"] == "function_not_available"


@pytest.mark.anyio
async def test_request_and_unexpected_errors_do_not_expose_formula(
    app: FastAPI, caplog: pytest.LogCaptureFixture
) -> None:
    marker = "PRIVATE_DEBUG_PROFILE_MARKER"
    invalid = await post(app, {"formula": "=SUM(A1)", "target_version": marker})
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "request_validation_error"
    assert marker not in invalid.text

    formula_marker = "PRIVATE_DEBUG_FORMULA_MARKER"
    app.state.formula_debugger = ExplodingDebugger()
    with caplog.at_level(logging.DEBUG):
        failed = await post(app, {"formula": f'="{formula_marker}"'})
    assert failed.status_code == 500
    assert failed.json()["error"]["code"] == "internal_error"
    assert formula_marker not in failed.text
    assert formula_marker not in caplog.text
