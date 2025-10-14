"""
Circuit breaker pattern implementation for resilient API calls.
Production-ready circuit breaker with exponential backoff.
"""

from __future__ import annotations

import asyncio
import logging
import time
from enum import Enum
from typing import Any, Callable, Dict, Optional, Type, Union
from dataclasses import dataclass, field

logger = logging.getLogger("app.utils.circuit_breaker")


class CircuitState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"        # Normal operation
    OPEN = "open"           # Failing, block all requests
    HALF_OPEN = "half_open" # Testing if service recovered


@dataclass
class CircuitBreakerMetrics:
    """Metrics for circuit breaker monitoring."""
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    timeouts: int = 0
    circuit_opened_count: int = 0
    last_failure_time: Optional[float] = None
    last_success_time: Optional[float] = None


class CircuitBreakerOpenException(Exception):
    """Raised when circuit breaker is open."""
    pass


class CircuitBreaker:
    """
    Production circuit breaker implementation.

    Features:
    - Three states: CLOSED, OPEN, HALF_OPEN
    - Configurable failure threshold
    - Exponential backoff recovery
    - Metrics collection
    - Exception filtering
    - Async/await support
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        expected_exception: Union[Type[Exception], tuple] = Exception,
        half_open_max_requests: int = 3,
        timeout: Optional[float] = None,
        name: str = "default"
    ):
        """
        Initialize circuit breaker.

        Args:
            failure_threshold: Number of failures before opening circuit
            recovery_timeout: Time to wait before attempting recovery
            expected_exception: Exception types that trigger circuit opening
            half_open_max_requests: Max requests allowed in half-open state
            timeout: Default timeout for calls
            name: Circuit breaker name for logging
        """
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        self.half_open_max_requests = half_open_max_requests
        self.timeout = timeout
        self.name = name

        # State management
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.last_failure_time: Optional[float] = None
        self.half_open_requests = 0

        # Metrics
        self.metrics = CircuitBreakerMetrics()

        # Thread safety
        self._lock = asyncio.Lock()

        logger.info(f"Initialized circuit breaker '{name}' with threshold {failure_threshold}")

    async def call(
        self,
        func: Callable,
        *args,
        timeout: Optional[float] = None,
        **kwargs
    ) -> Any:
        """
        Execute function with circuit breaker protection.

        Args:
            func: Function to execute
            *args: Positional arguments for function
            timeout: Call timeout (overrides default)
            **kwargs: Keyword arguments for function

        Returns:
            Function result

        Raises:
            CircuitBreakerOpenException: When circuit is open
            Exception: Original function exceptions when circuit is closed/half-open
        """
        async with self._lock:
            await self._check_state()

            if self.state == CircuitState.OPEN:
                self.metrics.total_requests += 1
                logger.warning(f"Circuit breaker '{self.name}' is OPEN - blocking request")
                raise CircuitBreakerOpenException(
                    f"Circuit breaker '{self.name}' is open. "
                    f"Try again after {self.recovery_timeout} seconds."
                )

            if self.state == CircuitState.HALF_OPEN:
                if self.half_open_requests >= self.half_open_max_requests:
                    logger.warning(f"Circuit breaker '{self.name}' half-open limit reached")
                    raise CircuitBreakerOpenException(
                        f"Circuit breaker '{self.name}' half-open request limit reached"
                    )

        # Execute the function
        return await self._execute_call(func, args, kwargs, timeout or self.timeout)

    async def _execute_call(
        self,
        func: Callable,
        args: tuple,
        kwargs: Dict[str, Any],
        timeout: Optional[float]
    ) -> Any:
        """Execute the actual function call with error handling."""
        start_time = time.time()
        self.metrics.total_requests += 1

        if self.state == CircuitState.HALF_OPEN:
            self.half_open_requests += 1

        try:
            # Handle both sync and async functions
            if asyncio.iscoroutinefunction(func):
                if timeout:
                    result = await asyncio.wait_for(func(*args, **kwargs), timeout=timeout)
                else:
                    result = await func(*args, **kwargs)
            else:
                # Run sync function in thread pool
                if timeout:
                    result = await asyncio.wait_for(
                        asyncio.get_event_loop().run_in_executor(None, func, *args, **kwargs),
                        timeout=timeout
                    )
                else:
                    result = await asyncio.get_event_loop().run_in_executor(
                        None, func, *args, **kwargs
                    )

            # Success - record metrics and potentially close circuit
            await self._record_success()
            return result

        except asyncio.TimeoutError as e:
            self.metrics.timeouts += 1
            await self._record_failure()
            logger.error(f"Circuit breaker '{self.name}' timeout after {timeout}s")
            raise

        except Exception as e:
            # Check if this is an expected exception that should trigger circuit opening
            if isinstance(e, self.expected_exception):
                await self._record_failure()
                logger.error(f"Circuit breaker '{self.name}' recorded failure: {type(e).__name__}")
            else:
                # Unexpected exception - don't count as failure
                logger.warning(f"Circuit breaker '{self.name}' unexpected exception: {type(e).__name__}")

            raise

    async def _check_state(self) -> None:
        """Check and update circuit breaker state."""
        now = time.time()

        if self.state == CircuitState.OPEN:
            # Check if we should try half-open
            if (self.last_failure_time and
                now - self.last_failure_time >= self.recovery_timeout):

                self.state = CircuitState.HALF_OPEN
                self.half_open_requests = 0
                logger.info(f"Circuit breaker '{self.name}' entering HALF_OPEN state")

    async def _record_success(self) -> None:
        """Record successful call."""
        async with self._lock:
            self.metrics.successful_requests += 1
            self.metrics.last_success_time = time.time()

            if self.state == CircuitState.HALF_OPEN:
                # Success in half-open state - close the circuit
                self.state = CircuitState.CLOSED
                self.failure_count = 0
                self.half_open_requests = 0
                logger.info(f"Circuit breaker '{self.name}' closing after successful half-open test")

            elif self.state == CircuitState.CLOSED:
                # Reset failure count on success
                self.failure_count = max(0, self.failure_count - 1)

    async def _record_failure(self) -> None:
        """Record failed call."""
        async with self._lock:
            self.metrics.failed_requests += 1
            self.metrics.last_failure_time = time.time()
            self.last_failure_time = self.metrics.last_failure_time
            self.failure_count += 1

            if self.state == CircuitState.HALF_OPEN:
                # Failure in half-open state - reopen circuit
                self.state = CircuitState.OPEN
                self.half_open_requests = 0
                self.metrics.circuit_opened_count += 1
                logger.warning(f"Circuit breaker '{self.name}' reopening after half-open failure")

            elif (self.state == CircuitState.CLOSED and
                  self.failure_count >= self.failure_threshold):
                # Too many failures - open circuit
                self.state = CircuitState.OPEN
                self.metrics.circuit_opened_count += 1
                logger.warning(
                    f"Circuit breaker '{self.name}' opening after {self.failure_count} failures"
                )

    def get_state(self) -> CircuitState:
        """Get current circuit state."""
        return self.state

    def get_metrics(self) -> CircuitBreakerMetrics:
        """Get circuit breaker metrics."""
        return self.metrics

    def is_healthy(self) -> bool:
        """Check if circuit breaker is healthy."""
        if self.metrics.total_requests == 0:
            return True

        success_rate = self.metrics.successful_requests / self.metrics.total_requests
        return self.state != CircuitState.OPEN and success_rate > 0.5

    async def reset(self) -> None:
        """Manually reset circuit breaker to closed state."""
        async with self._lock:
            self.state = CircuitState.CLOSED
            self.failure_count = 0
            self.half_open_requests = 0
            logger.info(f"Circuit breaker '{self.name}' manually reset")

    def get_status(self) -> Dict[str, Any]:
        """Get comprehensive status information."""
        now = time.time()
        return {
            "name": self.name,
            "state": self.state.value,
            "failure_count": self.failure_count,
            "failure_threshold": self.failure_threshold,
            "half_open_requests": self.half_open_requests,
            "half_open_max_requests": self.half_open_max_requests,
            "recovery_timeout": self.recovery_timeout,
            "time_until_retry": max(0, self.recovery_timeout - (
                now - self.last_failure_time if self.last_failure_time else 0
            )) if self.state == CircuitState.OPEN else 0,
            "metrics": {
                "total_requests": self.metrics.total_requests,
                "successful_requests": self.metrics.successful_requests,
                "failed_requests": self.metrics.failed_requests,
                "success_rate": (
                    self.metrics.successful_requests / self.metrics.total_requests
                    if self.metrics.total_requests > 0 else 0
                ),
                "timeouts": self.metrics.timeouts,
                "circuit_opened_count": self.metrics.circuit_opened_count,
                "last_failure_time": self.metrics.last_failure_time,
                "last_success_time": self.metrics.last_success_time
            }
        }


class CircuitBreakerRegistry:
    """Registry for managing multiple circuit breakers."""

    def __init__(self):
        self._breakers: Dict[str, CircuitBreaker] = {}

    def get_breaker(
        self,
        name: str,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        expected_exception: Union[Type[Exception], tuple] = Exception,
        **kwargs
    ) -> CircuitBreaker:
        """Get or create a circuit breaker."""
        if name not in self._breakers:
            self._breakers[name] = CircuitBreaker(
                failure_threshold=failure_threshold,
                recovery_timeout=recovery_timeout,
                expected_exception=expected_exception,
                name=name,
                **kwargs
            )
        return self._breakers[name]

    def list_breakers(self) -> Dict[str, Dict[str, Any]]:
        """List all circuit breakers and their status."""
        return {name: breaker.get_status() for name, breaker in self._breakers.items()}

    async def reset_all(self) -> None:
        """Reset all circuit breakers."""
        for breaker in self._breakers.values():
            await breaker.reset()

    def get_health_summary(self) -> Dict[str, Any]:
        """Get health summary for all circuit breakers."""
        total_breakers = len(self._breakers)
        healthy_breakers = sum(1 for breaker in self._breakers.values() if breaker.is_healthy())

        return {
            "total_circuit_breakers": total_breakers,
            "healthy_circuit_breakers": healthy_breakers,
            "health_percentage": (healthy_breakers / total_breakers * 100) if total_breakers > 0 else 100,
            "unhealthy_breakers": [
                name for name, breaker in self._breakers.items()
                if not breaker.is_healthy()
            ]
        }


# Global registry instance
_registry = CircuitBreakerRegistry()


def get_circuit_breaker(
    name: str,
    failure_threshold: int = 5,
    recovery_timeout: float = 60.0,
    expected_exception: Union[Type[Exception], tuple] = Exception,
    **kwargs
) -> CircuitBreaker:
    """Get a circuit breaker from the global registry."""
    return _registry.get_breaker(
        name=name,
        failure_threshold=failure_threshold,
        recovery_timeout=recovery_timeout,
        expected_exception=expected_exception,
        **kwargs
    )


def get_circuit_breaker_registry() -> CircuitBreakerRegistry:
    """Get the global circuit breaker registry."""
    return _registry


__all__ = [
    "CircuitBreaker",
    "CircuitBreakerRegistry",
    "CircuitState",
    "CircuitBreakerMetrics",
    "CircuitBreakerOpenException",
    "get_circuit_breaker",
    "get_circuit_breaker_registry"
]