from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List, Optional

import httpx
from flexinexus.packs.ecommerce.observability.tracing import create_span

from ..base import BaseAdapter, PlatformCapabilities, SearchFilters


logger = logging.getLogger("app.adapters.shopify.public")


class PublicShopifyAdapter(BaseAdapter):
    """Read-only Shopify adapter using public storefront JSON endpoints.

    Does not require Admin API access token. Uses endpoints commonly available on
    Shopify storefronts:
      - /search/suggest.json (predictive search)
      - /products.json (fallback with client-side filtering)
      - /collections.json (taxonomy sampling)
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        shop = (config.get("shop_domain") or "").replace(".myshopify.com", "")
        if not shop:
            raise ValueError("shop_domain required for PublicShopifyAdapter")
        self.shop_domain = f"{shop}.myshopify.com"
        self.base_origin = f"https://{self.shop_domain}"
        self.client = httpx.AsyncClient(timeout=httpx.Timeout(20.0))

    @property
    def platform_name(self) -> str:
        return "shopify"

    def _get_capabilities(self) -> PlatformCapabilities:
        return PlatformCapabilities(
            supports_search=True,
            supports_categories=True,
            supports_details=False,
            supports_batch=False,
            supports_real_time=False,
            max_results_per_request=50,
            rate_limit_per_minute=60,
            authentication_type="public"
        )

    async def search_products(self, filters: SearchFilters, **kwargs: Any) -> List[Dict[str, Any]]:
        query = (filters.query or "").strip()
        limit = min(max(int(getattr(filters, "limit", 20) or 20), 1), 50)

        # Try predictive search first
        results: List[Dict[str, Any]] = []
        # Optional Prometheus metrics
        try:
            from prometheus_client import Counter, Histogram
            _PUB_REQS = Counter("giftgenie_shopify_public_calls_total", "Public Shopify calls", labelnames=("type",))
            _PUB_LAT = Histogram("giftgenie_shopify_public_latency_seconds", "Latency of public Shopify calls", labelnames=("type",), buckets=(0.05,0.1,0.2,0.5,1.0,2.0,5.0))
        except Exception:
            _PUB_REQS = None
            _PUB_LAT = None
        try:
            url = f"{self.base_origin}/search/suggest.json"
            params = {
                "q": query or "gift",
                "resources[type]": "product",
                "resources[limit]": str(limit),
                "resources[options][unavailable_products]": "last",
                "resources[options][fields]": "title,product_type,variants.title,vendor,handle,tags"
            }
            import time as _t
            _t0 = _t.perf_counter()
            with create_span("adapter.shopify.public", {"method": "GET", "url": url}) as span:
                r = await self.client.get(url, params=params, headers={"Accept": "application/json"})
                try:
                    span.set_attribute("http.status_code", int(r.status_code))
                except Exception:
                    pass
            if r.status_code == 200:
                payload = r.json() or {}
                prods = (payload.get("resources", {}) or {}).get("results", [])
                # Normalize to REST-like structure expected by downstream
                for p in prods[:limit]:
                    try:
                        results.append({
                            "id": p.get("id") or p.get("legacyResourceId") or p.get("handle"),
                            "title": p.get("title"),
                            "handle": p.get("handle"),
                            "product_type": p.get("product_type") or p.get("productType"),
                            "vendor": p.get("vendor"),
                            "tags": p.get("tags") or [],
                            "variants": [{"price": p.get("price") or None, "compare_at_price": p.get("compare_at_price") or None}],
                            "images": [{"src": p.get("image")}] if p.get("image") else [],
                        })
                    except Exception:
                        continue
                try:
                    if _PUB_REQS is not None: _PUB_REQS.labels("predictive").inc()
                    if _PUB_LAT is not None:
                        _PUB_LAT.labels("predictive").observe((_t.perf_counter()-_t0))
                except Exception:
                    pass
        except Exception as exc:
            logger.debug("public.predictive_search_failed %s", exc)

        if results:
            return results[:limit]

        # Fallback: /products.json and simple filter
        try:
            import time as _t
            _t0 = _t.perf_counter()
            with create_span("adapter.shopify.public", {"method": "GET", "url": f"{self.base_origin}/products.json"}) as span:
                r2 = await self.client.get(f"{self.base_origin}/products.json", params={"limit": str(limit)})
                try:
                    span.set_attribute("http.status_code", int(r2.status_code))
                except Exception:
                    pass
            if r2.status_code == 200:
                data = r2.json() or {}
                prods = data.get("products", []) or []
                if query:
                    q = query.lower()
                    prods = [p for p in prods if q in (p.get("title", "").lower() or "") or q in (",".join(p.get("tags", [])).lower())]
                # Trim and map
                out: List[Dict[str, Any]] = []
                for p in prods[:limit]:
                    try:
                        out.append({
                            "id": p.get("id"),
                            "title": p.get("title"),
                            "handle": p.get("handle"),
                            "product_type": p.get("product_type"),
                            "vendor": p.get("vendor"),
                            "tags": p.get("tags"),
                            "variants": p.get("variants", []),
                            "images": p.get("images", []),
                        })
                    except Exception:
                        continue
                try:
                    if _PUB_REQS is not None: _PUB_REQS.labels("products_json").inc()
                    if _PUB_LAT is not None:
                        _PUB_LAT.labels("products_json").observe((_t.perf_counter()-_t0))
                except Exception:
                    pass
                return out
        except Exception as exc:
            logger.debug("public.products_fallback_failed %s", exc)

        return []

    async def extract_taxonomy(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {"structure": "public", "collections": [], "product_types": []}
        # Collections if exposed
        try:
            import time as _t
            _t0 = _t.perf_counter()
            with create_span("adapter.shopify.public", {"method": "GET", "url": f"{self.base_origin}/collections.json"}):
                rc = await self.client.get(f"{self.base_origin}/collections.json", params={"limit": "250"})
            if rc.status_code == 200:
                cols = (rc.json() or {}).get("collections", []) or []
                out["collections"] = [
                    {"id": c.get("id"), "title": c.get("title"), "handle": c.get("handle"), "type": "collection"}
                    for c in cols
                ]
            try:
                if _PUB_REQS is not None: _PUB_REQS.labels("collections").inc()
                if _PUB_LAT is not None:
                    _PUB_LAT.labels("collections").observe((_t.perf_counter()-_t0))
            except Exception:
                pass
        except Exception:
            pass
        # Product types from products listing
        try:
            import time as _t
            _t1 = _t.perf_counter()
            with create_span("adapter.shopify.public", {"method": "GET", "url": f"{self.base_origin}/products.json"}):
                rp = await self.client.get(f"{self.base_origin}/products.json", params={"limit": "250"})
            if rp.status_code == 200:
                prods = (rp.json() or {}).get("products", []) or []
                pts = sorted({(p.get("product_type") or "").strip() for p in prods if (p.get("product_type") or "").strip()})
                out["product_types"] = [
                    {"id": t.lower().replace(" ", "_"), "title": t, "handle": t.lower().replace(" ", "-"), "type": "product_type"}
                    for t in pts if t
                ]
            try:
                if _PUB_REQS is not None: _PUB_REQS.labels("products_for_types").inc()
                if _PUB_LAT is not None:
                    _PUB_LAT.labels("products_for_types").observe((_t.perf_counter()-_t1))
            except Exception:
                pass
        except Exception:
            pass
        out["categories"] = [*out.get("collections", []), *out.get("product_types", [])]
        return out

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()


__all__ = ["PublicShopifyAdapter"]
