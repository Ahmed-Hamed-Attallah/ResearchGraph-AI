"""Real-driver integration tests. Opt-in: RUN_NEO4J_TESTS=1 pytest -m integration

Uses NEO4J_* from your .env (local Docker Neo4j). Applies migrations and
creates/cleans up a temporary Paper node. Never point at production data.
"""

from __future__ import annotations

import os
from uuid import uuid4

import pytest

from src.config import Settings
from src.core.exceptions import ConflictError
from src.graph.client import Neo4jClient
from src.graph.migrations import run_migrations

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(os.getenv("RUN_NEO4J_TESTS") != "1", reason="set RUN_NEO4J_TESTS=1"),
]


async def test_migrations_idempotent_and_constraints_enforced() -> None:
    settings = Settings()
    client = Neo4jClient(
        settings.neo4j, max_concurrency=settings.concurrency.max_concurrent_neo4j_requests
    )
    paper_id = f"test:{uuid4().hex}"
    try:
        await client.verify_connectivity()
        first = await run_migrations(client)
        assert isinstance(first, list)
        assert await run_migrations(client) == []  # idempotent re-run

        await client.write("CREATE (:Paper {id: $id, title: 'integration'})", {"id": paper_id})
        with pytest.raises(ConflictError):
            await client.write("CREATE (:Paper {id: $id, title: 'duplicate'})", {"id": paper_id})
    finally:
        try:
            await client.write("MATCH (p:Paper {id: $id}) DELETE p", {"id": paper_id})
        finally:
            await client.close()