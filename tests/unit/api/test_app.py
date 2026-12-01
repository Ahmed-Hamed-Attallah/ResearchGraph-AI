"""Unit tests for structured logging setup and rotation/retention parsing."""

from __future__ import annotations

import json
import logging
import os
import time

import pytest
import structlog

from src.config import Settings
from src.config.logging import LoggingSettings
from src.core.logging import (
    RetentionRotatingFileHandler,
    configure_logging,
    parse_duration,
    parse_size,
)

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("value", "expected"),
    [("10 MB", 10 * 1024**2), ("512 KB", 512 * 1024), ("2 GB", 2 * 1024**3), ("100 B", 100)],
)
def test_parse_size(value, expected) -> None:
    assert parse_size(value) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [("7 days", 604800.0), ("12 hours", 43200.0), ("1 week", 604800.0), ("30 seconds", 30.0)],
)
def test_parse_duration(value, expected) -> None:
    assert parse_duration(value) == expected


@pytest.mark.parametrize("value", ["abc", "10 lightyears", ""])
def test_parse_size_invalid(value) -> None:
    with pytest.raises(ValueError):
        parse_size(value)


@pytest.mark.parametrize("value", ["abc", "7 fortnights", ""])
def test_parse_duration_invalid(value) -> None:
    with pytest.raises(ValueError):
        parse_duration(value)


def test_configure_logging_idempotent(tmp_path) -> None:
    settings = Settings(logging=LoggingSettings(file_path=tmp_path / "app.log"))
    configure_logging(settings)
    first = len(logging.getLogger().handlers)
    configure_logging(settings)
    assert len(logging.getLogger().handlers) == first == 2  # stderr + file


def test_json_format_writes_structured_events(tmp_path) -> None:
    log_file = tmp_path / "app.log"
    settings = Settings(logging=LoggingSettings(format="json", file_path=log_file))
    configure_logging(settings)
    structlog.get_logger("test").info("sample_event", answer=42)
    line = log_file.read_text(encoding="utf-8").strip().splitlines()[-1]
    record = json.loads(line)
    assert record["event"] == "sample_event"
    assert record["answer"] == 42
    assert record["level"] == "info"
    assert "timestamp" in record


def test_retention_prunes_old_backups(tmp_path) -> None:
    log_path = tmp_path / "t.log"
    handler = RetentionRotatingFileHandler(log_path, max_bytes=1000, retention_seconds=60)
    old = tmp_path / "t.log.1"
    old.write_text("old", encoding="utf-8")
    past = time.time() - 3600
    os.utime(old, (past, past))
    fresh = tmp_path / "t.log.2"
    fresh.write_text("fresh", encoding="utf-8")
    handler.doRollover()  # rotates current file, then prunes by age
    handler.close()
    remaining = {p.name for p in tmp_path.glob("t.log.*")}
    assert "t.log.3" in remaining  # the fresh backup survived (shifted index)
    assert all((tmp_path / name).stat().st_mtime >= past + 1 for name in remaining)