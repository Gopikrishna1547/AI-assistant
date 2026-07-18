"""Formula generation API contracts and confidentiality tests."""

import logging

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient, Response


async def post(app: FastAPI, payload: object) -> Response:
    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://test",
    ) as client:
        return await client.post("/api/v1/formulas/generate", json=payload)


@pytest.mark.anyio
async def test_generate_lookup_contract(app: FastAPI) -> None:
    response = await post(
        app,
        {
            "intent": "lookup",
            "target_version": "excel_2019",
            "lookup_value": "A2",
            "lookup_range": "B2:B100",
            "return_range": "C2:C100",
        },
    )
    assert response.status_code == 200
    assert response.headers["X-Request-ID"]
    body = response.json()
    assert body["primary"]["formula"].startswith("=XLOOKUP(")
    assert body["primary"]["explanation"]["analysis"]["compatible"] is False
    assert body["backward_compatible"]["formula"].startswith("=IFERROR(INDEX(")
    assert body["backward_compatible"]["explanation"]["analysis"]["compatible"] is True
    assert body["reusable"]["formula"].startswith("=LET(")


@pytest.mark.anyio
async def test_generate_top_n_defaults(app: FastAPI) -> None:
    response = await post(
        app,
        {"intent": "top_n", "data_range": "A2:D100", "sort_range": "D2:D100"},
    )
    assert response.status_code == 200
    assert response.json()["primary"]["formula"].endswith(",5)")
    assert response.json()["target_version"] == "microsoft_365"


@pytest.mark.anyio
async def test_missing_or_non_reference_input_is_safely_rejected(app: FastAPI) -> None:
    missing = await post(app, {"intent": "unique_values"})
    assert missing.status_code == 422
    assert missing.json()["error"]["code"] == "formula_generation_error"

    marker = "PRIVATE_GENERATION_MARKER"
    unsafe = await post(app, {"intent": "unique_values", "data_range": f'SUM("{marker}")'})
    assert unsafe.status_code == 422
    assert unsafe.json()["error"]["code"] == "formula_generation_error"
    assert marker not in unsafe.text


@pytest.mark.anyio
async def test_request_validation_does_not_echo_input(
    app: FastAPI, caplog: pytest.LogCaptureFixture
) -> None:
    marker = "PRIVATE_GENERATION_PROFILE_MARKER"
    with caplog.at_level(logging.DEBUG):
        response = await post(
            app,
            {"intent": "unique_values", "data_range": "A1:A2", "target_version": marker},
        )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "request_validation_error"
    assert marker not in response.text
    assert marker not in caplog.text
