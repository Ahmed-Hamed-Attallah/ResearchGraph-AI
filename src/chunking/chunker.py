"""Chunking facade: clean -> split -> quality gate -> stable records.

Indices are assigned AFTER gating so kept chunks are contiguous (pruning by
keep_count is therefore safe).
"""

from __future__ import annotations

from src.chunking.chunk_metadata import build_record
from src.chunking.quality_gate import QualityGate
from src.chunking.strategies import build_chunker
from src.config.settings import Settings
from src.preprocessing.cleaning import clean_text
from src.schemas.chunk import ChunkRecord


def chunk_text(text: str, paper_id: str, settings: Settings) -> list[ChunkRecord]:
    corpus = clean_text(text)
    if not corpus:
        return []
    cfg = settings.chunking
    pieces = build_chunker(cfg).split(corpus)
    gate = QualityGate(cfg)
    records: list[ChunkRecord] = []
    for piece in pieces:
        score = gate.score(piece)
        if cfg.chunk_quality_gate_enabled and score < cfg.chunk_quality_min_score:
            continue
        records.append(
            build_record(
                paper_id=paper_id,
                index=len(records),
                text=piece,
                corpus=corpus,
                strategy=cfg.strategy.value,
                quality_score=score,
            )
        )
    return records