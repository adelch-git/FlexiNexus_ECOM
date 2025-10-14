"""
Circuit Breaker Protocol (Interface).

Defines the contract for circuit breaker implementations without concrete dependencies.
"""

from __future__ import annotations

from typing import Protocol, Any, Callable, Optional, TypeVar
from enum import Enum


class CircuitState(str, Enum):
    """Circuit breaker states."""
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


T = TypeVar('T')


class CircuitBreakerProtocol(Protocol):
    """
    Protocol for circuit breaker implementations.

    Implementations must provide these methods.
    """

    async def call(
        self,
        func: Callable[..., T],
        *args: Any,
        **kwargs: Any
    ) -> T:
        """
        Execute function with circuit breaker protection.

        Args:
            func: Async function to execute
            *args: Positional arguments
            **kwargs: Keyword arguments

        Returns:
            Function result

        Raises:
            CircuitBreakerOpenError: If circuit is open
        """
        ...

    def get_state(self) -> CircuitState:
        """
        Get current circuit state.

        Returns:
            Current circuit state (CLOSED, OPEN, HALF_OPEN)
        """
        ...

    def get_statistics(self) -> dict[str, Any]:
        """
        Get circuit breaker statistics.

        Returns:
            Dictionary with stats (failures, successes, state, etc.)
        """
        ...

    def reset(self) -> None:
        """
        Manually reset circuit breaker to CLOSED state.
        """
        ...
