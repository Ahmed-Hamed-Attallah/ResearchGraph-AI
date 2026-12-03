"""Vector index ensure/guard tests."""

from __future__ import annotations

import pytest

from src.embeddings.vector_index import ensure_chunk_vector_index

pytestmark = pytest.mark.unit


class FakeClient:
    def __init__(self, show_rows: list[dict]) -> None:
        self.show_rows = show_rows
        self.writes: list[str] = []

    async def read(self, query, parameters=None):
        return self.show_rows

    async def write(self, query, parameters=None):
        self.writes.append(query)
        return []


async def test_creates_index_when_absent() -> None:
    client = FakeClient([])
    assert await ensure_chunk_vector_index(client, 768) is True
    assert "CREATE VECTOR INDEX" in client.writes[0]
    assert "768" in client.writes[0] and "cosine" in client.writes[0]


async def test_matching_index_is_noop() -> None:
    client = FakeClient([{"options": {"indexConfig": {"vector.dimensions": 768}}}])
    assert await ensure_chunk_vector_index(client, 768) is False
    assert client.writes == []


async def test_dimension_mismatch_aborts() -> None:
    client = FakeClient([{"options": {"indexConfig": {"vector.dimensions": 384}}}])
    with pytest.raises(RuntimeError, match="re-embedding"):
        await ensure_chunk_vector_index(client, 768)