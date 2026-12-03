"""Application lifespan: startup/shutdown orchestration.

Graph startup policy:
- development: start degraded if Neo4j is unreachable (warning + 503 on
  /health/detail) so the API works before the database is up.
- production: fail fast; the platform's restart policy handles recovery.
Later resources register cleanup on `app.state.exit_stack` and probes on
`app.state.health_service`.
"""

from __future__ import annotations

from contextlib import AsyncExitStack, asynccontextmanager
from datetime import datetime, timezone
from typing import AsyncIterator

import anyio
import structlog
from fastapi import FastAPI

from src.config.settings import Settings
from src.core.logging import configure_logging
from src.embeddings.vector_index import ensure_chunk_vector_index
from src.graph.client import Neo4jClient
from src.graph.migrations import run_migrations

STARTUP_CONNECT_TIMEOUT = 5.0


async def _initialize_graph(app: FastAPI, settings: Settings, log: structlog.stdlib.BoundLogger) -> None:
    client = Neo4jClient(
        settings.neo4j,
        max_concurrency=settings.concurrency.max_concurrent_neo4j_requests,
    )
    app.state.neo4j = client
    app.state.exit_stack.push_async_callback(client.close)

    async def probe() -> None:
        await app.state.neo4j.ping()

    app.state.health_service.register("neo4j", probe, critical=True)

    try:
        with anyio.fail_after(STARTUP_CONNECT_TIMEOUT):
            await client.verify_connectivity()
        applied = await run_migrations(client)
        created = await ensure_chunk_vector_index(client, settings.embedding.dimension)
        app.state.graph_ready = True
        log.info("graph_ready", migrations_applied=len(applied), vector_index_created=created)
    except Exception as exc:
        app.state.graph_ready = False
        detail = f"{type(exc).__name__}: {exc}"[:200]
        if settings.is_production:
            log.error("graph_startup_failed", error=detail)
            raise
        log.warning(
            "graph_unavailable_development",
            error=detail,
            hint="Start Neo4j and restart the API; /health/detail reports readiness.",
        )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings: Settings = app.state.settings
    configure_logging(settings)
    settings.ensure_runtime_directories()
    log = structlog.get_logger("src.lifecycle")

    app.state.neo4j = None
    app.state.graph_ready = False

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
        await _initialize_graph(app, settings, log)
        try:
            yield
        finally:
            uptime = (datetime.now(timezone.utc) - app.state.started_at).total_seconds()
            log.info("shutdown", uptime_seconds=round(uptime, 3))
    app.state.exit_stack = None