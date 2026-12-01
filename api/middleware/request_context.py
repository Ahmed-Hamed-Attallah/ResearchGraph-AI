"""Request context edge: request IDs, access logs, last-resort 500s.

Pure ASGI so SSE streaming and cancellation are unaffected. Unhandled
exceptions are logged and converted here (not in ServerErrorMiddleware) so
error responses keep the envelope and X-Request-ID header.
"""

from __future__ import annotations

import re
import time
from uuid import uuid4

import structlog
from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from api.errors import error_response
from src.config.constants import REQUEST_ID_HEADER

_REQUEST_ID_RE = re.compile(r"[A-Za-z0-9._-]{1,64}")


class RequestContextMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        incoming = Headers(scope=scope).get(REQUEST_ID_HEADER, "")
        request_id = incoming if _REQUEST_ID_RE.fullmatch(incoming) else uuid4().hex
        structlog.contextvars.bind_contextvars(request_id=request_id, method=scope["method"], path=scope["path"])
        log = structlog.get_logger("api.request")

        start = time.perf_counter()
        status_code: int | None = None
        response_started = False

        async def send_wrapper(message: Message) -> None:
            nonlocal status_code, response_started
            if message["type"] == "http.response.start":
                response_started = True
                status_code = message["status"]
                MutableHeaders(scope=message)[REQUEST_ID_HEADER] = request_id
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        except Exception:
            log.exception("unhandled_exception")
            if response_started:
                raise  # mid-stream failure: cannot replace the response
            await error_response(500, "internal_error", "An unexpected error occurred.", request_id=request_id)(
                scope, receive, send_wrapper
            )
        finally:
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            log.info("http_request", status=status_code if status_code is not None else 500, duration_ms=duration_ms)
            structlog.contextvars.clear_contextvars()