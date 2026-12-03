"""Schema operations: migration tracking and DDL execution.

`execute_ddl` accepts ONLY static statements defined in src/graph/migrations.py
— never user input, never LLM output. All data queries use $parameters.
"""

from __future__ import annotations

from typing import Any

from src.graph.repositories.base import BaseRepository


class SchemaRepository(BaseRepository):
    async def ensure_tracking_constraint(self) -> None:
        await self._client.write(
            "CREATE CONSTRAINT migration_version IF NOT EXISTS "
            "FOR (m:Migration) REQUIRE m.version IS UNIQUE"
        )

    async def applied_migrations(self) -> list[dict[str, Any]]:
        return await self._client.read(
            "MATCH (m:Migration) "
            "RETURN m.version AS version, m.checksum AS checksum "
            "ORDER BY m.version"
        )

    async def execute_ddl(self, statement: str) -> None:
        await self._client.write(statement)

    async def record_migration(self, version: int, name: str, checksum: str) -> None:
        await self._client.write(
            "MERGE (m:Migration {version: $version}) "
            "SET m.name = $name, m.checksum = $checksum, m.applied_at = datetime()",
            {"version": version, "name": name, "checksum": checksum},
        )