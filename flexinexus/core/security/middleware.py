from __future__ import annotations

import logging
from typing import Callable, Optional

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from flexinexus.core.reliability import RateLimitExceeded

logger = logging.getLogger("app.core.security.middleware")


def _client_key(request: Request) -> str:
    try:
        session = request.headers.get("X-Session-ID") or ""
        ip = (request.client.host if request.client else "unknown") or "unknown"
        return f"ip:{ip}|s:{session or '-'}"
    except Exception:
        return "ip:unknown|s:-"


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple global rate limit per client (IP/session) to protect the API surface.

    Endpoint-specific limits should be applied via the @rate_limit decorator,
    which will be enforced by the wrapper itself. This middleware adds a
    reasonable default guardrail for all requests.
    """

    def __init__(self, app, *, tokens: float = 1.0) -> None:
        super().__init__(app)
        self._tokens = tokens
        # Local import to avoid circular import at module load time
        from flexinexus.core.security import get_rate_limiter as _get
        self._limiter = _get()

    async def dispatch(self, request: Request, call_next):
        key = _client_key(request)
        try:
            # Use limiter defaults (configured at startup)
            await self._limiter.check_or_raise(identifier=key, tokens=self._tokens)
        except RateLimitExceeded as exc:
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Rate limit exceeded",
                    "limit": exc.limit,
                    "window_seconds": exc.window,
                    "retry_after_seconds": round(exc.retry_after, 2),
                },
            )
        return await call_next(request)


class SecurityEventMiddleware(BaseHTTPMiddleware):
    """Lightweight security middleware for logging and headers."""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        try:
            # Basic security headers (non-breaking defaults)
            response.headers.setdefault("X-Content-Type-Options", "nosniff")
            response.headers.setdefault("X-Frame-Options", "DENY")
            response.headers.setdefault("Referrer-Policy", "no-referrer")
        except Exception:
            pass
        return response


def register_security_handlers(app: FastAPI) -> None:
    """Register exception handlers for security-related errors."""

    @app.exception_handler(RateLimitExceeded)
    async def _rate_limit_handler(_request: Request, exc: RateLimitExceeded):  # type: ignore
        return JSONResponse(
            status_code=429,
            content={
                "detail": "Rate limit exceeded",
                "limit": exc.limit,
                "window_seconds": exc.window,
                "retry_after_seconds": round(exc.retry_after, 2),
            },
        )
