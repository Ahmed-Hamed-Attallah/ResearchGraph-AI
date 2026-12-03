"""Connector contract. Connectors yield RAW pages; normalization is separate."""

from __future__ import annotations

from abc import ABC, abstractmethod
from types import TracebackType
from typing import AsyncIterator

from src.schemas.ingestion import OpenAlexIngestionRequest


class SourceConnector(ABC):
    @abstractmethod
    async def __aenter__(self) -> "SourceConnector": ...

    @abstractmethod
    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...

    @abstractmethod
    def iter_pages(self, request: OpenAlexIngestionRequest) -> AsyncIterator[list[dict]]:
        """Yield pages of raw source records, respecting rate/size budgets."""
        ...