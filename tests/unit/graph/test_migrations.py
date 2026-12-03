"""Unit tests for the migration runner (in-memory fake graph)."""

from __future__ import annotations

import pytest

from src.graph.migrations import MIGRATIONS, run_migrations

pytestmark = pytest.mark.unit


class FakeGraph:
    """Minimal read/write surface used by SchemaRepository."""

    def __init__(self) -> None:
        self.writes: list[tuple[str, dict | None]] = []
        self.applied: list[dict] = []

    async def read(self, query, parameters=None):
        if "MATCH (m:Migration)" in query:
            return list(self.applied)
        return []

    async def write(self, query, parameters=None):
        self.writes.append((query, parameters))
        if "MERGE (m:Migration" in query:
            assert parameters is not None
            self.applied.append(
                {"version": parameters["version"], "checksum": parameters["checksum"]}
            )
        return []


async def test_fresh_run_applies_all_migrations() -> None:
    graph = FakeGraph()
    applied = await run_migrations(graph)
    assert applied == [m.version for m in MIGRATIONS]
    ddl = "\n".join(q for q, _ in graph.writes)
    assert "CREATE CONSTRAINT paper_id" in ddl
    assert "CREATE INDEX chunk_paper" in ddl
    # Migration bookkeeping is parameterized, never interpolated.
    record_writes = [(q, p) for q, p in graph.writes if "MERGE (m:Migration" in q]
    assert record_writes and all("$version" in q for q, _ in record_writes)


async def test_second_run_is_a_noop() -> None:
    graph = FakeGraph()
    await run_migrations(graph)
    graph.writes.clear()
    assert await run_migrations(graph) == []
    assert not any("CREATE CONSTRAINT paper_id" in q for q, _ in graph.writes)


async def test_checksum_drift_aborts() -> None:
    graph = FakeGraph()
    graph.applied = [{"version": MIGRATIONS[0].version, "checksum": "tampered"}]
    with pytest.raises(RuntimeError, match="immutable"):
        await run_migrations(graph)


def test_all_statements_are_idempotent() -> None:
    for migration in MIGRATIONS:
        for statement in migration.statements:
            assert ("IF NOT EXISTS" in statement or "IF EXISTS" in statement), statement


def test_migration_versions_are_unique_and_ordered() -> None:
    versions = [m.version for m in MIGRATIONS]
    assert versions == sorted(set(versions))