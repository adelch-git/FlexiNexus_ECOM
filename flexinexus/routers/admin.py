from __future__ import annotations

from typing import Dict, List, Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request, Header, UploadFile, File, Form
from pathlib import Path
from pydantic import BaseModel, ConfigDict, Field

from ..admin.preheat import preheat_ebay
from ..config import Settings, get_settings
from ..models.slots import SlotResponse
from ..models.products import Product
from ..services.ontology import load_concepts, map_slots_to_queries
from ..services.preheat import preheat_many
from ..adapters import get_adapter
from ..tools.build_ontologies_auto import BuilderConfig, build_for_ebay
from wrappers.gift_genie.engine.canonical import SemanticCompiler  # for promotion stub
from ..services.llm_client import LLMClient
from ..utils.redis_cache import cache_del
import hmac
import hashlib
import base64
import json
import csv
from pathlib import Path
import yaml
from ..services.ontology_shopify import build_shopify_ontology
from ..utils.redis_cache import RedisCache
from ..services.rag_assimilation import run_rag_assimilation, promote_facets
from ..services.pruner import suggest_prune, write_prune_file, PruneThresholds
from ..services.synonyms_builder import suggest_synonyms, merge_write_synonyms, suggest_synonyms_live
from ..services.ontology import _load_delta_facets
from ..telemetry import set_gdpr_mode_runtime
from ..services.ontology_builder import generate_versioned_structure, write_yaml_from_ontology
from ..services.ontology_validation import run_validator
from ..services.ontology_updater import promote_version
from ..utils.fileio import atomic_write_text

from fastapi import Depends
from ..utils.jwt_auth import verify_jwt, jwks_health


def require_admin(request: Request, settings: Settings = Depends(get_settings)) -> None:
    # JWT first if configured
    if (getattr(settings, 'environment', 'local') != 'local'):
        # Enforce JWT in non-local; require JWKS and health ok
        if not settings.admin_jwks_url or not jwks_health(settings.admin_jwks_url, ttl_seconds=300):
            raise HTTPException(status_code=503, detail="Admin auth unavailable")
        authz = request.headers.get("Authorization")
        claims = verify_jwt(authz or "", settings.admin_jwks_url, settings.admin_jwt_issuer, settings.admin_jwt_audience)
        if not claims:
            raise HTTPException(status_code=401, detail="Unauthorized")
        identity = str(claims.get("sub") or claims.get("oid") or "admin")
        tenant = str(claims.get("tenant") or claims.get("tid") or claims.get("org_id") or "default")
        roles = claims.get("roles") or claims.get("groups") or []
        try:
            if isinstance(roles, str):
                roles = [roles]
        except Exception:
            roles = []
        request.state.admin_identity = {"id": identity, "tenant": tenant, "roles": roles}
    else:
        token = getattr(settings, 'admin_token', None)
        if token:
            hdr = request.headers.get("X-Admin-Token")
            if hdr != token:
                raise HTTPException(status_code=401, detail="Unauthorized")
        identity = request.headers.get("X-Admin-Id") or "token"
        tenant = request.headers.get("X-Tenant-Id") or "default"
        request.state.admin_identity = {"id": identity, "tenant": tenant, "roles": ["admin"]}
    # Rate limit per minute
    if settings.redis_enabled and settings.admin_rate_limit_per_minute > 0:
        try:
            import time as _time
            rc = RedisCache(settings.redis_url or "", ssl=settings.redis_ssl)
            minute = int(_time.time() // 60)
            key = f"ratelimit:admin:{tenant}:{identity}:{minute}"
            count = rc.incr(key, 1)
            if count == 1:
                rc.expire(key, 60)
            if count > settings.admin_rate_limit_per_minute:
                raise HTTPException(status_code=429, detail="Rate limit exceeded")
        except HTTPException:
            raise
        except Exception:
            pass


def _require_role(request: Request, role: str) -> None:
    ident = getattr(request.state, 'admin_identity', None)
    roles = (ident or {}).get('roles') or []
    if role not in roles and 'admin' not in roles:
        raise HTTPException(status_code=403, detail="Forbidden: insufficient role")


def audit_log(action: str, details: dict) -> None:
    try:
        import json, datetime
        payload = {
            "ts": datetime.datetime.utcnow().isoformat() + "Z",
            "action": action,
            **details,
        }
        # Include tenant if present in details or request state
        atomic_write_text("admin_audit.log", (json.dumps(payload) + "\n"), encoding="utf-8")
    except Exception:
        pass


router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


# --- Ontology Generation (Universal) ----------------------------------------

@router.post("/ontology/generate")
async def ontology_generate(
    platform: str = Query(..., pattern="^(amazon|ebay|shopify)$"),
    out: Optional[str] = Query(None, description="Output directory, defaults to ontology/{platform}"),
    max_concepts: int = Query(200, ge=10, le=2000),
    clustering_method: str = Query("kmeans", pattern="^(kmeans|dbscan|hierarchical)$"),
    quality_metrics: bool = Query(True),
    settings: Settings = Depends(get_settings),
):
    """Generate ontology for a platform via the universal generator and write YAML files.

    Produces concepts.yml, mapping.yml, synonyms.yml, quality_report.json under the target directory.
    """
    # Guard admin feature flag
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")

    try:
        from wrappers.gift_genie.engine.ontology.universal_generator import UniversalOntologyGenerator, GenerationConfig
        from ..adapters import get_adapter
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"missing_dependencies: {exc}")

    target_dir = out or f"ontology/{platform.lower()}"

    # Build adapter
    try:
        adapter = get_adapter(platform, settings)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"adapter_unavailable: {exc}")

    # Configure generator
    cfg = GenerationConfig(
        max_concepts=max_concepts,
        use_ml_clustering=True,
        use_embeddings=True,
        clustering_method=clustering_method,
        quality_threshold=0.5,
    )
    gen = UniversalOntologyGenerator(cfg)

    # Generate and write YAML
    ontology = await gen.generate_ontology(adapter)
    report = write_yaml_from_ontology(platform, ontology, target_dir)

    try:
        audit_log("ontology.generate", {"platform": platform, "out": target_dir, "concepts": report.get("concepts")})
    except Exception:
        pass

    return {
        "status": "success",
        "platform": platform,
        "output": report,
    }


