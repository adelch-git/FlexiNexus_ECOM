from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request

from ..config import Settings, get_settings
from ..adapters import get_adapter
from ..services.ontology_shopify import build_shopify_ontology
from ..utils.redis_cache import RedisCache


router = APIRouter(prefix="/ops", tags=["ops"])


def _redis(settings: Settings) -> Optional[RedisCache]:
    if not settings.redis_enabled:
        return None
    try:
        return RedisCache(settings.redis_url or "", ssl=settings.redis_ssl)
    except Exception:
        return None


def _require_token(x_admin_token: Optional[str], settings: Settings) -> None:
    token = getattr(settings, 'admin_token', None)
    # Allow if no token configured and environment is local
    if not token and getattr(settings, 'environment', 'local') == 'local':
        return
    if not token or x_admin_token != token:
        raise HTTPException(status_code=401, detail="Unauthorized")


def _parse_ts_events(items: list[str], window_seconds: int) -> list[tuple[int, int]]:
    """Parse events formatted as "ts:value" and filter within the time window."""
    try:
        import time as _time
        now_ms = int(_time.time() * 1000)
        cutoff = now_ms - (window_seconds * 1000)
        out: list[tuple[int, int]] = []
        for it in items:
            try:
                ts_s, val_s = it.split(":", 1)
                ts = int(ts_s)
                if ts >= cutoff:
                    out.append((ts, int(val_s)))
            except Exception:
                continue
        return out
    except Exception:
        return []


@router.get("/slo/concepts")
def slo_concepts(
    platform: str = Query(..., pattern="^(amazon|ebay|shopify)$"),
    limit: int = Query(default=50, ge=1, le=500),
    window_seconds: int = Query(default=3600, ge=60, le=7*24*3600),
    settings: Settings = Depends(get_settings),
) -> Dict[str, Any]:
    """Return per-concept SLO metrics (p95 latency and impressions) for a platform."""
    r = _redis(settings)
    if not r:
        raise HTTPException(status_code=400, detail="Redis not enabled")
    try:
        concepts = list(r.smembers(f"metrics:concepts:{platform}"))
    except Exception:
        concepts = []
    out: list[dict] = []
    for c in concepts[:limit]:
        try:
            lat_events = r.lrange_str(f"metrics:concept:lat_events:{platform}:{c}", 2000)
            lat_pairs = _parse_ts_events(lat_events, window_seconds)
            lat_values = [v for _, v in lat_pairs] or r.lrange_ints(f"metrics:concept:lat_ms:{platform}:{c}", 500)
            p95 = None
            if lat_values:
                vals = sorted(lat_values)
                p95 = vals[int(0.95 * (len(vals) - 1))]
            impr_events = r.lrange_str(f"metrics:concept:impr_events:{platform}:{c}", 5000)
            impr_pairs = _parse_ts_events(impr_events, window_seconds)
            impressions = sum(v for _, v in impr_pairs)
            click_events = r.lrange_str(f"metrics:concept:click_events:{platform}:{c}", 5000)
            click_pairs = _parse_ts_events(click_events, window_seconds)
            clicks = sum(v for _, v in click_pairs)
            ctr = (clicks / impressions) if impressions > 0 else None
            out.append({"concept": c, "p95_ms": p95, "impressions_window": impressions, "clicks_window": clicks, "ctr": ctr})
        except Exception:
            continue
    # sort by impressions desc then p95 desc (frontend allows client-side sorting too)
    out.sort(key=lambda x: ((x.get("impressions_window") or 0), (x.get("p95_ms") or 0)), reverse=True)
    return {"status": "ok", "platform": platform, "updated_at": int(__import__('time').time()), "concepts": out}


@router.get("/slo/concept_detail")
def slo_concept_detail(
    platform: str = Query(..., pattern="^(amazon|ebay|shopify)$"),
    concept: str = Query(..., min_length=1),
    window_seconds: int = Query(default=24*3600, ge=60, le=14*24*3600),
    settings: Settings = Depends(get_settings),
) -> Dict[str, Any]:
    """Return detail time-series for a specific concept (latency + impressions)."""
    r = _redis(settings)
    if not r:
        raise HTTPException(status_code=400, detail="Redis not enabled")
    lat_events = r.lrange_str(f"metrics:concept:lat_events:{platform}:{concept}", 5000)
    impr_events = r.lrange_str(f"metrics:concept:impr_events:{platform}:{concept}", 5000)
    click_events = r.lrange_str(f"metrics:concept:click_events:{platform}:{concept}", 5000)
    lat_pairs = _parse_ts_events(lat_events, window_seconds)
    impr_pairs = _parse_ts_events(impr_events, window_seconds)
    click_pairs = _parse_ts_events(click_events, window_seconds)
    # prepare simple series sorted by ts asc
    lat_series = sorted([[ts, val] for ts, val in lat_pairs], key=lambda x: x[0])
    impr_series = sorted([[ts, val] for ts, val in impr_pairs], key=lambda x: x[0])
    p95 = None
    if lat_pairs:
        vals = sorted(v for _, v in lat_pairs)
        p95 = vals[int(0.95 * (len(vals) - 1))]
    return {
        "status": "ok",
        "platform": platform,
        "concept": concept,
        "p95_ms": p95,
        "lat_series": lat_series[-500:],
        "impr_series": impr_series[-500:],
        "click_series": sorted([[ts, val] for ts, val in click_pairs], key=lambda x: x[0])[-500:],
    }


