"""
Reliability Package - Production-grade reliability components.

Provides:
- Circuit Breakers (from utils.circuit_breaker)
- Rate Limiting (rate_limiter)
- Graceful Degradation (degradation)

Phase 3 Sprint 4 - Reliability integration.
"""

# Import existing circuit breaker
from flexinexus.core.utils.circuit_breaker import (
    CircuitBreaker,
    CircuitState,
    CircuitBreakerMetrics,
    CircuitBreakerOpenException,
)

# Import rate limiter
from .rate_limiter import (
    RateLimiter,
    TokenBucket,
    RateLimitExceeded,
    get_rate_limiter,
)

# Import graceful degradation
from .degradation import (
    GracefulDegradation,
    ServiceLevel,
    ServiceStatus,
    ServiceHealth,
    DegradationConfig,
    get_graceful_degradation,
)

# Aliases for convenience
CircuitOpenError = CircuitBreakerOpenException
CircuitBreakerError = CircuitBreakerOpenException

__all__ = [
    # Circuit Breaker
    "CircuitBreaker",
    "CircuitState",
    "CircuitBreakerMetrics",
    "CircuitBreakerOpenException",
    "CircuitOpenError",
    "CircuitBreakerError",
    # Rate Limiter
    "RateLimiter",
    "TokenBucket",
    "RateLimitExceeded",
    "get_rate_limiter",
    # Graceful Degradation
    "GracefulDegradation",
    "ServiceLevel",
    "ServiceStatus",
    "ServiceHealth",
    "DegradationConfig",
    "get_graceful_degradation",
]

