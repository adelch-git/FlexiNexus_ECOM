"""
Cache module for V2 suggestions (Standalone).

Two-level caching:
- L1: In-memory TTL cache (fast, process-local)
- L2: Redis cache (shared across processes, optional)

Zero dependencies on app.config, app.utils.
"""

from __future__ import annotations

import json
import hashlib
import logging
import threading
import time
from dataclasses import dataclass
from typing import Any, Dict, Generic, Hashable, Optional, TypeVar

logger = logging.getLogger("app.routers_v2.suggestions.cache")

# Type variables for generic cache
K = TypeVar("K", bound=Hashable)
V = TypeVar("V")


# ============================================================================
# L1 Cache: In-Memory TTL Cache
# ============================================================================

@dataclass
class _CacheEntry(Generic[V]):
    """Cache entry with expiration timestamp."""
    value: V
    expires_at: float


class TTLCache(Generic[K, V]):
    """
    Thread-safe in-memory cache with TTL (Time-To-Live).

    Features:
    - Automatic expiration based on TTL
    - Thread-safe with locks
    - Simple LRU eviction when max_items reached
    - Fast O(1) access
    """

    def __init__(self, default_ttl: float = 300.0, max_items: int = 1024) -> None:
        """
        Initialize TTL cache.

        Args:
            default_ttl: Default TTL in seconds (default: 5 minutes)
            max_items: Maximum cache size (default: 1024)
        """
        self._default_ttl = float(default_ttl)
        self._max_items = int(max_items)
        self._data: Dict[K, _CacheEntry[V]] = {}
        self._lock = threading.Lock()

    def _now(self) -> float:
        """Get current monotonic time."""
        return time.monotonic()

    def get(self, key: K) -> Optional[V]:
        """
        Get value from cache.

        Returns None if key not found or expired.
        """
        with self._lock:
            entry = self._data.get(key)
            if not entry:
                return None

            # Check expiration
            if entry.expires_at < self._now():
                self._data.pop(key, None)
                return None

            return entry.value

    def set(self, key: K, value: V, ttl: Optional[float] = None) -> None:
        """
        Set value in cache with optional TTL override.

        Args:
            key: Cache key
            value: Value to cache
            ttl: Optional TTL override (seconds)
        """
        ttl_val = self._default_ttl if ttl is None else float(ttl)
        expires_at = self._now() + max(0.0, ttl_val)

        with self._lock:
            # Evict if at capacity
            if len(self._data) >= self._max_items:
                self._evict_one()

            self._data[key] = _CacheEntry(value=value, expires_at=expires_at)

    def delete(self, key: K) -> None:
        """Delete key from cache."""
        with self._lock:
            self._data.pop(key, None)

    def clear(self) -> None:
        """Clear all cache entries."""
        with self._lock:
            self._data.clear()

    def _evict_one(self) -> None:
        """Evict one entry (expired or oldest)."""
        # Try expired first
        now = self._now()
        expired_keys = [k for k, e in self._data.items() if e.expires_at < now]
        if expired_keys:
            self._data.pop(expired_keys[0], None)
            return

        # Fallback: remove oldest (smallest expires_at)
        if self._data:
            oldest_key = min(self._data, key=lambda k: self._data[k].expires_at)
            self._data.pop(oldest_key, None)


# ============================================================================
# L2 Cache: Redis Cache (Optional)
# ============================================================================

class RedisCache:
    """
    Optional Redis-backed cache for shared storage.

    Features:
    - JSON serialization
    - Graceful degradation if Redis unavailable
    - Thread-safe
    - TTL support
    """

    def __init__(
        self,
        redis_url: Optional[str] = None,
        redis_ssl: bool = False,
        default_ttl: int = 3600,
    ):
        """
        Initialize Redis cache.

        Args:
            redis_url: Redis URL (e.g., 'redis://localhost:6379')
            redis_ssl: Enable SSL
            default_ttl: Default TTL in seconds
        """
        self.redis_url = redis_url
        self.redis_ssl = redis_ssl
        self.default_ttl = default_ttl
        self._client = None
        self._enabled = False

        if redis_url:
            self._init_client()

    def _init_client(self):
        """Initialize Redis client (lazy)."""
        try:
            import redis

            kwargs = {"decode_responses": False}
            if self.redis_ssl:
                kwargs["ssl"] = True

            self._client = redis.from_url(self.redis_url, **kwargs)
            self._enabled = True
            logger.info(f"Redis cache initialized: {self.redis_url}")

        except ImportError:
            logger.warning("redis-py not installed. Redis cache disabled.")
            self._enabled = False

        except Exception as exc:
            logger.warning(f"Redis connection failed: {exc}. Redis cache disabled.")
            self._enabled = False

    @property
    def enabled(self) -> bool:
        """Check if Redis is enabled and available."""
        return self._enabled and self._client is not None

    def get(self, key: str) -> Optional[Dict[str, Any]]:
        """
        Get value from Redis.

        Returns None if key not found or Redis unavailable.
        """
        if not self.enabled:
            return None

        try:
            value = self._client.get(key)
            if value is None:
                return None

            # Decode if bytes
            if isinstance(value, bytes):
                value = value.decode("utf-8")

            # Parse JSON
            return json.loads(value)

        except Exception as exc:
            logger.debug(f"Redis GET failed for key {key}: {exc}")
            return None

    def set(self, key: str, value: Dict[str, Any], ttl: Optional[int] = None) -> bool:
        """
        Set value in Redis with TTL.

        Args:
            key: Cache key
            value: Dict to cache (will be JSON-serialized)
            ttl: TTL in seconds (default: self.default_ttl)

        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            return False

        try:
            ttl_val = self.default_ttl if ttl is None else ttl
            serialized = json.dumps(value)
            self._client.setex(key, ttl_val, serialized)
            return True

        except Exception as exc:
            logger.debug(f"Redis SET failed for key {key}: {exc}")
            return False

    def delete(self, key: str) -> bool:
        """
        Delete key from Redis.

        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            return False

        try:
            self._client.delete(key)
            return True

        except Exception as exc:
            logger.debug(f"Redis DELETE failed for key {key}: {exc}")
            return False


