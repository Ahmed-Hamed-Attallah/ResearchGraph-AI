"""OpenAlex metadata ingestion: claim job -> fetch -> validate -> graph upsert.

Idempotent MERGE upserts make failed jobs safe to requeue. Execution happens
out-of-process (CLI now, dedicated worker in M9); the API only submits jobs.
"""

from __future__ import annotations

from typing import Any

import structlog

from src.config.settings import Settings
from src.core.exceptions import ConflictError
from src.graph.client import Neo4jClient
from src.graph.repositories.author_repository import AuthorRepository
from src.graph.repositories.concept_repository import ConceptRepository
from src.graph.repositories.institution_repository import InstitutionRepository
from src.graph.repositories.job_repository import JobRepository
from src.graph.repositories.paper_repository import PaperRepository
from src.ingestion.connectors.base import SourceConnector
from src.ingestion.connectors.openalex import OpenAlexConnector, normalize_work
from src.ingestion.storage.raw_storage import RawStorage
from src.ingestion.validators.metadata_validator import validate_paper
from src.schemas.ingestion import OpenAlexIngestionRequest
from src.schemas.job import JobRecord, JobState
from src.schemas.paper import PaperRecord

_log = structlog.get_logger("src.ingestion.metadata")

JOB_KIND = "openalex_metadata"


def _clean_props(props: dict[str, Any]) -> dict[str, Any]:
    """Null map values would delete properties on merge — strip them."""
    return {k: v for k, v in props.items() if v is not None}


