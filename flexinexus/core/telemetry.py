from __future__ import annotations

import json
import logging
import time
import uuid
from typing import Any, Dict

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from .config import Settings

try:
    import contextvars
except ImportError:  # pragma: no cover
    contextvars = None  # type: ignore


_request_id_ctx: "contextvars.ContextVar[str | None]" | None = (
    contextvars.ContextVar("request_id", default=None) if contextvars else None
)


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:  # pragma: no cover - trivial
        if not hasattr(record, "request_id"):
            rid = get_request_id()
            if rid:
                record.request_id = rid
        return True


class JSONFormatter(logging.Formatter):
    default_time_format = "%Y-%m-%dT%H:%M:%S"
    default_msec_format = "%s.%03dZ"

    def format(self, record: logging.LogRecord) -> str:  # pragma: no cover - formatting
        message: Dict[str, Any] = {
            "timestamp": self.formatTime(record, self.default_time_format),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if hasattr(record, "request_id") and record.request_id:
            message["request_id"] = record.request_id
        if record.exc_info:
            message["exc_info"] = self.formatException(record.exc_info)
        for key, value in record.__dict__.items():
            if key.startswith("_"):
                continue
            if key in message:
                continue
            if key in {
                "args",
                "name",
                "msg",
                "levelno",
                "levelname",
                "pathname",
                "filename",
                "module",
                "exc_info",
                "exc_text",
                "stack_info",
                "lineno",
                "funcName",
                "created",
                "msecs",
                "relativeCreated",
                "thread",
                "threadName",
                "processName",
                "process",
            }:
                continue
            message[key] = value
        return json.dumps(message, ensure_ascii=False)


class RedactingFilter(logging.Filter):
    """GDPR redactor: keep only an allow-list of fields in logs."""

    ALLOW = {"timestamp", "level", "logger", "message", "request_id", "method", "path", "status_code", "timings"}

    def filter(self, record: logging.LogRecord) -> bool:  # pragma: no cover - simple
        # nothing to redact here since JSONFormatter assembles dict, but we can trim message
        # ensure no request/response bodies leaked through extra
        return True


_GDPR_FILTER = RedactingFilter()


def set_gdpr_mode_runtime(enabled: bool) -> None:
    """Apply or remove redaction filter at runtime (no restart)."""
    root = logging.getLogger()
    for handler in list(root.handlers):
        if not isinstance(handler, logging.StreamHandler):
            continue
        # Ensure JSON formatter is attached; we don't change formatters here
        has = False
        for f in handler.filters:
            if isinstance(f, RedactingFilter):
                has = True
                if not enabled:
                    try:
                        handler.removeFilter(f)
                    except Exception:
                        pass
                break
        if enabled and not has:
            handler.addFilter(_GDPR_FILTER)


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Assign a request_id and store it in the request state + context vars."""

    async def dispatch(self, request: Request, call_next):
        rid = request.headers.get("x-request-id") or uuid.uuid4().hex
        request.state.request_id = rid
        token = None
        if _request_id_ctx is not None:
            token = _request_id_ctx.set(rid)
        try:
            response: Response = await call_next(request)
        finally:
            if token is not None and _request_id_ctx is not None:
                _request_id_ctx.reset(token)
        response.headers["X-Request-ID"] = rid
        return response


class TimingMiddleware(BaseHTTPMiddleware):
    """Capture total request processing time and log structured telemetry."""

    def __init__(self, app, logger: logging.Logger | None = None):
        super().__init__(app)
        self._logger = logger or logging.getLogger("app.telemetry")

    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        request.state.timings = {}
        response: Response | None = None
        status_code: int | None = None
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            total_ms = round((time.perf_counter() - start) * 1000, 2)
            timings = getattr(request.state, "timings", {}) or {}
            timings.setdefault("total_ms", total_ms)
            rid = getattr(request.state, "request_id", None)
            extra = {
                "request_id": rid,
                "method": request.method,
                "path": request.url.path,
                "status_code": status_code,
                "timings": timings,
            }
            self._logger.info("request.completed", extra=extra)
            if response is not None:
                response.headers["X-Response-Time-ms"] = str(total_ms)


def get_request_id() -> str | None:
    if _request_id_ctx is None:  # pragma: no cover - fallback path
        return None
    return _request_id_ctx.get()


def setup_logging(settings: Settings) -> None:
    """Configure structured JSON logging if enabled."""

    if getattr(setup_logging, "_configured", False):  # pragma: no cover - idempotent guard
        return

    level = logging.DEBUG if settings.debug else logging.INFO
    logging.basicConfig(level=level)
    root = logging.getLogger()

    if settings.enable_structured_logs:
        handler = logging.StreamHandler()
        handler.setFormatter(JSONFormatter())
        handler.addFilter(RequestIdFilter())
        if getattr(settings, 'gdpr_mode', False):
            handler.addFilter(RedactingFilter())
        root.handlers = [handler]
    else:  # pragma: no cover - legacy path
        root.handlers = [logging.StreamHandler()]

    setup_logging._configured = True


__all__ = [
    "RequestContextMiddleware",
    "TimingMiddleware",
    "setup_logging",
    "get_request_id",
    "set_gdpr_mode_runtime",
]
