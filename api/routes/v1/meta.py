"""Public service metadata for frontend bootstrap (non-secret config only)."""

from __future__ import annotations

from fastapi import APIRouter

from api.dependencies import SettingsDep
from api.schemas import MetaResponse
from src.config.constants import DEFAULT_LANGUAGE, SUPPORTED_LANGUAGES

router = APIRouter(tags=["meta"])


@router.get("/meta", response_model=MetaResponse)
async def service_meta(settings: SettingsDep) -> MetaResponse:
    return MetaResponse(
        name=settings.app.app_name,
        version=settings.app.app_version,
        environment=settings.app.app_env.value,
        api_v1_prefix=settings.app.api_v1_prefix,
        default_language=DEFAULT_LANGUAGE,
        languages=sorted(SUPPORTED_LANGUAGES),
        features=settings.features.model_dump(),
    )