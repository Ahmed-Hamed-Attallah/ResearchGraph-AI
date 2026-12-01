"""Liveness and readiness probes (root-level, for platform health checks)."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Request, Response

from api.dependencies import HealthServiceDep, SettingsDep
from api.schemas import ComponentStatus, HealthDetailResponse, LivenessResponse
from src.core.exceptions import NotFoundError

router = APIRouter(tags=["health"])


@router.get("/health", response_model=LivenessResponse)
async def liveness() -> LivenessResponse:
    """Process is up. No dependency checks (safe for aggressive probing)."""
    return LivenessResponse(status="ok")


@router.get("/health/detail", response_model=HealthDetailResponse)
async def readiness(
    request: Request,
    response: Response,
    settings: SettingsDep,
    health: HealthServiceDep,
) -> HealthDetailResponse:
    if not settings.monitoring.detailed_health_check_enabled:
        raise NotFoundError("Detailed health checks are disabled.")
    report = await health.run()
    response.status_code = 503 if report.status == "unavailable" else 200
    started_at: datetime | None = getattr(request.app.state, "started_at", None)
    uptime = (datetime.now(timezone.utc) - started_at).total_seconds() if started_at else None
    return HealthDetailResponse(
        status=report.status,
        app_name=settings.app.app_name,
        app_version=settings.app.app_version,
        environment=settings.app.app_env.value,
        uptime_seconds=uptime,
        components=[
            ComponentStatus(name=c.name, status=c.status, critical=c.critical, latency_ms=c.latency_ms, error=c.error)
            for c in report.components
        ],
    )