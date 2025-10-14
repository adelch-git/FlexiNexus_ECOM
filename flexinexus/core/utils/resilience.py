"""
Resilience utilities for production-grade error handling.

Provides:
- Retry logic with exponential backoff
- Circuit breaker pattern
- Timeout management
- Fallback strategies
- Error classification and handling

Enterprise-grade implementation for robust API integrations.
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Optional, TypeVar, Generic
from functools import wraps

logger = logging.getLogger(__name__)

T = TypeVar('T')


class ErrorSeverity(str, Enum):
    """Error severity classification."""
    TRANSIENT = "transient"  # Temporary, retry recommended
    PERMANENT = "permanent"  # Permanent, don't retry
    UNKNOWN = "unknown"  # Unknown, retry with caution


@dataclass
class RetryConfig:
    """Configuration for retry logic."""
    max_retries: int = 3
    initial_delay_s: float = 1.0
    max_delay_s: float = 30.0
    exponential_base: float = 2.0
    jitter: bool = True  # Add randomness to prevent thundering herd


@dataclass
class CircuitBreakerConfig:
    """Configuration for circuit breaker."""
    failure_threshold: int = 5  # Failures before opening circuit
    success_threshold: int = 2  # Successes to close circuit
    timeout_s: float = 60.0  # Time before attempting reset
    half_open_max_requests: int = 1  # Requests allowed in half-open state


class CircuitState(str, Enum):
    """Circuit breaker states."""
    CLOSED = "closed"  # Normal operation
    OPEN = "open"  # Blocking requests
    HALF_OPEN = "half_open"  # Testing if service recovered


@dataclass
class CircuitBreakerStats:
    """Circuit breaker statistics."""
    state: CircuitState = CircuitState.CLOSED
    failure_count: int = 0
    success_count: int = 0
    last_failure_time: float = 0.0
    last_state_change: float = field(default_factory=time.time)
    total_requests: int = 0
    total_failures: int = 0
    total_successes: int = 0


class CircuitBreakerError(Exception):
    """Raised when circuit breaker is open."""
    pass


def classify_error(error: Exception) -> ErrorSeverity:
    """
    Classify error severity for retry decisions.

    Args:
        error: Exception to classify

    Returns:
        ErrorSeverity indicating if error is transient or permanent
    """
    error_str = str(error).lower()
    error_type = type(error).__name__.lower()

    # Transient errors (retry recommended)
    transient_patterns = [
        "timeout", "connection", "network", "temporary", "unavailable",
        "429", "503", "504", "rate limit", "too many requests"
    ]

    # Permanent errors (don't retry)
    permanent_patterns = [
        "401", "403", "404", "400", "invalid", "authentication",
        "authorization", "not found", "bad request", "forbidden"
    ]

    # Check transient patterns
    if any(pattern in error_str or pattern in error_type for pattern in transient_patterns):
        return ErrorSeverity.TRANSIENT

    # Check permanent patterns
    if any(pattern in error_str or pattern in error_type for pattern in permanent_patterns):
        return ErrorSeverity.PERMANENT

    # Default to unknown (retry with caution)
    return ErrorSeverity.UNKNOWN


async def retry_with_backoff(
    func: Callable[..., T],
    config: Optional[RetryConfig] = None,
    error_classifier: Optional[Callable[[Exception], ErrorSeverity]] = None,
    context: str = "",
) -> T:
    """
    Retry async function with exponential backoff.

    Args:
        func: Async function to retry
        config: Retry configuration
        error_classifier: Function to classify errors
        context: Context for logging

    Returns:
        Result from function

    Raises:
        Last exception if all retries exhausted
    """
    config = config or RetryConfig()
    error_classifier = error_classifier or classify_error

    last_error = None
    delay = config.initial_delay_s

    for attempt in range(config.max_retries + 1):
        try:
            logger.debug(f"Attempt {attempt + 1}/{config.max_retries + 1} for {context}")
            result = await func()

            if attempt > 0:
                logger.info(f"✅ {context} succeeded after {attempt} retries")

            return result

        except Exception as e:
            last_error = e
            severity = error_classifier(e)

            # Don't retry permanent errors
            if severity == ErrorSeverity.PERMANENT:
                logger.error(f"❌ {context} failed with permanent error: {e}")
                raise

            # Last attempt
            if attempt == config.max_retries:
                logger.error(f"❌ {context} failed after {config.max_retries} retries: {e}")
                raise

            # Calculate next delay with exponential backoff
            if config.jitter:
                import random
                jitter_factor = 0.5 + random.random()  # 0.5 to 1.5
                actual_delay = min(delay * jitter_factor, config.max_delay_s)
            else:
                actual_delay = min(delay, config.max_delay_s)

            logger.warning(
                f"⚠️ {context} failed (attempt {attempt + 1}), "
                f"retrying in {actual_delay:.1f}s: {e}"
            )

            await asyncio.sleep(actual_delay)
            delay *= config.exponential_base

    # Should never reach here
    raise last_error or Exception("Unknown error in retry_with_backoff")


class CircuitBreaker:
    """
    Circuit breaker implementation for fault tolerance.

    Prevents cascading failures by stopping requests to failing services.

    States:
    - CLOSED: Normal operation, requests pass through
    - OPEN: Service failing, requests blocked
    - HALF_OPEN: Testing if service recovered
    """

    def __init__(
        self,
        name: str,
        config: Optional[CircuitBreakerConfig] = None
    ):
        """
        Initialize circuit breaker.

        Args:
            name: Circuit breaker name for logging
            config: Configuration
        """
        self.name = name
        self.config = config or CircuitBreakerConfig()
        self.stats = CircuitBreakerStats()
        self._lock = asyncio.Lock()

    async def call(self, func: Callable[..., T], *args, **kwargs) -> T:
        """
        Execute function through circuit breaker.

        Args:
            func: Async function to execute
            *args: Function arguments
            **kwargs: Function keyword arguments

        Returns:
            Function result

        Raises:
            CircuitBreakerError: If circuit is open
            Exception: Original exception from function
        """
        async with self._lock:
            self.stats.total_requests += 1

            # Check circuit state
            if self.stats.state == CircuitState.OPEN:
                # Check if timeout expired
                if time.time() - self.stats.last_failure_time >= self.config.timeout_s:
                    logger.info(f"🔄 Circuit breaker '{self.name}' transitioning to HALF_OPEN")
                    self.stats.state = CircuitState.HALF_OPEN
                    self.stats.success_count = 0
                    self.stats.last_state_change = time.time()
                else:
                    logger.warning(f"⛔ Circuit breaker '{self.name}' is OPEN, blocking request")
                    raise CircuitBreakerError(
                        f"Circuit breaker '{self.name}' is open. "
                        f"Service unavailable due to {self.stats.failure_count} recent failures."
                    )

            # Execute function
            try:
                result = await func(*args, **kwargs)
                await self._on_success()
                return result

            except Exception as e:
                await self._on_failure()
                raise

    async def _on_success(self):
        """Handle successful request."""
        async with self._lock:
            self.stats.total_successes += 1
            self.stats.success_count += 1
            self.stats.failure_count = 0  # Reset failure count on success

            if self.stats.state == CircuitState.HALF_OPEN:
                if self.stats.success_count >= self.config.success_threshold:
                    logger.info(f"✅ Circuit breaker '{self.name}' transitioning to CLOSED (service recovered)")
                    self.stats.state = CircuitState.CLOSED
                    self.stats.last_state_change = time.time()

    async def _on_failure(self):
        """Handle failed request."""
        async with self._lock:
            self.stats.total_failures += 1
            self.stats.failure_count += 1
            self.stats.success_count = 0  # Reset success count on failure
            self.stats.last_failure_time = time.time()

            if self.stats.state == CircuitState.CLOSED:
                if self.stats.failure_count >= self.config.failure_threshold:
                    logger.error(
                        f"🔴 Circuit breaker '{self.name}' OPENING "
                        f"({self.stats.failure_count} consecutive failures)"
                    )
                    self.stats.state = CircuitState.OPEN
                    self.stats.last_state_change = time.time()

            elif self.stats.state == CircuitState.HALF_OPEN:
                logger.warning(f"⚠️ Circuit breaker '{self.name}' re-opening (service still failing)")
                self.stats.state = CircuitState.OPEN
                self.stats.last_state_change = time.time()

    def get_stats(self) -> dict:
        """Get circuit breaker statistics."""
        return {
            "name": self.name,
            "state": self.stats.state.value,
            "failure_count": self.stats.failure_count,
            "success_count": self.stats.success_count,
            "total_requests": self.stats.total_requests,
            "total_failures": self.stats.total_failures,
            "total_successes": self.stats.total_successes,
            "uptime": time.time() - self.stats.last_state_change,
        }

    async def reset(self):
        """Manually reset circuit breaker."""
        async with self._lock:
            logger.info(f"🔄 Manually resetting circuit breaker '{self.name}'")
            self.stats.state = CircuitState.CLOSED
            self.stats.failure_count = 0
            self.stats.success_count = 0
            self.stats.last_state_change = time.time()


def with_retry(
    max_retries: int = 3,
    initial_delay_s: float = 1.0,
    context: Optional[str] = None,
):
    """
    Decorator for adding retry logic to async functions.

    Args:
        max_retries: Maximum number of retries
        initial_delay_s: Initial delay between retries
        context: Context for logging (uses function name if None)

    Example:
        @with_retry(max_retries=3, initial_delay_s=2.0)
        async def fetch_data():
            ...
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            config = RetryConfig(
                max_retries=max_retries,
                initial_delay_s=initial_delay_s
            )

            ctx = context or func.__name__

            async def call_func():
                return await func(*args, **kwargs)

            return await retry_with_backoff(
                call_func,
                config=config,
                context=ctx
            )

        return wrapper
    return decorator


