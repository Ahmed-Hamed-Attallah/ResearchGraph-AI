"""Async Neo4j client wrapper.

Guarantees:
- Bounded concurrency (semaphore from MAX_CONCURRENT_NEO4J_REQUESTS, which
  config validation keeps <= the driver pool size).
- Wall-clock bound per operation (NEO4J_TRANSACTION_TIMEOUT) on top of the
  driver's own transient-error retries (NEO4J_MAX_TRANSACTION_RETRY_TIME).
- Driver exceptions mapped to domain exceptions; parameters are never logged.
- TLS via '+s' URI schemes (AuraDB) handled by Neo4jSettings.driver_encrypted.
"""

from __future__ import annotations

import asyncio
from typing import Any

import anyio
import neo4j
import structlog
from neo4j import AsyncDriver, AsyncGraphDatabase, AsyncTransaction

from src.config.database import Neo4jSettings
from src.core.exceptions import (
    AppError,
    ConflictError,
    ServiceUnavailableError,
    UpstreamTimeoutError,
)

_QUERY_LOG_LENGTH = 120


class Neo4jClient:
    def __init__(
        self,
        settings: Neo4jSettings,
        *,
        max_concurrency: int,
        driver: AsyncDriver | None = None,  # injection point for unit tests
    ) -> None:
        self._settings = settings
        self._semaphore = asyncio.Semaphore(max_concurrency)
        self._driver = driver if driver is not None else self._build_driver(settings)
        self._log = structlog.get_logger("src.graph.client")

    @staticmethod
    def _build_driver(settings: Neo4jSettings) -> AsyncDriver:
        kwargs: dict[str, Any] = {
            "auth": (settings.username, settings.password.get_secret_value()),
            "max_connection_pool_size": settings.max_connection_pool_size,
            "connection_timeout": settings.connection_timeout,
            "max_transaction_retry_time": settings.max_transaction_retry_time,
            "user_agent": "ResearchGraph-AI",
        }
        encrypted = settings.driver_encrypted
        if encrypted is not None:  # None for neo4j+s:// — the scheme owns TLS
            kwargs["encrypted"] = encrypted
        return AsyncGraphDatabase.driver(settings.uri, **kwargs)

    async def read(self, query: str, parameters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        return await self._execute(query, parameters, write=False)

    async def write(self, query: str, parameters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        return await self._execute(query, parameters, write=True)

    async def ping(self) -> None:
        """Health probe: bounded, cheap, no side effects."""
        await self.read("RETURN 1 AS ok")

    async def verify_connectivity(self) -> None:
        await self._driver.verify_connectivity()

    async def close(self) -> None:
        await self._driver.close()

    # ------------------------------------------------------------------ internal

    async def _execute(
        self, query: str, parameters: dict[str, Any] | None, *, write: bool
    ) -> list[dict[str, Any]]:
        params = parameters or {}
        async with self._semaphore:
            try:
                with anyio.fail_after(self._settings.transaction_timeout):
                    return await self._run_in_session(query, params, write=write)
            except TimeoutError:
                self._log.error("neo4j_timeout", query=query[:_QUERY_LOG_LENGTH])
                raise UpstreamTimeoutError("Database operation timed out.") from None
            except neo4j.exceptions.ConstraintError as exc:
                raise ConflictError("Database constraint violation.") from exc
            except neo4j.exceptions.AuthError as exc:
                self._log.error("neo4j_auth_error")  # never log credentials
                raise ServiceUnavailableError("Database authentication failed.") from exc
            except (neo4j.exceptions.ServiceUnavailable, neo4j.exceptions.SessionExpired) as exc:
                raise ServiceUnavailableError("Database is unavailable.") from exc
            except neo4j.exceptions.ClientError as exc:
                # Bad Cypher / invalid request: a bug, not a client error. Sanitize.
                self._log.error("neo4j_client_error", error=str(exc), query=query[:_QUERY_LOG_LENGTH])
                raise AppError("Database query failed.") from exc
            except neo4j.exceptions.Neo4jError as exc:
                self._log.error("neo4j_error", error=str(exc))
                raise ServiceUnavailableError("Database operation failed.") from exc
            except neo4j.exceptions.DriverError as exc:
                self._log.error("neo4j_driver_error", error=str(exc))
                raise ServiceUnavailableError("Database is unavailable.") from exc

    async def _run_in_session(
        self, query: str, parameters: dict[str, Any], *, write: bool
    ) -> list[dict[str, Any]]:
        async with self._driver.session(database=self._settings.database) as session:
            if write:
                return await session.execute_write(self._tx_run, query, parameters)
            return await session.execute_read(self._tx_run, query, parameters)

    @staticmethod
    async def _tx_run(
        tx: AsyncTransaction, query: str, parameters: dict[str, Any]
    ) -> list[dict[str, Any]]:
        result = await tx.run(query, parameters)
        return [record.data() async for record in result]