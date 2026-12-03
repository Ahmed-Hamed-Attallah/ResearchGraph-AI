"""Chunk repository parameterization tests."""

from __future__ import annotations

import pytest

from src.graph.repositories.chunk_repository import ChunkRepository

pytestmark = pytest.mark.unit


class CapturingClient:
    def __init__(self) -> None:
        self.queries: list[tuple[str, dict | None]] = []

    async def read(self, query, parameters=None):
        self.queries.append((query, parameters))
        return []

    async def write(self, query, parameters=None):
        self.queries.append((query, parameters))
        return []


async def test_upsert_is_parameterized_with_embedding() -> None:
    client = CapturingClient()
    rows = [{"id": "p:c0000", "paper_id": "p", "props": {"index": 0}, "embedding": [0.1, 0.2]}]
    await ChunkRepository(client).upsert_chunks(rows)
    query, params = client.queries[0]
    assert "UNWIND $rows" in query and "PART_OF" in query
    assert params == {"rows": rows}
    assert "0.1" not in query  # vectors never interpolated


async def test_prune_uses_parameters() -> None:
    client = CapturingClient()
    await ChunkRepository(client).prune_stale("openalex:W1", 3)
    query, params = client.queries[0]
    assert "$paper_id" in query and "$keep_count" in query
    assert params == {"paper_id": "openalex:W1", "keep_count": 3}