"""Institution persistence."""

from __future__ import annotations

from typing import Any

from src.graph.repositories.base import BaseRepository

_UPSERT_INSTITUTIONS = """
UNWIND $rows AS row
MERGE (i:Institution {id: row.id})
SET i += row.props,
    i.updated_at = datetime(),
    i.ingested_at = coalesce(i.ingested_at, datetime())
"""


class InstitutionRepository(BaseRepository):
    async def upsert_institutions(self, rows: list[dict[str, Any]]) -> None:
        if rows:
            await self._client.write(_UPSERT_INSTITUTIONS, {"rows": rows})