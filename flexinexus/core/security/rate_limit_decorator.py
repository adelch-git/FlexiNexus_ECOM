"""
Rate limit decorator for API endpoints.

Enforces per-endpoint rate limits by leveraging the global RateLimiter.
This complements the global RateLimitMiddleware.
"""

from functools import wraps
from typing import Callable, Optional, Tuple

from fastapi import Request, HTTPException, status
from flexinexus.core.reliability import get_rate_limiter, RateLimitExceeded
from flexinexus.core.config import get_settings


def rate_limit(
    max_requests: int | str = 10,
    window_seconds: int = 60,
    key_func: Optional[Callable[[Request], str]] = None
):
    """
    Rate limit decorator for FastAPI endpoints.

    Args:
        max_requests: Maximum requests allowed in window
        window_seconds: Time window in seconds
        key_func: Optional function to extract rate limit key from request

    Usage:
        @router.post("/endpoint")
        @rate_limit(max_requests=5, window_seconds=60)
        async def my_endpoint():
            ...
    """
    def _resolve_limits(named: Optional[str]) -> Tuple[int, float]:
        if not named:
            try:
                return int(max_requests), float(window_seconds)
            except Exception:
                return 10, 60.0
        # Map named key to settings.security fields if available
        try:
            settings = get_settings()
            sec = getattr(settings, "security", None)
            if sec:
                # Build attribute names: rate_limit_<key> and rate_limit_<key>_window
                key = str(named).strip().lower()
                limit_val = getattr(sec, f"rate_limit_{key}", None)
                window_val = getattr(sec, f"rate_limit_{key}_window", None)
                if isinstance(limit_val, int) and isinstance(window_val, int):
                    return limit_val, float(window_val)
                if isinstance(limit_val, int) and window_val is None:
                    return limit_val, float(window_seconds)
        except Exception:
            pass
        # Fallback defaults for unknown keys
        if str(named).lower() in {"adapter_create", "ontology_generate"}:
            return 5, 60.0
        if str(named).lower() in {"mesh_search", "mesh_feedback"}:
            return 30, 60.0
        return 10, 60.0

    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Resolve request from args/kwargs (FastAPI injects Request positionally or by name)
            request: Optional[Request] = None
            for arg in args:
                if isinstance(arg, Request):
                    request = arg
                    break
            if request is None:
                request = kwargs.get("request")  # type: ignore

            # Build identifier key
            ident: str = "anonymous"
            if request is not None:
                if key_func is not None:
                    try:
                        ident = key_func(request)
                    except Exception:
                        ident = "anonymous"
                else:
                    try:
                        ip = (request.client.host if request.client else "unknown") or "unknown"
                        ident = f"ip:{ip}"
                    except Exception:
                        ident = "anonymous"

            limiter = get_rate_limiter()
            try:
                # Support string key or numeric limits
                named_key: Optional[str] = None
                if isinstance(max_requests, str):
                    named_key = max_requests
                limit_val, window_val = _resolve_limits(named_key)
                await limiter.check_or_raise(
                    identifier=ident,
                    limit_key=(getattr(func, "__qualname__", None) or named_key or None),
                    limit=limit_val,
                    window=window_val,
                    tokens=1.0,
                )
            except RateLimitExceeded as exc:
                # Surface as HTTP 429 for convenience
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail={
                        "message": "Rate limit exceeded",
                        "limit": exc.limit,
                        "window_seconds": exc.window,
                        "retry_after_seconds": round(exc.retry_after, 2),
                    },
                )

            return await func(*args, **kwargs)

        # Keep metadata for observability
        wrapper._rate_limit_config = {
            "max_requests": max_requests,
            "window_seconds": window_seconds,
            "has_custom_key": bool(key_func),
        }

        return wrapper

    return decorator


# Alias for backward compatibility
ratelimit = rate_limit
