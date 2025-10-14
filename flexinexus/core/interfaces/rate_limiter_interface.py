"""
Rate Limiter Protocol (Interface).

Defines the contract for rate limiting implementations without concrete dependencies.
"""

from __future__ import annotations

from typing import Protocol, Any, Dict, Optional
from datetime import datetime


class RateLimiterProtocol(Protocol):
    """
    Protocol for rate limiting implementations.

    Implementations must provide these methods.
    """

    async def check_rate_limit(
        self,
        key: str,
        limit: int,
        window_seconds: int
    ) -> tuple[bool, Dict[str, Any]]:
        """
        Check if rate limit is exceeded.

        Args:
            key: Unique identifier for rate limit (e.g., user_id, ip_hash)
            limit: Maximum requests allowed
            window_seconds: Time window in seconds

        Returns:
            Tuple of (allowed: bool, metadata: dict)
            metadata contains: requests_made, limit, reset_at, etc.
        """
        ...

    async def increment(
        self,
        key: str,
        window_seconds: int
    ) -> int:
        """
        Increment request counter.

        Args:
            key: Unique identifier
            window_seconds: Window duration

        Returns:
            Current request count
        """
        ...

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get rate limiter statistics.

        Returns:
            Dictionary with stats (active_keys, total_requests, etc.)
        """
        ...
