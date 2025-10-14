"""
Core interfaces (Protocols) for dependency injection.

This module defines abstract interfaces to break circular dependencies.
Implementation modules can be injected at runtime instead of imported at module load.
"""

from .rate_limiter_interface import RateLimiterProtocol
from .circuit_breaker_interface import CircuitBreakerProtocol

__all__ = [
    "RateLimiterProtocol",
    "CircuitBreakerProtocol",
]
