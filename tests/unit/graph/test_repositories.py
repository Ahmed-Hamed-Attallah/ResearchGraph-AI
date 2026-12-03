"""Repository tests: parameterization guarantees and job state machine."""

from __future__ import annotations

import pytest

from src.core.exceptions import ConflictError
from src.graph.repositories.job_repository import JobRepository
from src.graph.repositories.paper_repository import PaperRepository
from src.schemas.job import JOB_TRANSITIONS, JobState

pytestmark = pytest.mark.unit


class CapturingClient:
    def __init__(self, read_rows=None, write_rows=None) -> None:
        self.queries: list[tuple[str, dict | None]] = []
        self.read_rows = read_rows or []
        self.write_rows = write_rows or []

    async def read(self, query, parameters=None):
        self.queries.append((query, parameters))
        return self.read_rows

    async def write(self, query, parameters=None):
        self.queries.append((query, parameters))
        return self.write_rows


async def test_paper_upsert_is_parameterized() -> None:
    client = CapturingClient()
    repo = PaperRepository(client)
    rows = [{"id": "openalex:W1", "props": {"title": "T"}}]
    await repo.upsert_papers(rows)
    query, params = client.queries[0]
    assert "UNWIND $rows" in query
    assert params == {"rows": rows}
    assert "W1" not in query  # data never interpolated into Cypher


async def test_empty_batches_skip_writes() -> None:
    client = CapturingClient()
    repo = PaperRepository(client)
    await repo.upsert_papers([])
    await repo.link_citations([])
    assert client.queries == []


async def test_invalid_transition_rejected_before_query() -> None:
    client = CapturingClient()
    repo = JobRepository(client)
    with pytest.raises(ConflictError, match="Invalid job transition"):
        await repo.transition("j1", JobState.COMPLETED, JobState.RUNNING)
    assert client.queries == []  # guard fired before touching the database


async def test_transition_guard_when_state_mismatch() -> None:
    repo = JobRepository(CapturingClient(write_rows=[]))  # WHERE matched nothing
    with pytest.raises(ConflictError, match="not in state"):
        await repo.transition("j1", JobState.QUEUED, JobState.RUNNING)


def test_terminal_states_are_final_except_failed_requeue() -> None:
    assert JOB_TRANSITIONS[JobState.COMPLETED] == frozenset()
    assert JOB_TRANSITIONS[JobState.CANCELLED] == frozenset()
    assert JOB_TRANSITIONS[JobState.FAILED] == frozenset({JobState.QUEUED})