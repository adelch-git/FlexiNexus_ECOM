from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Header
from pydantic import BaseModel

from ..config import get_settings, Settings
from ..utils.redis_cache import RedisCache
import hashlib


router = APIRouter(prefix="/v1/track", tags=["tracking"])


class ClickBody(BaseModel):
    product_id: str
    platform: str | None = None


@router.post("/click")
def track_click(
    body: ClickBody,
    x_session_id: str | None = Header(default=None, alias="X-Session-ID"),
    settings: Settings = Depends(get_settings),
) -> dict[str, object]:
    if not body.product_id:
        raise HTTPException(status_code=400, detail="product_id required")
    if not settings.redis_enabled:
        return {"status": "ok", "stored": False}
    try:
        cache = RedisCache(settings.redis_url or "", ssl=settings.redis_ssl)
        platform = (body.platform or "").lower() if body.platform else None
        # Dedupe click per session+item (30 minutes window)
        ip_hash = None
        try:
            # No Request object here; rely on session header only for dedupe in this endpoint.
            ip_hash = None
        except Exception:
            ip_hash = None
        dedupe_key = None
        if platform and (x_session_id or ip_hash):
            try:
                session_or_ip = x_session_id or ip_hash or "anon"
                dkey = f"dedupe:click:{platform}:{session_or_ip}:{body.product_id}"
                pipe = cache.pipeline()
                pipe._client.setnx(dkey, b"1")
                pipe._client.expire(dkey, 1800)
                created = pipe.execute()[0]
                if not bool(created):
                    # Already counted; ignore
                    return {"status": "ok", "stored": False, "deduped": True}
            except Exception:
                pass
        cache.incr("metrics:suggestions:clicks_out", 1)
        if platform:
            cache.incr(f"metrics:suggestions:clicks_out:platform:{platform}", 1)
            # Per-concept CTR accounting
            try:
                key = f"map:prod_concepts:{platform}:{body.product_id}"
                concepts = cache.smembers(key)
                for c in concepts or []:
                    cache.incr(f"metrics:concept:clicks_out:{platform}:{c}", 1)
                    cache.lpush_trim_str(f"metrics:concept:click_events:{platform}:{c}", f"0:1", maxlen=5000)
            except Exception:
                pass
        # Store per-session analytics (recent clicks)
        try:
            if x_session_id:
                ev = {
                    "product_id": body.product_id,
                    "platform": platform,
                }
                cache.lpush_trim_str(f"analytics:session:clicks:{x_session_id}", json.dumps(ev), maxlen=200)
                try:
                    cache.expire(f"analytics:session:clicks:{x_session_id}", 7 * 24 * 3600)
                except Exception:
                    pass
        except Exception:
            pass
        return {"status": "ok", "stored": True}
    except Exception:
        return {"status": "ok", "stored": False}


__all__ = ["router"]
