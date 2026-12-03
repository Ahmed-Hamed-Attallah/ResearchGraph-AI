"""Strategy factory. Unimplemented strategies fail loudly, never silently."""

from __future__ import annotations

from src.chunking.base import BaseChunker
from src.chunking.recursive_chunker import RecursiveChunker
from src.chunking.semantic_chunker import SemanticChunker
from src.config.constants import ChunkingStrategy
from src.config.ingestion import ChunkingSettings


def build_chunker(cfg: ChunkingSettings) -> BaseChunker:
    if cfg.strategy is ChunkingStrategy.SEMANTIC:
        return SemanticChunker(cfg)
    if cfg.strategy is ChunkingStrategy.RECURSIVE:
        return RecursiveChunker(cfg)
    raise ValueError(
        f"Chunking strategy '{cfg.strategy.value}' is not implemented yet "
        "(planned with the full-text phase). Use 'semantic' or 'recursive'."
    )