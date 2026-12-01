"""Persistence configuration: Neo4j, in-process cache, optional Redis."""

from __future__ import annotations

from urllib.parse import urlparse

from pydantic import Field, SecretStr, field_validator, model_validator

from src.config.constants import NEO4J_URI_SCHEMES, TLS_URI_SCHEMES
from src.config.environments import EnvSettings


class Neo4jSettings(EnvSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "NEO4J_"}

    uri: str = "bolt://localhost:7687"
    username: str = "neo4j"
    password: SecretStr = SecretStr("CHANGE_ME")
    database: str = "neo4j"

    max_connection_pool_size: int = Field(default=20, ge=1, le=100)
    connection_timeout: float = Field(default=15.0, gt=0, le=120)
    max_transaction_retry_time: float = Field(default=15.0, gt=0, le=120)
    transaction_timeout: float = Field(default=30.0, gt=0, le=300)
    encrypted: bool = False

    @field_validator("uri")
    @classmethod
    def _valid_scheme(cls, value: str) -> str:
        scheme = urlparse(value).scheme.lower()
        if scheme not in NEO4J_URI_SCHEMES:
            raise ValueError(f"unsupported Neo4j URI scheme {scheme!r}; expected one of {sorted(NEO4J_URI_SCHEMES)}")
        return value

    @property
    def uses_tls_scheme(self) -> bool:
        return urlparse(self.uri).scheme.lower() in TLS_URI_SCHEMES

    @property
    def driver_encrypted(self) -> bool | None:
        """Value for the driver's `encrypted` kwarg.

        Returns None for '+s' schemes (e.g. AuraDB's neo4j+s://) because the
        driver forbids combining them with an explicit encrypted flag.
        """
        return None if self.uses_tls_scheme else self.encrypted


class CacheSettings(EnvSettings):
    """Bounded in-process cache (MVP). Redis is optional and future-facing."""

    model_config = EnvSettings.model_config | {"env_prefix": "CACHE_"}

    enabled: bool = True
    ttl: int = Field(default=300, ge=1, le=86_400)
    max_size: int = Field(default=1000, ge=1, le=1_000_000)


class RedisSettings(EnvSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "REDIS_"}

    enabled: bool = False
    url: str = "redis://localhost:6379/0"

    @model_validator(mode="after")
    def _check_url(self) -> "RedisSettings":
        if self.enabled and not self.url.startswith(("redis://", "rediss://")):
            raise ValueError("REDIS_URL must start with redis:// or rediss:// when Redis is enabled")
        return self