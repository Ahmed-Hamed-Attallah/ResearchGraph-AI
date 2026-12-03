"""Chunk domain records."""

from __future__ import annotations

from pydantic import BaseModel


class ChunkRecord(BaseModel):
    id: str
    paper_id: str
    index: int
    text: str
    word_count: int
    start_char: int
    end_char: int
    content_hash: str
    strategy: str
    quality_score: float