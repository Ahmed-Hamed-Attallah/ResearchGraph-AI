"""OpenAlex connector tests: normalization, pagination, retries, rate budget.

All HTTP is served by httpx.MockTransport — no network access.
"""

from __future__ import annotations

import time

import httpx
import pytest

from src.config import Settings
from src.core.exceptions import SourceError
from src.ingestion.connectors.openalex import (
    OpenAlexConnector,
    abstract_from_inverted_index,
    normalize_work,
)
from src.schemas.ingestion import OpenAlexIngestionRequest
from src.utils.async_utils import AsyncRateLimiter

pytestmark = pytest.mark.unit


def work_fixture(wid: str = "W1") -> dict:
    return {
        "id": f"https://openalex.org/{wid}",
        "doi": "https://doi.org/10.1234/ABC",
        "display_name": "Graph Neural Networks for Research",
        "publication_year": 2024,
        "publication_date": "2024-05-01",
        "language": "en",
        "cited_by_count": 7,
        "referenced_works": ["https://openalex.org/W2", "https://openalex.org/W3"],
        "abstract_inverted_index": {"hello": [0], "world": [1]},
        "authorships": [
            {
                "author": {
                    "id": "https://openalex.org/A1",
                    "display_name": "Ada Lovelace",
                    "orcid": "https://orcid.org/0000-0002-1825-0097",
                },
                "author_position": "first",
                "institutions": [
                    {
                        "id": "https://openalex.org/I1",
                        "display_name": "Cairo University",
                        "ror": "https://ror.org/03q21mh05",
                        "country_code": "EG",
                    }
                ],
            }
        ],
        "concepts": [
            {"id": "https://openalex.org/C1", "display_name": "GNN", "score": 0.9, "level": 2},
            {"id": "https://openalex.org/C2", "display_name": "Low signal", "score": 0.1},
        ],
        "primary_topic": {"field": {"id": "https://openalex.org/fields/17", "display_name": "Computer Science"}},
        "primary_location": {"source": {"id": "https://openalex.org/S1", "display_name": "NeurIPS"}},
    }


def test_abstract_reconstruction() -> None:
    assert abstract_from_inverted_index({"hello": [0], "world": [1]}) == "hello world"
    assert abstract_from_inverted_index(None) is None
    assert abstract_from_inverted_index({}) is None


def test_normalization() -> None:
    record = normalize_work(work_fixture())
    assert record is not None
    assert record.id == "openalex:W1"
    assert record.doi == "10.1234/abc"
    assert record.abstract == "hello world"
    assert record.authors[0].author.id == "openalex:A1"
    assert record.authors[0].institutions[0].id == "openalex:I1"
    assert [c.id for c in record.concepts] == ["openalex:C1"]  # low-score filtered
    assert record.field is not None and record.field.id == "openalex:field:17"
    assert record.references == ["openalex:W2", "openalex:W3"]
    assert record.venue_name == "NeurIPS"


def test_normalization_rejects_unusable_records() -> None:
    assert normalize_work({"id": "https://openalex.org/W9"}) is None  # no title
    assert normalize_work({"id": "https://openalex.org/X9", "display_name": "t"}) is None


def connector_with(handler, **env) -> OpenAlexConnector:
    settings = Settings()
    return OpenAlexConnector(settings, transport=httpx.MockTransport(handler))


async def test_pagination_and_params() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        cursor = request.url.params.get("cursor")
        if cursor == "*":
            return httpx.Response(200, json={"meta": {"next_cursor": "c2"}, "results": [work_fixture("W1")]})
        return httpx.Response(200, json={"meta": {"next_cursor": None}, "results": [work_fixture("W2")]})

    async with connector_with(handler) as connector:
        pages = [p async for p in connector.iter_pages(OpenAlexIngestionRequest(query="gnn", max_results=2))]
    assert [len(p) for p in pages] == [1, 1]
    assert calls[0].url.params["search"] == "gnn"
    assert "select" in calls[0].url.params
    assert calls[1].url.params["cursor"] == "c2"


async def test_retry_on_429_honors_retry_after() -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(429, headers={"Retry-After": "0"})
        return httpx.Response(200, json={"meta": {"next_cursor": None}, "results": [work_fixture()]})

    async with connector_with(handler) as connector:
        pages = [p async for p in connector.iter_pages(OpenAlexIngestionRequest(query="gnn"))]
    assert attempts == 2 and len(pages) == 1


async def test_4xx_fails_fast_without_retry() -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(403)

    async with connector_with(handler) as connector:
        with pytest.raises(SourceError):
            _ = [p async for p in connector.iter_pages(OpenAlexIngestionRequest(query="gnn"))]
    assert attempts == 1


async def test_rate_limiter_spaces_acquisitions() -> None:
    limiter = AsyncRateLimiter(5.0)  # 200ms spacing
    start = time.monotonic()
    for _ in range(3):
        await limiter.acquire()
    assert time.monotonic() - start >= 0.35  # two intervals, tolerant bound