"""Author persistence and affiliations."""

from __future__ import annotations

from typing import Any

from src.graph.repositories.base import BaseRepository

_UPSERT_AUTHORS = """
UNWIND $rows AS row
MERGE (a:Author {id: row.id})
SET a += row.props,
    a.updated_at = datetime(),
    a.ingested_at = coalesce(a.ingested_at, datetime())
"""

_LINK_AFFILIATIONS = """
UNWIND $rows AS row
MATCH (a:Author {id: row.author_id})
MATCH (i:Institution {id: row.institution_id})
MERGE (a)-[:AFFILIATED_WITH]->(i)
"""


class AuthorRepository(BaseRepository):
    async def upsert_authors(self, rows: list[dict[str, Any]]) -> None:
        if rows:
            await self._client.write(_UPSERT_AUTHORS, {"rows": rows})

    async def link_affiliations(self, rows: list[dict[str, Any]]) -> None:
        if rows:
            await self._client.write(_LINK_AFFILIATIONS, {"rows": rows})