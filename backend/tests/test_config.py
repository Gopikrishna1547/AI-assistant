"""Configuration validation tests."""

import pytest
from pydantic import ValidationError

from backend.app.core.config import Settings


def test_settings_parse_comma_separated_origins() -> None:
    settings = Settings(frontend_origins="https://one.example, https://two.example")
    assert settings.frontend_origins == ("https://one.example", "https://two.example")


@pytest.mark.parametrize("origin", ["*", "file:///tmp/app", "javascript:alert(1)"])
def test_settings_reject_unsafe_origin(origin: str) -> None:
    with pytest.raises(ValidationError):
        Settings(frontend_origins=(origin,))


def test_settings_reject_blank_app_name() -> None:
    with pytest.raises(ValidationError):
        Settings(app_name="   ")
