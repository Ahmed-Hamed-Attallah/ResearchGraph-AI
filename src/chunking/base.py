"""Chunker contract + shared packing helpers.

Sizes are WORD budgets (CHUNK_SIZE / CHUNK_OVERLAP / CHUNK_MIN_SIZE /
CHUNK_MAX_SIZE). Packing is a sliding window over units (sentences or
separator pieces) with sentence-aligned overlap; termination is guaranteed
because the window start strictly advances.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod

from src.config.ingestion import ChunkingSettings

COHESION_BREAK = 0.08  # Jaccard below this between adjacent sentences => topic shift
_WORD_RE = re.compile(r"\S+")


def word_count(text: str) -> int:
    return len(_WORD_RE.findall(text))


def content_words(text: str) -> set[str]:
    return {w.lower() for w in _WORD_RE.findall(text) if len(w) > 3 and w.isalpha()}


def cohesion(a: str, b: str) -> float:
    wa, wb = content_words(a), content_words(b)
    if not wa or not wb:
        return 1.0
    return len(wa & wb) / len(wa | wb)


def split_oversized(units: list[str], max_words: int) -> list[str]:
    out: list[str] = []
    for unit in units:
        words = unit.split()
        if len(words) <= max_words:
            out.append(unit)
        else:
            out.extend(" ".join(words[i : i + max_words]) for i in range(0, len(words), max_words))
    return out


def pack_units(
    units: list[str],
    *,
    target: int,
    overlap: int,
    min_words: int,
    max_words: int,
    break_on_cohesion: bool,
) -> list[str]:
    units = split_oversized(units, max_words)
    sizes = [word_count(u) for u in units]
    chunks: list[str] = []
    i, n = 0, len(units)
    while i < n:
        j, words = i, 0
        while j < n:
            if words + sizes[j] > target and words > 0:
                break
            if break_on_cohesion and words >= min_words and cohesion(units[j - 1], units[j]) < COHESION_BREAK:
                break
            words += sizes[j]
            j += 1
            if words >= target:
                break
        if j == i:
            j = i + 1
        chunks.append(" ".join(units[i:j]))
        if j >= n:
            break
        k, back = j, 0
        while k > i + 1 and back + sizes[k - 1] <= overlap:
            back += sizes[k - 1]
            k -= 1
        i = k if k > i else j
    return chunks


class BaseChunker(ABC):
    def __init__(self, cfg: ChunkingSettings) -> None:
        self._cfg = cfg

    @abstractmethod
    def split(self, text: str) -> list[str]: ...