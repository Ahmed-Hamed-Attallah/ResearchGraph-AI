"""Neo4j vector index management and search primitive (used by M6 retrieval).

The index dimension comes from validated config; a mismatch with an existing
index aborts loudly because model/dimension changes require re-embedding.
The ONLY literal interpolated into DDL is this validated integer.
"""

from __future__ import annotations

from typing import Any

from src.graph.client import Neo4jClient

CHUNK_VECTOR_INDEX = "chunk_embedding"

_SHOW_INDEX = (
    "SHOW INDEXES YIELD name, type, options "
    "WHERE name = $name RETURN name, type, options"
)

_QUERY_NODES = (
    "CALL db.index.vector.queryNodes($index_name, $top_k, $vector) "
    "YIELD node, score "
    "RETURN node {.*} AS chunk, score ORDER BY score DESC"
)


async def ensure_chunk_vector_index(client: Neo4jClient, dimension: int) -> bool:
    """Create the index if absent; return True when created. Guard mismatches."""
    rows = await client.read(_SHOW_INDEX, {"name": CHUNK_VECTOR_INDEX})
    if rows:
        options = rows[0].get("options") or {}
        existing = (options.get("indexConfig") or {}).get("vector.dimensions")
        if existing is not None and int(existing) != int(dimension):
            raise RuntimeError(
                f"Vector index '{CHUNK_VECTOR_INDEX}' has dimension {existing} but config "
                f"expects {dimension}. Changing embedding models requires re-embedding "
                "the corpus and rebuilding the index (see TECH_STACK §6)."
            )
        return False
    dim = int(dimension)  # validated by EmbeddingSettings (ge=8, le=4096)
    await client.write(
        f"CREATE VECTOR INDEX {CHUNK_VECTOR_INDEX} IF NOT EXISTS "
        "FOR (c:Chunk) ON (c.embedding) "
        f"OPTIONS {{indexConfig: {{`vector.dimensions`: {dim}, "
        "`vector.similarity_function`: 'cosine'}}"
    )
    return True


async def query_chunks(
    client: Neo4jClient, vector: list[float], top_k: int
) -> list[dict[str, Any]]:
    return await client.read(
        _QUERY_NODES,
        {"index_name": CHUNK_VECTOR_INDEX, "top_k": int(top_k), "vector": vector},
    )