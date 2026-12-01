"""Logging configuration (LOG_* variables)."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import field_validator

from src.config.constants import LogFormat
from src.config.environments import EnvSettings


class LoggingSettings(EnvSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "LOG_"}

    level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    format: LogFormat = LogFormat.CONSOLE
    file_path: Path = Path("logs/application.log")
    rotation: str = "10 MB"
    retention: str = "7 days"

    @field_validator("level", mode="before")
    @classmethod
    def _upper(cls, value: object) -> object:
        return value.upper() if isinstance(value, str) else value

    @field_validator("rotation", "retention")
    @classmethod
    def _not_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be empty (e.g. '10 MB', '7 days')")
        return value