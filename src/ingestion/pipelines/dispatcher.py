"""Routes claimed jobs to the right pipeline by kind (seed of the M9 worker)."""

from __future__ import annotations

from src.config.settings import Settings
from src.graph.client import Neo4jClient
from src.graph.repositories.job_repository import JobRepository
from src.ingestion.pipelines.embedding_pipeline import JOB_KIND as EMBEDDING_KIND
from src.ingestion.pipelines.embedding_pipeline import EmbeddingPipeline
from src.ingestion.pipelines.metadata_pipeline import JOB_KIND as METADATA_KIND
from src.ingestion.pipelines.metadata_pipeline import MetadataIngestionPipeline
from src.schemas.job import JobRecord, JobState


class PipelineDispatcher:
    def __init__(self, client: Neo4jClient, settings: Settings) -> None:
        self._jobs = JobRepository(client)
        self._pipelines = {
            METADATA_KIND: MetadataIngestionPipeline(client, settings),
            EMBEDDING_KIND: EmbeddingPipeline(client, settings),
        }

    async def run_next(self) -> JobRecord | None:
        job = await self._jobs.claim_next()
        if job is None:
            return None
        pipeline = self._pipelines.get(job.kind)
        if pipeline is None:
            return await self._jobs.transition(
                job.id, JobState.RUNNING, JobState.FAILED, error=f"Unknown job kind: {job.kind}"
            )
        return await pipeline.execute_claimed(job)