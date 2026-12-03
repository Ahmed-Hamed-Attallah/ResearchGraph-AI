"""Chunking + quality gate tests (deterministic, no ML dependencies)."""

from __future__ import annotations

import pytest

from src.chunking.chunker import chunk_text
from src.chunking.quality_gate import QualityGate
from src.chunking.recursive_chunker import RecursiveChunker
from src.chunking.semantic_chunker import SemanticChunker
from src.chunking.strategies import build_chunker
from src.config import Settings
from src.config.ingestion import ChunkingSettings

pytestmark = pytest.mark.unit

TOPIC_A = "Graph neural networks model relationships between entities in structured data. " * 6
TOPIC_B = "Clinical trials evaluate interventions for patient safety and regulatory approval. " * 6
ARABIC = "تُعد الشبكات العصبية البيانية من أهم تقنيات الذكاء الاصطناعي الحديثة. " * 8


def small_settings(**chunk_kwargs) -> Settings:
    defaults = {"chunk_size": 100, "chunk_overlap": 20, "chunk_min_size": 20, "chunk_max_size": 200}
    defaults.update(chunk_kwargs)
    return Settings(chunking=ChunkingSettings(**defaults))


def test_semantic_chunker_bounds_and_overlap() -> None:
    cfg = small_settings().chunking
    chunks = SemanticChunker(cfg).split(TOPIC_A + TOPIC_B)
    assert len(chunks) >= 2
    assert all(len(c.split()) <= cfg.chunk_max_size for c in chunks)
    shared = set(chunks[0].split()) & set(chunks[1].split())
    assert shared  # sentence-aligned overlap present


def test_recursive_chunker_respects_target() -> None:
    cfg = small_settings().chunking
    chunks = RecursiveChunker(cfg).split("para one. " * 30 + "\n\npara two. " * 30)
    assert chunks and all(len(c.split()) <= cfg.chunk_max_size for c in chunks)


def test_arabic_text_chunks_and_passes_gate() -> None:
    settings = small_settings()
    records = chunk_text(ARABIC, "openalex:W99", settings)
    assert records
    assert all(r.quality_score >= settings.chunking.chunk_quality_min_score for r in records)


def test_quality_gate_rejects_url_spam_and_short() -> None:
    gate = QualityGate(small_settings().chunking)
    assert gate.score(" ".join(f"https://example.com/{i}" for i in range(30))) < 0.5
    assert gate.score("hi") < 0.5
    assert gate.score(TOPIC_A) >= 0.5


def test_chunk_ids_are_contiguous_after_gating() -> None:
    settings = small_settings()
    text = TOPIC_A + " " + " ".join(f"https://spam.example/{i}" for i in range(40)) + " " + TOPIC_B
    records = chunk_text(text, "openalex:W1", settings)
    assert [r.index for r in records] == list(range(len(records)))
    assert all(r.id == f"openalex:W1:c{r.index:04d}" for r in records)


def test_unimplemented_strategy_fails_loudly() -> None:
    with pytest.raises(ValueError, match="not implemented"):
        build_chunker(ChunkingSettings(strategy="scientific"))