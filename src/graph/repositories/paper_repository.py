"""Paper persistence. Static Cypher templates + $rows parameters only.

Rows are {"id": ..., "props": {...}}; props must contain no None values
(Neo4j map-merge with nulls would delete existing properties).
"""

from __future__ import annotations

from typing import Any

from src.graph.repositories.base import BaseRepository

_UPSERT_PAPERS = """
UNWIND $rows AS row
MERGE (p:Paper {id: row.id})
SET p += row.props,
    p.updated_at = datetime(),
    p.ingested_at = coalesce(p.ingested_at, datetime())
"""

_LINK_AUTHORS = """
UNWIND $rows AS row
MATCH (p:Paper {id: row.paper_id})
MATCH (a:Author {id: row.author_id})
MERGE (a)-[r:AUTHORED]->(p)
SET r.position = row.position
"""

_LINK_CONCEPTS = """
UNWIND $rows AS row
MATCH (p:Paper {id: row.paper_id})
MATCH (c:Concept {id: row.concept_id})
MERGE (p)-[r:MENTIONS]->(c)
SET r.score = row.score
"""

_LINK_FIELDS = """
UNWIND $rows AS row
MATCH (p:Paper {id: row.paper_id})
MATCH (f:ResearchField {id: row.field_id})
MERGE (p)-[:BELONGS_TO]->(f)
"""

_LINK_CITATIONS = """
UNWIND $rows AS row
MATCH (p:Paper {id: row.citing_id})
MERGE (c:Paper {id: row.cited_id})
ON CREATE SET c.source = row.source, c.ingested_at = datetime()
MERGE (p)-[:CITES]->(c)
"""

_PAPERS_FOR_EMBEDDING = """
MATCH (p:Paper)
WHERE p.abstract IS NOT NULL
  AND ($paper_ids IS NULL OR p.id IN $paper_ids)
  AND ($force OR NOT EXISTS { MATCH (c:Chunk {paper_id: p.id}) })
RETURN p.id AS id, p.title AS title, p.abstract AS abstract
ORDER BY p.ingested_at DESC
LIMIT $limit
"""


class PaperRepository(BaseRepository):
    async def upsert_papers(self, rows: list[dict[str, Any]]) -> None:
        if rows:
            await self._client.write(_UPSERT_PAPERS, {"rows": rows})

    async def link_authors(self, rows: list[dict[str, Any]]) -> None:
        if rows:
            await self._client.write(_LINK_AUTHORS, {"rows": rows})

    async def link_concepts(self, rows: list[dict[str, Any]]) -> None:
        if rows:
            await self._client.write(_LINK_CONCEPTS, {"rows": rows})

    async def link_fields(self, rows: list[dict[str, Any]]) -> None:
        if rows:
            await self._client.write(_LINK_FIELDS, {"rows": rows})

    async def link_citations(self, rows: list[dict[str, Any]]) -> None:
        """CITES edges; cited papers are created as stubs and enriched later."""
        if rows:
            await self._client.write(_LINK_CITATIONS, {"rows": rows})

    async def papers_for_embedding(
        self, *, limit: int, force: bool, paper_ids: list[str] | None
    ) -> list[dict[str, Any]]:
        return await self._client.read(
            _PAPERS_FOR_EMBEDDING, {"limit": limit, "force": force, "paper_ids": paper_ids}
        )