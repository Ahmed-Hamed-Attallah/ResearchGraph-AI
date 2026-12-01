"""Authentication, CORS, and request-security configuration."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator

from src.config.environments import EnvSettings, StrList

_ORIGIN_RE = re.compile(r"^https?://[^\s/]+$")


class SecuritySettings(EnvSettings):
    secret_key: SecretStr = SecretStr("CHANGE_ME_GENERATE_A_SECURE_SECRET")
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    access_token_expire_minutes: int = Field(default=30, ge=1, le=10_080)
    refresh_token_expire_days: int = Field(default=7, ge=1, le=90)
    password_min_length: int = Field(default=8, ge=8, le=128)
    password_hash_algorithm: Literal["bcrypt", "argon2"] = "bcrypt"

    cors_allowed_origins: StrList = Field(
        default_factory=lambda: ["http://localhost:5173", "http://localhost:3000"]
    )
    cors_allow_credentials: bool = True

    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = Field(default=60, ge=1, le=10_000)
    max_request_body_size_mb: int = Field(default=10, ge=1, le=200)

    @field_validator("cors_allowed_origins")
    @classmethod
    def _valid_origins(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for origin in value:
            origin = origin.rstrip("/")
            if origin != "*" and not _ORIGIN_RE.match(origin):
                raise ValueError(f"invalid CORS origin {origin!r}: expected scheme://host[:port] without path")
            cleaned.append(origin)
        return cleaned

    @model_validator(mode="after")
    def _no_wildcard_with_credentials(self) -> "SecuritySettings":
        if self.cors_allow_credentials and "*" in self.cors_allowed_origins:
            raise ValueError("CORS wildcard '*' is not allowed with CORS_ALLOW_CREDENTIALS=true")
        return self