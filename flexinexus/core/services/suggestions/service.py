"""
Business logic for suggestions V2 (Day 4: With Cache + Metrics).

Core flow:
1. Simple keyword extraction from query
2. eBay API call (with OAuth token caching)
3. Product conversion
4. Scoring & ranking
5. Response generation

Day 4 Features:
✅ Two-level cache (L1 in-memory + L2 Redis)
- OAuth tokens cached (50min L1, 1h L2)
- Search results cached (5min L1, 30min L2)

✅ Prometheus metrics
- Request counters (total, success, error)
- Latency histograms (total, token, search)
- Cache hit/miss rates
"""

from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional

import httpx

from ...config import Settings, get_settings
from ...services.suggestions.slots import extract_slots as shared_extract_slots
from .providers import ProductProvider  # V2 standalone, zero circular deps
from .models import (
    Product,
    Recommendation,
    SuggestionRequest,
    SuggestionResponse,
    SlotResponse,
)
from .converters import apply_badges
from .cache import TwoLevelCache, make_cache_key
from .metrics import SuggestionsMetrics
from .ontology import build_search_keywords, format_search_query


logger = logging.getLogger("app.routers_v2.suggestions.service")


# ============================================================================
# Helper Functions
# ============================================================================

def extract_keywords_simple(query: str, max_keywords: int = 5) -> List[str]:
    """
    Simple keyword extraction from query.

    Splits on spaces, filters short words, takes top N.
    MVP implementation - no LLM, no NLP.
    """
    if not query:
        return []

    # Simple tokenization
    words = query.lower().split()

    # Filter short words and common stopwords
    stopwords = {"le", "la", "les", "un", "une", "des", "pour", "avec", "de", "du", "et", "ou"}
    keywords = [w.strip() for w in words if len(w) >= 3 and w not in stopwords]

    # Take top N
    return keywords[:max_keywords]


async def get_ebay_access_token(
    client_id: str,
    client_secret: str,
    env: str = "sandbox"
) -> Optional[str]:
    """
    Get eBay OAuth access token.

    Returns None if credentials missing or request fails.
    """
    if not client_id or not client_secret:
        return None

    try:
        base_url = (
            "https://api.ebay.com"
            if env == "prod"
            else "https://api.sandbox.ebay.com"
        )

        url = f"{base_url}/identity/v1/oauth2/token"

        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                data={
                    "grant_type": "client_credentials",
                    "scope": "https://api.ebay.com/oauth/api_scope",
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                auth=(client_id, client_secret),
                timeout=10.0,
            )

            if response.status_code == 200:
                data = response.json()
                return data.get("access_token")

    except Exception as exc:
        logger.warning(f"Failed to get eBay access token: {exc}")

    return None


def score_product_simple(product: Product, query_lower: str) -> float:
    """
    Simple scoring based on title match and price availability.

    MVP implementation - basic heuristics only.
    """
    score = 0.0

    # Title relevance (simple keyword match)
    title_lower = product.title.lower()
    query_words = query_lower.split()

    matches = sum(1 for word in query_words if word in title_lower)
    if matches > 0:
        score += (matches / len(query_words)) * 50.0  # Max 50 points

    # Price availability
    if product.price is not None:
        score += 20.0

    # Image availability
    if product.image:
        score += 10.0

    # Rating bonus
    if product.rating and product.rating >= 4.0:
        score += 10.0

    # Reviews bonus
    if product.reviews_count and product.reviews_count >= 10:
        score += 10.0

    return min(score, 100.0) / 100.0


def make_reason_simple(product: Product, score: float) -> str:
    """Generate simple reason for recommendation."""
    reasons = []

    if product.price is not None:
        reasons.append(f"{product.price:.2f} {product.currency or 'EUR'}")

    if product.rating and product.reviews_count:
        reasons.append(f"{product.rating}/5 ({product.reviews_count} avis)")
    elif product.rating:
        reasons.append(f"{product.rating}/5")

    if product.brand:
        reasons.append(f"Marque: {product.brand}")

    if not reasons:
        reasons.append("Produit recommandé")

    return " · ".join(reasons)


# ============================================================================
# Main Service Class
# ============================================================================

