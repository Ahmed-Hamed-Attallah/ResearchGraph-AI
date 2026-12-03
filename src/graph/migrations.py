"""Ordered, idempotent, checksum-guarded schema migrations.

Rules:
- Every statement uses IF NOT EXISTS / IF EXISTS (safe to re-run).
- Applied migrations are IMMUTABLE: a checksum mismatch aborts startup.
  Evolve the schema by appending a new Migration, never by editing history.
- Vector/fulltext indexes arrive with their phases (M5/M6), not here.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

import structlog

from src.graph.client import Neo4jClient
from src.graph.repositories.schema_repository import SchemaRepository

_log = structlog.get_logger("src.graph.migrations")


@dataclass(frozen=True)
class Migration:
    version: int
    name: str
    statements: tuple[str, ...]

    @property
    def checksum(self) -> str:
        return hashlib.sha256("\n".join(self.statements).encode("utf-8")).hexdigest()


MIGRATIONS: tuple[Migration, ...] = (
    Migration(
        version=1,
        name="core_identity_constraints",
        statements=(
            "CREATE CONSTRAINT paper_id IF NOT EXISTS FOR (n:Paper) REQUIRE n.id IS UNIQUE",
            "CREATE CONSTRAINT author_id IF NOT EXISTS FOR (n:Author) REQUIRE n.id IS UNIQUE",
            "CREATE CONSTRAINT institution_id IF NOT EXISTS FOR (n:Institution) REQUIRE n.id IS UNIQUE",
            "CREATE CONSTRAINT concept_id IF NOT EXISTS FOR (n:Concept) REQUIRE n.id IS UNIQUE",
            "CREATE CONSTRAINT method_id IF NOT EXISTS FOR (n:Method) REQUIRE n.id IS UNIQUE",
            "CREATE CONSTRAINT dataset_id IF NOT EXISTS FOR (n:Dataset) REQUIRE n.id IS UNIQUE",
            "CREATE CONSTRAINT chunk_id IF NOT EXISTS FOR (n:Chunk) REQUIRE n.id IS UNIQUE",
            "CREATE INDEX chunk_paper IF NOT EXISTS FOR (n:Chunk) ON (n.paper_id)",
        ),
    ),
    Migration(
        version=2,
        name="doc_schema_alignment_and_jobs",
        statements=(
            # Align with SYSTEM_STRUCTURE §9 node types.
            "CREATE CONSTRAINT research_field_id IF NOT EXISTS FOR (n:ResearchField) REQUIRE n.id IS UNIQUE",
            "CREATE CONSTRAINT publication_id IF NOT EXISTS FOR (n:Publication) REQUIRE n.id IS UNIQUE",
            "CREATE CONSTRAINT methodology_id IF NOT EXISTS FOR (n:Methodology) REQUIRE n.id IS UNIQUE",
            # M3 used 'Method'; the canonical label is 'Methodology'. Nothing
            # has written Method nodes yet, so dropping the constraint is safe.
            "DROP CONSTRAINT method_id IF EXISTS",
            # Durable job records (SYSTEM_STRUCTURE §11).
            "CREATE CONSTRAINT job_id IF NOT EXISTS FOR (j:Job) REQUIRE j.id IS UNIQUE",
            "CREATE INDEX job_state IF NOT EXISTS FOR (j:Job) ON (j.state)",
        ),
    ),
)

if len({m.version for m in MIGRATIONS}) != len(MIGRATIONS):
    raise RuntimeError("duplicate migration versions in MIGRATIONS")


async def run_migrations(client: Neo4jClient) -> list[int]:
    """Apply pending migrations in order; return the versions applied."""
    repo = SchemaRepository(client)
    await repo.ensure_tracking_constraint()
    applied = {row["version"]: row["checksum"] for row in await repo.applied_migrations()}

    newly_applied: list[int] = []
    for migration in sorted(MIGRATIONS, key=lambda m: m.version):
        if migration.version in applied:
            if applied[migration.version] != migration.checksum:
                raise RuntimeError(
                    f"Migration {migration.version} ({migration.name}) checksum mismatch: "
                    "applied migrations are immutable; add a new migration instead."
                )
            continue
        for statement in migration.statements:
            await repo.execute_ddl(statement)
        await repo.record_migration(migration.version, migration.name, migration.checksum)
        newly_applied.append(migration.version)
        _log.info("migration_applied", version=migration.version, name=migration.name)
    return newly_applied