"""Embedding model contract (sync encode; async orchestration lives above)."""

from __future__ import annotations

from typing import Protocol


class EmbeddingModel(Protocol):
    def encode(self, texts: list[str], batch_size: int) -> list[list[float]]: ...