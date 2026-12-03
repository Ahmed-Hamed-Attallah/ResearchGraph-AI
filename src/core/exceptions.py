"""Domain exception hierarchy.

Services raise these; the API layer maps them to a consistent error envelope.
Never leak internal details (stack traces, driver errors) to clients.
"""

from __future__ import annotations

from typing import Any, ClassVar


class AppError(Exception):
    """Base application error with an HTTP mapping and a stable machine code."""

    status_code: ClassVar[int] = 500
    code: ClassVar[str] = "internal_error"
    default_message: ClassVar[str] = "An unexpected error occurred."

    def __init__(self, message: str | None = None, *, details: dict[str, Any] | None = None) -> None:
        self.message = message or self.default_message
        self.details = details
        super().__init__(self.message)


class NotFoundError(AppError):
    status_code: ClassVar[int] = 404
    code: ClassVar[str] = "not_found"
    default_message: ClassVar[str] = "Resource not found."


class ConflictError(AppError):
    status_code: ClassVar[int] = 409
    code: ClassVar[str] = "conflict"
    default_message: ClassVar[str] = "Resource state conflict."


class DomainValidationError(AppError):
    status_code: ClassVar[int] = 422
    code: ClassVar[str] = "validation_error"
    default_message: ClassVar[str] = "Request validation failed."


class AuthenticationError(AppError):
    status_code: ClassVar[int] = 401
    code: ClassVar[str] = "authentication_required"
    default_message: ClassVar[str] = "Authentication required."


class PermissionDeniedError(AppError):
    status_code: ClassVar[int] = 403
    code: ClassVar[str] = "permission_denied"
    default_message: ClassVar[str] = "Permission denied."


class RateLimitExceededError(AppError):
    status_code: ClassVar[int] = 429
    code: ClassVar[str] = "rate_limit_exceeded"
    default_message: ClassVar[str] = "Rate limit exceeded. Try again later."


class BodyTooLargeError(AppError):
    status_code: ClassVar[int] = 413
    code: ClassVar[str] = "body_too_large"
    default_message: ClassVar[str] = "Request body is too large."


class UpstreamTimeoutError(AppError):
    status_code: ClassVar[int] = 504
    code: ClassVar[str] = "upstream_timeout"
    default_message: ClassVar[str] = "An upstream dependency timed out."


class ServiceUnavailableError(AppError):
    status_code: ClassVar[int] = 503
    code: ClassVar[str] = "service_unavailable"
    default_message: ClassVar[str] = "Service temporarily unavailable."


class UpstreamError(AppError):
    """Retryable upstream failure (5xx, exhausted network retries)."""

    status_code: ClassVar[int] = 502
    code: ClassVar[str] = "upstream_error"
    default_message: ClassVar[str] = "An upstream source failed."


class SourceError(AppError):
    """Non-retryable source rejection (4xx other than 429)."""

    status_code: ClassVar[int] = 502
    code: ClassVar[str] = "source_error"
    default_message: ClassVar[str] = "The external source rejected the request."


class SourceRateLimited(UpstreamError):
    """429 from a source; carries Retry-After seconds when provided."""

    code: ClassVar[str] = "source_rate_limited"
    default_message: ClassVar[str] = "The external source rate-limited the request."

    def __init__(self, message: str | None = None, *, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after