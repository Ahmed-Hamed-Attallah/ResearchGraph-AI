"""Retrieval and query-intelligence configuration."""

from __future__ import annotations

from pydantic import Field

from src.config.constants import MAX_GRAPH_DEPTH_CAP
from src.config.environments import EnvSettings


class RetrievalSettings(EnvSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "RETRIEVAL_"}

    top_k: int = Field(default=10, ge=1, le=100)
    vector_top_k: int = Field(default=20, ge=1, le=200)
    keyword_top_k: int = Field(default=20, ge=1, le=200)
    graph_top_k: int = Field(default=20, ge=1, le=200)
    score_threshold: float = Field(default=0.35, ge=0.0, le=1.0)
    timeout: float = Field(default=20.0, gt=0, le=300)
    max_context_tokens: int = Field(default=6000, ge=512, le=128_000)

    # Graph/hybrid knobs live outside the RETRIEVAL_ namespace in .env.
    graph_max_depth: int = Field(default=3, ge=1, le=MAX_GRAPH_DEPTH_CAP, validation_alias="GRAPH_MAX_DEPTH")
    graph_max_nodes: int = Field(default=100, ge=1, le=1000, validation_alias="GRAPH_MAX_NODES")
    hybrid_enabled: bool = Field(default=True, validation_alias="HYBRID_RETRIEVAL_ENABLED")
    rrf_k: int = Field(default=60, ge=1, le=1000, validation_alias="RRF_K")


class QueryIntelligenceSettings(EnvSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "QUERY_"}

    language_detection_enabled: bool = True
    translation_enabled: bool = True
    expansion_enabled: bool = True
    decomposition_enabled: bool = True
    max_subqueries: int = Field(default=5, ge=1, le=10)
    max_entities: int = Field(default=20, ge=1, le=50)
    max_plan_retries: int = Field(default=2, ge=0, le=5)
    clarification_enabled: bool = True
    preserve_user_language: bool = True