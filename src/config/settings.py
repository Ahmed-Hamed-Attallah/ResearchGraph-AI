"""Application settings composition and cross-domain validation.

Each section is an independent BaseSettings that reads its own env vars from
the shared .env file. `Settings` composes them and enforces cross-domain
invariants (production hardening, pool/concurrency alignment, ...).
"""

from __future__ import annotations

import logging
import re
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from pydantic import Field, field_validator, model_validator

from src.config.concurrency import ConcurrencySettings, QueueSettings, StreamingSettings, WorkerSettings
from src.config.constants import (
    MIN_SECRET_KEY_LENGTH,
    PLACEHOLDER_SECRET_VALUES,
    LLMProvider,
)
from src.config.database import CacheSettings, Neo4jSettings, RedisSettings
from src.config.embeddings import EmbeddingSettings, RerankerSettings
from src.config.environments import DeploymentSettings, EnvSettings, Environment
from src.config.ingestion import (
    ArxivSettings,
    ChunkingSettings,
    CrossrefSettings,
    ExternalAPISettings,
    ExtractionSettings,
    IngestionSettings,
    OpenAlexSettings,
)
from src.config.llm import (
    AnthropicSettings,
    GenerationSettings,
    GoogleSettings,
    GroqSettings,
    LLMSettings,
    OllamaSettings,
    OpenAISettings,
)
from src.config.logging import LoggingSettings
from src.config.retrieval import QueryIntelligenceSettings, RetrievalSettings
from src.config.security import SecuritySettings

_logger = logging.getLogger("src.config")
_URL_RE = re.compile(r"^https?://[^\s]+$")


class AppSettings(EnvSettings):
    app_name: str = "ResearchGraph-AI"
    app_version: str = "0.1.0"
    app_env: Environment = Environment.DEVELOPMENT
    debug: bool = False
    timezone: str = "Africa/Cairo"
    host: str = "0.0.0.0"
    port: int = Field(default=8000, ge=1, le=65_535)
    api_v1_prefix: str = "/api/v1"
    frontend_url: str = "http://localhost:5173"
    backend_url: str = "http://localhost:8000"

    @field_validator("timezone")
    @classmethod
    def _valid_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except Exception as exc:
            raise ValueError(f"unknown TIMEZONE {value!r} (use an IANA name, e.g. Africa/Cairo)") from exc
        return value

    @field_validator("frontend_url", "backend_url")
    @classmethod
    def _valid_url(cls, value: str) -> str:
        if not _URL_RE.match(value):
            raise ValueError("must be an http(s) URL")
        return value.rstrip("/")

    @field_validator("api_v1_prefix")
    @classmethod
    def _valid_prefix(cls, value: str) -> str:
        if not value.startswith("/") or value.endswith("/"):
            raise ValueError("API_V1_PREFIX must start with '/' and not end with '/'")
        return value


class EvaluationSettings(EnvSettings):
    evaluation_enabled: bool = True
    evaluation_dataset_path: Path = Path("data/evaluation")
    evaluation_top_k: int = Field(default=10, ge=1, le=100)
    retrieval_evaluation_enabled: bool = True
    generation_evaluation_enabled: bool = True
    citation_evaluation_enabled: bool = True


class MonitoringSettings(EnvSettings):
    metrics_enabled: bool = True
    prometheus_enabled: bool = False
    health_check_enabled: bool = True
    detailed_health_check_enabled: bool = True


class FeatureFlagsSettings(EnvSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "FEATURE_"}

    authentication: bool = True
    research_chat: bool = True
    graph_explorer: bool = True
    paper_discovery: bool = True
    author_intelligence: bool = False
    research_comparison: bool = False
    research_analytics: bool = False


