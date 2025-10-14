from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Dict, Iterable, Optional

from ..config import get_settings

try:  # pragma: no cover - optional dependency
    import redis  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    redis = None

_SIMPLE_CLIENT = None
_SIMPLE_SIGNATURE = None


def _get_simple_client():
    if redis is None:
        return None
    settings = get_settings()
    url = settings.redis_url
    if not url:
        return None
    signature = (url, settings.redis_ssl)
    global _SIMPLE_CLIENT, _SIMPLE_SIGNATURE
    if _SIMPLE_CLIENT is not None and _SIMPLE_SIGNATURE == signature:
        return _SIMPLE_CLIENT
    try:
        kwargs = {'decode_responses': False}
        if settings.redis_ssl:
            kwargs['ssl'] = True
        client = redis.from_url(url, **kwargs)
    except Exception:
        _SIMPLE_CLIENT = None
        _SIMPLE_SIGNATURE = None
        return None
    _SIMPLE_CLIENT = client
    _SIMPLE_SIGNATURE = signature
    return _SIMPLE_CLIENT


def cache_set(key: str, data: dict, ttl: int) -> None:
    client = _get_simple_client()
    if client is None:
        return
    try:
        client.setex(key, ttl, json.dumps(data))
    except Exception:
        return


def cache_get(key: str):
    client = _get_simple_client()
    if client is None:
        return None
    try:
        value = client.get(key)
    except Exception:
        return None
    if value is None:
        return None
    if isinstance(value, bytes):
        value = value.decode("utf-8")
    try:
        return json.loads(value)
    except Exception:
        return None


def cache_sadd(key: str, *members: str) -> None:
    if not members:
        return
    client = _get_simple_client()
    if client is None:
        return
    try:
        client.sadd(key, *members)
    except Exception:
        return


def cache_smembers(key: str) -> set[str]:
    client = _get_simple_client()
    if client is None:
        return set()
    try:
        # Add timeout to prevent blocking
        import threading
        import queue
        result_queue = queue.Queue()
        
        def get_members():
            try:
                members = client.smembers(key)
                result_queue.put(("success", members))
            except Exception as e:
                result_queue.put(("error", e))
        
        thread = threading.Thread(target=get_members, daemon=True)
        thread.start()
        thread.join(timeout=1)  # 1 second timeout
        
        if thread.is_alive():
            # Redis is slow/unresponsive, return empty set
            return set()
        
        try:
            status, members = result_queue.get_nowait()
            if status != "success":
                return set()
        except queue.Empty:
            return set()
            
    except Exception:
        return set()
    
    values: set[str] = set()
    for member in members:
        if isinstance(member, bytes):
            values.add(member.decode("utf-8"))
        else:
            values.add(str(member))
    return values


def cache_del(key: str) -> None:
    """Delete a single key from Redis if available."""
    client = _get_simple_client()
    if client is None:
        return
    try:
        client.delete(key)
    except Exception:
        return


@dataclass
class RedisCache:
    url: str
    default_ttl_seconds: int = 3600
    ssl: bool = False

    def __post_init__(self) -> None:
        if redis is None:  # pragma: no cover
            raise RuntimeError("redis-py is not installed")
        kwargs = {'decode_responses': False}
        if self.ssl:
            kwargs['ssl'] = True
        self._client = redis.Redis.from_url(
            self.url,
            **kwargs,
        )

    def available(self) -> bool:
        try:
            self._client.ping()
            return True
        except Exception:
            return False

    # -- Generic operations -------------------------------------------------

    def get(self, key: str) -> Optional[bytes]:
        try:
            return self._client.get(key)
        except Exception:
            return None

    def set(self, key: str, value: bytes, ttl_seconds: Optional[int] = None) -> None:
        ttl = ttl_seconds if ttl_seconds is not None else self.default_ttl_seconds
        try:
            self._client.setex(key, ttl, value)
        except Exception:
            # Connection refused or transient errors should not crash callers
            return

    def delete(self, *keys: str) -> None:
        try:
            self._client.delete(*keys)
        except Exception:
            return

    def expire(self, key: str, ttl_seconds: int) -> None:
        try:
            self._client.expire(key, ttl_seconds)
        except Exception:
            return

    # -- Metrics helpers ---------------------------------------------------

    def incr(self, key: str, amount: int = 1) -> int:
        try:
            return int(self._client.incrby(key, amount))
        except Exception:
            return 0

    def get_int(self, key: str) -> int:
        try:
            val = self._client.get(key)
            if not val:
                return 0
            if isinstance(val, bytes):
                val = val.decode("utf-8")
            return int(val)
        except Exception:
            return 0

    def lpush_trim(self, key: str, value: int, maxlen: int = 1000) -> None:
        try:
            pipe = self._client.pipeline()
            pipe.lpush(key, value)
            pipe.ltrim(key, 0, maxlen - 1)
            pipe.execute()
        except Exception:
            return

    def lrange_ints(self, key: str, count: int = 1000) -> list[int]:
        try:
            items = self._client.lrange(key, 0, count - 1)
            result: list[int] = []
            for it in items:
                try:
                    if isinstance(it, bytes):
                        it = it.decode("utf-8")
                    result.append(int(it))
                except Exception:
                    continue
            return result
        except Exception:
            return []

    def lpush_trim_str(self, key: str, value: str, maxlen: int = 5000) -> None:
        try:
            pipe = self._client.pipeline()
            pipe.lpush(key, value)
            pipe.ltrim(key, 0, maxlen - 1)
            pipe.execute()
        except Exception:
            return

    def lrange_str(self, key: str, count: int = 5000) -> list[str]:
        try:
            items = self._client.lrange(key, 0, count - 1)
            out: list[str] = []
            for it in items:
                if isinstance(it, bytes):
                    out.append(it.decode("utf-8"))
                else:
                    out.append(str(it))
            return out
        except Exception:
            return []

    def sadd(self, key: str, *members: str) -> None:
        if not members:
            return
        try:
            self._client.sadd(key, *members)
        except Exception:
            return

    def smembers(self, key: str) -> set[str]:
        try:
            raw = self._client.smembers(key)
        except Exception:
            return set()
        return {member.decode("utf-8") for member in raw}

    def pipeline(self):  # pragma: no cover - pass-through helper
        return self._client.pipeline()

    # -- JSON helpers -------------------------------------------------------

    def get_json(self, key: str) -> Optional[Dict[str, Any]]:
        blob = self.get(key)
        if not blob:
            return None
        try:
            return json.loads(blob.decode("utf-8"))
        except Exception:
            return None

    def set_json(self, key: str, data: Dict[str, Any], ttl_seconds: Optional[int] = None) -> None:
        payload = json.dumps(data).encode("utf-8")
        self.set(key, payload, ttl=ttl_seconds)


__all__ = ["RedisCache", "cache_set", "cache_get", "cache_sadd", "cache_smembers"]
__all__.append("cache_del")
