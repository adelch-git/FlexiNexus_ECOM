from __future__ import annotations

import json
import logging
import time
from typing import Any, Dict, List, Optional, Sequence

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from ..config import Settings, get_settings
from ..models.products import Product
from ..models.response import Recommendation, SuggestionResponse
from ..models.slots import SlotResponse, SuggestionRequest
from ..services.keywords import build_search_keywords
from ..services.llm_client import LLMClient
from ..services.ontology import map_slots_to_queries
from ..services.paapi_client import AmazonPAAPIClient
from ..services.ebay_client import EbayClient
from ..services.rag import ReviewRAG
from ..services.scoring import make_reason, make_reason_bullets, score_product
from ..services.catalog_cache import CatalogCache
from ..utils.cache import TTLCache
from ..utils.normalizer import normalize_text
from ..utils.quality import deduplicate_by_asin, ensure_diversity, filter_low_quality
from ..utils.redis_cache import RedisCache, cache_get, cache_sadd, cache_set, cache_smembers

logger = logging.getLogger("app.router.suggestions")

router = APIRouter(prefix="/v1/suggestions", tags=["suggestions"])

_SUGGESTION_CACHE = TTLCache[str, Dict[str, object]](default_ttl=900, max_items=256)
_REDIS_SUGGESTIONS: Optional[RedisCache] = None


def _redis_cache(settings: Settings) -> Optional[RedisCache]:
    global _REDIS_SUGGESTIONS
    if not settings.redis_enabled:
        return None
    if _REDIS_SUGGESTIONS is None:
        try:
            _REDIS_SUGGESTIONS = RedisCache(
                settings.redis_url or "",
                ssl=settings.redis_ssl,
                default_ttl_seconds=settings.suggestions_cache_ttl_seconds,
            )
        except Exception as exc:
            logger.warning("suggestions.redis_unavailable %s", exc)
            _REDIS_SUGGESTIONS = None
    return _REDIS_SUGGESTIONS


def _cache_key(query: str, slots: SlotResponse, include_keywords: List[str], platform: str) -> str:
    raw = {
        "query": normalize_text(query),
        "slots": slots.model_dump(),
        "keywords": include_keywords,
        "platform": platform,
    }
    return json.dumps(raw, sort_keys=True)



def pool_from_cache(platform: str, concepts: List[str], cap: int = 200) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for concept in concepts:
        members = list(cache_smembers(f"cat:{platform}:{concept}"))
        if not members:
            continue
        for member in members[:cap]:
            payload = cache_get(f"prod:{platform}:{member}")
            if isinstance(payload, dict):
                items.append(payload)
    return items


def _ebay_item_to_product(item: Dict[str, Any]) -> Optional[Product]:
    item_id = item.get("itemId") or item.get("itemIdStr") or item.get("legacyItemId")
    if not item_id:
        return None

    title = item.get("title") or "Produit"
    price_info = item.get("price") or {}
    price_value = price_info.get("value")
    currency = price_info.get("currency") or price_info.get("currencyCode")
    price: Optional[float]
    try:
        price = float(price_value) if price_value is not None else None
    except (TypeError, ValueError):
        price = None

    image = None
    image_info = item.get("image")
    if isinstance(image_info, dict):
        image = image_info.get("imageUrl") or image_info.get("url")
    elif isinstance(image_info, list) and image_info:
        first = image_info[0]
        if isinstance(first, dict):
            image = first.get("imageUrl") or first.get("url")

    url = item.get("itemWebUrl") or item.get("itemAffiliateWebUrl") or item.get("itemHref")

    rating = None
    reviews_count = None
    review_info = item.get("reviewRating") or item.get("reviews")
    if isinstance(review_info, dict):
        rating_raw = review_info.get("averageRating") or review_info.get("rating")
        try:
            rating = float(rating_raw) if rating_raw is not None else None
        except (TypeError, ValueError):
            rating = None
        reviews_raw = review_info.get("reviewCount") or review_info.get("count")
        try:
            reviews_count = int(reviews_raw) if reviews_raw is not None else None
        except (TypeError, ValueError):
            reviews_count = None

    categories: List[str] = []
    for cat in item.get("categories") or []:
        if isinstance(cat, dict):
            name = cat.get("categoryName") or cat.get("value")
        else:
            name = str(cat)
        if name and name not in categories:
            categories.append(name)

    highlights: List[str] = []
    for highlight in item.get("marketingHighlights") or []:
        if isinstance(highlight, dict):
            text = highlight.get("text")
        else:
            text = str(highlight)
        if text:
            highlights.append(text)
    short_desc = item.get("shortDescription")
    if short_desc:
        highlights.append(short_desc)

    marketplace = None
    location = item.get("itemLocation")
    if isinstance(location, dict):
        marketplace = location.get("country")
    if marketplace:
        marketplace = str(marketplace).upper()

    return Product(
        asin=str(item_id),
        title=title,
        url=url,
        price=price,
        currency=currency,
        image=image,
        rating=rating,
        reviews_count=reviews_count,
        availability=item.get("availabilityStatus"),
        categories=categories,
        features=highlights,
        marketplace=marketplace or "EBAY",
        brand=item.get("brand") or item.get("manufacturer"),
    )


