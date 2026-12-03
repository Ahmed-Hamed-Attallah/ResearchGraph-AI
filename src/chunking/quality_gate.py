"""Deterministic, language-agnostic chunk quality scoring (0..1).

Signals: length adequacy, alphabetic ratio (str.isalpha covers Arabic),
lexical diversity, URL density. Heavy boilerplate/URL spam is penalized.
"""

from __future__ import annotations

import re

from src.config.ingestion import ChunkingSettings

_URL_RE = re.compile(r"https?://\S+")


class QualityGate:
    def __init__(self, cfg: ChunkingSettings) -> None:
        self._min_words = cfg.chunk_min_size

    def score(self, text: str) -> float:
        words = text.split()
        n = len(words)
        if n == 0:
            return 0.0
        length = min(1.0, n / max(1, self._min_words))
        nonspace = [c for c in text if not c.isspace()]
        alpha = sum(c.isalpha() for c in nonspace) / max(1, len(nonspace))
        diversity = len({w.lower() for w in words}) / n
        url_ratio = sum(len(m.group()) for m in _URL_RE.finditer(text)) / max(1, len(text))
        score = 0.3 * length + 0.3 * alpha + 0.2 * diversity + 0.2 * (1.0 - url_ratio)
        if url_ratio > 0.3:
            score *= 0.4
        if alpha < 0.5:
            score *= 0.5
        return round(score, 4)

    def passes(self, text: str) -> bool:
        return self.score(text) >= self._min_score

    @property
    def _min_score(self) -> float:
        return self._cfg_score

    # cfg score is injected below to keep the gate cheap to construct
    def __init_subclass__(cls) -> None:  # pragma: no cover
        pass