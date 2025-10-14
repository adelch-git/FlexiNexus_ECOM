from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

import yaml

from ..config import get_settings
from ..utils.redis_cache import RedisCache, cache_smembers

logger = logging.getLogger("app.services.pruner")


@dataclass
class PruneThresholds:
    min_coverage: int = 5  # minimum cached items per concept
    min_ctr: float = 0.05  # 5% CTR (approx; per-concept if available)
    max_p95_ms: Optional[int] = None  # optional latency cap per platform


def _load_global_metrics(redis: Optional[RedisCache], platform: str) -> Dict[str, float]:
    """Best-effort read of basic counters to approximate CTR and latency."""
    out = {"ctr": 0.0, "p95_ms": None}
    if not redis:
        return out
    try:
        total = redis.get_int(f"metrics:suggestions:requests_total:platform:{platform}")
        clicks = redis.get_int(f"metrics:suggestions:clicks_out:platform:{platform}")
        lat_samples = redis.lrange_ints(f"metrics:suggestions:lat_ms:platform:{platform}", 1000)
        ctr = (clicks / total) if total > 0 else 0.0
        p95 = None
        if lat_samples:
            s = sorted(lat_samples)
            p95 = s[int(0.95 * (len(s) - 1))]
        out["ctr"] = ctr
        out["p95_ms"] = p95
    except Exception:
        pass
    return out


def _platform_defaults(platform: str) -> PruneThresholds:
    plat = platform.lower()
    # Tuned defaults by platform (heuristic)
    if plat == "ebay":
        return PruneThresholds(min_coverage=8, min_ctr=0.03)
    if plat == "shopify":
        return PruneThresholds(min_coverage=3, min_ctr=0.04)
    # Amazon default
    return PruneThresholds(min_coverage=5, min_ctr=0.05)