def _store_ebay_item(concepts: List[str], item_id: str, data: Dict[str, Any], settings: Settings) -> None:
    ttl = settings.product_cache_ttl_seconds
    cache_set(f"prod:ebay:{item_id}", data, ttl)
    for concept in concepts:
        cache_sadd(f"cat:ebay:{concept}", item_id)


def _load_cached_response(key: str, settings: Settings) -> Optional[SuggestionResponse]:
    cached = _SUGGESTION_CACHE.get(key)
    if cached:
        return SuggestionResponse(**cached)
    redis = _redis_cache(settings)
    if redis:
        blob = redis.get(key)
        if blob:
            try:
                data = json.loads(blob.decode("utf-8"))
                _SUGGESTION_CACHE.set(key, data, ttl=settings.suggestions_cache_ttl_seconds)
                return SuggestionResponse(**data)
            except Exception:
                logger.debug("suggestions.redis_decode_failed %s", key)
    return None


def _store_cached_response(key: str, response: SuggestionResponse, settings: Settings) -> None:
    data = response.model_dump()
    _SUGGESTION_CACHE.set(key, data, ttl=settings.suggestions_cache_ttl_seconds)
    redis = _redis_cache(settings)
    if redis:
        try:
            redis.set(key, json.dumps(data).encode("utf-8"), ttl_seconds=settings.suggestions_cache_ttl_seconds)
        except Exception:
            logger.debug("suggestions.redis_store_failed %s", key)


def _derive_budget(slots: SlotResponse) -> (Optional[float], Optional[float]):
    budget = slots.budget_eur
    if budget is None:
        return None, None
    min_budget = max(0.0, budget * 0.5)
    return min_budget, budget



def _apply_price_refresh(target: Product, fresh: Product) -> None:
    for field in ("price", "currency", "availability", "is_prime", "free_returns", "rating", "reviews_count"):
        value = getattr(fresh, field, None)
        if value is not None:
            setattr(target, field, value)
    if fresh.marketplace:
        target.marketplace = fresh.marketplace
    if fresh.url:
        target.url = fresh.url
    if fresh.image and not target.image:
        target.image = fresh.image


def _merge_bullets(review_bullets: Sequence[str], base_bullets: Sequence[str], limit: int = 3) -> List[str]:
    merged: List[str] = []
    seen: set[str] = set()
    for source in (review_bullets, base_bullets):
        for item in source:
            snippet = item.strip()
            if not snippet:
                continue
            key = snippet.lower()
            if key in seen:
                continue
            seen.add(key)
            merged.append(snippet)
            if len(merged) >= limit:
                return merged
    return merged

def _determine_persona(slots: SlotResponse) -> Optional[str]:
    if "senior" in slots.constraints:
        return "senior"
    if slots.age is not None and slots.age >= 60:
        return "senior"
    return None


def _apply_badges(
    recommendation: Recommendation,
    persona: Optional[str],
    budget_max: Optional[float],
) -> Recommendation:
    badges: List[str] = []
    if recommendation.product.is_prime:
        badges.append("Prime")
    if persona == "senior":
        badges.append("Senior-friendly")
    if budget_max is not None and recommendation.product.price is not None:
        if recommendation.product.price <= budget_max:
            badges.append("Sous budget")
    recommendation.badges = badges
    return recommendation


