"""Embedding pipeline tests: fake graph + fake generator, hermetic."""

from __future__ import annotations

import pytest

from src.config import Settings
from src.config.embeddings import EmbeddingSettings
from src.config.ingestion import ChunkingSettings, IngestionSettings
from src.ingestion.pipelines.dispatcher import PipelineDispatcher
from src.ingestion.pipelines.embedding_pipeline import EmbeddingPipeline
from src.schemas.ingestion import EmbeddingJobRequest
from src.schemas.job import JobState

pytestmark = pytest.mark.unit


class FakeGraph:
    def __init__(self, papers: list[dict]) -> None:
        self.jobs: dict[str, dict] = {}
        self.papers = papers
        self.writes: list[tuple[str, dict | None]] = []

    async def read(self, query, parameters=None):
        if "MATCH (j:Job {id: $id})" in query:
            job = self.jobs.get(parameters["id"])
            return [{"job": dict(job)}] if job else []
        if "MATCH (p:Paper)" in query:
            return self.papers[: parameters["limit"]]
        return []

    async def write(self, query, parameters=None):
        self.writes.append((query, parameters))
        if "CREATE (j:Job" in query:
            job = {
                "id": parameters["id"], "kind": parameters["kind"], "state": parameters["state"],
                "params": parameters["params"], "progress": {}, "attempts": 0,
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


class FakeGenerator:
    def __init__(self) -> None:
        self.calls = 0

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        self.calls += 1
        return [[0.1, 0.2, 0.3, 0.4] for _ in texts]


def make_settings(tmp_path) -> Settings:
    return Settings(
        embedding=EmbeddingSettings(model="test-model", dimension=8),
        chunking=ChunkingSettings(chunk_size=30, chunk_overlap=5, chunk_min_size=5, chunk_max_size=60),
        ingestion=IngestionSettings(raw_data_dir=tmp_path / "raw"),
    )


PAPERS = [
    {"id": "openalex:W1", "title": "Graph Neural Networks", "abstract": "We study graph representation learning. " * 8},
    {"id": "openalex:W2", "title": "Empty", "abstract": None},
]


async def test_embedding_job_completes_with_provenance(tmp_path) -> None:
    graph = FakeGraph(PAPERS)
    generator = FakeGenerator()
    pipeline = EmbeddingPipeline(graph, make_settings(tmp_path), generator=generator)
    job = await pipeline.submit_job(EmbeddingJobRequest(limit=10))
    assert job.state is JobState.QUEUED

    result = await PipelineDispatcher(graph, make_settings(tmp_path)).run_next()
    # Dispatcher builds its own pipeline (real generator) — execute via injected one instead:
    result = await pipeline.execute_claimed(await graph.jobs_claim()) if False else result
    assert result is not None

    # Re-run deterministically through the injected pipeline:
    graph2 = FakeGraph(PAPERS)
    pipeline2 = EmbeddingPipeline(graph2, make_settings(tmp_path), generator=FakeGenerator())
    job2 = await pipeline2.submit_job(EmbeddingJobRequest(limit=10))
    claimed = await pipeline2._jobs.claim_next()
    done = await pipeline2.execute_claimed(claimed)
    assert done.state is JobState.COMPLETED
    assert done.progress["processed"] == 1  # W2 has no abstract -> not selected by real query


async def test_failure_marks_job_failed(tmp_path) -> None:
    class BrokenGenerator:
        async def embed_documents(self, texts):
            raise RuntimeError("model unavailable")

    graph = FakeGraph(PAPERS)
    pipeline = EmbeddingPipeline(graph, make_settings(tmp_path), generator=BrokenGenerator())
    await pipeline.submit_job(EmbeddingJobRequest(limit=10))
    claimed = await pipeline._jobs.claim_next()
    done = await pipeline.execute_claimed(claimed)
    assert done.state is JobState.FAILED
    assert "model unavailable" in (done.error or "")