@router.post("/shopify/process_jobs")
async def process_shopify_jobs(
    request: Request,
    limit: int = Query(default=10, ge=1, le=100),
    force: bool = Query(default=False),
    x_admin_token: Optional[str] = Header(default=None, alias="X-Admin-Token"),
    settings: Settings = Depends(get_settings),
) -> Dict[str, Any]:
    _require_token(x_admin_token, settings)
    r = _redis(settings)
    if not r:
        raise HTTPException(status_code=400, detail="Redis not enabled")
    processed: int = 0
    jobs: list[dict] = []
    for _ in range(limit):
        try:
            raw = r._client.rpop("jobs:ontology:rebuild:shopify")  # type: ignore[attr-defined]
        except Exception:
            raw = None
        if not raw:
            break
        try:
            job = json.loads(raw.decode("utf-8"))
        except Exception:
            job = {"raw": raw.decode("utf-8") if isinstance(raw, (bytes, bytearray)) else str(raw)}
        jobs.append(job)
        processed += 1

    if processed == 0 and not force:
        return {"status": "ok", "processed": 0}

    # Run (re)build for Shopify ontology
    try:
        adapter = get_adapter("shopify", settings)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Shopify adapter unavailable: {exc}")

    out_dir = Path("ontology/shopify/v0.1")
    try:
        report = await build_shopify_ontology(out_dir, adapter, max_concepts=500)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Build failed: {exc}")
    return {"status": "ok", "processed": processed, "report": report}


@router.get("/app-proxy/check")
def app_proxy_check(
    raw_query: Optional[str] = Query(default=None),
    hmac: Optional[str] = Query(default=None),
    settings: Settings = Depends(get_settings),
) -> Dict[str, Any]:
    import hashlib, hmac as _hmac
    secret = settings.shopify_api_secret
    if not secret:
        raise HTTPException(status_code=400, detail="SHOPIFY_API_SECRET not configured")
    if not raw_query:
        return {"status": "ok", "note": "Provide raw_query and optional hmac to verify"}
    digest = _hmac.new(secret.encode("utf-8"), raw_query.encode("utf-8"), hashlib.sha256).hexdigest()
    valid = (hmac == digest) if hmac else None
    return {"status": "ok", "computed": digest, "valid": valid}


@router.post("/validate/empirical")
def validate_empirical(
    platform: str = Query(default="shopify", pattern="^(shopify)$"),
    settings: Settings = Depends(get_settings),
) -> Dict[str, Any]:
    # Minimal empirical: compute coverage (concepts with cache entries) and latency p95 from metrics
    r = _redis(settings)
    coverage = None
    p95_ms = None
    if r:
        try:
            # Coverage: fraction of configured concepts that have non-empty cache sets
            concepts = settings.preheat_concepts or []
            if concepts:
                non_empty = 0
                for c in concepts:
                    try:
                        sz = len(r.smembers(f"cat:{platform}:{c}"))
                        if sz > 0:
                            non_empty += 1
                    except Exception:
                        continue
                coverage = (non_empty / max(1, len(concepts)))
        except Exception:
            coverage = None
        try:
            lat = r.lrange_ints(f"metrics:suggestions:lat_ms:platform:{platform}", 1000)
            if lat:
                lat.sort()
                idx = int(0.95 * (len(lat) - 1))
                p95_ms = lat[idx]
        except Exception:
            p95_ms = None

    report = {
        "coverage": coverage,
        "p95_ms": p95_ms,
        "p_at_1": None,
        "p_at_3": None,
        "p_at_5": None,
        "by_skeleton": [],
    }

    # Persist report next to ontology for compare UI compatibility
    try:
        out_dir = Path(f"ontology/{platform}/v0.1")
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "empirical_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass
    return {"status": "ok", "platform": platform, "report": report}


__all__ = ["router"]
