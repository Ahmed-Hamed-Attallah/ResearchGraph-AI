"""FastAPI dependency providers. State is owned by the app factory/lifespan."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from src.config.settings import Settings
from src.services.health import HealthService


def get_app_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def get_health_service(request: Request) -> HealthService:
    service: HealthService = request.app.state.health_service
    return service


SettingsDep = Annotated[Settings, Depends(get_app_settings)]
HealthServiceDep = Annotated[HealthService, Depends(get_health_service)]