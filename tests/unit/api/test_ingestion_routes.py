"""Ingestion/job API tests against the hermetic app with a swapped fake graph."""

from __future__ import annotations

import pytest

from src.config import Settings
from src.config.ingestion import IngestionSettings
from tests.unit.ingestion.test_metadata_pipeline import FakeGraph

pytestmark = pytest.mark.unit


async def test_submit_returns_202_and_job_is_queryable(app, client) -> None:
    app.state.neo4j = FakeGraph()
    resp = await client.post(
        "/api/v1/ingestion/openalex", json={"query": "graph neural networks", "max_results": 5}
    )
    assert resp.status_code == 202
    body = resp.json()
    assert body["state"] == "QUEUED" and body["kind"] == "openalex_metadata"

    job = await client.get(f"/api/v1/jobs/{body['job_id']}")
    assert job.status_code == 200
    assert job.json()["params"]["query"] == "graph neural networks"


async def test_unknown_job_404_envelope(app, client) -> None:
    app.state.neo4j = FakeGraph()
    resp = await client.get("/api/v1/jobs/does-not-exist")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "not_found"


async def test_invalid_request_422(client) -> None:
    resp = await client.post("/api/v1/ingestion/openalex", json={"query": "", "max_results": 5})
    assert resp.status_code == 422
    resp = await client.post(
        "/api/v1/ingestion/openalex", json={"query": "x", "from_year": 2024, "to_year": 2020}
    )
    assert resp.status_code == 422


async def test_ingestion_disabled_404() -> None:
    from tests.unit.api.test_app import api_client, running_app, unit_settings

    settings = unit_settings(ingestion=IngestionSettings(enabled=False))
    async with running_app(settings) as application, api_client(application) as c:
        application.state.neo4j = FakeGraph()
        resp = await c.post("/api/v1/ingestion/openalex", json={"query": "x"})
        assert resp.status_code == 404