"""API-layer tests: app factory, middleware, error envelope, health probes."""

from __future__ import annotations

import json
import re
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import Request

from api.app import create_app
from src.config import Settings
from src.config.database import Neo4jSettings
from src.config.logging import LoggingSettings
from src.config.security import SecuritySettings
from src.config.settings import MonitoringSettings
from src.core.exceptions import NotFoundError

pytestmark = pytest.mark.unit


def unit_settings(**overrides) -> Settings:
    """Hermetic settings: Neo4j at port 1 refuses instantly (no real DB contact)."""
    overrides.setdefault("neo4j", Neo4jSettings(uri="bolt://127.0.0.1:1", connection_timeout=1))
    return Settings(**overrides)


def healthy_neo4j() -> SimpleNamespace:
    return SimpleNamespace(ping=AsyncMock(return_value=None))


@asynccontextmanager
async def running_app(settings: Settings):
    application = create_app(settings)
    async with application.router.lifespan_context(application):
        yield application


def api_client(application) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=application), base_url="http://test")


async def test_liveness_and_request_id(client) -> None:
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
    assert re.fullmatch(r"[0-9a-f]{32}", resp.headers["X-Request-ID"])


async def test_request_id_echo_and_sanitization(client) -> None:
    resp = await client.get("/health", headers={"X-Request-ID": "trace-abc_123"})
    assert resp.headers["X-Request-ID"] == "trace-abc_123"
    resp = await client.get("/health", headers={"X-Request-ID": "bad id with spaces!"})
    assert re.fullmatch(r"[0-9a-f]{32}", resp.headers["X-Request-ID"])


async def test_development_starts_degraded_without_database(app, client) -> None:
    assert app.state.graph_ready is False
    assert (await client.get("/health")).status_code == 200  # liveness unaffected
    resp = await client.get("/health/detail")
    assert resp.status_code == 503
    body = resp.json()
    assert body["status"] == "unavailable"
    neo4j_component = next(c for c in body["components"] if c["name"] == "neo4j")
    assert neo4j_component["status"] == "error" and neo4j_component["critical"] is True


async def test_health_detail_ok_with_uptime(app, client) -> None:
    app.state.neo4j = healthy_neo4j()
    resp = await client.get("/health/detail")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["uptime_seconds"] is not None
    assert any(c["name"] == "neo4j" and c["status"] == "ok" for c in body["components"])


async def test_health_detail_degraded_and_unavailable() -> None:
    async def broken() -> None:
        raise RuntimeError("component down")

    settings = unit_settings()
    async with running_app(settings) as application:
        application.state.neo4j = healthy_neo4j()
        application.state.health_service.register("broken", broken)  # non-critical
        async with api_client(application) as c:
            resp = await c.get("/health/detail")
            assert resp.status_code == 200
            assert resp.json()["status"] == "degraded"

    async with running_app(settings) as application:
        application.state.neo4j = healthy_neo4j()
        application.state.health_service.register("broken", broken, critical=True)
        async with api_client(application) as c:
            resp = await c.get("/health/detail")
            assert resp.status_code == 503
            assert resp.json()["status"] == "unavailable"
            component = next(x for x in resp.json()["components"] if x["name"] == "broken")
            assert component["error"].startswith("RuntimeError")


async def test_health_detail_disabled_returns_404_envelope() -> None:
    settings = unit_settings(monitoring=MonitoringSettings(detailed_health_check_enabled=False))
    async with running_app(settings) as application, api_client(application) as c:
        resp = await c.get("/health/detail")
        assert resp.status_code == 404
        assert resp.json()["error"]["code"] == "not_found"


async def test_health_disabled_entirely() -> None:
    settings = unit_settings(
        monitoring=MonitoringSettings(health_check_enabled=False, detailed_health_check_enabled=False)
    )
    async with running_app(settings) as application, api_client(application) as c:
        assert (await c.get("/health")).status_code == 404