# --- Canary Auto-Rollback ----------------------------------------------------

@router.post("/canary/check_and_rollback")
def canary_check_and_rollback(
    platform: str = Query(..., pattern="^(amazon|ebay|shopify)$"),
    stable_version: str = Query(...),
    canary_version: str = Query(...),
    request: Request = None,
    settings: Settings = Depends(get_settings),
) -> Dict[str, object]:
    # Guards
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    if not settings.canary_auto_rollback_enabled:
        return {"status": "disabled"}
    if settings.deploy_mode.lower() != "canary":
        return {"status": "ignored", "reason": "not_in_canary_mode"}
    if platform.lower() not in set(settings.canary_auto_rollback_platforms or []):
        return {"status": "ignored", "reason": "platform_not_enabled"}
    if request is not None:
        _require_role(request, "admin")

    # Compute windows & SLOs similar to metrics-lite
    rc = RedisCache(settings.redis_url or "", ssl=settings.redis_ssl) if settings.redis_enabled else None
    def _p95_from_events(key: str, window_ms: int) -> int | None:
        if not rc:
            return None
        events = rc.lrange_str(key, 5000)
        if not events:
            return None
        import time as _time
        now_ms = int(_time.time() * 1000)
        vals: list[int] = []
        cutoff = now_ms - window_ms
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

    plat = platform.lower()
    p95_5m = _p95_from_events(f"metrics:suggestions:lat_events:platform:{plat}", 5 * 60 * 1000)
    p95_1h = _p95_from_events(f"metrics:suggestions:lat_events:platform:{plat}", 60 * 60 * 1000)

    # Coverage/CTR approximés (globaux)
    if rc:
        t = rc.get_int(f"metrics:suggestions:requests_total:platform:{plat}")
        ne = rc.get_int(f"metrics:suggestions:non_empty:platform:{plat}")
        clicks = rc.get_int(f"metrics:suggestions:clicks_out:platform:{plat}")
    else:
        t = ne = clicks = 0
    coverage = (ne / t) if t > 0 else 0.0
    ctr = (clicks / t) if t > 0 else 0.0
    lat_ok = (p95_5m is not None and ((plat == 'ebay' and p95_5m <= 500) or (plat != 'ebay' and p95_5m <= 700))) and \
             (p95_1h is not None and ((plat == 'ebay' and p95_1h <= 500) or (plat != 'ebay' and p95_1h <= 700)))
    cov_ok = coverage >= 0.85
    ctr_ok = ctr >= (0.03 if plat == 'ebay' else 0.05)

    breach = []
    if not lat_ok:
        breach.append('latency')
    # Use current coverage/ctr; in a full implementation compute windowed values
    if not cov_ok:
        breach.append('coverage')
    if not ctr_ok:
        breach.append('ctr')

    # Hysteresis: require 3 consecutive breach checks for any SLO
    # HOLD: if platform is on hold, skip
    if rc:
        h = rc.get(f"canary:hold:{plat}")
        if h:
            try:
                audit_log("canary.skipped_due_to_hold", {"platform": platform, "breach": breach})
            except Exception:
                pass
            return {"status": "hold", "breach": breach}

    if rc and breach:
        triggered = False
        why = None
        for slo in breach:
            bkey = f"canary:breach_count:{plat}:{slo}"
            cnt = rc.incr(bkey, 1)
            rc.expire(bkey, 3600)  # 1h window for breach counting
            if cnt >= 3:  # three consecutive
                triggered = True
                why = slo
                break
        if not triggered:
            return {"status": "ok", "breach": breach, "action": "monitoring"}
        # Cooldown
        last_key = f"canary:last_rollback_ts:{plat}"
        import time as _time
        now = int(_time.time())
        last = rc.get_int(last_key)
        if last and (now - last) < settings.canary_cooldown_seconds:
            return {"status": "cooldown", "since": last}
        # Rollback
        rep = promote_version(f"{settings.ontology_base_dir}/{platform}", stable_version)
        try:
            from ..metrics.prometheus import get_metrics_registry
            reg = get_metrics_registry()
            reg.canary_rollbacks_total.labels(platform=plat).inc()
        except Exception:
            pass
        rc.set(last_key, str(now).encode('utf-8'), ttl_seconds=settings.canary_cooldown_seconds)
        try:
            audit_log("canary.rollback", {
                "platform": platform,
                "from": canary_version,
                "to": stable_version,
                "reason": why,
                "p95_5m": p95_5m,
                "p95_1h": p95_1h,
                "coverage": coverage,
                "ctr": ctr,
            })
        except Exception:
            pass
        return {"status": "rolled_back", "report": rep}
    return {"status": "ok", "breach": breach}


@router.get("/canary/status")
def canary_status(platform: str = Query(..., pattern="^(amazon|ebay|shopify)$"), settings: Settings = Depends(get_settings)) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    if not settings.redis_enabled:
        return {"status": "ok", "hold": False}
    rc = RedisCache(settings.redis_url or "", ssl=settings.redis_ssl)
    plat = platform.lower()
    val = rc.get(f"canary:hold:{plat}")
    hold = bool(val)
    until = None
    try:
        if val:
            raw = val.decode("utf-8") if isinstance(val,(bytes,bytearray)) else str(val)
            if raw.startswith("until:"):
                until = int(raw.split(":",1)[1])
    except Exception:
        until = None
    return {"status": "ok", "platform": platform, "hold": hold, "until": until}


@router.post("/canary/hold")
def canary_hold(
    platform: str = Query(..., pattern="^(amazon|ebay|shopify)$"),
    hold: bool = Query(...),
    reason: str | None = Query(default=None),
    ttl_seconds: int = Query(default=3600, ge=60, le=24*3600),
    request: Request = None,
    settings: Settings = Depends(get_settings),
) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    if request is not None:
        _require_role(request, "admin")
    if not settings.redis_enabled:
        raise HTTPException(status_code=400, detail="Redis not enabled")
    rc = RedisCache(settings.redis_url or "", ssl=settings.redis_ssl)
    plat = platform.lower()
    if hold:
        import time as _time
        until = int(_time.time()) + ttl_seconds
        rc.set(f"canary:hold:{plat}", f"until:{until}".encode("utf-8"), ttl_seconds=ttl_seconds)
        audit_log("canary.hold", {"platform": platform, "hold": True, "ttl": ttl_seconds, "reason": reason or ""})
        return {"status": "ok", "platform": platform, "hold": True, "until": until}
    else:
        rc.delete(f"canary:hold:{plat}")
        audit_log("canary.hold", {"platform": platform, "hold": False, "reason": reason or ""})
        return {"status": "ok", "platform": platform, "hold": False}


