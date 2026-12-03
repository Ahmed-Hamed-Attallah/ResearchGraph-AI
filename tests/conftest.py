"""Shared test fixtures for the backend test suite."""
from __future__ import annotations

import sys
from pathlib import Path

import httpx
import pytest
import pytest_asyncio  # <-- Added explicit import

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from api.app import create_app  # noqa: E402
from src.config import Settings, get_settings  # noqa: E402
from src.config.database import Neo4jSettings  # noqa: E402


@pytest.fixture(autouse=True)
def _isolated_settings(monkeypatch: pytest.MonkeyPatch):
    """Deterministic CWD for .env resolution and a fresh settings cache."""
    monkeypatch.chdir(ROOT)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def settings() -> Settings:
    # Hermetic unit suite: port 1 refuses instantly, so tests never touch a
    # real Neo4j (and never run migrations against a developer's database).
    return Settings(neo4j=Neo4jSettings(uri="bolt://127.0.0.1:1", connection_timeout=1))


# Changed from @pytest.fixture to @pytest_asyncio.fixture
@pytest_asyncio.fixture
async def app(settings: Settings):
    application = create_app(settings)
    async with application.router.lifespan_context(application):
        yield application


# Changed from @pytest.fixture to @pytest_asyncio.fixture
@pytest_asyncio.fixture
async def client(app):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c