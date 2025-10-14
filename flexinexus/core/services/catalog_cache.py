
from __future__ import annotations

import logging
from typing import Iterable, List, Sequence

from pydantic import ValidationError

from ..config import Settings
from ..models.products import Product
from ..utils.cache import TTLCache
from ..utils.redis_cache import RedisCache

log = logging.getLogger("app.catalog_cache")


class CatalogCache:
    """Hybrid (Redis + in-process) cache for catalogue candidates and products."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.platform = settings.catalog_platform
        self.redis: RedisCache | None = None
        self._memory_categories: TTLCache[str, List[str]] = TTLCache(
            default_ttl=settings.category_cache_ttl_seconds,
            max_items=256,
        )
        self._memory_products: TTLCache[str, dict] = TTLCache(
            default_ttl=settings.product_cache_ttl_seconds,
            max_items=4096,
        )
        if settings.redis_enabled:
            try:
                self.redis = RedisCache(
                    settings.redis_url or "",
                    ssl=settings.redis_ssl,
                    default_ttl=settings.product_cache_ttl_seconds,
                )
                # If Redis is not available, fall back to memory-only to avoid hard failures in tests
                if not self.redis.available():
                    self.redis = None
            except Exception as exc:  # pragma: no cover - redis optional
                log.warning("catalog_cache.redis_unavailable %s", exc)
                self.redis = None

    # -- key helpers -------------------------------------------------------

    def _cat_key(self, platform: str, concept: str) -> str:
        return f"cat:{platform}:{concept}"

    def _prod_key(self, platform: str, asin: str) -> str:
        return f"prod:{platform}:{asin}"

    # -- public API --------------------------------------------------------

    def store_products(
        self,
        platform: str,
        concept: str,
        products: Sequence[Product],
        *,
        category_ttl: int | None = None,
        product_ttl: int | None = None,
    ) -> int:
        if not products:
            return 0
        limit = min(len(products), self.settings.preheat_top_n)
        products = products[:limit]
        cat_key = self._cat_key(platform, concept)
        product_ttl = product_ttl or self.settings.product_cache_ttl_seconds
        category_ttl = category_ttl or self.settings.category_cache_ttl_seconds

        identifiers: list[str] = []
        for product in products:
            if not product.asin:
                continue
            identifiers.append(product.asin)
            payload = product.model_dump()
            self._memory_products.set(
                self._prod_key(platform, product.asin),
                payload,
                ttl=product_ttl,
            )
            if self.redis:
                self.redis.set_json(
                    self._prod_key(platform, product.asin),
                    payload,
                    ttl=product_ttl,
                )

        if identifiers:
            self._memory_categories.set(cat_key, identifiers, ttl=category_ttl)
            if self.redis:
                try:
                    pipe = self.redis.pipeline()
                    pipe.delete(cat_key)
                    pipe.sadd(cat_key, *identifiers)
                    pipe.expire(cat_key, category_ttl)
                    pipe.execute()
                except Exception:
                    # Redis down - continue with memory cache only
                    pass

        return len(identifiers)

    def get_products(
        self,
        platform: str,
        concepts: Iterable[str],
        *,
        limit: int | None = None,
    ) -> List[Product]:
        seen: set[str] = set()
        results: List[Product] = []
        target = limit or self.settings.preheat_top_n

        for concept in concepts:
            if limit is not None and len(results) >= limit:
                break
            for product in self._fetch_for_concept(platform, concept):
                if product.asin and product.asin in seen:
                    continue
                results.append(product)
                if product.asin:
                    seen.add(product.asin)
                if len(results) >= target:
                    return results
        return results

    # -- internal helpers --------------------------------------------------

    def _fetch_for_concept(self, platform: str, concept: str) -> List[Product]:
        asin_list: List[str] = []
        cat_key = self._cat_key(platform, concept)

        cached = self._memory_categories.get(cat_key)
        if cached:
            asin_list.extend(cached)

        if self.redis:
            redis_members = sorted(self.redis.smembers(cat_key))
            for member in redis_members:
                if member not in asin_list:
                    asin_list.append(member)

        products: List[Product] = []
        for asin in asin_list:
            data = None
            if self.redis:
                data = self.redis.get_json(self._prod_key(platform, asin))
            if data is None:
                data = self._memory_products.get(self._prod_key(platform, asin))
            if not data:
                continue
            try:
                products.append(Product(**data))
            except ValidationError:
                continue
        return products


__all__ = ["CatalogCache"]
