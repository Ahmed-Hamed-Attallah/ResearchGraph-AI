"""Pipeline tests with a fake connector and an in-memory job/graph store."""

from __future__ import annotations

import pytest

from src.config import Settings
from src.config.ingestion import IngestionSettings
from src.ingestion.connectors.base import SourceConnector
from src.ingestion.connectors.openalex import normalize_work
from src.ingestion.pipelines.metadata_pipeline import MetadataIngestionPipeline
from src.schemas.ingestion import OpenAlexIngestionRequest
from src.schemas.job import JobState
from tests.unit.ingestion.test_openalex import work_fixture

pytestmark = pytest.mark.unit


class FakeGraph:
    """Routes the repository queries used by the pipeline against memory."""

    def __init__(self) -> None:
        self.jobs: dict[str, dict] = {}
        self.writes: list[tuple[str, dict | None]] = []

    async def read(self, query, parameters=None):
        if "MATCH (j:Job {id: $id})" in query:
            job = self.jobs.get(parameters["id"])
            return [{"job": dict(job)}] if job else []
        return []

    async def write(self, query, parameters=None):
        self.writes.append((query, parameters))
        if "CREATE (j:Job" in query:
            job = {
                "id": parameters["id"],
                "kind": parameters["kind"],
                "state": parameters["state"],
                "params": parameters["params"],
                "progress": {},
                "attempts": 0,
            }
            self.jobs[job["id"]] = job
            return [{"job": dict(job)}]
        if "MATCH (j:Job {state: $queued})" in query:
            for job in self.jobs.values():
                if job["state"] == "QUEUED":
                    job["state"] = "RUNNING"
                    job["attempts"] += 1
                    return [{"job": dict(job)}]
            return []
        if "WHERE j.state = $from_state" in query:
            job = self.jobs.get(parameters["id"])
            if job and job["state"] == parameters["from_state"]:
                job["state"] = parameters["to_state"]
                if parameters["error"] is not None:
                    job["error"] = parameters["error"]
                return [{"job": dict(job)}]
            return []
        if "SET j.progress" in query:
            job = self.jobs.get(parameters["id"])
            if job and job["state"] == "RUNNING":
                job["progress"] = parameters["progress"]
                return [{"job": dict(job)}]
            return []
        return []


class FakeConnector(SourceConnector):
    def __init__(self, pages: list[list[dict]], fail: bool = False) -> None:
        self.pages = pages
        self.fail = fail

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return None

    async def iter_pages(self, request):
        if self.fail:
            raise RuntimeError("source exploded")
        for page in self.pages:
            yield page


def make_settings(tmp_path) -> Settings:
    return Settings(
        ingestion=IngestionSettings(
            batch_size=2, raw_data_dir=tmp_path / "raw", processed_data_dir=tmp_path / "processed"
        )
    )


async def test_submit_and_run_completes(tmp_path) -> None:
    graph = FakeGraph()
    connector = FakeConnector([[work_fixture("W1"), work_fixture("W2"), work_fixture("W3")]])
    pipeline = MetadataIngestionPipeline(graph, make_settings(tmp_path), connector=connector)

    job = await pipeline.submit_job(OpenAlexIngestionRequest(query="gnn", max_results=3))
    assert job.state is JobState.QUEUED

    result = await pipeline.run_next_job()
    assert result is not None and result.state is JobState.COMPLETED
    assert result.progress["processed"] == 3
    assert result.progress["papers"] == 3
    assert result.progress["citations"] == 6

    upserts = [p for q, p in graph.writes if "MERGE (p:Paper {id: row.id})" in q]
    assert upserts and all(None not in row["props"].values() for p in upserts for row in p["rows"])
    raw_pages = list((tmp_path / "raw" / "openalex" / job.id).glob("page-*.json"))
    assert len(raw_pages) == 1


async def test_failure_marks_job_failed(tmp_path) -> None:
    graph = FakeGraph()
    pipeline = MetadataIngestionPipeline(
        graph, make_settings(tmp_path), connector=FakeConnector([], fail=True)
    )
    await pipeline.submit_job(OpenAlexIngestionRequest(query="gnn"))
    result = await pipeline.run_next_job()
    assert result is not None and result.state is JobState.FAILED
    assert "source exploded" in (result.error or "")


async def test_run_next_with_empty_queue_returns_none(tmp_path) -> None:
    pipeline = MetadataIngestionPipeline(FakeGraph(), make_settings(tmp_path), connector=FakeConnector([]))
    assert await pipeline.run_next_job() is None


def test_normalize_fixture_is_valid() -> None:
    assert normalize_work(work_fixture()) is not None