class PreheatBody(BaseModel):
    concepts: Optional[List[str]] = None
    platform: Optional[str] = None
    top_n: Optional[int] = Field(default=None, alias="limit", ge=1)
    dry_run: bool = False

    model_config = ConfigDict(populate_by_name=True)

    @staticmethod
    def _normalize(items: Optional[List[str]]) -> Optional[List[str]]:
        if not items:
            return None
        normalized: List[str] = []
        for item in items:
            slug = item.strip()
            if not slug:
                continue
            if slug not in normalized:
                normalized.append(slug)
        return normalized or None

    def normalized_concepts(self) -> Optional[List[str]]:
        return self._normalize(self.concepts)


@router.post("/preheat")
def preheat_endpoint(
    *,
    platform: Optional[str] = Query(default=None),
    concepts: Optional[List[str]] = Query(default=None),
    top_n: Optional[int] = Query(default=None, ge=1),
    body: Optional[PreheatBody] = Body(default=None),
    settings: Settings = Depends(get_settings),
) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")

    requested_platform = (platform or (body.platform if body and body.platform else settings.default_platform)).lower()
    query_concepts = PreheatBody._normalize(concepts) if concepts else None
    incoming_concepts = query_concepts or (body.normalized_concepts() if body else None) or settings.preheat_concepts
    if not incoming_concepts:
        raise HTTPException(status_code=400, detail="No concepts provided")

    limit = top_n or (body.top_n if body and body.top_n else settings.preheat_top_n)
    if limit <= 0:
        raise HTTPException(status_code=400, detail="top_n must be positive")
    dry_run = bool(body.dry_run) if body else False

    if requested_platform == "ebay":
        loaded: Dict[str, int] = {}
        concepts_data = load_concepts("ebay")
        concept_cfgs = concepts_data.get("concepts", {}) if isinstance(concepts_data, dict) else {}
        for concept in incoming_concepts:
            slot = SlotResponse(relation="autre", interests=[concept], occasion="none", mode="gift")
            mapped = map_slots_to_queries(slot, "ebay")
            keywords = mapped.get("keywords_inc") or list((concept_cfgs.get(concept, {}) or {}).get("include_keywords", []) or [])
            if not keywords:
                keywords = [concept]
            category_ids = mapped.get("category_ids") or []
            try:
                count = preheat_ebay(concept, keywords, category_ids, limit, dry_run=dry_run)
            except RuntimeError as exc:
                raise HTTPException(status_code=503, detail=str(exc)) from exc
            loaded[concept] = count
        return {
            "platform": "ebay",
            "concepts": incoming_concepts,
            "limit": limit,
            "dry_run": dry_run,
            "loaded": loaded,
        }

    if requested_platform == "amazon":
        results = preheat_many(
            settings,
            incoming_concepts,
            platform=requested_platform,
            limit=limit,
            dry_run=dry_run,
        )
        summary = {
            "requested": len(incoming_concepts),
            "fetched": sum(result.get("fetched", 0) for result in results),
            "stored": sum(result.get("stored", 0) for result in results),
        }
        return {
            "platform": requested_platform,
            "concepts": incoming_concepts,
            "limit": limit,
            "dry_run": dry_run,
            "summary": summary,
            "results": results,
        }

    raise HTTPException(status_code=400, detail=f"Platform not supported for preheat: {requested_platform}")


__all__ = ["router"]


@router.post("/build_ontologies")
def build_ontologies(
    *,
    platform: str = Query(default="ebay"),
    out: Optional[str] = Query(default=None),
    max_concepts: int = Query(default=200, ge=10, le=2000),
    coverage_target: float = Query(default=0.6, ge=0.2, le=0.99),
    audit_llm: bool = Query(default=False),
    settings: Settings = Depends(get_settings),
) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    out_dir = out or f"ontology/{platform}/v0.1"
    cfg = BuilderConfig(
        platform=platform,
        out_dir=Path(out_dir),  # type: ignore[name-defined]
        max_concepts=max_concepts,
        coverage_target=coverage_target,
        audit_llm=audit_llm,
        llm_provider=settings.llm_provider,
    )
    if platform.lower() == "ebay":
        report = build_for_ebay(cfg)
    else:
        raise HTTPException(status_code=400, detail=f"Platform not supported: {platform}")
    return {"status": "ok", "platform": platform, "out": out_dir, "report": report}


class FeedbackBody(BaseModel):
    platform: str
    concept: str
    reason: Optional[str] = None
    trigger_rebuild: bool = False


@router.post("/feedback/low_yield")
def feedback_low_yield(
    body: FeedbackBody,
    settings: Settings = Depends(get_settings),
) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    report: Dict[str, object] = {"accepted": True}
    if body.trigger_rebuild and body.platform.lower() == "ebay":
        out_dir = f"ontology/{body.platform}/v0.1"
        cfg = BuilderConfig(platform=body.platform, out_dir=Path(out_dir), max_concepts=200, coverage_target=0.6)
        report = build_for_ebay(cfg)
    return {
        "status": "ok",
        "platform": body.platform,
        "concept": body.concept,
        "reason": body.reason,
        "rebuild": body.trigger_rebuild,
        "report": report,
    }


@router.post("/ontology/promote_canonical")
def promote_canonical(
    threshold: int = Query(default=10, ge=1, le=1000),
    settings: Settings = Depends(get_settings),
) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    # Placeholder endpoint to acknowledge promotion; actual learning store is in-memory.
    # In production, this would persist and reload static mappings.
    return {"status": "ok", "promoted_threshold": threshold}


# --- Shopify Webhook Receiver -------------------------------------------------

def _verify_shopify_signature(secret: str, body: bytes, signature: str) -> bool:
    try:
        digest = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).digest()
        computed = base64.b64encode(digest).decode("utf-8")
        # Timing-safe compare
        return hmac.compare_digest(computed, signature or "")
    except Exception:
        return False


