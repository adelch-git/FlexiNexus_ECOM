"""
Security utilities for Gift Genie.

Provides input validation, sanitization, rate limiting, and security helpers.

Rate limiting is provided by app.core.reliability.RateLimiter and exposed here
with a small integration layer (middleware + exception handlers).
"""

from .validation import (
    validate_platform_name,
    validate_version_id,
    sanitize_string,
    safe_path_join,
    validate_query_string,
)

from .exceptions import (
    SecurityError,
    InvalidInputError,
    PathTraversalError,
    RateLimitExceededError,
)

from .constants import (
    ValidationConstants,
    SecurityHeaders,
)

from .rate_limit_decorator import (
    rate_limit,
    ratelimit,
)

# Middlewares and handlers
from .middleware import (
    RateLimitMiddleware,
    SecurityEventMiddleware,
    register_security_handlers,
)

# Provide get_rate_limiter configured from settings
from typing import Optional
from flexinexus.core.reliability import get_rate_limiter as _base_get_rate_limiter, RateLimiter

def get_rate_limiter(settings: Optional[object] = None) -> RateLimiter:  # loose type to avoid import cycles
    """Initialize and return the global RateLimiter.

    If settings are provided, configure default limit/window from settings.security
    (falls back to defaults if unavailable).
    """
    try:
        if settings is not None and hasattr(settings, "security"):
            sec = settings.security
            limit = getattr(sec, "rate_limit_universal_search", 100)
            window = getattr(sec, "rate_limit_universal_window", 60)
            return _base_get_rate_limiter(limit=limit, window=window)
    except Exception:
        pass
    return _base_get_rate_limiter()

__all__ = [
    # Validation
    "validate_platform_name",
    "validate_version_id",
    "sanitize_string",
    "safe_path_join",
    "validate_query_string",

    # Exceptions
    "SecurityError",
    "InvalidInputError",
    "PathTraversalError",
    "RateLimitExceededError",

    # Constants
    "ValidationConstants",
    "SecurityHeaders",

    # Rate limiting
    "rate_limit",
    "ratelimit",

    # Middlewares / handlers
    "RateLimitMiddleware",
    "SecurityEventMiddleware",
    "register_security_handlers",

    # Runtime accessor
    "get_rate_limiter",
]
