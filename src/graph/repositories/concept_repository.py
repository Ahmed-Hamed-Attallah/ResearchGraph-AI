"""Concept and ResearchField persistence."""

from __future__ import annotations

from typing import Any

from src.graph.repositories.base import BaseRepository

_UPSERT_CONCEPTS = """
UNWIND $rows AS row
MERGE (c:Concept {id: row.id})
SET c += row.props,
    c.updated_at = datetime(),
    c.ingested_at = coalesce(c.ingested_at, datetime())
"""

_UPSERT_FIELDS = """
UNWIND $rows AS row
MERGE (f:ResearchField {id: row.id})
SET f += row.props,
    f.updated_at = datetime(),
    f.ingested_at = coalesce(f.ingested_at, datetime())
"""


class ConceptRepository(BaseRepository):
    async def upsert_concepts(self, rows: list[dict[str, Any]]) -> None:
        if rows:
            await self._client.write(_UPSERT_CONCEPTS, {"rows": rows})

    async def upsert_fields(self, rows: list[dict[str, Any]]) -> None:
        if rows:
            await self._client.write(_UPSERT_FIELDS, {"rows": rows})