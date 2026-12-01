"""Request body size enforcement (MAX_REQUEST_BODY_SIZE_MB).

Fast path: reject declared Content-Length over the limit before buffering.
Streaming path: count received bytes for chunked bodies without a length.
"""

from __future__ import annotations

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send
from structlog.contextvars import get_contextvars

from api.errors import error_response
from src.core.exceptions import BodyTooLargeError


class BodySizeLimitMiddleware:
    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        declared = Headers(scope=scope).get("content-length")
        if declared is not None:
            try:
                length = int(declared)
            except ValueError:
                length = 0
            if length > self.max_bytes:
                await error_response(
                    413,
                    "body_too_large",
                    self._message(),
                    request_id=get_contextvars().get("request_id"),
                )(scope, receive, send)
                return

        received = 0

        async def limited_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    raise BodyTooLargeError(self._message())
            return message

        await self.app(scope, limited_receive, send)

    def _message(self) -> str:
        return f"Request body exceeds the {self.max_bytes // (1024 * 1024)} MB limit."