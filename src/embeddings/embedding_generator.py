"""Async embedding orchestration: prefixes, batching, normalization, bounds.

Covers document/query/batch embedding (text_embeddings/query_embeddings/
batch_embeddings in the target structure are methods here until size warrants
splitting). CPU-bound encode runs in a thread under a semaphore
(MAX_CONCURRENT_EMBEDDING_REQUESTS) so the event loop stays responsive.
"""

from __future__ import annotations

import asyncio
import math

import anyio
import structlog

from src.config.settings import Settings
from src.core.exceptions import AppError
from src.embeddings.base import EmbeddingModel
from src.embeddings.embedding_cache import EmbeddingCache
from src.embeddings.model_manager import SentenceTransformerManager

_log = structlog.get_logger("src.embeddings")


class EmbeddingGenerator:
    def __init__(self, settings: Settings, *, model: EmbeddingModel | None = None) -> None:
        self._cfg = settings.embedding
        self._model = model if model is not None else SentenceTransformerManager(settings)
        self._semaphore = asyncio.Semaphore(settings.concurrency.max_concurrent_embedding_requests)
        self._cache = EmbeddingCache(
            enabled=self._cfg.cache_enabled,
            max_size=self._cfg.cache_size,
            model_id=self._cfg.model,
        )

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return await self._embed(texts, self._cfg.document_prefix)

    async def embed_query(self, text: str) -> list[float]:
        return (await self._embed([text], self._cfg.query_prefix))[0]

    async def _embed(self, texts: list[str], prefix: str) -> list[list[float]]:
        if not texts:
            return []
        results: dict[int, list[float]] = {}
        missing: list[int] = []
        for i, text in enumerate(texts):
            cached = self._cache.get(self._cache.key(prefix + text))
            if cached is not None:
                results[i] = cached
            else:
                missing.append(i)

        for start in range(0, len(missing), self._cfg.batch_size):
            batch = missing[start : start + self._cfg.batch_size]
            payload = [prefix + texts[i] for i in batch]
            async with self._semaphore:
                vectors = await anyio.to_thread.run_sync(self._model.encode, payload, self._cfg.batch_size)
            if len(vectors) != len(batch):
                raise AppError("Embedding provider returned an unexpected result count.")
            for i, vector in zip(batch, vectors, strict=True):
                vector = self._validate_and_normalize(vector)
                results[i] = vector
                self._cache.put(self._cache.key(prefix + texts[i]), vector)
        return [results[i] for i in range(len(texts))]

    def _validate_and_normalize(self, vector: list[float]) -> list[float]:
        if len(vector) != self._cfg.dimension:
            raise AppError(
                f"Embedding dimension mismatch: model produced {len(vector)}, "
                f"config expects {self._cfg.dimension}."
            )
        if not self._cfg.normalize:
            return vector
        norm = math.sqrt(sum(x * x for x in vector)) or 1.0
        return [x / norm for x in vector]