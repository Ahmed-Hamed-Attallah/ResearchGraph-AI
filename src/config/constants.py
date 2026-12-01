"""Static application constants and configuration enums.

These are code-level contracts, not environment-tunable values. Anything an
operator may change per environment belongs in the *Settings classes instead.
"""

from __future__ import annotations

from enum import Enum


class CaseInsensitiveStrEnum(str, Enum):
    """String enum that accepts case-insensitive input (e.g. env values)."""

    @classmethod
    def _missing_(cls, value: object) -> "CaseInsensitiveStrEnum | None":
        if isinstance(value, str):
            member = cls._value2member_map_.get(value.strip().lower())
            if isinstance(member, cls):
                return member
        return None

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.value


class LLMProvider(CaseInsensitiveStrEnum):
    OLLAMA = "ollama"
    GROQ = "groq"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"


class EmbeddingProvider(CaseInsensitiveStrEnum):
    SENTENCE_TRANSFORMERS = "sentence_transformers"
    OLLAMA = "ollama"


class ComputeDevice(CaseInsensitiveStrEnum):
    CPU = "cpu"
    CUDA = "cuda"
    MPS = "mps"
    AUTO = "auto"


class LogFormat(CaseInsensitiveStrEnum):
    CONSOLE = "console"
    JSON = "json"


class ChunkingStrategy(CaseInsensitiveStrEnum):
    SEMANTIC = "semantic"
    RECURSIVE = "recursive"
    SCIENTIFIC = "scientific"
    SECTION = "section"


class EntityExtractionProvider(CaseInsensitiveStrEnum):
    LLM = "llm"
    GLINER = "gliner"


class ResponseLanguage(CaseInsensitiveStrEnum):
    AUTO = "auto"
    AR = "ar"
    EN = "en"


SUPPORTED_LANGUAGES: frozenset[str] = frozenset({"ar", "en"})
DEFAULT_LANGUAGE: str = "en"

REQUEST_ID_HEADER: str = "X-Request-ID"

MIN_SECRET_KEY_LENGTH: int = 32
PLACEHOLDER_SECRET_VALUES: frozenset[str] = frozenset(
    {"", "CHANGE_ME", "CHANGE_ME_GENERATE_A_SECURE_SECRET", "changeme", "secret", "password"}
)

# Hard cap so no configuration can authorize unbounded graph traversal.
MAX_GRAPH_DEPTH_CAP: int = 5

# Known embedding dimensions; used to catch model/dimension mismatches early.
KNOWN_EMBEDDING_DIMENSIONS: dict[str, int] = {
    "intfloat/multilingual-e5-small": 384,
    "intfloat/multilingual-e5-base": 768,
    "intfloat/multilingual-e5-large": 1024,
    "intfloat/multilingual-e5-large-instruct": 1024,
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2": 384,
}

SUPPORTED_UPLOAD_EXTENSIONS: frozenset[str] = frozenset({"pdf", "json", "txt", "md", "html", "xml"})

NEO4J_URI_SCHEMES: frozenset[str] = frozenset(
    {"neo4j", "neo4j+s", "neo4j+ssc", "bolt", "bolt+s", "bolt+ssc"}
)
# URI schemes where TLS is negotiated by the scheme itself; the driver forbids
# passing an explicit `encrypted=` flag alongside them (AuraDB uses neo4j+s).
TLS_URI_SCHEMES: frozenset[str] = frozenset({"neo4j+s", "neo4j+ssc", "bolt+s", "bolt+ssc"})