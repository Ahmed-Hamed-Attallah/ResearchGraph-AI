"""Application lifespan: startup/shutdown orchestration.

Resources acquired later (Neo4j driver in M3, worker handles, ...) register
their cleanup on `app.state.exit_stack` and their probes on
`app.state.health_service` -- no edits to this module required.
"""

from __future__ import annotations

from contextlib import AsyncExitStack, asynccontextmanager
from datetime import datetime, timezone
from typing import AsyncIterator

import structlog
from fastapi import FastAPI

from src.config.settings import Settings
from src.core.logging import configure_logging


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings: Settings = app.state.settings
    configure_logging(settings)
    settings.ensure_runtime_directories()
    log = structlog.get_logger("src.lifecycle")

    async with AsyncExitStack() as stack:
        app.state.exit_stack = stack
        app.state.started_at = datetime.now(timezone.utc)
        log.info(
            "startup",
            app_name=settings.app.app_name,
            app_version=settings.app.app_version,
            environment=settings.app.app_env.value,
            host=settings.app.host,
            port=settings.app.port,
            llm_provider=settings.llm.provider.value,
            embedding_model=settings.embedding.model,
        )
        try:
            yield
        finally:
            uptime = (datetime.now(timezone.utc) - app.state.started_at).total_seconds()
            log.info("shutdown", uptime_seconds=round(uptime, 3))
    app.state.exit_stack = None