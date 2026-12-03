"""Separator-hierarchy chunking (paragraphs -> lines -> sentences -> words)."""

from __future__ import annotations

from src.chunking.base import BaseChunker, pack_units, word_count

_SEPARATORS = ("\n\n", "\n", ". ", " ")


class RecursiveChunker(BaseChunker):
    def split(self, text: str) -> list[str]:
        units = self._explode(text, _SEPARATORS)
        return pack_units(
            units,
            target=self._cfg.chunk_size,
            overlap=self._cfg.chunk_overlap,
            min_words=self._cfg.chunk_min_size,
            max_words=self._cfg.chunk_max_size,
            break_on_cohesion=False,
        )

    def _explode(self, text: str, separators: tuple[str, ...]) -> list[str]:
        pieces = [p.strip() for p in (text.split(separators[0]) if separators else [text]) if p.strip()]
        out: list[str] = []
        for piece in pieces:
            if word_count(piece) > self._cfg.chunk_size and len(separators) > 1:
                out.extend(self._explode(piece, separators[1:]))
            else:
                out.append(piece)
        return out