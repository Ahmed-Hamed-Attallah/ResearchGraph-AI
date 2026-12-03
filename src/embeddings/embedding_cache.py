"""Bounded in-process LRU cache for embeddings (EMBEDDING_CACHE_*)."""

from __future__ import annotations

import hashlib
from collections import OrderedDict


class EmbeddingCache:
    def __init__(self, *, enabled: bool, max_size: int, model_id: str) -> None:
        self._enabled = enabled
        self._max_size = max_size
        self._model_id = model_id
        self._store: OrderedDict[str, list[float]] = OrderedDict()

    def key(self, text: str) -> str:
        return hashlib.sha256(f"{self._model_id}|{text}".encode("utf-8")).hexdigest()

    def get(self, key: str) -> list[float] | None:
        if not self._enabled or key not in self._store:
            return None
        self._store.move_to_end(key)
        return self._store[key]

    def put(self, key: str, vector: list[float]) -> None:
        if not self._enabled:
            return
        self._store[key] = vector
        self._store.move_to_end(key)
        while len(self._store) > self._max_size:
            self._store.popitem(last=False)