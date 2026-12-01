"""Readiness aggregation with per-check timeouts and bounded execution.

Checks are async callables: return None for healthy, raise for unhealthy.
Critical failures => 'unavailable' (503); non-critical => 'degraded' (200).
M3 registers the Neo4j probe; later milestones add Ollama/provider probes.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Awaitable, Callable

import anyio

DEFAULT_CHECK_TIMEOUT = 2.0

HealthCheck = Callable[[], Awaitable[None]]


@dataclass(frozen=True)
class ComponentHealth:
    name: str
    status: str  # "ok" | "error"
    critical: bool
    latency_ms: float
    error: str | None = None


@dataclass(frozen=True)
class HealthReport:
    status: str  # "ok" | "degraded" | "unavailable"
    components: tuple[ComponentHealth, ...]


@dataclass(frozen=True)
class _Registered:
    check: HealthCheck
    critical: bool


class HealthService:
    def __init__(self, check_timeout: float = DEFAULT_CHECK_TIMEOUT) -> None:
        self._checks: dict[str, _Registered] = {}
        self._timeout = check_timeout

    def register(self, name: str, check: HealthCheck, *, critical: bool = False) -> None:
        if name in self._checks:
            raise ValueError(f"health check {name!r} is already registered")
        self._checks[name] = _Registered(check=check, critical=critical)

    async def run(self) -> HealthReport:
        results = await asyncio.gather(*(self._run_one(name, reg) for name, reg in self._checks.items()))
        if any(c.status == "error" and c.critical for c in results):
            status = "unavailable"
        elif any(c.status == "error" for c in results):
            status = "degraded"
        else:
            status = "ok"
        return HealthReport(status=status, components=tuple(results))

    async def _run_one(self, name: str, reg: _Registered) -> ComponentHealth:
        start = time.perf_counter()
        try:
            with anyio.fail_after(self._timeout):
                await reg.check()
        except TimeoutError:
            return ComponentHealth(name, "error", reg.critical, self._ms(start), error=f"timeout after {self._timeout}s")
        except Exception as exc:
            return ComponentHealth(name, "error", reg.critical, self._ms(start), error=f"{type(exc).__name__}: {exc}"[:200])
        return ComponentHealth(name, "ok", reg.critical, self._ms(start))

    @staticmethod
    def _ms(start: float) -> float:
        return round((time.perf_counter() - start) * 1000, 2)