class MetadataIngestionPipeline:
    def __init__(
        self,
        client: Neo4jClient,
        settings: Settings,
        *,
        connector: SourceConnector | None = None,  # test injection
    ) -> None:
        self._settings = settings
        self._jobs = JobRepository(client)
        self._papers = PaperRepository(client)
        self._authors = AuthorRepository(client)
        self._institutions = InstitutionRepository(client)
        self._concepts = ConceptRepository(client)
        self._raw = RawStorage(settings.ingestion.raw_data_dir)
        self._connector = connector
        self._batch_size = settings.ingestion.batch_size

    async def submit_job(self, request: OpenAlexIngestionRequest) -> JobRecord:
        job = await self._jobs.create(JOB_KIND, request.model_dump(exclude_none=True))
        queued = await self._jobs.transition(job.id, JobState.SUBMITTED, JobState.QUEUED)
        _log.info("ingestion_job_queued", job_id=queued.id, query=request.query)
        return queued

    async def get_job(self, job_id: str) -> JobRecord | None:
        return await self._jobs.get(job_id)

    async def run_next_job(self) -> JobRecord | None:
        job = await self._jobs.claim_next()
        if job is None:
            return None
        return await self.execute_claimed(job)

    async def execute_claimed(self, job: JobRecord) -> JobRecord:
        if job.kind != JOB_KIND:
            raise ConflictError(f"MetadataIngestionPipeline cannot execute kind '{job.kind}'")
        try:
            progress = await self._execute(job)
            await self._jobs.update_progress(job.id, progress)
            completed = await self._jobs.transition(job.id, JobState.RUNNING, JobState.COMPLETED)
            _log.info("ingestion_job_completed", job_id=job.id, **progress)
            return completed
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"[:500]
            _log.error("ingestion_job_failed", job_id=job.id, error=error)
            return await self._jobs.transition(job.id, JobState.RUNNING, JobState.FAILED, error=error)

    # ------------------------------------------------------------------ internal

    async def _execute(self, job: JobRecord) -> dict[str, Any]:
        request = OpenAlexIngestionRequest(**job.params)
        connector = self._connector if self._connector is not None else OpenAlexConnector(self._settings)
        processed = skipped = page_number = 0
        totals: dict[str, int] = {}
        batch: list[PaperRecord] = []

        async with connector:
            async for page in connector.iter_pages(request):
                page_number += 1
                await self._raw.save_page(job.id, page_number, page)
                for raw in page:
                    record = normalize_work(raw)
                    if record is None or not validate_paper(record):
                        skipped += 1
                        continue
                    batch.append(record)
                    if len(batch) >= self._batch_size:
                        processed, totals = await self._flush(batch, processed, totals)
                        batch = []
                        await self._jobs.update_progress(
                            job.id, {"processed": processed, "skipped": skipped, **totals}
                        )
            if batch:
                processed, totals = await self._flush(batch, processed, totals)
        return {"processed": processed, "skipped": skipped, **totals}

    async def _flush(
        self, batch: list[PaperRecord], processed: int, totals: dict[str, int]
    ) -> tuple[int, dict[str, int]]:
        counts = await self._persist_batch(batch)
        processed += len(batch)
        for key, value in counts.items():
            totals[key] = totals.get(key, 0) + value
        return processed, totals

    async def _persist_batch(self, records: list[PaperRecord]) -> dict[str, int]:
        papers: list[dict[str, Any]] = []
        authors: dict[str, dict[str, Any]] = {}
        institutions: dict[str, dict[str, Any]] = {}
        concepts: dict[str, dict[str, Any]] = {}
        fields: dict[str, dict[str, Any]] = {}
        author_links: list[dict[str, Any]] = []
        affiliations: dict[tuple[str, str], dict[str, Any]] = {}
        concept_links: list[dict[str, Any]] = []
        field_links: list[dict[str, Any]] = []
        citations: list[dict[str, Any]] = []

        for rec in records:
            papers.append(
                {
                    "id": rec.id,
                    "props": _clean_props(
                        {
                            "title": rec.title,
                            "abstract": rec.abstract,
                            "doi": rec.doi,
                            "publication_year": rec.publication_year,
                            "publication_date": rec.publication_date,
                            "language": rec.language,
                            "cited_by_count": rec.cited_by_count,
                            "venue_id": rec.venue_id,
                            "venue_name": rec.venue_name,
                            "source": rec.source,
                            "source_url": rec.source_url,
                        }
                    ),
                }
            )
            for authorship in rec.authors:
                a = authorship.author
                authors[a.id] = {
                    "id": a.id,
                    "props": _clean_props({"name": a.name, "orcid": a.orcid, "source": "openalex"}),
                }
                author_links.append(
                    {"paper_id": rec.id, "author_id": a.id, "position": authorship.position}
                )
                for inst in authorship.institutions:
                    institutions[inst.id] = {
                        "id": inst.id,
                        "props": _clean_props(
                            {
                                "name": inst.name,
                                "ror": inst.ror,
                                "country_code": inst.country_code,
                                "source": "openalex",
                            }
                        ),
                    }
                    affiliations[(a.id, inst.id)] = {"author_id": a.id, "institution_id": inst.id}
            for c in rec.concepts:
                concepts[c.id] = {
                    "id": c.id,
                    "props": _clean_props({"name": c.name, "level": c.level, "source": "openalex"}),
                }
                concept_links.append({"paper_id": rec.id, "concept_id": c.id, "score": c.score})
            if rec.field is not None:
                fields[rec.field.id] = {
                    "id": rec.field.id,
                    "props": {"name": rec.field.name, "source": "openalex"},
                }
                field_links.append({"paper_id": rec.id, "field_id": rec.field.id})
            for ref in rec.references:
                citations.append({"citing_id": rec.id, "cited_id": ref, "source": "openalex"})

        # Entities first, then papers, then relationships, then citation stubs.
        await self._institutions.upsert_institutions(list(institutions.values()))
        await self._authors.upsert_authors(list(authors.values()))
        await self._concepts.upsert_concepts(list(concepts.values()))
        await self._concepts.upsert_fields(list(fields.values()))
        await self._papers.upsert_papers(papers)
        await self._authors.link_affiliations(list(affiliations.values()))
        await self._papers.link_authors(author_links)
        await self._papers.link_concepts(concept_links)
        await self._papers.link_fields(field_links)
        await self._papers.link_citations(citations)

        return {
            "papers": len(papers),
            "authors": len(authors),
            "institutions": len(institutions),
            "concepts": len(concepts),
            "fields": len(fields),
            "citations": len(citations),
        }