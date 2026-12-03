"""Ingestion submission. Durable jobs only — execution is out-of-process."""

from __future__ import annotations

from fastapi import APIRouter

from api.dependencies import MetadataPipelineDep, SettingsDep
from src.core.exceptions import NotFoundError
from src.ingestion.pipelines.embedding_pipeline import EmbeddingPipeline
from src.schemas.ingestion import EmbeddingJobRequest, OpenAlexIngestionRequest
from src.schemas.job import JobCreatedResponse

router = APIRouter(tags=["ingestion"])


@router.post("/ingestion/openalex", response_model=JobCreatedResponse, status_code=202)
async def submit_openalex_ingestion(
    body: OpenAlexIngestionRequest,
    settings: SettingsDep,
    pipeline: MetadataPipelineDep,
) -> JobCreatedResponse:
    if not settings.ingestion.enabled:
        raise NotFoundError("Ingestion is disabled.")
    job = await pipeline.submit_job(body)
    return JobCreatedResponse(job_id=job.id, kind=job.kind, state=job.state)


@router.post("/ingestion/embeddings", response_model=JobCreatedResponse, status_code=202)
async def submit_embedding_job(
    body: EmbeddingJobRequest,
    settings: SettingsDep,
    pipeline: MetadataPipelineDep,
) -> JobCreatedResponse:
    if not settings.ingestion.enabled:
        raise NotFoundError("Ingestion is disabled.")
    # Job submission never loads the embedding model; execution (CLI/worker)
    # fails explicitly if the 'ml' extra is missing.
    embedding = EmbeddingPipeline(pipeline._jobs._client, settings)  # noqa: SLF001
    job = await embedding.submit_job(body)
    return JobCreatedResponse(job_id=job.id, kind=job.kind, state=job.state)