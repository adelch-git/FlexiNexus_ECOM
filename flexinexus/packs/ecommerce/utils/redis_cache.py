"""
Redis cache stub for e-commerce pack compatibility.
"""

from typing import Any, Optional


async def cache_get(key: str) -> Optional[Any]:
    """Get value from cache (stub - always returns None)."""
    return None


async def cache_set(key: str, value: Any, ttl: int = 3600) -> bool:
    """Set value in cache (stub - no-op)."""
    return True


__all__ = ["cache_get", "cache_set"]