@router.post("/shopify/webhook")
async def shopify_webhook(
    request: Request,
    x_shopify_hmac_sha256: str | None = Header(default=None, alias="X-Shopify-Hmac-Sha256"),
    x_shopify_topic: str | None = Header(default=None, alias="X-Shopify-Topic"),
    x_shopify_shop_domain: str | None = Header(default=None, alias="X-Shopify-Shop-Domain"),
    settings: Settings = Depends(get_settings),
):
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")

    raw = await request.body()
    verified = True
    if settings.shopify_webhook_secret:
        verified = _verify_shopify_signature(settings.shopify_webhook_secret, raw, x_shopify_hmac_sha256 or "")
    if not verified:
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    topic = (x_shopify_topic or "").lower()
    shop = (x_shopify_shop_domain or settings.shopify_shop_domain or "").replace(".myshopify.com", "")

    cleared_keys: list[str] = []
    try:
        payload = json.loads(raw.decode("utf-8")) if raw else {}
    except Exception:
        payload = {}

    # Invalidate taxonomy cache on collections update
    if topic.startswith("collections/"):
        key = f"shopify_taxonomy_{shop}"
        cache_del(key)
        cleared_keys.append(key)

    # Invalidate product cache on product mutations
    if topic.startswith("products/"):
        prod_id = str(payload.get("id") or payload.get("product", {}).get("id") or "").replace("gid://shopify/Product/", "")
        if prod_id:
            key = f"shopify_product_{prod_id}_{shop}"
            cache_del(key)
            cleared_keys.append(key)

    return {
        "status": "ok",
        "topic": topic,
        "shop": shop,
        "cleared": cleared_keys,
    }


# --- Mini Analytics (lite) ----------------------------------------------------

@router.get("/metrics-lite")
def metrics_lite(settings: Settings = Depends(get_settings)) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")

    # Very light counters derived from Redis preheated concepts
    platforms = ["amazon", "ebay", "shopify"]
    concept_counts: dict[str, dict[str, int]] = {}
    from ..utils.redis_cache import cache_smembers

    concepts = settings.preheat_concepts or []
    for plat in platforms:
        plat_counts: dict[str, int] = {}
        for c in concepts:
            try:
                plat_counts[c] = len(cache_smembers(f"cat:{plat}:{c}"))
            except Exception:
                plat_counts[c] = 0
        concept_counts[plat] = plat_counts

    # Metrics from Redis counters
    lite: dict[str, object] = {}
    try:
        from ..utils.redis_cache import RedisCache
        rc = RedisCache(settings.redis_url or "", ssl=settings.redis_ssl)
        total = rc.get_int("metrics:suggestions:requests_total")
        non_empty = rc.get_int("metrics:suggestions:non_empty")
        clicks = rc.get_int("metrics:suggestions:clicks_out")
        lat_samples = rc.lrange_ints("metrics:suggestions:lat_ms", 1000)
        p95 = None
        if lat_samples:
            s = sorted(lat_samples)
            idx = int(0.95 * (len(s) - 1))
            p95 = s[idx]
        # Time-window percentiles (5m, 1h, 24h) from lat_events entries
        import time as _time
        now_ms = int(_time.time() * 1000)
        def _p95_from_events(key: str, window_ms: int) -> int | None:
            events = rc.lrange_str(key, 5000)
            vals: list[int] = []
            cutoff = now_ms - window_ms
            for ev in events:
                try:
                    ts_s, val_s = ev.split(":", 1)
                    ts = int(ts_s)
                    if ts >= cutoff:
                        vals.append(int(val_s))
                except Exception:
                    continue
            if not vals:
                return None
            vals.sort()
            return vals[int(0.95 * (len(vals) - 1))]
        p95_5m = _p95_from_events("metrics:suggestions:lat_events", 5 * 60 * 1000)
        p95_1h = _p95_from_events("metrics:suggestions:lat_events", 60 * 60 * 1000)
        p95_24h = _p95_from_events("metrics:suggestions:lat_events", 24 * 60 * 60 * 1000)
        ctr = (clicks / total) if total > 0 else 0.0

        by_platform: dict[str, dict[str, object]] = {}
        for plat in ["amazon", "ebay", "shopify", "csv"]:
            t = rc.get_int(f"metrics:suggestions:requests_total:platform:{plat}")
            ne = rc.get_int(f"metrics:suggestions:non_empty:platform:{plat}")
            c = rc.get_int(f"metrics:suggestions:clicks_out:platform:{plat}")
            latp = rc.lrange_ints(f"metrics:suggestions:lat_ms:platform:{plat}", 1000)
            p95p = None
            if latp:
                sp = sorted(latp)
                p95p = sp[int(0.95 * (len(sp) - 1))]
            # Time-windowed p95
            p95p_5m = _p95_from_events(f"metrics:suggestions:lat_events:platform:{plat}", 5 * 60 * 1000)
            p95p_1h = _p95_from_events(f"metrics:suggestions:lat_events:platform:{plat}", 60 * 60 * 1000)
            p95p_24h = _p95_from_events(f"metrics:suggestions:lat_events:platform:{plat}", 24 * 60 * 60 * 1000)
            # Provide small sample for sparklines (last 50)
            samples = rc.lrange_ints(f"metrics:suggestions:lat_ms:platform:{plat}", 50)
            by_platform[plat] = {
                "requests_total": t,
                "responses_non_empty": ne,
                "ctr": round((c / t), 4) if t > 0 else 0.0,
                "latency_p95_ms": p95p,
                "latency_p95_ms_5m": p95p_5m,
                "latency_p95_ms_1h": p95p_1h,
                "latency_p95_ms_24h": p95p_24h,
                "latency_samples": samples,
            }

        # SLOs
        slo = {}
        try:
            from ..metrics.prometheus import get_metrics_registry
            reg = get_metrics_registry()
            def _slo_ok_p95(plat: str, p95_val: int | None) -> bool:
                if plat == "ebay":
                    return p95_val is not None and p95_val <= 500
                return p95_val is not None and p95_val <= 700
            for plat, m in (by_platform or {}).items():
                ok_lat = _slo_ok_p95(plat, m.get("latency_p95_ms_5m") or m.get("latency_p95_ms"))
                # approximate coverage from non-empty ratio
                t = m.get("requests_total") or 0
                ne = m.get("responses_non_empty") or 0
                cov = (ne / t) if t > 0 else 0
                ok_cov = cov >= 0.85
                ctr = m.get("ctr") or 0.0
                ok_ctr = ctr >= (0.03 if plat == "ebay" else 0.05)
                slo[plat] = {"latency": ok_lat, "coverage": ok_cov, "ctr": ok_ctr}
                try:
                    reg.slo_status.labels(platform=plat, slo="latency").set(1 if ok_lat else 0)
                    reg.slo_status.labels(platform=plat, slo="coverage").set(1 if ok_cov else 0)
                    reg.slo_status.labels(platform=plat, slo="ctr").set(1 if ok_ctr else 0)
                except Exception:
                    pass
        except Exception:
            pass

        # Canary HOLD flags per platform
        holds: dict[str, object] = {}
        try:
            if settings.redis_enabled:
                rc = RedisCache(settings.redis_url or "", ssl=settings.redis_ssl)
                for plat in ["amazon","ebay","shopify","csv"]:
                    val = rc.get(f"canary:hold:{plat}")
                    hold = False
                    until = None
                    if val:
                        try:
                            raw = val.decode("utf-8") if isinstance(val, (bytes,bytearray)) else str(val)
                            if raw.startswith("until:"):
                                until = int(raw.split(":",1)[1])
                            hold = True
                        except Exception:
                            hold = True
                    holds[plat] = {"hold": hold, "until": until}
        except Exception:
            pass

        lite = {
            "requests_total": total,
            "responses_non_empty": non_empty,
            "ctr": round(ctr, 4),
            "latency_p95_ms": p95,
            "latency_p95_ms_5m": p95_5m,
            "latency_p95_ms_1h": p95_1h,
            "latency_p95_ms_24h": p95_24h,
            "by_platform": by_platform,
            "latency_samples": lat_samples[:50] if lat_samples else [],
            "slo": slo,
            "canary_hold": holds,
        }
    except Exception:
        lite = {}

    return {
        "status": "ok",
        "timestamp": __import__("datetime").datetime.now().isoformat(),
        "platform_default": settings.default_platform,
        "preheated_concepts": concepts,
        "catalog_counts": concept_counts,
        "metrics_lite": lite,
        "sla": {"hot_ms": settings.sla_hot_p95_ms, "cold_ms": settings.sla_cold_p95_ms},
    }


