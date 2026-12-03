"""Chunk identity and provenance metadata."""

from __future__ import annotations

import hashlib

from src.schemas.chunk import ChunkRecord


def build_record(
    *, paper_id: str, index: int, text: str, corpus: str, strategy: str, quality_score: float
) -> ChunkRecord:
    start = max(corpus.find(text), 0)  # best-effort offset (overlap may repeat text)
    return ChunkRecord(
        id=f"{paper_id}:c{index:04d}",
        paper_id=paper_id,
        index=index,
        text=text,
        word_count=len(text.split()),
        start_char=start,
        end_char=start + len(text),
        content_hash=hashlib.sha256(text.encode("utf-8")).hexdigest()[:16],
        strategy=strategy,
        quality_score=quality_score,
    )