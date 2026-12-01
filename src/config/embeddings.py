"""Embedding and reranker configuration."""

from __future__ import annotations

from pydantic import Field, model_validator

from src.config.constants import KNOWN_EMBEDDING_DIMENSIONS, ComputeDevice, EmbeddingProvider
from src.config.environments import EnvSettings, OptionalStr


class EmbeddingSettings(EnvSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "EMBEDDING_"}

    provider: EmbeddingProvider = EmbeddingProvider.SENTENCE_TRANSFORMERS
    model: str = "intfloat/multilingual-e5-base"
    device: ComputeDevice = ComputeDevice.CPU
    batch_size: int = Field(default=16, ge=1, le=256)
    dimension: int = Field(default=768, ge=8, le=4096)
    normalize: bool = True
    query_prefix: str = "query:"
    document_prefix: str = "passage:"
    cache_enabled: bool = True
    cache_size: int = Field(default=1000, ge=1, le=100_000)

    @model_validator(mode="after")
    def _validate_model_contract(self) -> "EmbeddingSettings":
        known = KNOWN_EMBEDDING_DIMENSIONS.get(self.model)
        if known is not None and self.dimension != known:
            raise ValueError(
                f"EMBEDDING_DIMENSION={self.dimension} does not match model {self.model!r} "
                f"(expected {known}). Changing models requires re-embedding the corpus."
            )
        if "e5" in self.model.lower() and (not self.query_prefix or not self.document_prefix):
            raise ValueError("E5 models require non-empty query/passage prefixes (e.g. 'query:', 'passage:')")
        return self


class RerankerSettings(EnvSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "RERANKER_"}

    enabled: bool = False
    model: OptionalStr = None
    device: ComputeDevice = ComputeDevice.CPU
    top_k: int = Field(default=10, ge=1, le=100)
    batch_size: int = Field(default=8, ge=1, le=64)

    @model_validator(mode="after")
    def _enabled_needs_model(self) -> "RerankerSettings":
        if self.enabled and not self.model:
            raise ValueError("RERANKER_MODEL is required when RERANKER_ENABLED=true")
        return self