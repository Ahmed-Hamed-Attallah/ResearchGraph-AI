"""Lazy sentence-transformers loader.

- Import happens on first encode, never at module import: lightweight
  environments (CI, Render Free) run the API without torch installed.
- Models are cached per (model, device); a threading.Lock guards loading
  because encode runs in worker threads.
"""

from __future__ import annotations

import threading
from typing import Any

from src.config.settings import Settings
from src.core.exceptions import ServiceUnavailableError

_MODEL_CACHE: dict[tuple[str, str], Any] = {}
_LOAD_LOCK = threading.Lock()


class SentenceTransformerManager:
    def __init__(self, settings: Settings) -> None:
        self._model_name = settings.embedding.model
        self._device = settings.embedding.device.value

    def encode(self, texts: list[str], batch_size: int) -> list[list[float]]:
        model = self._load()
        vectors = model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=False,  # normalization is the generator's job
        )
        return [[float(x) for x in row] for row in vectors]

    def _load(self) -> Any:
        key = (self._model_name, self._device)
        with _LOAD_LOCK:
            if key not in _MODEL_CACHE:
                try:
                    from sentence_transformers import SentenceTransformer
                except ImportError as exc:
                    raise ServiceUnavailableError(
                        "Embedding provider not installed. Install the 'ml' extra: "
                        "pip install -e '.[ml]' (CPU torch wheels recommended)."
                    ) from exc
                _MODEL_CACHE[key] = SentenceTransformer(self._model_name, device=self._device)
            return _MODEL_CACHE[key]