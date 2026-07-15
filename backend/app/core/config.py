"""Validated application configuration."""

from functools import lru_cache
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables or a local `.env` file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: Literal["development", "test", "staging", "production"] = "development"
    app_name: str = "Advanced AI Excel Expert Assistant"
    app_version: str = "0.1.0"
    frontend_origins: tuple[str, ...] = ("http://localhost:3000",)

    @field_validator("app_name", "app_version")
    @classmethod
    def reject_blank_values(cls, value: str) -> str:
        """Reject empty identifiers that would make diagnostics ambiguous."""
        normalized = value.strip()
        if not normalized:
            raise ValueError("must not be blank")
        return normalized

    @field_validator("frontend_origins", mode="before")
    @classmethod
    def parse_origins(cls, value: object) -> object:
        """Accept a comma-separated environment value without permitting wildcards."""
        if isinstance(value, str):
            value = tuple(origin.strip() for origin in value.split(",") if origin.strip())
        return value

    @field_validator("frontend_origins")
    @classmethod
    def reject_unsafe_origins(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if not value:
            raise ValueError("must contain at least one origin")
        if "*" in value:
            raise ValueError("wildcard origins are not allowed")
        if any(not origin.startswith(("http://", "https://")) for origin in value):
            raise ValueError("origins must use http or https")
        return value


@lru_cache
def get_settings() -> Settings:
    """Return one validated settings instance per process."""
    return Settings()
