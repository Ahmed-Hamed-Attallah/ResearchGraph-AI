"""Typed response contracts for the API layer (OpenAPI-visible)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class LivenessResponse(BaseModel):
    status: Literal["ok"]


class ComponentStatus(BaseModel):
    name: str
    status: Literal["ok", "error"]
    critical: bool
    latency_ms: float
    error: str | None = None


class HealthDetailResponse(BaseModel):
    status: Literal["ok", "degraded", "unavailable"]
    app_name: str
    app_version: str
    environment: str
    uptime_seconds: float | None = None
    components: list[ComponentStatus]


class MetaResponse(BaseModel):
    name: str
    version: str
    environment: str
    api_v1_prefix: str
    default_language: str
    languages: list[str]
    features: dict[str, bool]