"""Sentence-aware chunking with lexical-cohesion topic-shift detection.

Dependency-free and deterministic. Embedding-based semantic segmentation is a
future enhancement gated by benchmarks (TECH_STACK §17).
"""

from __future__ import annotations

import re

from src.chunking.base import BaseChunker, pack_units

_SENTENCE_RE = re.compile(r"[^.!?؟\n]+[.!?؟]?", re.UNICODE)


class SemanticChunker(BaseChunker):
    def split(self, text: str) -> list[str]:
        sentences = [m.group().strip() for m in _SENTENCE_RE.finditer(text) if m.group().strip()]
        if not sentences:
            return []
        return pack_units(
            sentences,
            target=self._cfg.chunk_size,
            overlap=self._cfg.chunk_overlap,
            min_words=self._cfg.chunk_min_size,
            max_words=self._cfg.chunk_max_size,
            break_on_cohesion=True,
        )