"""Durable chunking + embedding job for ingested papers.

Selects papers with abstracts lacking chunks (or force re-embed), chunks with
the quality gate, embeds in bounded batches, upserts with model provenance,
and prunes stale chunks. Idempotent: safe to requeue after failure.
"""

from __future__ import annotations

from typing import Any

import structlog

from src.chunking.chunker import chunk_text
from src.config.settings import Settings
from src.core.exceptions import ConflictError
from src.embeddings.embedding_generator import EmbeddingGenerator
from src.graph.client import Neo4jClient
from src.graph.repositories.chunk_repository import ChunkRepository
from src.graph.repositories.job_repository import JobRepository
from src.graph.repositories.paper_repository import PaperRepository
from src.schemas.ingestion import EmbeddingJobRequest
from src.schemas.job import JobRecord, JobState

_log = structlog.get_logger("src.ingestion.embedding")

JOB_KIND = "chunk_embedding"


def _clean_props(props: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in props.items() if v is not None}


class EmbeddingPipeline:
    def __init__(
        self,
        client: Neo4jClient,
        settings: Settings,
        *,
        generator: EmbeddingGenerator | None = None,  # test injection
    ) -> None:
        self._settings = settings
        self._jobs = JobRepository(client)
        self._papers = PaperRepository(client)
        self._chunks = ChunkRepository(client)
        self._generator = generator if generator is not None else EmbeddingGenerator(settings)

    async def submit_job(self, request: EmbeddingJobRequest) -> JobRecord:
        job = await self._jobs.create(JOB_KIND, request.model_dump(exclude_none=True))
        queued = await self._jobs.transition(job.id, JobState.SUBMITTED, JobState.QUEUED)
        _log.info("embedding_job_queued", job_id=queued.id, limit=request.limit)
        return queued

    async def execute_claimed(self, job: JobRecord) -> JobRecord:
        if job.kind != JOB_KIND:
            raise ConflictError(f"EmbeddingPipeline cannot execute kind '{job.kind}'")
        try:
            progress = await self._execute(job)
            await self._jobs.update_progress(job.id, progress)
            completed = await self._jobs.transition(job.id, JobState.RUNNING, JobState.COMPLETED)
            _log.info("embedding_job_completed", job_id=job.id, **progress)
            return completed
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"[:500]
            _log.error("embedding_job_failed", job_id=job.id, error=error)
            return await self._jobs.transition(job.id, JobState.RUNNING, JobState.FAILED, error=error)

    async def _execute(self, job: JobRecord) -> dict[str, Any]:
        request = EmbeddingJobRequest(**job.params)
        papers = await self._papers.papers_for_embedding(
            limit=request.limit, force=request.force, paper_ids=request.paper_ids
        )
        processed = embedded = skipped = 0
        model_id = self._settings.embedding.model
        dimension = self._settings.embedding.dimension

        for paper in papers:
            text = f"{paper.get('title') or ''}\n\n{paper.get('abstract') or ''}"
            records = chunk_text(text, paper["id"], self._settings)
            if not records:
                skipped += 1
                continue
            vectors = await self._generator.embed_documents([r.text for r in records])
            rows = [
                {
                    "id": r.id,
                    "paper_id": r.paper_id,
                    "props": _clean_props(
                        {
                            "paper_id": r.paper_id,
                            "index": r.index,
                            "text": r.text,
                            "word_count": r.word_count,
                            "start_char": r.start_char,
                            "end_char": r.end_char,
                            "content_hash": r.content_hash,
                            "strategy": r.strategy,
                            "quality_score": r.quality_score,
                            "embedding_model": model_id,
                            "embedding_dim": dimension,
                        }
                    ),
                    "embedding": vector,
                }
                for r, vector in zip(records, vectors, strict=True)
            ]
            await self._chunks.upsert_chunks(rows)
            await self._chunks.prune_stale(paper["id"], len(records))
            processed += 1
            embedded += len(records)
            await self._jobs.update_progress(
                job.id,
                {"processed": processed, "embedded": embedded, "skipped": skipped, "scanned": len(papers)},
            )
        return {"processed": processed, "embedded": embedded, "skipped": skipped, "scanned": len(papers)}