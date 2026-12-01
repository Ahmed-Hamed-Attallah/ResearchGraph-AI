"""Unit tests for the configuration layer (src/config)."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.config import Environment, Settings, get_settings
from src.config.constants import LLMProvider

pytestmark = pytest.mark.unit

ROOT = Path(__file__).resolve().parents[3]
ENV_FILE = ROOT / ".env.example" if (ROOT / ".env.example").exists() else ROOT / ".env"


def _mapped_env_names() -> set[str]:
    names: set[str] = set()
    for field in Settings.model_fields.values():
        cls = field.annotation
        prefix = cls.model_config.get("env_prefix", "")
        for name, f in cls.model_fields.items():
            alias = f.validation_alias
            names.add((alias if isinstance(alias, str) else prefix + name).upper())
    return names


@pytest.mark.skipif(not ENV_FILE.exists(), reason="no .env.example or .env present")
def test_every_env_variable_is_mapped() -> None:
    keys = {
        line.split("=", 1)[0].strip()
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#") and "=" in line
    }
    assert keys <= _mapped_env_names(), f"unmapped env keys: {keys - _mapped_env_names()}"


def test_defaults_without_env_file(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)  # no .env here -> pure defaults
    settings = Settings()
    assert settings.app.app_env is Environment.DEVELOPMENT
    assert settings.app.port == 8000
    assert settings.llm.provider is LLMProvider.OLLAMA
    assert settings.embedding.dimension == 768
    assert settings.retrieval.graph_max_depth == 3


def test_blank_api_key_becomes_none(monkeypatch) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("GROQ_MODEL", "")
    settings = Settings()
    assert settings.groq.api_key is None
    assert settings.groq.model is None
    assert settings.groq.is_configured is False
    assert settings.llm_fallback_available is False


def test_comma_separated_env_lists(monkeypatch) -> None:
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "http://a.example, http://b.example")
    monkeypatch.setenv("INGESTION_ALLOWED_EXTENSIONS", "pdf, md")
    settings = Settings()
    assert settings.security.cors_allowed_origins == ["http://a.example", "http://b.example"]
    assert settings.ingestion.allowed_extensions == ["pdf", "md"]


def test_secrets_are_masked_in_safe_dump() -> None:
    dump = Settings().safe_dump()
    assert dump["security"]["secret_key"] == "**********"
    assert dump["neo4j"]["password"] == "**********"


def test_production_rejects_insecure_defaults(monkeypatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DEBUG", "true")
    monkeypatch.setenv("SECRET_KEY", "CHANGE_ME_GENERATE_A_SECURE_SECRET")
    monkeypatch.setenv("NEO4J_PASSWORD", "CHANGE_ME")
    with pytest.raises(ValueError, match="production"):
        Settings()


def test_production_hardened_config_passes(monkeypatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DEBUG", "false")
    monkeypatch.setenv("SECRET_KEY", "k" * 48)
    monkeypatch.setenv("NEO4J_PASSWORD", "a-real-password")
    monkeypatch.setenv("NEO4J_URI", "neo4j+s://abc.databases.neo4j.io")
    monkeypatch.setenv("LLM_FALLBACK_ENABLED", "false")
    monkeypatch.setenv("PRODUCTION_FRONTEND_URL", "https://researchgraph.example.com")
    settings = Settings()
    assert settings.is_production
    assert settings.neo4j.driver_encrypted is None  # TLS handled by neo4j+s scheme
    assert "https://researchgraph.example.com" in settings.effective_cors_origins


@pytest.mark.parametrize(
    ("env", "pattern"),
    [
        ({"CHUNK_OVERLAP": "600"}, "CHUNK_OVERLAP"),
        ({"EMBEDDING_DIMENSION": "384"}, "EMBEDDING_DIMENSION"),
        ({"LLM_FALLBACK_PROVIDER": "ollama"}, "must differ"),
        ({"MAX_CONCURRENT_NEO4J_REQUESTS": "50"}, "cannot exceed"),
        ({"CORS_ALLOWED_ORIGINS": "*"}, "wildcard"),
        ({"RERANKER_ENABLED": "true", "RERANKER_MODEL": ""}, "RERANKER_MODEL"),
        ({"GRAPH_MAX_DEPTH": "9"}, "less than or equal to 5"),
        ({"TIMEZONE": "Not/AZone"}, "TIMEZONE"),
    ],
)
def test_invalid_values_fail_fast(monkeypatch, env, pattern) -> None:
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    with pytest.raises(ValueError, match=pattern):
        Settings()


def test_get_settings_is_cached() -> None:
    assert get_settings() is get_settings()