# ============================================================================
# Unified Two-Level Cache
# ============================================================================

class TwoLevelCache:
    """
    Two-level cache combining L1 (in-memory) and L2 (Redis).

    Features:
    - L1: Fast in-memory cache (process-local)
    - L2: Shared Redis cache (optional, across processes)
    - Automatic fallback if Redis unavailable
    - Read-through: Checks L1 → L2 → None
    - Write-through: Writes to both L1 and L2
    """

    def __init__(
        self,
        l1_ttl: float = 300.0,
        l1_max_items: int = 1024,
        redis_url: Optional[str] = None,
        redis_ssl: bool = False,
        l2_ttl: int = 3600,
    ):
        """
        Initialize two-level cache.

        Args:
            l1_ttl: L1 cache TTL in seconds (default: 5min)
            l1_max_items: L1 cache max size
            redis_url: Optional Redis URL for L2
            redis_ssl: Enable SSL for Redis
            l2_ttl: L2 cache TTL in seconds (default: 1h)
        """
        # L1: In-memory cache
        self.l1 = TTLCache[str, Dict[str, Any]](
            default_ttl=l1_ttl,
            max_items=l1_max_items,
        )

        # L2: Redis cache (optional)
        self.l2 = RedisCache(
            redis_url=redis_url,
            redis_ssl=redis_ssl,
            default_ttl=l2_ttl,
        )

        logger.info(
            f"Two-level cache initialized: "
            f"L1 (TTL={l1_ttl}s, max={l1_max_items}), "
            f"L2 (Redis={'enabled' if self.l2.enabled else 'disabled'})"
        )

    def get(self, key: str) -> Optional[Dict[str, Any]]:
        """
        Get value from cache (L1 → L2).

        Returns:
            Cached dict or None if not found
        """
        # Try L1 first (fast)
        value = self.l1.get(key)
        if value is not None:
            return value

        # Try L2 (Redis)
        if self.l2.enabled:
            value = self.l2.get(key)
            if value is not None:
                # Populate L1 for next time
                self.l1.set(key, value)
                return value

        return None

    def set(
        self,
        key: str,
        value: Dict[str, Any],
        l1_ttl: Optional[float] = None,
        l2_ttl: Optional[int] = None,
    ) -> None:
        """
        Set value in both L1 and L2 caches.

        Args:
            key: Cache key
            value: Dict to cache
            l1_ttl: Optional L1 TTL override
            l2_ttl: Optional L2 TTL override
        """
        # Write to L1
        self.l1.set(key, value, ttl=l1_ttl)

        # Write to L2 (if enabled)
        if self.l2.enabled:
            self.l2.set(key, value, ttl=l2_ttl)

    def delete(self, key: str) -> None:
        """Delete key from both L1 and L2."""
        self.l1.delete(key)
        if self.l2.enabled:
            self.l2.delete(key)

    def clear_l1(self) -> None:
        """Clear L1 cache only."""
        self.l1.clear()


# ============================================================================
# Cache Key Utilities
# ============================================================================

def make_cache_key(prefix: str, *parts: Any) -> str:
    """
    Generate deterministic cache key from parts.

    Args:
        prefix: Key prefix (e.g., "token", "search", "product")
        *parts: Key components

    Returns:
        Cache key string
    """
    # Serialize parts
    serialized_parts = []
    for part in parts:
        if isinstance(part, (str, int, float, bool)):
            serialized_parts.append(str(part))
        elif isinstance(part, dict):
            serialized_parts.append(json.dumps(part, sort_keys=True))
        else:
            serialized_parts.append(str(part))

    # Combine
    combined = ":".join([prefix] + serialized_parts)

    # Hash if too long (Redis key limits)
    if len(combined) > 200:
        hash_digest = hashlib.sha256(combined.encode("utf-8")).hexdigest()[:16]
        return f"{prefix}:{hash_digest}"

    return combined


__all__ = [
    "TTLCache",
    "RedisCache",
    "TwoLevelCache",
    "make_cache_key",
]
