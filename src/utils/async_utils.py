"""Async concurrency utilities."""

from __future__ import annotations

import asyncio
import time


class AsyncRateLimiter:
    """Spacing-based limiter: guarantees <= rate_per_second acquisitions.

    Serializes acquirers through a lock and schedules the next allowed slot.
    Suitable for polite-pool external API budgets (one connector instance).
    """

    def __init__(self, rate_per_second: float) -> None:
        if rate_per_second <= 0:
            raise ValueError("rate_per_second must be positive")
        self._interval = 1.0 / rate_per_second
        self._lock = asyncio.Lock()
        self._next_at = 0.0

    async def acquire(self) -> None:
        async with self._lock:
            now = time.monotonic()
            wait = self._next_at - now
            if wait > 0:
                await asyncio.sleep(wait)
                now = time.monotonic()
            self._next_at = now + self._interval