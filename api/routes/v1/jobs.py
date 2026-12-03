"""Job status inspection."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Path

from api.dependencies import MetadataPipelineDep
from src.core.exceptions import NotFoundError
from src.schemas.job import JobRecord

router = APIRouter(tags=["jobs"])

JobIdPath = Annotated[str, Path(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")]


@router.get("/jobs/{job_id}", response_model=JobRecord)
async def get_job(job_id: JobIdPath, pipeline: MetadataPipelineDep) -> JobRecord:
    job = await pipeline.get_job(job_id)
    if job is None:
        raise NotFoundError("Job not found.")
    return job