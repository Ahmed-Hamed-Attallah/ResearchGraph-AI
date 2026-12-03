"""Repository base class."""

from __future__ import annotations

from src.graph.client import Neo4jClient


class BaseRepository:
    def __init__(self, client: Neo4jClient) -> None:
        self._client = client