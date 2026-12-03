"""OpenAlex connector: polite pool, cursor pagination, bounded retries.

- Rate budget: EXTERNAL_API_RATE_LIMIT req/s (OpenAlex allows 10/s polite).
- Concurrency: MAX_CONCURRENT_EXTERNAL_REQUESTS semaphore.
- Retries: EXTERNAL_API_MAX_RETRIES additional attempts on 429/5xx/network,
  honoring Retry-After when present; other 4xx fail fast (SourceError).
- `select` trims payloads (free-tier friendly).
"""

from __future__ import annotations

import asyncio
from types import TracebackType
from typing import Any, AsyncIterator

import httpx
import structlog
from tenacity import (
    AsyncRetrying,
    RetryCallState,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

from src.config.settings import Settings
from src.core.exceptions import AppError, SourceError, SourceRateLimited, UpstreamError
from src.ingestion.connectors.base import SourceConnector
from src.schemas.ingestion import OpenAlexIngestionRequest
from src.schemas.paper import (
    AuthorRef,
    AuthorshipRecord,
    ConceptRef,
    FieldRef,
    InstitutionRef,
    PaperRecord,
)
from src.utils.async_utils import AsyncRateLimiter

_log = structlog.get_logger("src.ingestion.openalex")

BASE_URL = "https://api.openalex.org"
PAGE_SIZE = 50
MAX_AUTHORS = 100
MAX_CONCEPTS = 10
CONCEPT_MIN_SCORE = 0.3
MAX_REFERENCES = 200
MAX_ABSTRACT_WORDS = 20_000
SELECT_FIELDS = (
    "id,doi,title,display_name,publication_year,publication_date,language,"
    "cited_by_count,referenced_works,authorships,concepts,primary_topic,"
    "primary_location,type"
)


def _short_id(url: str | None) -> str:
    return (url or "").rsplit("/", 1)[-1]


def _parse_retry_after(value: str | None) -> float | None:
    try:
        return max(0.0, float(value)) if value is not None else None
    except ValueError:
        return None  # HTTP-date form: fall back to exponential backoff


def abstract_from_inverted_index(index: dict[str, list[int]] | None) -> str | None:
    """OpenAlex ships abstracts as {word: [positions]}; reconstruct text."""
    if not index:
        return None
    positions: list[tuple[int, str]] = []
    for word, indices in index.items():
        for i in indices:
            positions.append((i, word))
    if not positions:
        return None
    positions.sort()
    size = positions[-1][0] + 1
    if size > MAX_ABSTRACT_WORDS:
        return None
    words = [""] * size
    for i, word in positions:
        words[i] = word
    return " ".join(words).strip() or None


def normalize_work(raw: dict[str, Any]) -> PaperRecord | None:
    """Map a raw OpenAlex work to a PaperRecord; None for unusable records."""
    short = _short_id(raw.get("id"))
    title = raw.get("display_name") or raw.get("title")
    if not short.startswith("W") or not title:
        return None

    authors: list[AuthorshipRecord] = []
    for authorship in (raw.get("authorships") or [])[:MAX_AUTHORS]:
        author = authorship.get("author") or {}
        aid = _short_id(author.get("id"))
        name = author.get("display_name")
        if not aid.startswith("A") or not name:
            continue
        institutions: list[InstitutionRef] = []
        for inst in authorship.get("institutions") or []:
            iid = _short_id(inst.get("id"))
            if iid.startswith("I") and inst.get("display_name"):
                institutions.append(
                    InstitutionRef(
                        id=f"openalex:{iid}",
                        name=inst["display_name"],
                        ror=inst.get("ror"),
                        country_code=inst.get("country_code"),
                    )
                )
        authors.append(
            AuthorshipRecord(
                author=AuthorRef(
                    id=f"openalex:{aid}",
                    name=name,
                    orcid=_short_id(author.get("orcid")) or None,
                ),
                institutions=institutions,
                position=authorship.get("author_position"),
            )
        )

    concepts_raw = [
        c for c in (raw.get("concepts") or []) if (c.get("score") or 0) >= CONCEPT_MIN_SCORE
    ]
    concepts_raw.sort(key=lambda c: c.get("score") or 0, reverse=True)
    concepts: list[ConceptRef] = []
    for c in concepts_raw[:MAX_CONCEPTS]:
        cid = _short_id(c.get("id"))
        if cid.startswith("C") and c.get("display_name"):
            concepts.append(
                ConceptRef(id=f"openalex:{cid}", name=c["display_name"], level=c.get("level"), score=c.get("score"))
            )

    field_raw = (raw.get("primary_topic") or {}).get("field") or {}
    fid = _short_id(str(field_raw.get("id"))) if field_raw.get("id") else ""
    field = (
        FieldRef(id=f"openalex:field:{fid}", name=field_raw["display_name"])
        if fid and field_raw.get("display_name")
        else None
    )

    source = (raw.get("primary_location") or {}).get("source") or {}
    references = [
        f"openalex:{_short_id(w)}"
        for w in (raw.get("referenced_works") or [])[:MAX_REFERENCES]
        if _short_id(w).startswith("W")
    ]
    doi = (raw.get("doi") or "").replace("https://doi.org/", "").lower() or None

    return PaperRecord(
        id=f"openalex:{short}",
        source="openalex",
        source_url=raw.get("id"),
        title=title,
        abstract=abstract_from_inverted_index(raw.get("abstract_inverted_index")),
        doi=doi,
        publication_year=raw.get("publication_year"),
        publication_date=raw.get("publication_date"),
        language=raw.get("language"),
        cited_by_count=raw.get("cited_by_count"),
        venue_id=_short_id(source.get("id")) or None,
        venue_name=source.get("display_name"),
        authors=authors,
        concepts=concepts,
        field=field,
        references=references,
    )


class OpenAlexConnector(SourceConnector):
    def __init__(
        self,
        settings: Settings,
        *,
        transport: httpx.BaseTransport | None = None,  # test injection (MockTransport)
    ) -> None:
        self._email = settings.openalex.email
        self._timeout = settings.external_api.timeout
        self._max_attempts = settings.external_api.max_retries + 1
        self._semaphore = asyncio.Semaphore(settings.concurrency.max_concurrent_external_requests)
        self._limiter = AsyncRateLimiter(settings.external_api.rate_limit)
        self._transport = transport
        self._client: httpx.AsyncClient | None = None
        self._backoff = wait_exponential_jitter(initial=1.0, max=10.0)

    async def __aenter__(self) -> "OpenAlexConnector":
        self._client = httpx.AsyncClient(
            base_url=BASE_URL,
            timeout=self._timeout,
            transport=self._transport,
            headers={"User-Agent": "ResearchGraph-AI (https://github.com/researchgraph-ai)"},
        )
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def iter_pages(self, request: OpenAlexIngestionRequest) -> AsyncIterator[list[dict]]:
        cursor = "*"
        fetched = 0
        while fetched < request.max_results:
            params: dict[str, Any] = {
                "search": request.query,
                "per-page": min(PAGE_SIZE, request.max_results - fetched),
                "cursor": cursor,
                "select": SELECT_FIELDS,
            }
            filters = []
            if request.from_year is not None:
                filters.append(f"from_publication_date:{request.from_year}-01-01")
            if request.to_year is not None:
                filters.append(f"to_publication_date:{request.to_year}-12-31")
            if filters:
                params["filter"] = ",".join(filters)
            if self._email:
                params["mailto"] = self._email

            page = await self._fetch_page(params)
            results = page.get("results") or []
            if not results:
                return
            fetched += len(results)
            yield results
            cursor = (page.get("meta") or {}).get("next_cursor")
            if not cursor:
                return

    # ------------------------------------------------------------------ internal

    def _wait_strategy(self, retry_state: RetryCallState) -> float:
        exc = retry_state.outcome.exception() if retry_state.outcome else None
        retry_after = getattr(exc, "retry_after", None)
        if retry_after is not None:
            return min(float(retry_after), 30.0)
        return self._backoff(retry_state)

    async def _fetch_page(self, params: dict[str, Any]) -> dict[str, Any]:
        try:
            async for attempt in AsyncRetrying(
                stop=stop_after_attempt(self._max_attempts),
                wait=self._wait_strategy,
                retry=retry_if_exception_type((httpx.TransportError, UpstreamError)),
                reraise=True,
            ):
                with attempt:
                    return await self._request_page(params)
        except httpx.TransportError as exc:
            raise UpstreamError("OpenAlex connection failed.") from exc
        raise AppError("OpenAlex request failed.")  # unreachable safety net

    async def _request_page(self, params: dict[str, Any]) -> dict[str, Any]:
        if self._client is None:
            raise AppError("Connector used outside its async context.")
        async with self._semaphore:
            await self._limiter.acquire()
            response = await self._client.get("/works", params=params)
        if response.status_code == 429:
            raise SourceRateLimited(
                retry_after=_parse_retry_after(response.headers.get("Retry-After"))
            )
        if response.status_code >= 500:
            raise UpstreamError(f"OpenAlex returned {response.status_code}.")
        if response.status_code >= 400:
            raise SourceError(f"OpenAlex rejected the request ({response.status_code}).")
        data: dict[str, Any] = response.json()
        return data