def suggest_prune(platform: str, thresholds: Optional[PruneThresholds] = None) -> Dict[str, object]:
    """Heuristic pruner based on cached coverage and coarse CTR/latency signals.

    - coverage: count items in cat:{platform}:{concept}
    - CTR: global by platform (approx proxy)
    - latency: global p95 by platform
    """
    settings = get_settings()
    plat = platform.lower()
    redis = None
    if settings.redis_url:
        try:
            redis = RedisCache(settings.redis_url or "", ssl=settings.redis_ssl)
        except Exception:
            redis = None
    th = thresholds or _platform_defaults(plat)
    metrics = _load_global_metrics(redis, plat)
    # Iterate concepts from configured preheat list as the working set
    concepts = settings.preheat_concepts or []
    coverage: dict[str, int] = {}
    for c in concepts:
        try:
            coverage[c] = len(cache_smembers(f"cat:{plat}:{c}"))
        except Exception:
            coverage[c] = 0

    pruned_concepts: list[str] = []
    ctr_by_concept: dict[str, float] = {}
    p95_by_concept: dict[str, Optional[int]] = {}
    # Rule: low coverage and low CTR => prune
    def _count_events(key: str, window_ms: int) -> int:
        try:
            events = redis.lrange_str(key, 5000) if redis else []
            if not events:
                return 0
            import time as _time
            now_ms = int(_time.time() * 1000)
            cutoff = now_ms - window_ms
            n = 0
            for ev in events:
                try:
                    ts_s, _ = ev.split(":", 1)
                    if int(ts_s) >= cutoff:
                        n += 1
                except Exception:
                    continue
            return n
        except Exception:
            return 0

    def _p95_window(lat_key: str, window_ms: int) -> Optional[int]:
        try:
            events = redis.lrange_str(lat_key, 5000) if redis else []
            if not events:
                return None
            import time as _time
            now_ms = int(_time.time() * 1000)
            cutoff = now_ms - window_ms
            vals: list[int] = []
            for ev in events:
                try:
                    ts_s, val_s = ev.split(":", 1)
                    if int(ts_s) >= cutoff:
                        vals.append(int(val_s))
                except Exception:
                    continue
            if not vals:
                return None
            vals.sort()
            return vals[int(0.95 * (len(vals) - 1))]
        except Exception:
            return None

    decisions: list[dict] = []

    for c, count in coverage.items():
        ctr = 0.0
        try:
            if redis:
                # Prefer event-window CTR
                imp_1h = _count_events(f"metrics:concept:impr_events:{plat}:{c}", 60 * 60 * 1000)
                clk_1h = _count_events(f"metrics:concept:click_events:{plat}:{c}", 60 * 60 * 1000)
                imp_24h = _count_events(f"metrics:concept:impr_events:{plat}:{c}", 24 * 60 * 60 * 1000)
                clk_24h = _count_events(f"metrics:concept:click_events:{plat}:{c}", 24 * 60 * 60 * 1000)
                ctr_1h = (clk_1h / imp_1h) if imp_1h > 0 else 0.0
                ctr_24h = (clk_24h / imp_24h) if imp_24h > 0 else 0.0
                ctr = ctr_24h if ctr_24h > 0 else ctr_1h
        except Exception:
            ctr = 0.0
        ctr_by_concept[c] = ctr
        p95_1h = None
        p95_24h = None
        try:
            if redis:
                p95_1h = _p95_window(f"metrics:concept:lat_events:{plat}:{c}", 60 * 60 * 1000)
                p95_24h = _p95_window(f"metrics:concept:lat_events:{plat}:{c}", 24 * 60 * 60 * 1000)
        except Exception:
            p95_1h = None
            p95_24h = None
        p95_by_concept[c] = p95_24h or p95_1h
        # Fall back to global ctr if concept-specific is missing
        eff_ctr = ctr if ctr > 0 else (metrics.get("ctr") or 0.0)
        # Hysteresis & state
        state_key = f"pruner:state:{plat}:{c}"
        cooldown_key = f"pruner:cooldown_until:{plat}:{c}"
        state = None
        cooldown_until = 0
        try:
            if redis:
                blob = redis.get(state_key)
                state = (blob.decode("utf-8") if isinstance(blob, (bytes, bytearray)) else str(blob)) if blob else None
                cooldown_until = redis.get_int(cooldown_key)
        except Exception:
            state = None
        import time as _time
        now = int(_time.time())
        high_latency = ((p95_1h or p95_24h or 0) > get_settings().pruner_max_p95_ms)
        min_reqs = get_settings().pruner_min_requests
        imp_24h = _count_events(f"metrics:concept:impr_events:{plat}:{c}", 24 * 60 * 60 * 1000)
        cond_candidate = (count < th.min_coverage) or high_latency
        cond_ctr_low = eff_ctr < th.min_ctr
        decision = None
        if imp_24h >= min_reqs and cond_candidate and cond_ctr_low:
            # consider inactivation
            if state != "inactive":
                pruned_concepts.append(c)
                decision = {
                    "concept": c,
                    "from": state or "active",
                    "to": "inactive",
                    "reason": "low_ctr_or_latency",
                    "windows": {
                        "ctr_1h": ctr_1h,
                        "ctr_24h": ctr_24h,
                        "p95_1h": p95_1h,
                        "p95_24h": p95_24h,
                    },
                }
                try:
                    if redis:
                        redis.set(state_key, b"inactive", ttl_seconds=None)
                        cd = now + get_settings().pruner_cooldown_seconds
                        redis.set(cooldown_key, str(cd).encode("utf-8"), ttl_seconds=get_settings().pruner_cooldown_seconds)
                        decision["cooldown_until"] = cd
                except Exception:
                    pass
        else:
            # consider reactivation if past cooldown and ctr acceptable
            if state == "inactive" and (cooldown_until == 0 or now >= cooldown_until) and eff_ctr >= th.min_ctr:
                decision = {"concept": c, "from": "inactive", "to": "active", "reason": "recovered_ctr"}
                try:
                    if redis:
                        redis.set(state_key, b"active", ttl_seconds=None)
                        redis.delete(cooldown_key)
                except Exception:
                    pass
        if decision:
            decisions.append(decision)

    # Platform-specific heuristics
    pruned_keywords: list[str] = []
    pruned_category_ids: list[str] = []
    if plat == "amazon":
        # Common noise for physical gifts
        pruned_keywords.extend(["ebook", "kindle"])
    elif plat == "ebay":
        pruned_keywords.extend(["spare", "replacement", "repair", "parts"])
    elif plat == "shopify":
        pruned_keywords.extend(["default collection", "sale-random"])  # tag-like noise

    # Construct report
    report = {
        "platform": plat,
        "metrics": metrics,
        "coverage": coverage,
        "ctr_by_concept": ctr_by_concept,
        "p95_by_concept": p95_by_concept,
        "suggest_prune": {
            "concepts": pruned_concepts,
            "category_ids": pruned_category_ids,
            "keywords": pruned_keywords,
        },
        "decisions": decisions,
    }
    return report


def write_prune_file(platform: str, out_path: Optional[str] = None, rules: Optional[Dict[str, object]] = None) -> Dict[str, object]:
    plat = platform.lower()
    base = Path(out_path) if out_path else (Path("ontology") / plat / "prune.yml")
    base.parent.mkdir(parents=True, exist_ok=True)
    payload = {"prune": rules or {}}
    with base.open("w", encoding="utf-8") as fh:
        yaml.safe_dump(payload, fh, sort_keys=True, allow_unicode=True)
    return {"written": str(base.resolve())}


__all__ = ["PruneThresholds", "suggest_prune", "write_prune_file"]
