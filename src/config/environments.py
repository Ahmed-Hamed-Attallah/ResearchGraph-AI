"""Environment primitives shared by all settings modules.

Contains the Environment enum, the BaseSettings base class (single .env
contract), reusable field types, and deployment-detection settings.
"""

from __future__ import annotations

from typing import Annotated, Any

from pydantic import BeforeValidator, SecretStr
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from src.config.constants import CaseInsensitiveStrEnum


class Environment(CaseInsensitiveStrEnum):
    DEVELOPMENT = "development"
    TESTING = "testing"
    STAGING = "staging"
    PRODUCTION = "production"


def _blank_to_none(value: Any) -> Any:
    """Treat empty env strings (e.g. GROQ_API_KEY=) as unset."""
    if isinstance(value, str) and not value.strip():
        return None
    return value


def _split_csv(value: Any) -> Any:
    """Accept comma-separated env strings or an already-parsed list."""
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return value


blank_to_none = BeforeValidator(_blank_to_none)

OptionalStr = Annotated[str | None, blank_to_none]
OptionalSecret = Annotated[SecretStr | None, blank_to_none]
# NoDecode disables pydantic-settings' JSON parsing so "a,b,c" reaches the validator.
StrList = Annotated[list[str], NoDecode, BeforeValidator(_split_csv)]


class EnvSettings(BaseSettings):
    """Base for every settings section: one .env file, ignore unknown keys."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        validate_default=True,
        frozen=True,
    )


class DeploymentSettings(EnvSettings):
    """Deployment-target detection (DOCKER_ENV, RENDER_ENV, ...)."""

    docker_env: bool = False
    render_env: bool = False
    production_frontend_url: OptionalStr = None

    @property
    def is_containerized(self) -> bool:
        return self.docker_env or self.render_env