"""LLM provider and generation configuration."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field, field_validator, model_validator

from src.config.constants import LLMProvider, ResponseLanguage
from src.config.environments import EnvSettings, OptionalSecret, OptionalStr, blank_to_none


class LLMSettings(EnvSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "LLM_"}

    provider: LLMProvider = LLMProvider.OLLAMA
    fallback_enabled: bool = True
    fallback_provider: Annotated[LLMProvider | None, blank_to_none] = LLMProvider.GROQ
    temperature: float = Field(default=0.1, ge=0.0, le=2.0)
    max_tokens: int = Field(default=2048, ge=1, le=32_768)
    timeout: float = Field(default=60.0, gt=0, le=600)
    max_retries: int = Field(default=2, ge=0, le=10)

    @model_validator(mode="after")
    def _check_fallback(self) -> "LLMSettings":
        if self.fallback_enabled:
            if self.fallback_provider is None:
                raise ValueError("LLM_FALLBACK_PROVIDER is required when LLM_FALLBACK_ENABLED=true")
            if self.fallback_provider == self.provider:
                raise ValueError("LLM_FALLBACK_PROVIDER must differ from LLM_PROVIDER")
        return self


class OllamaSettings(EnvSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "OLLAMA_"}

    base_url: str = "http://localhost:11434"
    model: str = "qwen2.5:3b"
    keep_alive: str = "5m"
    num_ctx: int = Field(default=4096, ge=512, le=131_072)

    @field_validator("base_url")
    @classmethod
    def _http_url(cls, value: str) -> str:
        if not value.startswith(("http://", "https://")):
            raise ValueError("OLLAMA_BASE_URL must be an http(s) URL")
        return value.rstrip("/")


class _APIKeyProviderSettings(EnvSettings):
    """Shared shape for external providers accessed over HTTP (no SDKs)."""

    api_key: OptionalSecret = None
    model: OptionalStr = None

    @model_validator(mode="after")
    def _key_needs_model(self) -> "_APIKeyProviderSettings":
        if self.api_key is not None and not self.model:
            raise ValueError("model must be set when an API key is provided")
        return self

    @property
    def is_configured(self) -> bool:
        return self.api_key is not None and bool(self.model)


class GroqSettings(_APIKeyProviderSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "GROQ_"}


class OpenAISettings(_APIKeyProviderSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "OPENAI_"}


class AnthropicSettings(_APIKeyProviderSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "ANTHROPIC_"}


class GoogleSettings(_APIKeyProviderSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "GOOGLE_"}


class GenerationSettings(EnvSettings):
    model_config = EnvSettings.model_config | {"env_prefix": "GENERATION_"}

    enabled: bool = True
    max_context_tokens: int = Field(default=6000, ge=512, le=128_000)
    max_output_tokens: int = Field(default=2048, ge=1, le=32_768)
    require_evidence: bool = True
    allow_insufficient_evidence: bool = True
    response_language: ResponseLanguage = ResponseLanguage.AUTO

    # These live outside the GENERATION_ namespace in .env.
    citation_validation_enabled: bool = Field(default=True, validation_alias="CITATION_VALIDATION_ENABLED")
    citation_required: bool = Field(default=True, validation_alias="CITATION_REQUIRED")

    @model_validator(mode="after")
    def _citations_consistent(self) -> "GenerationSettings":
        if self.citation_required and not self.citation_validation_enabled:
            raise ValueError("CITATION_REQUIRED=true requires CITATION_VALIDATION_ENABLED=true")
        return self