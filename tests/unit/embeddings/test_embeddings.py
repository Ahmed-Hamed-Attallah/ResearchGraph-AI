"""Embedding orchestration tests with a fake model (no torch required)."""

from __future__ import annotations

import asyncio
import math
import threading
import time

import pytest

from src.config import Settings
from src.config.concurrency import ConcurrencySettings
from src.config.embeddings import EmbeddingSettings
from src.core.exceptions import AppError
from src.embeddings.embedding_cache import EmbeddingCache
from src.embeddings.embedding_generator import EmbeddingGenerator

pytestmark = pytest.mark.unit


class FakeModel:
    def __init__(self, dim: int = 4, delay: float = 0.0) -> None:
        self.dim = dim
        self.delay = delay
        self.calls: list[list[str]] = []
        self._lock = threading.Lock()
        self.active = 0
        self.peak = 0

    def encode(self, texts: list[str], batch_size: int) -> list[list[float]]:
        with self._lock:
            self.calls.append(list(texts))
            self.active += 1
            self.peak = max(self.peak, self.active)
        if self.delay:
            time.sleep(self.delay)
        with self._lock:
            self.active -= 1
        return [[float(len(t)), 1.0, 2.0, 3.0][: self.dim] for t in texts]


def make_settings(**emb_kwargs) -> Settings:
    defaults = {"model": "test-model", "dimension": 4, "batch_size": 2}
    defaults.update(emb_kwargs)
    return Settings(
        embedding=EmbeddingSettings(**defaults),
        concurrency=ConcurrencySettings(max_concurrent_embedding_requests=2),
    )


async def test_prefixes_batching_and_normalization() -> None:
    model = FakeModel()
    gen = EmbeddingGenerator(make_settings(), model=model)
    vectors = await gen.embed_documents(["a", "bb", "ccc", "dddd", "eeeee"])
    assert [len(c) for c in model.calls] == [2, 2, 1]
    assert all(t.startswith("passage:") for call in model.calls for t in call)
    assert all(abs(math.sqrt(sum(x * x for x in v)) - 1.0) < 1e-9 for v in vectors)
    query = await gen.embed_query("question")
    assert model.calls[-1] == ["query:question"]
    assert len(query) == 4


async def test_dimension_mismatch_raises() -> None:
    gen = EmbeddingGenerator(make_settings(dimension=8), model=FakeModel(dim=4))
    with pytest.raises(AppError, match="dimension mismatch"):
        await gen.embed_documents(["text"])


async def test_cache_avoids_reencoding() -> None:
    model = FakeModel()
    gen = EmbeddingGenerator(make_settings(), model=model)
    await gen.embed_documents(["same text"])
    await gen.embed_documents(["same text"])
    assert len(model.calls) == 1


async def test_embedding_concurrency_is_bounded() -> None:
    model = FakeModel(delay=0.05)
    gen = EmbeddingGenerator(make_settings(batch_size=1), model=model)
    await asyncio.gather(*(gen.embed_documents([f"text {i}"]) for i in range(6)))
    assert model.peak <= 2


def test_lru_cache_evicts() -> None:
    cache = EmbeddingCache(enabled=True, max_size=2, model_id="m")
    for key in ("a", "b", "c"):
        cache.put(key, [1.0])
    assert cache.get("a") is None and cache.get("c") == [1.0]