@router.get("/metrics/dashboards")
def dashboards(settings: Settings = Depends(get_settings)) -> Dict[str, object]:
    return {
        "status": "ok",
        "grafana_url": settings.grafana_url,
        "dashboard_json": "docs/grafana_dashboard.json",
    }


# --- Seasonal Bias Toggle -----------------------------------------------------

@router.get("/seasonal/bias")
def get_seasonal_bias(settings: Settings = Depends(get_settings)) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    if not settings.redis_enabled:
        return {"status": "ok", "platforms": {}}
    rc = RedisCache(settings.redis_url or "", ssl=settings.redis_ssl)
    platforms = {}
    for plat in ["amazon", "ebay", "shopify", "csv"]:
        val = rc.get_int(f"feature:seasonal_bias:{plat}")
        platforms[plat] = bool(val)
    return {"status": "ok", "platforms": platforms}


@router.post("/seasonal/bias")
def set_seasonal_bias(
    platform: str = Query(..., pattern="^(amazon|ebay|shopify|csv)$"),
    enabled: bool = Query(...),
    settings: Settings = Depends(get_settings),
) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    if not settings.redis_enabled:
        raise HTTPException(status_code=400, detail="Redis not enabled")
    rc = RedisCache(settings.redis_url or "", ssl=settings.redis_ssl)
    rc.set(f"feature:seasonal_bias:{platform}", b"1" if enabled else b"0", ttl_seconds=settings.hot_concepts_ttl_seconds)
    return {"status": "ok", "platform": platform, "enabled": enabled}


@router.post("/seasonal/bias/all")
def set_seasonal_bias_all(
    enabled: bool = Query(...),
    settings: Settings = Depends(get_settings),
) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    if not settings.redis_enabled:
        raise HTTPException(status_code=400, detail="Redis not enabled")
    rc = RedisCache(settings.redis_url or "", ssl=settings.redis_ssl)
    platforms = ["amazon", "ebay", "shopify", "csv"]
    for plat in platforms:
        rc.set(f"feature:seasonal_bias:{plat}", b"1" if enabled else b"0", ttl_seconds=settings.hot_concepts_ttl_seconds)
    return {"status": "ok", "enabled": enabled, "platforms": platforms}


# --- Concept Stats Drill-down -------------------------------------------------

@router.get("/concepts/stats")
def concepts_stats(
    platform: str = Query(..., pattern="^(amazon|ebay|shopify|csv)$"),
    settings: Settings = Depends(get_settings),
) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    if not settings.redis_enabled:
        return {"status": "ok", "platform": platform, "concepts": []}
    rc = RedisCache(settings.redis_url or "", ssl=settings.redis_ssl)
    concepts = settings.preheat_concepts or []
    import time as _time
    now_ms = int(_time.time() * 1000)

    def _p95_from_events(key: str, window_ms: int) -> int | None:
        events = rc.lrange_str(key, 5000)
        vals: list[int] = []
        cutoff = now_ms - window_ms
        for ev in events:
            try:
                ts_s, val_s = ev.split(":", 1)
                ts = int(ts_s)
                if ts >= cutoff:
                    vals.append(int(val_s))
            except Exception:
                continue
        if not vals:
            return None
        vals.sort()
        return vals[int(0.95 * (len(vals) - 1))]

    out: list[dict[str, object]] = []
    for c in concepts:
        try:
            coverage = len(rc.smembers(f"cat:{platform}:{c}")) if platform != "csv" else 0
        except Exception:
            coverage = 0
        req = rc.get_int(f"metrics:concept:requests_total:{platform}:{c}")
        clk = rc.get_int(f"metrics:concept:clicks_out:{platform}:{c}")
        ctr = (clk / req) if req > 0 else 0.0
        lat = rc.lrange_ints(f"metrics:concept:lat_ms:{platform}:{c}", 1000)
        p95 = None
        if lat:
            lat.sort()
            p95 = lat[int(0.95 * (len(lat) - 1))]
        p95_5m = _p95_from_events(f"metrics:concept:lat_events:{platform}:{c}", 5 * 60 * 1000)
        p95_1h = _p95_from_events(f"metrics:concept:lat_events:{platform}:{c}", 60 * 60 * 1000)
        p95_24h = _p95_from_events(f"metrics:concept:lat_events:{platform}:{c}", 24 * 60 * 60 * 1000)
        out.append({
            "concept": c,
            "coverage": coverage,
            "requests": req,
            "clicks": clk,
            "ctr": round(ctr, 4),
            "latency_p95_ms": p95,
            "latency_p95_ms_5m": p95_5m,
            "latency_p95_ms_1h": p95_1h,
            "latency_p95_ms_24h": p95_24h,
        })

    return {"status": "ok", "platform": platform, "concepts": out}


