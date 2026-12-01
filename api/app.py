"""Application factory.

Middleware order (outermost -> innermost): CORS -> RequestContext ->
BodySizeLimit -> FastAPI exception handling -> routes. Pure-ASGI middleware
keeps SSE streaming and cancellation intact.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.errors import register_exception_handlers
from api.middleware.body_limit import BodySizeLimitMiddleware
from api.middleware.request_context import RequestContextMiddleware
from api.routes.health import router as health_router
from api.routes.v1.router import router as v1_router
from src.config import get_settings
from src.config.constants import REQUEST_ID_HEADER
from src.config.settings import Settings
from src.core.lifecycle import lifespan
from src.services.health import HealthService


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings if settings is not None else get_settings()
    docs_enabled = not settings.is_production

    app = FastAPI(
        title=settings.app.app_name,
        version=settings.app.app_version,
        lifespan=lifespan,
        docs_url="/docs" if docs_enabled else None,
        redoc_url="/redoc" if docs_enabled else None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )

    app.state.settings = settings
    app.state.health_service = HealthService()
    app.state.started_at = None
    app.state.exit_stack = None

    register_exception_handlers(app)

    app.add_middleware(
        BodySizeLimitMiddleware,
        max_bytes=settings.security.max_request_body_size_mb * 1024 * 1024,
    )
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.effective_cors_origins,
        allow_credentials=settings.security.cors_allow_credentials,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", REQUEST_ID_HEADER],
        expose_headers=[REQUEST_ID_HEADER],
        max_age=600,
    )

    if settings.monitoring.health_check_enabled:
        app.include_router(health_router)
    app.include_router(v1_router, prefix=settings.app.api_v1_prefix)
    return app