@router.post("/", response_model=SuggestionResponse)
async def suggest(
    request: Request,
    payload: SuggestionRequest,
    platform: Optional[str] = Query(default=None),
    debug: bool = Query(default=False, alias="debug"),
    settings: Settings = Depends(get_settings),
) -> SuggestionResponse:
    if not payload.query:
        raise HTTPException(status_code=400, detail="La requete ne peut pas etre vide")

    active_platform = (platform or settings.default_platform).lower()
    if active_platform not in {"amazon", "ebay"}:
        raise HTTPException(status_code=400, detail=f"Unsupported platform: {active_platform}")

    trace: Optional[Dict[str, Any]] = None
    if debug:
        trace = {
            "request": payload.model_dump(),
            "platform": active_platform,
        }

    timings: Dict[str, float] = {}
    total_start = time.perf_counter()

    llm_client = LLMClient(settings)
    slots: SlotResponse
    if payload.force_slots:
        slots = payload.force_slots
        slots_source = "provided"
    else:
        llm_start = time.perf_counter()
        slots = llm_client.extract_slots(payload.query, payload.language)
        llm_duration = round((time.perf_counter() - llm_start) * 1000, 2)
        timings["llm_ms"] = llm_duration
        slots_source = llm_client.last_source or "heuristic"
        if trace is not None:
            trace["llm"] = {
                "provider": settings.llm_provider,
                "model": settings.llm_model,
                "temperature": settings.llm_temperature,
                "duration_ms": llm_duration,
                "retries": settings.llm_max_retries,
                "source": slots_source,
            }
    if trace is not None:
        trace["slots_source"] = slots_source
        trace["slots"] = slots.model_dump()

    mapped = map_slots_to_queries(slots, active_platform)
    include_keywords = mapped.get("keywords_inc", [])
    exclude_keywords = mapped.get("keywords_exc", [])
    cache_concepts = mapped.get("concepts", []) or []
    category_ids = mapped.get("category_ids", []) or []
    policy = mapped.get("policy", {}) or {}
    min_rating = float(policy.get("min_rating", settings.min_rating))
    min_reviews = int(policy.get("min_reviews", settings.min_reviews))
    min_score = float(policy.get("min_score", settings.min_score))
    whitelist_brands = policy.get("whitelist_brands", []) if isinstance(policy, dict) else []
    if active_platform == "ebay":
        min_rating = 0.0
        min_reviews = 0
        min_score = 0.0

    if trace is not None:
        trace["ontology"] = {
            "concepts": cache_concepts,
            "keywords_inc": include_keywords,
            "keywords_exc": exclude_keywords,
            "category_ids": category_ids,
            "policy": policy,
        }

    search_terms = build_search_keywords(
        payload.query,
        include=include_keywords,
        language=payload.language,
        exclude=exclude_keywords,
        max_terms=12,
    )
    if trace is not None:
        trace["search_terms"] = search_terms

    cache_key = _cache_key(payload.query, slots, search_terms, active_platform)
    cached = _load_cached_response(cache_key, settings)
    if cached:
        cached.timings_ms.setdefault("cache", True)
        if debug:
            cached.debug = {"cache_hit": True, "cache_key": cache_key}
        return cached

    min_budget, max_budget = _derive_budget(slots)
    if trace is not None:
        trace["budget"] = {"min": min_budget, "max": max_budget}

    products: List[Product] = []
    product_sources: List[str] = []
    seen_ids: set[str] = set()
    paapi_client: Optional[AmazonPAAPIClient] = None
    catalog_cache: Optional[CatalogCache] = None

    if trace is not None and cache_concepts:
        cache_snapshot: Dict[str, Any] = {}
        for concept in cache_concepts:
            cache_snapshot[concept] = len(cache_smembers(f"cat:{active_platform}:{concept}"))
        trace["cache"] = {"concepts": cache_snapshot}

    if active_platform == "amazon":
        catalog_cache = CatalogCache(settings)
        paapi_client = AmazonPAAPIClient(settings)
        if cache_concepts:
            cached_products = catalog_cache.get_products(
                active_platform,
                cache_concepts,
                limit=settings.preheat_top_n,
            )
            if cached_products:
                products.extend(cached_products)
                product_sources.extend(["cache"] * len(cached_products))
                seen_ids = {p.asin for p in cached_products if p.asin}

        if not products:
            pa_start = time.perf_counter()
            pa_products = paapi_client.search_products(
                browse_nodes=category_ids,
                keywords=search_terms,
                price_min=min_budget,
                price_max=max_budget,
                max_pages=settings.paapi_max_pages,
            )
            timings["paapi_ms"] = round((time.perf_counter() - pa_start) * 1000, 2)
            if pa_products:
                products.extend(pa_products)
                product_sources.extend(["paapi"] * len(pa_products))

            if cache_concepts and pa_products:
                for concept in cache_concepts:
                    catalog_cache.store_products(
                        active_platform,
                        concept,
                        pa_products,
                        category_ttl=settings.category_cache_ttl_seconds,
                        product_ttl=settings.product_cache_ttl_seconds,
                    )
    else:
        cached_items = pool_from_cache("ebay", cache_concepts, cap=settings.preheat_top_n)
        if trace is not None:
            trace.setdefault("cache", {}).update({"items_loaded": len(cached_items)})
        for raw in cached_items:
            product = _ebay_item_to_product(raw)
            if not product or (product.asin and product.asin in seen_ids):
                continue
            if product.asin:
                seen_ids.add(product.asin)
            products.append(product)
            product_sources.append("cache")

        target = max(settings.preheat_top_n, payload.page_size * 4)
        ebay_calls: List[Dict[str, Any]] = []
        if len(products) < target:
            ebay_client = EbayClient()
            query_terms = search_terms or include_keywords or [payload.query]
            query_str = " ".join(term for term in query_terms if term).strip() or payload.query
            offset = 0
            ebay_start = time.perf_counter()
            while len(products) < target:
                limit_fetch = min(50, target - len(products))
                category_hint = category_ids[0] if category_ids else None
                call_info = {
                    "offset": offset,
                    "limit": limit_fetch,
                    "category_id": category_hint,
                }
                try:
                    batch = ebay_client.search_items(
                        q=query_str,
                        category_id=category_hint,
                        limit=limit_fetch,
                        offset=offset,
                    )
                    call_info["count"] = len(batch)
                except Exception as exc:  # pragma: no cover - network failure
                    call_info["error"] = str(exc)
                    ebay_calls.append(call_info)
                    logger.warning("ebay.search_failed", exc_info=exc)
                    break
                if not batch:
                    ebay_calls.append(call_info)
                    break
                offset += len(batch)
                ebay_calls.append(call_info)
                for raw in batch:
                    item_id = raw.get("itemId") or raw.get("itemIdStr") or raw.get("legacyItemId")
                    if not item_id or item_id in seen_ids:
                        continue
                    product = _ebay_item_to_product(raw)
                    if not product:
                        continue
                    products.append(product)
                    product_sources.append("browse_api")
                    seen_ids.add(item_id)
                    if cache_concepts:
                        _store_ebay_item(cache_concepts, item_id, raw, settings)
                    if len(products) >= target:
                        break
                if len(batch) < 1:
                    break
            timings["ebay_ms"] = round((time.perf_counter() - ebay_start) * 1000, 2)
        if trace is not None:
            trace.setdefault("ebay_calls", ebay_calls)

    if trace is not None:
        trace["products"] = [
            {
                "asin": prod.asin,
                "title": prod.title,
                "price": prod.price,
                "source": product_sources[idx] if idx < len(product_sources) else "unknown",
            }
            for idx, prod in enumerate(products)
        ]

    if not products:
        note = "Plus de resultats arrivent, reessayez dans un instant."
        if trace is not None:
            trace["status"] = {"reason": "no_products"}
        response = SuggestionResponse(
            query=payload.query,
            mode=payload.mode,
            items=[],
            gift_notes=None,
            note=note,
            timings_ms=timings,
            debug=trace,
        )
        cached_copy = response if trace is None else response.model_copy(update={"debug": None})
        _store_cached_response(cache_key, cached_copy, settings)
        return response

    review_highlights: Dict[str, List[str]] = {}
    if active_platform == "amazon" and products and paapi_client:
        refresh_asins = [p.asin for p in products if p.asin]
        if refresh_asins:
            market_hint = next((p.marketplace for p in products if p.marketplace), None)
            marketplace_code = (market_hint or "FR").upper()
            price_start = time.perf_counter()
            price_updates = paapi_client.get_items(refresh_asins, marketplace=marketplace_code)
            timings["price_ms"] = round((time.perf_counter() - price_start) * 1000, 2)
            for product in products:
                updated = price_updates.get(product.asin)
                if updated:
                    _apply_price_refresh(product, updated)
            review_rag = ReviewRAG(settings)
            review_highlights = review_rag.batch_highlights(refresh_asins, max_items=2)
            if trace is not None:
                trace["review_highlights"] = {key: len(val) for key, val in review_highlights.items()}

    persona = _determine_persona(slots)
    persona_policy = policy.get("persona") if isinstance(policy, dict) else None
    persona_prefs = persona_policy.get("prefer") if isinstance(persona_policy, dict) else []
    max_weight = persona_policy.get("max_weight_kg") if isinstance(persona_policy, dict) else None

    scoring_trace: List[Dict[str, Any]] = []
    recommendations: List[Recommendation] = []
    for idx, product in enumerate(products):
        if active_platform == "amazon" and paapi_client and not product.url:
            product.url = paapi_client.build_affiliate_url(product.asin, product.marketplace)
        score = score_product(
            product,
            slots.interests,
            persona=persona,
            persona_prefs=persona_prefs if isinstance(persona_prefs, list) else None,
            max_weight_kg=max_weight if isinstance(max_weight, (int, float)) else None,
            budget_min=min_budget,
            budget_max=max_budget,
        )
        reason = make_reason(product, slots.relation, slots.interests, payload.language)
        base_bullets = make_reason_bullets(
            product,
            payload.language,
            persona=persona,
            budget_max=max_budget,
            max_items=2,
        )
        review_bullets = review_highlights.get(product.asin or "", [])
        bullets = _merge_bullets(review_bullets, base_bullets, limit=3)
        if not bullets:
            bullets = base_bullets
        recommendation = Recommendation(product=product, reason=reason, score=score, bullets=bullets)
        recommendation = _apply_badges(recommendation, persona, max_budget)
        recommendations.append(recommendation)
        if trace is not None:
            scoring_trace.append(
                {
                    "asin": product.asin,
                    "title": product.title,
                    "score": score,
                    "price": product.price,
                    "source": product_sources[idx] if idx < len(product_sources) else "unknown",
                }
            )

    deduped = deduplicate_by_asin(recommendations)
    qualified = filter_low_quality(
        deduped,
        min_score=min_score,
        min_rating=min_rating,
        min_reviews=min_reviews,
        blacklist_terms=exclude_keywords,
        whitelist_brands=whitelist_brands if isinstance(whitelist_brands, list) else None,
    )
    ranked = sorted(qualified, key=lambda r: r.score, reverse=True)
    diversified = ensure_diversity(ranked, min_categories=2)
    top_n = diversified[: payload.page_size]

    if trace is not None and scoring_trace:
        deduped_asins = {rec.product.asin for rec in deduped if rec.product.asin}
        qualified_asins = {rec.product.asin for rec in qualified if rec.product.asin}
        diversified_asins = {rec.product.asin for rec in diversified if rec.product.asin}
        selected_asins = {rec.product.asin for rec in top_n if rec.product.asin}
        for entry in scoring_trace:
            asin = entry.get("asin")
            if asin:
                entry["deduped"] = asin in deduped_asins
                entry["qualified"] = asin in qualified_asins
                entry["diversified"] = asin in diversified_asins
                entry["selected"] = asin in selected_asins
        trace["scoring"] = scoring_trace

    gift_notes = None
    if payload.mode == "gift":
        gift_notes = "Pensez a ajouter un emballage cadeau et un mot personnalise."

    note = None
    if len(top_n) < payload.page_size:
        note = "Plus de resultats arrivent, reessayez dans un instant."

    total_ms = round((time.perf_counter() - total_start) * 1000, 2)
    timings["total_ms"] = total_ms
    if trace is not None:
        trace["timings"] = dict(timings)

    response = SuggestionResponse(
        query=payload.query,
        mode=payload.mode,
        items=top_n,
        gift_notes=gift_notes,
        note=note,
        timings_ms=timings,
        debug=trace,
    )

    if hasattr(request.state, "timings") and isinstance(request.state.timings, dict):
        request.state.timings.update(timings)

    cached_copy = response if trace is None else response.model_copy(update={"debug": None})
    _store_cached_response(cache_key, cached_copy, settings)
    return response


__all__ = ["router"]
