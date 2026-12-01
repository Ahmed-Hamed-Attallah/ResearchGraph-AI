"""Orchestration, concurrency, queue, streaming, and worker settings."""

from __future__ import annotations

from pydantic import Field, model_validator

from src.config.environments import EnvSettings


class ConcurrencySettings(EnvSettings):
    """Separate admission limits per resource class (async != unlimited)."""

    max_concurrent_requests: int = Field(default=10, ge=1, le=1000)
    max_concurrent_requests_per_user: int = Field(default=2, ge=1, le=100)
    max_concurrent_neo4j_requests: int = Field(default=10, ge=1, le=500)
    max_concurrent_embedding_requests: int = Field(default=2, ge=1, le=64)
    max_concurrent_llm_requests: int = Field(default=3, ge=1, le=100)
    max_concurrent_external_requests: int = Field(default=5, ge=1, le=100)

    request_timeout: float = Field(default=60.0, gt=0, le=600)
    request_queue_max_size: int = Field(default=100, ge=1, le=10_000)
    request_cancellation_enabled: bool = True
    request_streaming_enabled: bool = True


class QueueSettings(EnvSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "QUEUE_"}

    enabled: bool = True
    worker_count: int = Field(default=1, ge=1, le=8)
    max_retries: int = Field(default=3, ge=0, le=10)


class StreamingSettings(EnvSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "STREAMING_"}

    enabled: bool = True
    heartbeat_interval: float = Field(default=15.0, ge=1, le=60)
    timeout: float = Field(default=120.0, ge=5, le=3600)

    @model_validator(mode="after")
    def _heartbeat_below_timeout(self) -> "StreamingSettings":
        if self.heartbeat_interval >= self.timeout:
            raise ValueError("STREAMING_HEARTBEAT_INTERVAL must be smaller than STREAMING_TIMEOUT")
        return self


class WorkerSettings(EnvSettings):
    """Durable background worker (Neo4j-backed job records)."""

    model_config = EnvSettings.model_config | {"env_prefix": "WORKER_"}

    enabled: bool = Field(default=True, validation_alias="WORKERS_ENABLED")
    poll_interval: float = Field(default=5.0, ge=1, le=300)
    job_timeout: float = Field(default=600.0, ge=10, le=7200)
    max_retries: int = Field(default=3, ge=0, le=10)