# --- RAG Assimilation ---------------------------------------------------------

@router.post("/rag/assimilation")
def rag_assimilation_job(out: Optional[str] = Query(default="ontology/ontology_delta.yml")) -> Dict[str, object]:
    report = run_rag_assimilation(out)
    try:
        _load_delta_facets(out)
    except Exception:
        pass
    return {"status": "ok", "report": report}


@router.post("/rag/promote")
def rag_promote_facets(names: List[str] = Body(..., embed=True), delta: Optional[str] = Query(default="ontology/ontology_delta.yml")) -> Dict[str, object]:
    report = promote_facets(names, delta)
    try:
        _load_delta_facets(delta)
    except Exception:
        pass
    return {"status": "ok", "report": report}


@router.post("/rag/vote")
def rag_vote(
    name: str = Query(...),
    delta: Optional[str] = Query(default="ontology/ontology_delta.yml"),
    settings: Settings = Depends(get_settings),
) -> Dict[str, object]:
    # Increment vote in Redis; promote if threshold reached
    if not settings.redis_enabled:
        return {"status": "error", "error": "redis_disabled"}
    rc = RedisCache(settings.redis_url or "", ssl=settings.redis_ssl)
    key = f"rag:votes:{name}"
    count = rc.incr(key, 1)
    threshold = getattr(settings, 'rag_promote_threshold', 3) if hasattr(settings, 'rag_promote_threshold') else 3
    promoted = False
    if count >= threshold:
        promote_facets([name], delta)
        promoted = True
        # Optionally expire the vote key to avoid infinite growth
        try:
            rc.expire(key, 24 * 3600)
        except Exception:
            pass
        try:
            _load_delta_facets(delta)
        except Exception:
            pass
    return {"status": "ok", "name": name, "votes": count, "promoted": promoted}


@router.get("/rag/delta")
def rag_delta(out: Optional[str] = Query(default="ontology/ontology_delta.yml"), settings: Settings = Depends(get_settings)) -> Dict[str, object]:
    p = Path(out)
    if not p.exists():
        return {"status": "ok", "candidates": []}
    try:
        data = p.read_text(encoding="utf-8")
        obj = json.loads(data) if p.suffix.lower() == ".json" else json.loads(data)
    except Exception:
        obj = {}
    cands = obj.get("candidates", [])
    # Attach votes if Redis enabled
    if settings.redis_enabled and cands:
        try:
            rc = RedisCache(settings.redis_url or "", ssl=settings.redis_ssl)
            for cand in cands:
                name = str(cand.get("facet") or "")
                if not name:
                    continue
                cand["votes"] = rc.get_int(f"rag:votes:{name}")
        except Exception:
            pass
    promoted_count = sum(1 for c in cands if c.get("status") == "promoted")
    return {"status": "ok", "candidates": cands, "promoted_count": promoted_count}


@router.post("/rag/purge")
def rag_purge_delta(out: Optional[str] = Query(default="ontology/ontology_delta.yml")) -> Dict[str, object]:
    p = Path(out)
    if not p.exists():
        return {"status": "ok", "purged": False}
    try:
        p.unlink()
        _load_delta_facets(out)
        return {"status": "ok", "purged": True}
    except Exception as exc:
        return {"status": "error", "error": str(exc)}


# --- GDPR Mode ---------------------------------------------------------------

@router.get("/gdpr")
def get_gdpr(settings: Settings = Depends(get_settings)) -> Dict[str, object]:
    return {"status": "ok", "gdpr_mode": bool(settings.gdpr_mode)}


@router.post("/gdpr")
def set_gdpr(enabled: bool = Query(...), settings: Settings = Depends(get_settings)) -> Dict[str, object]:
    try:
        try:
            settings.gdpr_mode = bool(enabled)  # type: ignore[attr-defined]
        except Exception:
            pass
        set_gdpr_mode_runtime(bool(enabled))
        return {"status": "ok", "gdpr_mode": bool(enabled)}
    except Exception as exc:
        return {"status": "error", "error": str(exc)}


# --- CSV Universal Ingestion --------------------------------------------------

