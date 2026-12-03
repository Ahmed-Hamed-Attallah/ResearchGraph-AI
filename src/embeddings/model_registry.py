"""Model versioning metadata (TECH_STACK §6: changing models requires re-embedding)."""

from __future__ import annotations

from dataclasses import dataclass

from src.config.constants import KNOWN_EMBEDDING_DIMENSIONS
from src.config.embeddings import EmbeddingSettings


@dataclass(frozen=True)
class EmbeddingModelInfo:
    name: str
    dimension: int
    query_prefix: str
    document_prefix: str


def describe(cfg: EmbeddingSettings) -> EmbeddingModelInfo:
    return EmbeddingModelInfo(
        name=cfg.model,
        dimension=KNOWN_EMBEDDING_DIMENSIONS.get(cfg.model, cfg.dimension),
        query_prefix=cfg.query_prefix,
        document_prefix=cfg.document_prefix,
    )