class Settings(EnvSettings):
    """Root settings object. Instantiate via `get_settings()`."""

    app: AppSettings = Field(default_factory=AppSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    neo4j: Neo4jSettings = Field(default_factory=Neo4jSettings)
    llm: LLMSettings = Field(default_factory=LLMSettings)
    ollama: OllamaSettings = Field(default_factory=OllamaSettings)
    groq: GroqSettings = Field(default_factory=GroqSettings)
    openai: OpenAISettings = Field(default_factory=OpenAISettings)
    anthropic: AnthropicSettings = Field(default_factory=AnthropicSettings)
    google: GoogleSettings = Field(default_factory=GoogleSettings)
    embedding: EmbeddingSettings = Field(default_factory=EmbeddingSettings)
    reranker: RerankerSettings = Field(default_factory=RerankerSettings)
    retrieval: RetrievalSettings = Field(default_factory=RetrievalSettings)
    query: QueryIntelligenceSettings = Field(default_factory=QueryIntelligenceSettings)
    ingestion: IngestionSettings = Field(default_factory=IngestionSettings)
    openalex: OpenAlexSettings = Field(default_factory=OpenAlexSettings)
    arxiv: ArxivSettings = Field(default_factory=ArxivSettings)
    crossref: CrossrefSettings = Field(default_factory=CrossrefSettings)
    external_api: ExternalAPISettings = Field(default_factory=ExternalAPISettings)
    chunking: ChunkingSettings = Field(default_factory=ChunkingSettings)
    extraction: ExtractionSettings = Field(default_factory=ExtractionSettings)
    generation: GenerationSettings = Field(default_factory=GenerationSettings)
    concurrency: ConcurrencySettings = Field(default_factory=ConcurrencySettings)
    queue: QueueSettings = Field(default_factory=QueueSettings)
    streaming: StreamingSettings = Field(default_factory=StreamingSettings)
    worker: WorkerSettings = Field(default_factory=WorkerSettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    cache: CacheSettings = Field(default_factory=CacheSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    evaluation: EvaluationSettings = Field(default_factory=EvaluationSettings)
    monitoring: MonitoringSettings = Field(default_factory=MonitoringSettings)
    deployment: DeploymentSettings = Field(default_factory=DeploymentSettings)
    features: FeatureFlagsSettings = Field(default_factory=FeatureFlagsSettings)

    # ------------------------------------------------------------------ helpers

    @property
    def is_production(self) -> bool:
        return self.app.app_env is Environment.PRODUCTION

    @property
    def is_development(self) -> bool:
        return self.app.app_env is Environment.DEVELOPMENT

    @property
    def is_testing(self) -> bool:
        return self.app.app_env is Environment.TESTING

    @property
    def effective_frontend_url(self) -> str:
        if self.is_production and self.deployment.production_frontend_url:
            return self.deployment.production_frontend_url.rstrip("/")
        return self.app.frontend_url

    @property
    def effective_cors_origins(self) -> list[str]:
        origins = list(self.security.cors_allowed_origins)
        if self.is_production and self.deployment.production_frontend_url:
            url = self.deployment.production_frontend_url.rstrip("/")
            if url not in origins:
                origins.append(url)
        return origins

    @property
    def llm_fallback_available(self) -> bool:
        """True only if fallback is enabled AND its provider is usable."""
        if not self.llm.fallback_enabled or self.llm.fallback_provider is None:
            return False
        provider = self.llm.fallback_provider
        if provider is LLMProvider.OLLAMA:
            return True
        config = {
            LLMProvider.GROQ: self.groq,
            LLMProvider.OPENAI: self.openai,
            LLMProvider.ANTHROPIC: self.anthropic,
            LLMProvider.GOOGLE: self.google,
        }[provider]
        return config.is_configured

    def ensure_runtime_directories(self) -> list[Path]:
        """Create data/log directories. Call from app lifespan, not import."""
        paths = [self.logging.file_path.parent, *self.ingestion.data_dirs]
        for path in paths:
            path.mkdir(parents=True, exist_ok=True)
        return paths

    def safe_dump(self) -> dict:
        """JSON-safe dump with secrets masked, suitable for startup logs."""
        return self.model_dump(mode="json")

    # -------------------------------------------------------------- validation

    @model_validator(mode="after")
    def _validate_cross_domain(self) -> "Settings":
        errors: list[str] = []
        secret = self.security.secret_key.get_secret_value()

        if self.is_production:
            if self.app.debug:
                errors.append("DEBUG must be false in production")
            if secret in PLACEHOLDER_SECRET_VALUES or len(secret) < MIN_SECRET_KEY_LENGTH:
                errors.append(
                    f"SECRET_KEY must be a non-placeholder value of at least {MIN_SECRET_KEY_LENGTH} characters in production"
                )
            if self.neo4j.password.get_secret_value() in PLACEHOLDER_SECRET_VALUES:
                errors.append("NEO4J_PASSWORD must be a real credential in production")
            if not self.effective_cors_origins:
                errors.append("CORS_ALLOWED_ORIGINS must be configured in production")
            if self.llm.fallback_enabled and not self.llm_fallback_available:
                errors.append("LLM fallback is enabled but the fallback provider lacks credentials/model")
            if self.monitoring.detailed_health_check_enabled:
                _logger.warning("Detailed health checks are enabled in production; restrict them to authenticated operators.")
        else:
            if secret in PLACEHOLDER_SECRET_VALUES:
                _logger.warning("SECRET_KEY is a placeholder. Acceptable in %s; never deploy it.", self.app.app_env.value)
            if self.llm.fallback_enabled and not self.llm_fallback_available:
                _logger.warning(
                    "LLM fallback to '%s' is enabled but not configured; fallback will be unavailable at runtime.",
                    self.llm.fallback_provider.value if self.llm.fallback_provider else "unset",
                )

        if self.concurrency.max_concurrent_neo4j_requests > self.neo4j.max_connection_pool_size:
            errors.append("MAX_CONCURRENT_NEO4J_REQUESTS cannot exceed NEO4J_MAX_CONNECTION_POOL_SIZE")

        if self.ingestion.enabled and self.ingestion.max_file_size_mb > self.security.max_request_body_size_mb:
            _logger.warning(
                "INGESTION_MAX_FILE_SIZE_MB=%s exceeds MAX_REQUEST_BODY_SIZE_MB=%s; "
                "uploads above the body limit will be rejected. Align the two limits.",
                self.ingestion.max_file_size_mb,
                self.security.max_request_body_size_mb,
            )

        if errors:
            raise ValueError("; ".join(errors))
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached settings accessor used by FastAPI dependencies and services."""
    return Settings()