@router.post("/catalog/csv")
async def ingest_catalog_csv(
    *,
    platform: str = Query(default="csv"),
    concept: str = Query(..., description="Concept key under which to store items"),
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")

    # Parse CSV
    content = await file.read()
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        text = content.decode("latin-1")

    reader = csv.DictReader(text.splitlines())
    rows = list(reader)

    def _split(val: str | None) -> list[str]:
        if not val:
            return []
        # Support comma or semicolon separated lists
        parts = [p.strip() for p in str(val).replace(";", ",").split(",")]
        return [p for p in parts if p]

    products: list[Product] = []
    for row in rows:
        try:
            asin = row.get("asin") or row.get("id") or row.get("sku") or row.get("handle")
            price = row.get("price")
            rating = row.get("rating")
            reviews = row.get("reviews_count") or row.get("reviews")
            prod = Product(
                asin=str(asin) if asin else None,
                title=row.get("title") or row.get("name") or "Produit",
                url=row.get("url") or row.get("link") or None,
                price=float(price) if price not in (None, "") else None,
                currency=row.get("currency") or "EUR",
                image=row.get("image") or row.get("image_url") or None,
                rating=float(rating) if rating not in (None, "") else None,
                reviews_count=int(reviews) if reviews not in (None, "") else None,
                availability=row.get("availability") or None,
                categories=_split(row.get("categories") or row.get("collections")),
                features=_split(row.get("features") or row.get("tags")),
                marketplace=(row.get("marketplace") or platform).upper(),
                brand=row.get("brand") or None,
            )
            if prod.asin:
                products.append(prod)
        except Exception:
            continue

    from ..services.catalog_cache import CatalogCache

    cache = CatalogCache(settings)
    stored = cache.store_products(platform, concept, products)

    return {"status": "ok", "platform": platform, "concept": concept, "received": len(rows), "stored": stored}


# --- Shopify Ontology Builder -------------------------------------------------

@router.post("/ontology/shopify/build")
async def build_ontology_shopify(
    *,
    out: str | None = Query(default=None, description="Output directory (defaults to ontology/shopify)"),
    settings: Settings = Depends(get_settings),
) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    if not settings.shopify_enabled:
        raise HTTPException(status_code=400, detail="Shopify not configured")
    adapter = get_adapter("shopify", settings)
    out_dir = out or "ontology/shopify"
    report = await build_shopify_ontology(out_dir, adapter)
    return {"status": "ok", "platform": "shopify", "out": out_dir, "report": report}


# --- Ontology edit (light) ----------------------------------------------------

@router.get("/ontology/{platform}")
def read_ontology(platform: str, settings: Settings = Depends(get_settings)) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    base = Path("ontology") / platform
    result: Dict[str, object] = {"platform": platform}
    try:
        with (base / "concepts.yml").open("r", encoding="utf-8") as fh:
            result["concepts"] = yaml.safe_load(fh) or {}
    except Exception:
        result["concepts"] = {}
    try:
        with (base / "mapping.yml").open("r", encoding="utf-8") as fh:
            result["mapping"] = yaml.safe_load(fh) or {}
    except Exception:
        result["mapping"] = {}
    return result


@router.put("/ontology/{platform}")
def write_ontology(
    platform: str,
    body: Dict[str, object] = Body(...),
    settings: Settings = Depends(get_settings),
) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    base = Path("ontology") / platform
    base.mkdir(parents=True, exist_ok=True)
    concepts = body.get("concepts") or {}
    mapping = body.get("mapping") or {}
    with (base / "concepts.yml").open("w", encoding="utf-8") as fh:
        yaml.safe_dump(concepts, fh, sort_keys=True, allow_unicode=True)
    with (base / "mapping.yml").open("w", encoding="utf-8") as fh:
        yaml.safe_dump(mapping, fh, sort_keys=True, allow_unicode=True)
    return {"status": "ok", "platform": platform}


# --- Pruner ------------------------------------------------------------------

@router.post("/pruner/build")
def pruner_build(
    platform: str = Query(..., pattern="^(amazon|ebay|shopify)$"),
    min_coverage: int = Query(default=5, ge=0, le=10000),
    min_ctr: float = Query(default=0.05, ge=0.0, le=1.0),
    write: bool = Query(default=True),
    apply_status: bool = Query(default=False, description="Set status=inactive in versioned concepts.yml"),
    out: str | None = Query(default=None),
    request: Request = None,
    settings: Settings = Depends(get_settings),
) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    report = suggest_prune(platform, PruneThresholds(min_coverage=min_coverage, min_ctr=min_ctr))
    written = None
    if write:
        rules = report.get("suggest_prune") or {}
        written = write_prune_file(platform, out, rules) if isinstance(rules, dict) else None
        try:
            from ..services.ontology import _load_platform_prune as _reload
            _reload(platform)  # refresh cache
        except Exception:
            pass
    # Optionally set inactive in versioned concepts.yml
    updated = None
    if apply_status:
        # Guard: do not apply status during canary
        if settings.deploy_mode.lower() == 'canary':
            return {"status": "blocked", "reason": "pruner_apply_in_canary"}
        if request is not None:
            _require_role(request, "admin")
        try:
            import yaml
            ver = settings.ontology_version
            cpath = Path(settings.ontology_base_dir) / platform / ver / "concepts.yml"
            if cpath.exists():
                data = yaml.safe_load(cpath.read_text(encoding="utf-8")) or {}
                cs = data.get("concepts") or []
                pruned = set(report.get("suggest_prune", {}).get("concepts", []))
                count = 0
                for c in cs:
                    if c.get("id") in pruned:
                        if c.get("status") != "inactive":
                            c["status"] = "inactive"
                            count += 1
                        c["pruned_by_pruner"] = True
                        c["pruner_reason"] = "low_ctr_or_latency"
                        cd = None
                        try:
                            decs = report.get("decisions") or []
                            for d in decs:
                                if d.get("concept") == c.get("id"):
                                    cd = d.get("cooldown_until")
                                    if d.get("windows"):
                                        c["pruner_windows"] = d["windows"]
                                    break
                        except Exception:
                            cd = None
                        if cd:
                            c["cooldown_until"] = cd
                atomic_write_text(cpath, yaml.safe_dump(data, sort_keys=False, allow_unicode=True))
                updated = {"file": str(cpath), "count": count}
                audit_log("pruner.apply_status", {"platform": platform, "count": count})
        except Exception:
            updated = {"error": True}
    return {"status": "ok", "report": report, "write": written, "updated": updated}


@router.get("/ontology/{platform}/prune")
def read_prune(platform: str, settings: Settings = Depends(get_settings)) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    p = Path("ontology") / platform / "prune.yml"
    if not p.exists():
        return {"platform": platform, "prune": {}}
    try:
        obj = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except Exception:
        obj = {}
    return {"platform": platform, **obj}


@router.put("/ontology/{platform}/prune")
def write_prune(platform: str, body: Dict[str, object] = Body(...), request: Request = None, settings: Settings = Depends(get_settings)) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    if request is not None:
        _require_role(request, "admin")
    p = Path("ontology") / platform / "prune.yml"
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8") as fh:
        yaml.safe_dump(body, fh, sort_keys=True, allow_unicode=True)
    try:
        from ..services.ontology import _load_platform_prune as _reload
        _reload(platform)
    except Exception:
        pass
    return {"status": "ok", "platform": platform}


# --- Synonyms Builder --------------------------------------------------------

@router.post("/synonyms/build")
async def synonyms_build(
    platform: str = Query(..., pattern="^(amazon|ebay|shopify)$"),
    concepts: list[str] | None = Body(default=None, embed=True),
    write: bool = Query(default=True),
    out: str | None = Query(default=None),
    request: Request = None,
    settings: Settings = Depends(get_settings),
) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    suggs = suggest_synonyms(platform, concepts)
    # Enrich with live adapter facets when available
    try:
        live = await suggest_synonyms_live(platform, concepts)
        # merge live into suggs
        for k, v in live.items():
            suggs.setdefault(k, []).extend(v)
    except Exception:
        pass
    written = None
    if write:
        if request is not None:
            _require_role(request, "admin")
        # Allow partial merge via optional 'selected' body key
        try:
            body = await request.json()  # type: ignore
        except Exception:
            body = None
        if body and isinstance(body, dict) and body.get("selected"):
            # selected: [{concept: str, aliases:[...] }]
            sub: Dict[str, List] = {}
            for it in body.get("selected"):
                try:
                    sub.setdefault(it.get("concept"), []).append(type("S", (), {"aliases": it.get("aliases", [])})())
                except Exception:
                    continue
            written = merge_write_synonyms(platform, sub, out)
        else:
            written = merge_write_synonyms(platform, suggs, out)
        try:
            from ..services.ontology import _load_platform_synonyms as _reload
            _reload(platform)
        except Exception:
            pass
        try:
            audit_log("synonyms.merge", {"platform": platform, "write": True})
        except Exception:
            pass
    # Simplify response
    flat = {k: [s.aliases for s in v] for k, v in suggs.items()}
    return {"status": "ok", "suggestions": flat, "write": written}


# --- Ontology Build/Validate/Version ----------------------------------------

@router.post("/ontology/build")
def admin_ontology_build(
    platform: str = Query(..., pattern="^(amazon|ebay|shopify)$"),
    out: str | None = Query(default=None),
    dry_run: bool = Query(default=False),
    settings: Settings = Depends(get_settings),
) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    version = settings.ontology_version
    out_dir = out or f"{settings.ontology_base_dir}/{platform}/{version}"
    # Use existing unversioned concepts if available for seeds
    seed_path = Path("ontology") / platform
    seed_concepts: Dict[str, object] = {}
    try:
        import yaml
        if (seed_path / "concepts.yml").exists():
            seed = yaml.safe_load((seed_path / "concepts.yml").read_text(encoding="utf-8")) or {}
            seed_concepts = (seed.get("concepts") or {}) if isinstance(seed.get("concepts"), dict) else {}
    except Exception:
        seed_concepts = {}
    report = generate_versioned_structure(platform, out_dir, seed_concepts, dry_run=dry_run)
    # Write a small builder_report.json
    try:
        if not dry_run:
            atomic_write_text(Path(out_dir, "builder_report.json"), json.dumps(report, indent=2))
            audit_log("ontology.build", {"platform": platform, "out": out_dir, "dry_run": dry_run})
    except Exception:
        pass
    return {"status": "ok", "platform": platform, "out": out_dir, "report": report}


@router.post("/ontology/validate")
def admin_ontology_validate(
    platform: str = Query(..., pattern="^(amazon|ebay|shopify)$"),
    version: str | None = Query(default=None),
    settings: Settings = Depends(get_settings),
) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    ver = version or settings.ontology_version
    base = f"{settings.ontology_base_dir}/{platform}/{ver}"
    result = run_validator(base, base, settings.ontology_min_coverage)
    try:
        audit_log("ontology.validate", {"platform": platform, "version": ver})
    except Exception:
        pass
    return {"status": "ok", "platform": platform, "version": ver, "result": result}


@router.get("/ontology/metrics")
def admin_ontology_metrics(
    platform: str = Query(..., pattern="^(amazon|ebay|shopify)$"),
    version: str | None = Query(default=None),
    settings: Settings = Depends(get_settings),
) -> Dict[str, object]:
    ver = version or settings.ontology_version
    base = Path(settings.ontology_base_dir) / platform / ver
    emp = base / "empirical_report.json"
    if not emp.exists():
        return {"status": "missing", "platform": platform, "version": ver}
    try:
        data = json.loads(emp.read_text(encoding="utf-8"))
    except Exception:
        data = {}
    return {"status": "ok", "platform": platform, "version": ver, "empirical": data}


@router.post("/ontology/version/promote")
def admin_ontology_promote(
    platform: str = Query(..., pattern="^(amazon|ebay|shopify)$"),
    version: str = Query(...),
    request: Request = None,
    settings: Settings = Depends(get_settings),
) -> Dict[str, object]:
    if request is not None:
        _require_role(request, "admin")
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    plat_dir = f"{settings.ontology_base_dir}/{platform}"
    rep = promote_version(plat_dir, version)
    # Invalidate LLM cache namespace token
    try:
        if settings.redis_enabled:
            rc = RedisCache(settings.redis_url or "", ssl=settings.redis_ssl)
            rc.incr(f"llm:ver_token:{platform}", 1)
    except Exception:
        pass
    try:
        audit_log("ontology.promote", {"platform": platform, "version": version})
    except Exception:
        pass
    return {"status": "ok", "platform": platform, "version": version, "promoted": rep}


@router.get("/ontology/{platform}/synonyms")
def read_synonyms(platform: str, settings: Settings = Depends(get_settings)) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    p = Path("ontology") / platform / "synonyms.yml"
    if not p.exists():
        return {"platform": platform, "synonyms": {}}
    try:
        obj = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except Exception:
        obj = {}
    return {"platform": platform, **obj}


@router.put("/ontology/{platform}/synonyms")
def write_synonyms(platform: str, body: Dict[str, object] = Body(...), request: Request = None, settings: Settings = Depends(get_settings)) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")
    if request is not None:
        _require_role(request, "admin")
    p = Path("ontology") / platform / "synonyms.yml"
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8") as fh:
        yaml.safe_dump(body, fh, sort_keys=True, allow_unicode=True)
    try:
        from ..services.ontology import _load_platform_synonyms as _reload
        _reload(platform)
    except Exception:
        pass
    return {"status": "ok", "platform": platform}
