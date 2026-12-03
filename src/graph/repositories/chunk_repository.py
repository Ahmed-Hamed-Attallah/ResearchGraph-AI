"""Chunk persistence with embeddings. Parameterized UNWIND batches only."""

from __future__ import annotations

from typing import Any

from src.graph.repositories.base import BaseRepository

_UPSERT_CHUNKS = """
UNWIND $rows AS row
MERGE (c:Chunk {id: row.id})
SET c += row.props,
    c.embedding = row.embedding,
    c.updated_at = datetime(),
    c.embedded_at = datetime()
WITH c, row
MATCH (p:Paper {id: row.paper_id})
MERGE (c)-[:PART_OF]->(p)
"""

_PRUNE_STALE = """
MATCH (c:Chunk {paper_id: $paper_id})
WHERE c.index >= $keep_count
DETACH DELETE c
"""


class ChunkRepository(BaseRepository):
    async def upsert_chunks(self, rows: list[dict[str, Any]]) -> None:
        """rows: {"id", "paper_id", "props": {...no None values...}, "embedding": [floats]}"""
        if rows:
            await self._client.write(_UPSERT_CHUNKS, {"rows": rows})

    async def prune_stale(self, paper_id: str, keep_count: int) -> None:
        """Remove chunks beyond the new count after re-chunking."""
        await self._client.write(_PRUNE_STALE, {"paper_id": paper_id, "keep_count": keep_count})