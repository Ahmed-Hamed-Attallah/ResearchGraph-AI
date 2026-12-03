"""Unit tests for Neo4jClient: mapping, bounds, and error translation (fake driver)."""

from __future__ import annotations

import asyncio
import inspect

import neo4j
import pytest

from src.config.database import Neo4jSettings
from src.core.exceptions import (
    AppError,
    ConflictError,
    ServiceUnavailableError,
    UpstreamTimeoutError,
)
from src.graph.client import Neo4jClient

pytestmark = pytest.mark.unit


class FakeRecord:
    def __init__(self, data: dict) -> None:
        self._data = data

    def data(self) -> dict:
        return self._data


class FakeResult:
    def __init__(self, records: list[dict]) -> None:
        self._records = records

    def __aiter__(self):
        return self._iter()

    async def _iter(self):
        for record in self._records:
            yield FakeRecord(record)


class FakeTransaction:
    def __init__(self, behavior) -> None:
        self._behavior = behavior

    async def run(self, query, parameters=None):
        outcome = self._behavior(query, parameters or {})
        if inspect.isawaitable(outcome):
            outcome = await outcome
        return FakeResult(outcome)


class FakeSession:
    def __init__(self, behavior) -> None:
        self._behavior = behavior

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def execute_read(self, fn, *args):
        return await fn(FakeTransaction(self._behavior), *args)

    async def execute_write(self, fn, *args):
        return await fn(FakeTransaction(self._behavior), *args)


class FakeDriver:
    def __init__(self, behavior=None) -> None:
        self.behavior = behavior or (lambda q, p: [{"ok": 1}])
        self.closed = False

    def session(self, database=None):
        return FakeSession(self.behavior)

    async def verify_connectivity(self):
        return None

    async def close(self):
        self.closed = True


def make_client(behavior=None, *, max_concurrency=2, **settings_kwargs) -> Neo4jClient:
    return Neo4jClient(
        Neo4jSettings(**settings_kwargs),
        max_concurrency=max_concurrency,
        driver=FakeDriver(behavior),
    )


async def test_read_and_write_return_records() -> None:
    client = make_client()
    assert await client.read("MATCH (n) RETURN n") == [{"ok": 1}]
    assert await client.write("CREATE (n) RETURN n") == [{"ok": 1}]
    await client.ping()  # must not raise
    await client.close()


async def test_concurrency_is_bounded() -> None:
    active = 0
    peak = 0

    async def slow(query, params):
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0.02)
        active -= 1
        return [{"ok": 1}]

    client = make_client(slow, max_concurrency=2)
    await asyncio.gather(*(client.read("MATCH (n) RETURN n") for _ in range(10)))
    assert peak <= 2
    await client.close()


async def test_timeout_maps_to_upstream_timeout() -> None:
    async def slower_than_timeout(query, params):
        await asyncio.sleep(0.2)
        return []

    client = make_client(slower_than_timeout, transaction_timeout=0.05)
    with pytest.raises(UpstreamTimeoutError):
        await client.read("MATCH (n) RETURN n")
    await client.close()


@pytest.mark.parametrize(
    ("driver_error", "domain_error"),
    [
        (neo4j.exceptions.ConstraintError("duplicate"), ConflictError),
        (neo4j.exceptions.AuthError("bad credentials"), ServiceUnavailableError),
        (neo4j.exceptions.ServiceUnavailable("down"), ServiceUnavailableError),
        (neo4j.exceptions.SessionExpired("expired"), ServiceUnavailableError),
        (neo4j.exceptions.ClientError("bad cypher"), AppError),
        (neo4j.exceptions.TransientError("busy"), ServiceUnavailableError),
    ],
)
async def test_driver_errors_map_to_domain_errors(driver_error, domain_error) -> None:
    def raise_error(query, params):
        raise driver_error

    client = make_client(raise_error)
    with pytest.raises(domain_error):
        await client.write("CREATE (n)")
    await client.close()


async def test_client_builds_real_drivers_for_both_tls_modes() -> None:
    # AsyncGraphDatabase.driver() is lazy: construction opens no connections.
    for uri in ("bolt://localhost:7687", "neo4j+s://example.databases.neo4j.io"):
        client = Neo4jClient(Neo4jSettings(uri=uri), max_concurrency=1)
        await client.close()