async def with_fallback(
    primary: Callable[..., T],
    fallback: Callable[..., T],
    context: str = "",
) -> T:
    """
    Execute primary function with fallback on failure.

    Args:
        primary: Primary async function
        fallback: Fallback async function
        context: Context for logging

    Returns:
        Result from primary or fallback

    Example:
        result = await with_fallback(
            primary=lambda: fetch_from_api(),
            fallback=lambda: fetch_from_cache(),
            context="fetch_products"
        )
    """
    try:
        logger.debug(f"Trying primary function for {context}")
        result = await primary()
        return result

    except Exception as e:
        logger.warning(f"Primary function failed for {context}, using fallback: {e}")

        try:
            result = await fallback()
            logger.info(f"✅ Fallback succeeded for {context}")
            return result

        except Exception as fallback_error:
            logger.error(f"❌ Both primary and fallback failed for {context}: {fallback_error}")
            raise


# Global circuit breakers registry
_circuit_breakers: dict[str, CircuitBreaker] = {}


def get_circuit_breaker(
    name: str,
    config: Optional[CircuitBreakerConfig] = None
) -> CircuitBreaker:
    """
    Get or create circuit breaker by name.

    Args:
        name: Circuit breaker name
        config: Configuration (only used when creating new breaker)

    Returns:
        CircuitBreaker instance
    """
    if name not in _circuit_breakers:
        _circuit_breakers[name] = CircuitBreaker(name, config)

    return _circuit_breakers[name]


def get_all_circuit_breakers() -> dict[str, CircuitBreaker]:
    """Get all registered circuit breakers."""
    return _circuit_breakers.copy()


__all__ = [
    "RetryConfig",
    "CircuitBreakerConfig",
    "CircuitBreaker",
    "CircuitBreakerError",
    "CircuitState",
    "ErrorSeverity",
    "retry_with_backoff",
    "with_retry",
    "with_fallback",
    "classify_error",
    "get_circuit_breaker",
    "get_all_circuit_breakers",
]
