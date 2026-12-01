"""Structured logging setup (structlog + stdlib logging).

Honors LOG_LEVEL, LOG_FORMAT (console|json), LOG_FILE_PATH, LOG_ROTATION
(size-based, e.g. "10 MB") and LOG_RETENTION (age-based, e.g. "7 days").
All stdlib loggers (uvicorn, neo4j, ...) are routed through the same formatter.
"""

from __future__ import annotations

import logging
import re
import sys
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

import structlog

from src.config.constants import LogFormat
from src.config.settings import Settings

# Upper bound on rotated files; age-based pruning usually removes them sooner.
MAX_LOG_BACKUPS = 10

_SIZE_RE = re.compile(r"\s*(\d+(?:\.\d+)?)\s*(B|KB|MB|GB)\s*", re.IGNORECASE)
_SIZE_FACTORS = {"B": 1, "KB": 1024, "MB": 1024**2, "GB": 1024**3}
_DURATION_RE = re.compile(r"\s*(\d+(?:\.\d+)?)\s*(seconds?|minutes?|hours?|days?|weeks?)\s*", re.IGNORECASE)
_DURATION_FACTORS = {"second": 1, "minute": 60, "hour": 3600, "day": 86400, "week": 604800}


def parse_size(value: str) -> int:
    """Parse '10 MB' style sizes into bytes (binary units)."""
    match = _SIZE_RE.fullmatch(value)
    if match is None:
        raise ValueError(f"invalid size {value!r}; expected e.g. '10 MB' (B|KB|MB|GB)")
    return int(float(match.group(1)) * _SIZE_FACTORS[match.group(2).upper()])


def parse_duration(value: str) -> float:
    """Parse '7 days' style durations into seconds."""
    match = _DURATION_RE.fullmatch(value)
    if match is None:
        raise ValueError(f"invalid duration {value!r}; expected e.g. '7 days' (seconds|minutes|hours|days|weeks)")
    unit = match.group(2).lower().rstrip("s")
    return float(match.group(1)) * _DURATION_FACTORS[unit]


class RetentionRotatingFileHandler(RotatingFileHandler):
    """Size-based rotation plus age-based pruning of rotated backups."""

    def __init__(
        self,
        filename: str | Path,
        *,
        max_bytes: int,
        retention_seconds: float,
        backup_count: int = MAX_LOG_BACKUPS,
    ) -> None:
        super().__init__(filename, maxBytes=max_bytes, backupCount=backup_count, encoding="utf-8")
        self._retention_seconds = retention_seconds
        self._log_path = Path(filename)

    def doRollover(self) -> None:
        super().doRollover()
        self._prune_expired()

    def _prune_expired(self) -> None:
        cutoff = time.time() - self._retention_seconds
        for backup in self._log_path.parent.glob(self._log_path.name + ".*"):
            try:
                if backup.stat().st_mtime < cutoff:
                    backup.unlink()
            except OSError:  # pragma: no cover - best-effort cleanup
                pass


def configure_logging(settings: Settings) -> None:
    """Idempotent logging setup. Called once from the application lifespan."""
    cfg = settings.logging
    level = logging.getLevelName(cfg.level)

    renderer: structlog.typing.Processor = (
        structlog.dev.ConsoleRenderer(colors=sys.stderr.isatty())
        if cfg.format is LogFormat.CONSOLE
        else structlog.processors.JSONRenderer()
    )

    shared_processors: list[structlog.typing.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ]

    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[structlog.stdlib.ProcessorFormatter.remove_processors_meta, renderer],
        foreign_pre_chain=shared_processors,
    )

    cfg.file_path.parent.mkdir(parents=True, exist_ok=True)
    stream_handler = logging.StreamHandler(sys.stderr)
    stream_handler.setFormatter(formatter)
    file_handler = RetentionRotatingFileHandler(
        cfg.file_path,
        max_bytes=parse_size(cfg.rotation),
        retention_seconds=parse_duration(cfg.retention),
    )
    file_handler.setFormatter(formatter)

    root = logging.getLogger()
    for handler in root.handlers[:]:
        root.removeHandler(handler)
        handler.close()
    root.setLevel(level)
    root.addHandler(stream_handler)
    root.addHandler(file_handler)

    # Route uvicorn's loggers through the root handlers (uniform format).
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        logger = logging.getLogger(name)
        logger.handlers.clear()
        logger.propagate = True