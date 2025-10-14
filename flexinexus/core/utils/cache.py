from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Any, Callable, Generic, Hashable, Optional, TypeVar


K = TypeVar("K", bound=Hashable)
V = TypeVar("V")


@dataclass
class _Entry(Generic[V]):
    value: V
    expires_at: float


class TTLCache(Generic[K, V]):
    """Simple in-memory TTL cache with thread safety.

    - Not process-safe. Intended for single-process app instances.
    - Use for lightweight memoization and request-scoped caching.
    """

    def __init__(self, default_ttl: float = 300.0, max_items: int = 1024) -> None:
        self._default_ttl = float(default_ttl)
        self._max_items = int(max_items)
        self._data: dict[K, _Entry[V]] = {}
        self._lock = threading.Lock()

    def _now(self) -> float:
        return time.monotonic()

    def get(self, key: K) -> Optional[V]:
        with self._lock:
            entry = self._data.get(key)
            if not entry:
                return None
            if entry.expires_at < self._now():
                self._data.pop(key, None)
                return None
            return entry.value

    def set(self, key: K, value: V, ttl: Optional[float] = None) -> None:
        ttl_val = self._default_ttl if ttl is None else float(ttl)
        exp = self._now() + max(0.0, ttl_val)
        with self._lock:
            if len(self._data) >= self._max_items:
                # naive eviction: remove one expired or oldest item
                self._evict_one()
            self._data[key] = _Entry(value=value, expires_at=exp)

    def invalidate(self, key: K) -> None:
        with self._lock:
            self._data.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._data.clear()

    def _evict_one(self) -> None:
        # Try expired first
        now = self._now()
        expired_keys = [k for k, e in self._data.items() if e.expires_at < now]
        if expired_keys:
            self._data.pop(expired_keys[0], None)
            return
        # Fallback: remove the item with the smallest expires_at (oldest)
        if self._data:
            oldest_key = min(self._data, key=lambda k: self._data[k].expires_at)
            self._data.pop(oldest_key, None)


def cacheable(cache: TTLCache[K, V], ttl: Optional[float] = None, key_fn: Optional[Callable[..., K]] = None):
    """Decorator to cache function results.

    Example:
        cache = TTLCache[str, Any](default_ttl=60)

        @cacheable(cache, ttl=30, key_fn=lambda q: q)
        def search(q: str) -> list[str]:
            ...
    """

    def decorator(func: Callable[..., V]) -> Callable[..., V]:
        def wrapper(*args: Any, **kwargs: Any) -> V:
            key: K
            if key_fn is not None:
                key = key_fn(*args, **kwargs)  # type: ignore[assignment]
            else:
                key = (func.__qualname__, args, tuple(sorted(kwargs.items())))  # type: ignore[assignment]

            hit = cache.get(key)
            if hit is not None:
                return hit

            value = func(*args, **kwargs)
            cache.set(key, value, ttl=ttl)
            return value

        return wrapper

    return decorator

