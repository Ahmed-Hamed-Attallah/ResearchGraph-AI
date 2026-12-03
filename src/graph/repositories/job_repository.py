"""Durable Neo4j-backed job records with guarded state transitions.

claim_next assumes a single worker (QUEUE_WORKER_COUNT=1). Multi-worker
leasing is hardened in M9; the guarded transition prevents double execution
from corrupting terminal states in the meantime.
"""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from src.core.exceptions import ConflictError
from src.graph.repositories.base import BaseRepository
from src.schemas.job import JOB_TRANSITIONS, TERMINAL_STATES, JobRecord, JobState

_CREATE_JOB = """
CREATE (j:Job {id: $id})
SET j.kind = $kind, j.state = $state, j.params = $params, j.progress = $progress,
    j.attempts = 0, j.created_at = datetime(), j.updated_at = datetime()
RETURN j {.*} AS job
"""

_CLAIM_NEXT = """
MATCH (j:Job {state: $queued})
WITH j ORDER BY j.created_at ASC LIMIT 1
SET j.state = $running, j.started_at = datetime(),
    j.updated_at = datetime(), j.attempts = j.attempts + 1
RETURN j {.*} AS job
"""

_TRANSITION = """
MATCH (j:Job {id: $id})
WHERE j.state = $from_state
SET j.state = $to_state, j.updated_at = datetime(),
    j.error = coalesce($error, j.error),
    j.finished_at = CASE WHEN $terminal THEN datetime() ELSE j.finished_at END
RETURN j {.*} AS job
"""

_UPDATE_PROGRESS = """
MATCH (j:Job {id: $id, state: $running})
SET j.progress = $progress, j.updated_at = datetime()
RETURN j {.*} AS job
"""

_GET_JOB = "MATCH (j:Job {id: $id}) RETURN j {.*} AS job"


def _to_job(row: dict[str, Any]) -> JobRecord:
    data = dict(row)
    for key in ("created_at", "updated_at", "started_at", "finished_at"):
        value = data.get(key)
        if value is not None and hasattr(value, "isoformat"):
            data[key] = value.isoformat()
    return JobRecord(**data)


class JobRepository(BaseRepository):
    async def create(self, kind: str, params: dict[str, Any]) -> JobRecord:
        rows = await self._client.write(
            _CREATE_JOB,
            {
                "id": uuid4().hex,
                "kind": kind,
                "state": JobState.SUBMITTED.value,
                "params": params,
                "progress": {},
            },
        )
        return _to_job(rows[0]["job"])

    async def get(self, job_id: str) -> JobRecord | None:
        rows = await self._client.read(_GET_JOB, {"id": job_id})
        return _to_job(rows[0]["job"]) if rows else None

    async def claim_next(self) -> JobRecord | None:
        rows = await self._client.write(
            _CLAIM_NEXT, {"queued": JobState.QUEUED.value, "running": JobState.RUNNING.value}
        )
        return _to_job(rows[0]["job"]) if rows else None

    async def transition(
        self, job_id: str, from_state: JobState, to_state: JobState, *, error: str | None = None
    ) -> JobRecord:
        if to_state not in JOB_TRANSITIONS[from_state]:
            raise ConflictError(f"Invalid job transition: {from_state.value} -> {to_state.value}")
        rows = await self._client.write(
            _TRANSITION,
            {
                "id": job_id,
                "from_state": from_state.value,
                "to_state": to_state.value,
                "error": error,
                "terminal": to_state in TERMINAL_STATES,
            },
        )
        if not rows:
            raise ConflictError(f"Job {job_id} is not in state {from_state.value}")
        return _to_job(rows[0]["job"])

    async def update_progress(self, job_id: str, progress: dict[str, Any]) -> None:
        await self._client.write(
            _UPDATE_PROGRESS,
            {"id": job_id, "running": JobState.RUNNING.value, "progress": progress},
        )