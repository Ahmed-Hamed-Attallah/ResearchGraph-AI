"""Ingestion, external research sources, chunking, and extraction settings."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field, field_validator, model_validator

from src.config.constants import (
    SUPPORTED_UPLOAD_EXTENSIONS,
    ChunkingStrategy,
    EntityExtractionProvider,
)
from src.config.environments import EnvSettings, OptionalStr, StrList


class IngestionSettings(EnvSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "INGESTION_"}

    enabled: bool = True
    batch_size: int = Field(default=20, ge=1, le=500)
    max_concurrent_jobs: int = Field(default=2, ge=1, le=16)
    max_file_size_mb: int = Field(default=50, ge=1, le=500)
    allowed_extensions: StrList = Field(default_factory=lambda: ["pdf", "json", "txt", "md"])
    duplicate_check_enabled: bool = True
    retry_attempts: int = Field(default=3, ge=0, le=10)

    # Data directories live outside the INGESTION_ namespace in .env.
    raw_data_dir: Path = Field(default=Path("data/raw"), validation_alias="RAW_DATA_DIR")
    processed_data_dir: Path = Field(default=Path("data/processed"), validation_alias="PROCESSED_DATA_DIR")
    sample_data_dir: Path = Field(default=Path("data/samples"), validation_alias="SAMPLE_DATA_DIR")
    evaluation_data_dir: Path = Field(default=Path("data/evaluation"), validation_alias="EVALUATION_DATA_DIR")
    manifests_dir: Path = Field(default=Path("data/manifests"), validation_alias="MANIFESTS_DIR")

    @field_validator("allowed_extensions")
    @classmethod
    def _normalize_extensions(cls, value: list[str]) -> list[str]:
        cleaned = list(dict.fromkeys(v.strip().lower().lstrip(".") for v in value if v.strip()))
        if not cleaned:
            raise ValueError("INGESTION_ALLOWED_EXTENSIONS must not be empty")
        unsupported = set(cleaned) - SUPPORTED_UPLOAD_EXTENSIONS
        if unsupported:
            raise ValueError(f"unsupported extensions {sorted(unsupported)}; supported: {sorted(SUPPORTED_UPLOAD_EXTENSIONS)}")
        return cleaned

    @property
    def data_dirs(self) -> list[Path]:
        return [
            self.raw_data_dir,
            self.processed_data_dir,
            self.sample_data_dir,
            self.evaluation_data_dir,
            self.manifests_dir,
        ]


class _ContactSourceSettings(EnvSettings):
    enabled: bool = True
    email: OptionalStr = None  # polite-pool contact; optional but recommended

    @field_validator("email")
    @classmethod
    def _looks_like_email(cls, value: str | None) -> str | None:
        if value is not None and ("@" not in value or "." not in value.split("@")[-1]):
            raise ValueError("must be a valid contact email for the API polite pool")
        return value


class OpenAlexSettings(_ContactSourceSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "OPENALEX_"}


class CrossrefSettings(_ContactSourceSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "CROSSREF_"}


class ArxivSettings(EnvSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "ARXIV_"}

    enabled: bool = True
    max_results: int = Field(default=100, ge=1, le=2000)


class ExternalAPISettings(EnvSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "EXTERNAL_API_"}

    timeout: float = Field(default=30.0, gt=0, le=300)
    max_retries: int = Field(default=3, ge=0, le=10)
    rate_limit: int = Field(default=5, ge=1, le=100)  # requests/second budget per connector


class ChunkingSettings(EnvSettings):
    strategy: ChunkingStrategy = Field(default=ChunkingStrategy.SEMANTIC, validation_alias="CHUNKING_STRATEGY")
    chunk_size: int = Field(default=500, ge=10, le=8192)
    chunk_overlap: int = Field(default=80, ge=0)
    chunk_min_size: int = Field(default=100, ge=1)
    chunk_max_size: int = Field(default=1000, ge=10)
    chunk_quality_gate_enabled: bool = True
    chunk_quality_min_score: float = Field(default=0.5, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def _sizes_consistent(self) -> "ChunkingSettings":
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("CHUNK_OVERLAP must be smaller than CHUNK_SIZE")
        if not (self.chunk_min_size <= self.chunk_size <= self.chunk_max_size):
            raise ValueError("require CHUNK_MIN_SIZE <= CHUNK_SIZE <= CHUNK_MAX_SIZE")
        return self


class ExtractionSettings(EnvSettings):
    entity_extraction_enabled: bool = True
    entity_extraction_provider: EntityExtractionProvider = EntityExtractionProvider.LLM
    relationship_extraction_enabled: bool = True
    entity_resolution_enabled: bool = True
    entity_confidence_threshold: float = Field(default=0.75, ge=0.0, le=1.0)
    relationship_confidence_threshold: float = Field(default=0.70, ge=0.0, le=1.0)