class SuggestionServiceV2:
    """
    Suggestion service V2 (Day 4+: Complete with LLM + Ontology).

    Core functionality:
    - LLM slot extraction (OpenAI/Anthropic + heuristic fallback)
    - Ontology-based query enhancement
    - eBay API integration with caching
    - Advanced scoring with persona awareness
    - Response generation with badges

    Day 4+ Features:
    ✅ Two-level cache (L1 in-memory + L2 Redis)
    ✅ Prometheus metrics (requests, latency, cache hits)
    ✅ LLM slot extraction (relation, age, interests, occasion, budget)
    ✅ Ontology mapping (interests → eBay keywords)
    ✅ Query enhancement with slots

    Still Missing:
    - RAG reviews (future enhancement)
    """

    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or get_settings()
        self.ebay_client_id = getattr(self.settings, "ebay_client_id", None)
        self.ebay_client_secret = getattr(self.settings, "ebay_client_secret", None)
        self.ebay_env = getattr(self.settings, "ebay_env", "sandbox")
        self.default_currency = getattr(
            getattr(self.settings, "quality", None), "default_currency", "EUR"
        )
        self._access_token: Optional[str] = None

        redis_enabled = getattr(self.settings.cache, "redis_enabled", False)
        redis_url = getattr(self.settings.cache, "redis_url", None)
        redis_ssl = getattr(self.settings.cache, "redis_ssl", False)

        self.cache_enabled = redis_enabled
        if self.cache_enabled:
            self.cache = TwoLevelCache(
                l1_ttl=300.0,  # L1: 5 minutes
                l1_max_items=1024,
                redis_url=redis_url,
                redis_ssl=redis_ssl,
                l2_ttl=1800,  # L2: 30 minutes
            )
            logger.info("Cache enabled (L1+L2)")
        else:
            self.cache = None
            logger.info("Cache disabled")

        # Initialize metrics (if enabled)
        self.metrics_enabled = True
        self.metrics = SuggestionsMetrics(enabled=True)
        logger.info("Metrics enabled (Prometheus)")

        # Initialize ProductProvider (V2 standalone version)
        self.provider = ProductProvider(
            settings=self.settings,
            cache=self.cache,
            cache_enabled=self.cache_enabled,
            metrics=self.metrics,
        )
        logger.info("ProductProvider initialized")

    async def _ensure_token(self) -> bool:
        """
        Ensure eBay access token is available (with caching).

        Cache strategy:
        - L1: 50min (tokens last 2h, refresh before expiry)
        - L2: 1h (Redis shared across processes)
        """
        # Check in-memory token first
        if self._access_token:
            return True

        # Check credentials
        if not self.ebay_client_id or not self.ebay_client_secret:
            logger.warning("eBay credentials not configured")
            return False

        # Try cache
        if self.cache_enabled and self.cache:
            cache_key = make_cache_key(
                "ebay_token",
                self.ebay_client_id[:8],  # Partial ID for security
                self.ebay_env,
            )
            cached = self.cache.get(cache_key)
            if cached and "access_token" in cached:
                self._access_token = cached["access_token"]
                logger.debug("eBay token retrieved from cache")
                return True

        # Get fresh token
        self._access_token = await get_ebay_access_token(
            self.ebay_client_id,
            self.ebay_client_secret,
            self.ebay_env,
        )

        # Cache token if successful
        if self._access_token and self.cache_enabled and self.cache:
            cache_key = make_cache_key(
                "ebay_token",
                self.ebay_client_id[:8],
                self.ebay_env,
            )
            self.cache.set(
                cache_key,
                {"access_token": self._access_token},
                l1_ttl=3000.0,  # L1: 50min (token lasts 2h)
                l2_ttl=3600,    # L2: 1h
            )
            logger.debug("eBay token cached")

        return self._access_token is not None

    async def generate_suggestions(
        self,
        payload: SuggestionRequest,
        platform: str = "ebay",
        debug: bool = False,
    ) -> SuggestionResponse:
        """
        Generate gift suggestions (MVP).

        Args:
            payload: Request with query and parameters
            platform: Platform (only 'ebay' supported in MVP)
            debug: Enable debug trace

        Returns:
            SuggestionResponse with recommendations
        """
        total_start = time.perf_counter()
        timings: Dict[str, float] = {}
        trace: Optional[Dict[str, Any]] = {} if debug else None

        # Validate query
        if not payload.query or not payload.query.strip():
            return SuggestionResponse(
                query=payload.query,
                mode=payload.mode,
                items=[],
                total=0,
                note="Query cannot be empty",
                timings_ms=timings,
            )

        active_platform = (platform or "ebay").lower()
        supported_platforms = {"ebay", "amazon", "shopify"}
        if active_platform not in supported_platforms:
            return SuggestionResponse(
                query=payload.query,
                mode=payload.mode,
                items=[],
                total=0,
                note=f"Platform '{platform}' not supported. Supported platforms: {', '.join(sorted(supported_platforms))}",
                timings_ms=timings,
            )

        # ===== Step 1: LLM Slot Extraction =====
        slots, slots_source = await shared_extract_slots(
            payload=payload,
            settings=self.settings,
            timings=timings,
            trace=trace,
        )

        if trace is not None:
            trace["slots"] = {
                "relation": slots.relation,
                "age": slots.age,
                "interests": slots.interests,
                "occasion": slots.occasion,
                "budget_eur": slots.budget_eur,
                "mode": slots.mode,
                "constraints": slots.constraints,
            }
            trace["slots_source"] = slots_source

        # ===== Step 2: Ontology Query Enhancement =====
        query_start = time.perf_counter()
        if slots and (slots.interests or slots.occasion or slots.relation):
            # Use ontology to build search keywords
            search_keywords = build_search_keywords(
                slots=slots,
                base_query=payload.query,
                max_keywords=8,
            )
            search_query = format_search_query(search_keywords)
            logger.debug(f"Ontology-enhanced query: {search_keywords}")
        else:
            # Fallback to simple keyword extraction
            keywords = extract_keywords_simple(payload.query, max_keywords=5)
            search_query = " ".join(keywords) if keywords else payload.query
            logger.debug(f"Simple keyword extraction: {keywords}")

        timings["query_enhancement_ms"] = (time.perf_counter() - query_start) * 1000

        if trace:
            trace["search_query"] = search_query

        # ===== Step 3: Platform-specific token preparation =====
        if active_platform == "ebay":
            token_start = time.perf_counter()
            token_ok = await self._ensure_token()
            timings["token_ms"] = (time.perf_counter() - token_start) * 1000
        else:
            token_ok = True
            timings["token_ms"] = 0.0

        # ===== Step 4: Search Products (platform-specific) =====
        products, search_info = await self._search_products(
            platform=active_platform,
            search_query=search_query,
            payload=payload,
            token_ok=token_ok,
            timings=timings,
            trace=trace,
            slots=slots,
        )
        cache_hit = bool(search_info.get("cache_hit", False))
        used_fixture = bool(search_info.get("used_fixture", False))

        if self.metrics_enabled:
            self.metrics.record_search_latency(active_platform, timings.get("search_ms", 0.0) / 1000.0)

        # ===== Step 6: Scoring & Ranking =====
        score_start = time.perf_counter()
        query_lower = payload.query.lower()

        recommendations: List[Recommendation] = []
        for product in products:
            score = score_product_simple(product, query_lower)
            reason = make_reason_simple(product, score)

            # Apply badges (using slots if available)
            badges = apply_badges(
                product,
                persona=slots.relation if slots else None,
                budget_max=slots.budget_eur if slots else None,
                occasion=slots.occasion if slots else None,
            )

            recommendations.append(
                Recommendation(
                    product=product,
                    score=score,
                    reason=reason,
                    badges=badges,
                )
            )

        # Sort by score (descending)
        recommendations.sort(key=lambda r: r.score, reverse=True)

        # Take top N
        recommendations = recommendations[:payload.page_size]

        timings["score_ms"] = (time.perf_counter() - score_start) * 1000

        # ===== Step 7: Build Response =====
        timings["total_ms"] = (time.perf_counter() - total_start) * 1000

        # Build note based on features used
        note = None
        if len(recommendations) > 0:
            features_used = []
            if slots and (slots.interests or slots.occasion):
                features_used.append("ontology")
            if cache_hit:
                features_used.append("cached")
            if self.settings.llm_enabled:
                features_used.append("LLM slots")
            if used_fixture:
                features_used.append("fixtures")

            if features_used:
                note = f"Features: {', '.join(features_used)}"

        response = SuggestionResponse(
            query=payload.query,
            mode=payload.mode,
            items=recommendations,
            total=len(recommendations),
            note=note,
            trace=trace,
            timings_ms=timings,
        )

        logger.info(
            f"Suggestions generated: query='{payload.query}', "
            f"results={len(recommendations)}, "
            f"time={timings['total_ms']:.1f}ms"
        )

        # ===== Record Final Metrics =====
        if self.metrics_enabled:
            # Record request status
            status = "ok" if len(recommendations) > 0 else "empty"
            self.metrics.record_request(active_platform, status)

            # Record total latency
            total_latency_seconds = timings["total_ms"] / 1000.0
            self.metrics.record_latency(active_platform, total_latency_seconds)

            # Record token latency (if token was fetched)
            if "token_ms" in timings and timings["token_ms"] > 0:
                token_latency_seconds = timings["token_ms"] / 1000.0
                self.metrics.record_token_latency(active_platform, token_latency_seconds)

            # Record results count
            self.metrics.record_results_count(active_platform, len(recommendations))

        return response


    async def _search_products(
        self,
        platform: str,
        search_query: str,
        payload: SuggestionRequest,
        token_ok: bool,
        timings: Dict[str, float],
        trace: Optional[Dict[str, Any]],
        slots: Optional[SlotResponse],
    ) -> tuple[List[Product], Dict[str, Any]]:
        access_token = self._access_token if platform == "ebay" and token_ok else None
        return await self.provider.fetch_products(
            platform=platform,
            search_query=search_query,
            payload=payload,
            slots=slots,
            timings=timings,
            trace=trace,
            access_token=access_token,
        )


__all__ = ["SuggestionServiceV2"]