async def test_app_error_envelope(app, client) -> None:
    @app.get("/boom")
    async def boom() -> None:
        raise NotFoundError("Paper not found.")

    resp = await client.get("/boom", headers={"X-Request-ID": "err-trace-1"})
    assert resp.status_code == 404
    error = resp.json()["error"]
    assert error["code"] == "not_found"
    assert error["message"] == "Paper not found."
    assert error["request_id"] == "err-trace-1"


async def test_unhandled_exception_returns_sanitized_500(app, client) -> None:
    @app.get("/crash")
    async def crash() -> None:
        raise RuntimeError("secret internal detail")

    resp = await client.get("/crash")
    assert resp.status_code == 500
    error = resp.json()["error"]
    assert error["code"] == "internal_error"
    assert "secret internal detail" not in resp.text
    assert error["request_id"] == resp.headers["X-Request-ID"]


async def test_request_validation_envelope(app, client) -> None:
    @app.get("/validate")
    async def validate(q: int) -> dict:
        return {"q": q}

    resp = await client.get("/validate", params={"q": "abc"})
    assert resp.status_code == 422
    error = resp.json()["error"]
    assert error["code"] == "validation_error"
    assert error["details"][0]["loc"] == ["query", "q"]


async def test_body_limit_content_length_and_streamed() -> None:
    settings = unit_settings(security=SecuritySettings(max_request_body_size_mb=1))
    async with running_app(settings) as application:

        @application.post("/echo")
        async def echo(request: Request) -> dict:
            return {"size": len(await request.body())}

        async with api_client(application) as c:
            ok = await c.post("/echo", content=b"x" * 500_000)
            assert ok.status_code == 200
            assert ok.json() == {"size": 500_000}

            declared = await c.post("/echo", content=b"x" * (1024 * 1024 + 1))
            assert declared.status_code == 413
            assert declared.json()["error"]["code"] == "body_too_large"

            async def chunks():  # chunked transfer, no content-length header
                yield b"x" * 600_000
                yield b"y" * 600_000

            streamed = await c.post("/echo", content=chunks())
            assert streamed.status_code == 413


async def test_cors_preflight_allowed_and_rejected(client) -> None:
    headers = {"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"}
    resp = await client.options("/health", headers=headers)
    assert resp.status_code == 200
    assert resp.headers["access-control-allow-origin"] == "http://localhost:5173"

    resp = await client.options("/health", headers={**headers, "Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in resp.headers


async def test_meta_endpoint(client, settings) -> None:
    resp = await client.get(f"{settings.app.api_v1_prefix}/meta")
    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == settings.app.app_name
    assert body["languages"] == ["ar", "en"]
    assert body["features"] == settings.features.model_dump()


async def test_docs_disabled_in_production(monkeypatch, client) -> None:
    assert (await client.get("/docs")).status_code == 200  # development
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DEBUG", "false")
    monkeypatch.setenv("SECRET_KEY", "k" * 48)
    monkeypatch.setenv("NEO4J_PASSWORD", "a-real-password")
    monkeypatch.setenv("LLM_FALLBACK_ENABLED", "false")
    # No lifespan here: docs gating is a factory concern, and production
    # lifespan would (correctly) fail fast without a reachable database.
    application = create_app(Settings())
    async with api_client(application) as c:
        assert (await c.get("/docs")).status_code == 404
        assert (await c.get("/openapi.json")).status_code == 404


async def test_request_id_appears_in_json_logs(tmp_path) -> None:
    settings = unit_settings(logging=LoggingSettings(format="json", file_path=tmp_path / "app.log"))
    async with running_app(settings) as application, api_client(application) as c:
        resp = await c.get("/health", headers={"X-Request-ID": "log-trace-42"})
        request_id = resp.headers["X-Request-ID"]
    lines = settings.logging.file_path.read_text(encoding="utf-8").splitlines()
    events = [json.loads(line) for line in lines if line.strip()]
    access = [e for e in events if e.get("event") == "http_request" and e.get("request_id") == request_id]
    assert access and access[-1]["status"] == 200 and access[-1]["path"] == "/health"