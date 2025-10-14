"""
Product provider for suggestions V2 - Standalone, zero circular deps.

Handles multi-platform product retrieval with cache + fixtures fallback.
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx

from .models import Product, SuggestionRequest, SlotResponse
from .cache import make_cache_key
from .converters import (
    amazon_entry_to_product,
    ebay_item_to_product,
    shopify_entry_to_product,
)

logger = logging.getLogger("app.routers.suggestions.providers")


class ProductProvider:
    """Fetch products across platforms with fallback mechanisms."""

    def __init__(
        self,
        settings,
        cache,
        cache_enabled: bool,
        metrics=None,
    ):
        self.settings = settings
        self.cache = cache
        self.cache_enabled = cache_enabled
        self.metrics = metrics
        self._fixture_products: Optional[List[Product]] = None

    async def fetch_products(
        self,
        platform: str,
        search_query: str,
        payload: SuggestionRequest,
        slots: Optional[SlotResponse],
        timings: Dict[str, float],
        trace: Optional[Dict[str, Any]],
        access_token: Optional[str] = None,
    ) -> Tuple[List[Product], Dict[str, Any]]:
        platform = platform.lower()
        if platform == "ebay":
            return await self._fetch_ebay_products(
                search_query=search_query,
                payload=payload,
                timings=timings,
                trace=trace,
                access_token=access_token,
            )
        return await self._fetch_adapter_products(
            platform=platform,
            search_query=search_query,
            payload=payload,
            slots=slots,
            timings=timings,
            trace=trace,
        )

    async def _fetch_ebay_products(
        self,
        search_query: str,
        payload: SuggestionRequest,
        timings: Dict[str, float],
        trace: Optional[Dict[str, Any]],
        access_token: Optional[str],
    ) -> Tuple[List[Product], Dict[str, Any]]:
        products: List[Product] = []
        cache_hit = False
        used_fixture = False

        if not access_token:
            logger.warning("eBay credentials not configured; using fixtures fallback")
        else:
            search_start = time.perf_counter()
            items: List[Dict[str, Any]] = []
            cache_key = None

            if self.cache_enabled and self.cache:
                cache_key = make_cache_key(
                    "ebay_search",
                    search_query,
                    payload.page_size * 2,
                    self.settings.ebay_env,
                )
                cached_items = self.cache.get(cache_key)
                if cached_items and "items" in cached_items:
                    items = cached_items["items"]
                    cache_hit = True
                    logger.debug("eBay cache hit: %s items", len(items))
                    if self.metrics:
                        self.metrics.record_cache_hit("ebay")

            if not cache_hit:
                items = await search_ebay_products(
                    search_query,
                    access_token,
                    limit=payload.page_size * 2,
                    env=self.settings.ebay_env,
                )

                if self.metrics:
                    self.metrics.record_cache_miss("ebay")

                if items and self.cache_enabled and self.cache and cache_key:
                    self.cache.set(
                        cache_key,
                        {"items": items},
                        l1_ttl=300.0,
                        l2_ttl=1800,
                    )
                    logger.debug("Cached eBay search: %s items", len(items))

            timings["search_ms"] = (time.perf_counter() - search_start) * 1000
            timings["cache_hit"] = 1.0 if cache_hit else 0.0

            convert_start = time.perf_counter()
            for item in items:
                product = ebay_item_to_product(item)
                if product:
                    products.append(product)
            timings["convert_ms"] = (time.perf_counter() - convert_start) * 1000

        if not products:
            used_fixture = True
            fixture_start = time.perf_counter()
            products = self._search_fixture_products(
                search_query,
                limit=payload.page_size * 3,
            )
            timings["fixture_ms"] = (time.perf_counter() - fixture_start) * 1000
            timings.setdefault("search_ms", 0.0)
            timings.setdefault("convert_ms", 0.0)
            timings["cache_hit"] = 0.0

        if trace is not None:
            if used_fixture:
                trace["source"] = "fixtures"
                trace["fixtures_available"] = len(products)
            else:
                trace["ebay_items_count"] = len(products)
            trace["cache_hit"] = cache_hit

        return products, {"cache_hit": cache_hit, "used_fixture": used_fixture}

    async def _fetch_adapter_products(
        self,
        platform: str,
        search_query: str,
        payload: SuggestionRequest,
        slots: Optional[SlotResponse],
        timings: Dict[str, float],
        trace: Optional[Dict[str, Any]],
    ) -> Tuple[List[Product], Dict[str, Any]]:
        products: List[Product] = []
        used_fixture = False

        search_start = time.perf_counter()
        results: List[Dict[str, Any]] = []

        try:
            # Import adapter here to avoid circular deps
            from ...adapters import get_adapter

            adapter = get_adapter(platform, self.settings)
            filters = self._build_search_filters(platform, search_query, payload, slots)

            # Simple logging instead of tracing to avoid circular deps
            logger.debug(f"Adapter search: platform={platform}, query={search_query}")
            results = await adapter.search_products(filters)

        except Exception as exc:
            logger.warning("%s.adapter_search_failed %s", platform, exc)

        timings["search_ms"] = (time.perf_counter() - search_start) * 1000

        convert_start = time.perf_counter()
        for entry in results or []:
            product = self._convert_adapter_product(platform, entry)
            if product:
                products.append(product)
        timings["convert_ms"] = (time.perf_counter() - convert_start) * 1000 if results else 0.0

        if not products:
            used_fixture = True
            fixture_start = time.perf_counter()
            products = self._search_fixture_products(
                search_query,
                limit=payload.page_size * 3,
            )
            timings["fixture_ms"] = (time.perf_counter() - fixture_start) * 1000

        if trace is not None:
            trace.setdefault("adapter", {})[platform] = len(products)
            if used_fixture:
                trace["adapter_fallback"] = platform

        return products, {"cache_hit": False, "used_fixture": used_fixture}

    def _build_search_filters(
        self,
        platform: str,
        search_query: str,
        payload: SuggestionRequest,
        slots: Optional[SlotResponse],
    ):
        budget_max = getattr(slots, "budget_eur", None) if slots else None
        Filters = type(
            "SearchFilters",
            (),
            {
                "query": search_query,
                "category_id": None,
                "price_min": None,
                "price_max": budget_max,
                "limit": max(payload.page_size * 4, 20),
                "offset": 0,
            },
        )
        filters = Filters()
        if platform == "amazon":
            setattr(filters, "browse_node_id", None)
        if platform == "shopify":
            setattr(filters, "collection_id", None)
        return filters

    def _convert_adapter_product(self, platform: str, entry: Dict[str, Any]) -> Optional[Product]:
        if platform == "amazon":
            return amazon_entry_to_product(entry)
        if platform == "shopify":
            return shopify_entry_to_product(
                entry,
                shop_domain=getattr(self.settings, "shopify_shop_domain", None),
                default_currency=getattr(getattr(self.settings, "quality", None), "default_currency", "EUR"),
            )
        if platform == "ebay":
            return ebay_item_to_product(entry)
        return None

    def _load_fixture_products(self) -> List[Product]:
        if self._fixture_products is not None:
            return self._fixture_products

        product_path: Optional[Path] = None
        here = Path(__file__).resolve()
        for parent in list(here.parents)[:7]:
            candidate = parent / "fixtures" / "products_sample.json"
            if candidate.exists():
                product_path = candidate
                break

        if not product_path:
            logger.warning("Fixture products file not found; fallback disabled")
            self._fixture_products = []
            return self._fixture_products

        try:
            raw = json.loads(product_path.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.warning("Failed to read fixture products: %s", exc)
            self._fixture_products = []
            return self._fixture_products

        products: List[Product] = []
        for entry in raw:
            try:
                products.append(
                    Product(
                        asin=str(entry.get("asin") or entry.get("id") or ""),
                        title=str(entry.get("title") or "Produit"),
                        url=entry.get("url"),
                        price=float(entry["price"]) if entry.get("price") is not None else None,
                        compare_at_price=float(entry["compare_at_price"])
                        if entry.get("compare_at_price") is not None
                        else None,
                        currency=entry.get("currency") or "EUR",
                        image=entry.get("image"),
                        rating=entry.get("rating"),
                        reviews_count=entry.get("reviews_count"),
                        availability=entry.get("availability"),
                        categories=list(entry.get("categories") or []),
                        features=list(entry.get("features") or []),
                        marketplace=entry.get("marketplace") or "FIXTURE",
                        brand=entry.get("brand"),
                    )
                )
            except Exception as exc:
                logger.debug("Invalid fixture product skipped: %s", exc)

        self._fixture_products = products
        return self._fixture_products

    def _search_fixture_products(self, query: str, limit: int) -> List[Product]:
        fixtures = self._load_fixture_products()
        if not fixtures:
            return []

        tokens = {token for token in query.lower().split() if len(token) >= 3}
        if not tokens:
            return fixtures[:limit]

        def relevance(product: Product) -> int:
            blob_parts = [
                product.title,
                " ".join(product.categories),
                " ".join(product.features),
                product.brand or "",
            ]
            blob = " ".join(blob_parts).lower()
            return sum(1 for token in tokens if token in blob)

        scored = sorted(fixtures, key=relevance, reverse=True)
        filtered = [p for p in scored if relevance(p) > 0]
        if not filtered:
            filtered = scored

        return filtered[:limit]


async def search_ebay_products(
    query: str,
    access_token: str,
    limit: int = 20,
    env: str = "sandbox",
) -> List[Dict[str, Any]]:
    """Search eBay Browse API for products."""
    if not access_token:
        return []

    try:
        base_url = (
            "https://api.ebay.com"
            if env == "prod"
            else "https://api.sandbox.ebay.com"
        )

        url = f"{base_url}/buy/browse/v1/item_summary/search"

        params = {
            "q": query,
            "limit": min(limit, 200),
        }

        headers = {
            "Authorization": f"Bearer {access_token}",
            "X-EBAY-C-MARKETPLACE-ID": "EBAY_US",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient() as client:
            response = await client.get(
                url,
                params=params,
                headers=headers,
                timeout=15.0,
            )

            if response.status_code == 200:
                data = response.json()
                items = data.get("itemSummaries", [])
                logger.info("eBay search returned %s items", len(items))
                return items
            else:
                logger.warning("eBay API error: %s", response.status_code)
                logger.warning("Response: %s", response.text[:500])
                return []

    except Exception as exc:
        logger.error("eBay search failed: %s", exc)
        return []


__all__ = ["ProductProvider", "search_ebay_products"]
