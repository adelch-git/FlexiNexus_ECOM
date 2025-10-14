from __future__ import annotations

import hashlib
import hmac
import json
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Iterable, List, Optional, Sequence

import httpx

from ..config import Settings
from ..models.products import Product
from ..utils.cache import TTLCache
from ..utils.normalizer import normalize_text
from ..utils.redis_cache import RedisCache

logger = logging.getLogger("app.paapi")

_FIXTURE_ROWS: Optional[list[dict]] = None

@dataclass
class AmazonPAAPIClient:
    settings: Settings
    _cache: TTLCache[str, List[Product]] = field(init=False)
    _price_cache: TTLCache[str, Product] = field(init=False)
    _redis: Optional[RedisCache] = None

    def __post_init__(self) -> None:
        logging.getLogger("app.paapi").warning(
            "AmazonPAAPIClient is deprecated in favor of app.adapters.amazon.AmazonAdapter; it will be removed in a future release."
        )
        self._cache = TTLCache(
            default_ttl=self.settings.paapi_cache_ttl_seconds,
            max_items=2048,
        )
        self._price_cache = TTLCache(
            default_ttl=self.settings.price_cache_ttl_seconds,
            max_items=4096,
        )

    def is_configured(self) -> bool:
        return bool(self.settings.paapi_enabled)

    def search_products(
        self,
        browse_nodes: Optional[Sequence[int]] = None,
        keywords: Optional[Sequence[str]] = None,
        page: int = 1,
        max_pages: Optional[int] = None,
        price_min: Optional[float] = None,
        price_max: Optional[float] = None,
        marketplace: Optional[str] = None,
    ) -> List[Product]:
        market = (marketplace or "FR").upper()
        if not self.is_configured():
            return self._simulate_from_fixtures(keywords, price_min, price_max, market, page)

        collected: List[Product] = []
        total_pages = max_pages or self.settings.paapi_max_pages
        for idx in range(page, page + total_pages):
            key = self._cache_key(browse_nodes, keywords, idx, price_min, price_max, market)
            cached = self._get_cached(key)
            if cached is not None:
                collected.extend(cached)
                continue
            payload = self._build_payload(
                browse_nodes=browse_nodes,
                keywords=keywords,
                page=idx,
                price_min=price_min,
                price_max=price_max,
                marketplace=market,
            )
            products = self._execute_search(payload, key, market)
            collected.extend(products)
            if not products:
                break
        return self._deduplicate(collected)

    def _execute_search(self, payload: Dict[str, object], cache_key: str, marketplace: str) -> List[Product]:
        endpoint = f"https://{self.settings.paapi_host}/paapi5/searchitems"
        headers = self._sign_headers(payload)
        timeout = self.settings.paapi_timeout_seconds
        retries = 3
        backoff = self.settings.paapi_backoff_factor

        last_error: Optional[Exception] = None
        for attempt in range(retries):
            try:
                with httpx.Client(timeout=timeout) as client:
                    response = client.post(endpoint, headers=headers, json=payload)
                if response.status_code == 429:
                    logger.warning(
                        "paapi.rate_limited",
                        attempt=attempt + 1,
                        retry_after=response.headers.get("Retry-After"),
                    )
                    time.sleep(backoff * (attempt + 1))
                    continue
                response.raise_for_status()
                data = response.json()
                items = data.get("ItemsResult", {}).get("Items", [])
                products: List[Product] = []
                for item in items:
                    mapped = self._map_product(item, marketplace)
                    if mapped is not None:
                        products.append(mapped)
                self._cache_response(cache_key, products)
                return products
            except Exception as exc:  # pragma: no cover
                last_error = exc
                logger.error("paapi.search_failed %s", exc)
                time.sleep(backoff * (attempt + 1))
        if last_error:
            logger.error("paapi.search_aborted %s", last_error)
        return []

    def _cache_response(self, key: str, products: List[Product]) -> None:
        self._cache.set(key, products, ttl=self.settings.paapi_cache_ttl_seconds)
        redis = self._redis_client()
        if redis:
            try:
                payload = json.dumps([p.model_dump() for p in products]).encode("utf-8")
                redis.set(key, payload, ttl=self.settings.paapi_cache_ttl_seconds)
            except Exception:
                logger.debug("paapi.redis_store_failed %s", key)

    def _get_cached(self, key: str) -> Optional[List[Product]]:
        redis = self._redis_client()
        if redis:
            try:
                blob = redis.get(key)
                if blob:
                    data = json.loads(blob.decode("utf-8"))
                    products = [Product(**item) for item in data]
                    self._cache.set(key, products, ttl=self.settings.paapi_cache_ttl_seconds)
                    return products
            except Exception:
                logger.debug("paapi.redis_read_failed %s", key)
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        return None

    def _redis_client(self) -> Optional[RedisCache]:
        if not self.settings.redis_enabled:
            return None
        if self._redis is None:
            try:
                self._redis = RedisCache(
                    self.settings.redis_url or "",
                    ssl=self.settings.redis_ssl,
                    default_ttl=self.settings.paapi_cache_ttl_seconds,
                )
            except Exception as exc:
                logger.warning("paapi.redis_unavailable %s", exc)
                self._redis = None
        return self._redis

    def get_items(
        self,
        asins: Sequence[str],
        marketplace: Optional[str] = None,
        force_refresh: bool = False,
    ) -> Dict[str, Product]:
        market = (marketplace or "FR").upper()
        unique: List[str] = []
        seen: set[str] = set()
        for asin in asins:
            if not asin:
                continue
            token = asin.strip()
            if not token or token in seen:
                continue
            seen.add(token)
            unique.append(token)
        if not unique:
            return {}
        results: Dict[str, Product] = {}
        pending: List[str] = []
        for asin in unique:
            if not force_refresh:
                cached = self._get_cached_price(asin, market)
                if cached:
                    results[asin] = cached
                    continue
            pending.append(asin)
        if pending:
            fetched: List[Product]
            if not self.is_configured():
                fetched = self._simulate_get_items(pending, market)
            else:
                fetched = []
                for chunk in self._chunk(pending, 10):
                    fetched.extend(self._execute_get_items(chunk, market))
            for product in fetched:
                if not getattr(product, "asin", None):
                    continue
                self._cache_price(product.asin, market, product)
                results[product.asin] = product
        return results

    def _chunk(self, items: Sequence[str], size: int) -> Iterable[Sequence[str]]:
        for index in range(0, len(items), size):
            yield items[index : index + size]

    def _price_cache_key(self, asin: str, marketplace: str) -> str:
        return f"price:{marketplace}:{asin}"

    def _get_cached_price(self, asin: str, marketplace: str) -> Optional[Product]:
        key = self._price_cache_key(asin, marketplace)
        cached = self._price_cache.get(key)
        if cached is not None:
            return cached
        redis = self._redis_client()
        if redis:
            data = redis.get_json(key)
            if data:
                try:
                    product = Product(**data)
                except Exception:
                    return None
                self._price_cache.set(key, product, ttl=self.settings.price_cache_ttl_seconds)
                return product
        return None

    def _cache_price(self, asin: str, marketplace: str, product: Product) -> None:
        key = self._price_cache_key(asin, marketplace)
        self._price_cache.set(key, product, ttl=self.settings.price_cache_ttl_seconds)
        redis = self._redis_client()
        if redis:
            try:
                redis.set_json(
                    key,
                    product.model_dump(),
                    ttl=self.settings.price_cache_ttl_seconds,
                )
            except Exception:
                logger.debug("paapi.redis_price_store_failed %s", key)

    def _execute_get_items(self, asins: Sequence[str], marketplace: str) -> List[Product]:
        if not asins:
            return []
        endpoint = f"https://{self.settings.paapi_host}/paapi5/getitems"
        payload = self._build_get_items_payload(asins, marketplace)
        headers = self._sign_headers(
            payload,
            target="com.amazon.paapi5.v1.ProductAdvertisingAPIv1.GetItems",
            path="/paapi5/getitems",
        )
        timeout = self.settings.paapi_timeout_seconds
        retries = 3
        backoff = self.settings.paapi_backoff_factor

        last_error: Optional[Exception] = None
        for attempt in range(retries):
            try:
                with httpx.Client(timeout=timeout) as client:
                    response = client.post(endpoint, headers=headers, json=payload)
                if response.status_code == 429:
                    logger.warning(
                        "paapi.getitems_rate_limited",
                        attempt=attempt + 1,
                        retry_after=response.headers.get("Retry-After"),
                    )
                    time.sleep(backoff * (attempt + 1))
                    continue
                response.raise_for_status()
                data = response.json()
                items = data.get("ItemsResult", {}).get("Items", [])
                products: List[Product] = []
                for item in items:
                    mapped = self._map_product(item, marketplace)
                    if mapped is not None:
                        products.append(mapped)
                if not products:
                    errors = data.get("Errors") or []
                    if errors:
                        logger.debug("paapi.getitems_errors %s", errors)
                return products
            except Exception as exc:  # pragma: no cover
                last_error = exc
                logger.error("paapi.getitems_failed %s", exc)
                time.sleep(backoff * (attempt + 1))
        if last_error:
            logger.error("paapi.getitems_aborted %s", last_error)
        return []

    def _build_get_items_payload(self, asins: Sequence[str], marketplace: str) -> Dict[str, object]:
        payload: Dict[str, object] = {
            "PartnerTag": self.settings.associate_tag,
            "PartnerType": self.settings.paapi_partner_type,
            "Marketplace": self._marketplace_domain(marketplace),
            "ItemIds": list(asins),
            "Resources": self._default_resources(),
        }
        return payload

    def _simulate_get_items(self, asins: Sequence[str], marketplace: str) -> List[Product]:
        records = self._load_fixture_rows()
        if not records:
            return []
        wanted = set(asins)
        results: List[Product] = []
        for row in records:
            asin = row.get("asin")
            if asin not in wanted:
                continue
            try:
                product = Product(**row)
            except Exception:
                continue
            if not product.marketplace:
                product.marketplace = marketplace
            results.append(product)
        return results

    def _load_fixture_rows(self) -> list[dict]:
        global _FIXTURE_ROWS
        if _FIXTURE_ROWS is not None:
            return _FIXTURE_ROWS
        from pathlib import Path
        import json as jsonlib

        here = Path(__file__).resolve()
        fixture = None
        for parent in list(here.parents)[:6]:
            candidate = parent / "fixtures" / "products_sample.json"
            if candidate.exists():
                fixture = candidate
                break
        if fixture is None:
            _FIXTURE_ROWS = []
            return _FIXTURE_ROWS
        try:
            _FIXTURE_ROWS = jsonlib.loads(fixture.read_text(encoding="utf-8"))
        except Exception:
            _FIXTURE_ROWS = []
        return _FIXTURE_ROWS

    def _default_resources(self) -> List[str]:
        return [
            "Images.Primary.Large",
            "Images.Primary.Medium",
            "ItemInfo.Title",
            "ItemInfo.Features",
            "ItemInfo.Classifications",
            "ItemInfo.ByLineInfo",
            "Offers.Listings.Price",
            "Offers.Listings.DeliveryInfo.IsPrimeEligible",
            "Offers.Listings.DeliveryInfo.IsFreeShippingEligible",
            "Offers.Listings.ReturnPolicy.IsFreeReturnsEligible",
            "Offers.Listings.Availability.Type",
            "CustomerReviews.Count",
            "CustomerReviews.StarRating",
            "BrowseNodeInfo.BrowseNodes.DisplayName",
            "BrowseNodeInfo.BrowseNodes.Ancestor",
            "BrowseNodeInfo.BrowseNodes.Id",
        ]

    def _build_payload(
        self,
        browse_nodes: Optional[Sequence[int]],
        keywords: Optional[Sequence[str]],
        page: int,
        price_min: Optional[float],
        price_max: Optional[float],
        marketplace: str,
    ) -> Dict[str, object]:
        keyword_str = " ".join(k for k in (keywords or []) if k)
        payload: Dict[str, object] = {
            "PartnerTag": self.settings.associate_tag,
            "PartnerType": self.settings.paapi_partner_type,
            "Marketplace": self._marketplace_domain(marketplace),
            "SearchIndex": "All",
            "ItemPage": page,
            "Resources": self._default_resources(),
        }
        if keyword_str:
            payload["Keywords"] = keyword_str
        if browse_nodes:
            payload["BrowseNodeIds"] = [str(bn) for bn in browse_nodes]
        if price_min is not None:
            payload["MinPrice"] = int(price_min * 100)
        if price_max is not None:
            payload["MaxPrice"] = int(price_max * 100)
        return payload

    def _map_product(self, item: Dict[str, object], marketplace: str) -> Optional[Product]:
        try:
            asin = item.get("ASIN")
            title = (item.get("ItemInfo", {}).get("Title", {}) or {}).get("DisplayValue")
            if not asin or not title:
                return None
            detail_url = item.get("DetailPageURL")
            images = item.get("Images", {}).get("Primary", {})
            image_url = (
                (images.get("Large") or {}).get("URL")
                or (images.get("Medium") or {}).get("URL")
            )
            offers = (item.get("Offers", {}) or {}).get("Listings", [])
            price = None
            currency = None
            is_prime = None
            free_returns = None
            availability = None
            if offers:
                offer = offers[0]
                price_info = offer.get("Price") or {}
                amount = price_info.get("Amount")
                currency = price_info.get("Currency")
                if amount is not None:
                    price = float(amount)
                delivery = offer.get("DeliveryInfo") or {}
                is_prime = delivery.get("IsPrimeEligible")
                free_shipping = delivery.get("IsFreeShippingEligible")
                returns = offer.get("ReturnPolicy") or {}
                free_returns = returns.get("IsFreeReturnsEligible")
                availability = (offer.get("Availability") or {}).get("Type")
                if free_shipping and free_returns is None:
                    free_returns = free_shipping
            reviews = item.get("CustomerReviews", {})
            rating = reviews.get("StarRating")
            review_count = reviews.get("Count")
            browse_nodes = item.get("BrowseNodeInfo", {}).get("BrowseNodes", [])
            categories = [bn.get("DisplayName") for bn in browse_nodes if bn.get("DisplayName")]
            browse_ids: List[int] = []
            for bn in browse_nodes:
                identifier = bn.get("Id")
                if identifier is None:
                    continue
                try:
                    browse_ids.append(int(identifier))
                except (TypeError, ValueError):
                    continue
            if detail_url and self.settings.associate_tag and "tag=" not in detail_url:
                separator = "&" if "?" in detail_url else "?"
                detail_url = f"{detail_url}{separator}tag={self.settings.associate_tag}"
            brand = (
                item.get("ItemInfo", {})
                .get("ByLineInfo", {})
                .get("Brand", {})
                .get("DisplayValue")
            )
            features = item.get("ItemInfo", {}).get("Features", {}).get("DisplayValues", [])
            return Product(
                asin=asin,
                title=title,
                url=detail_url,
                price=price,
                currency=currency,
                image=image_url,
                rating=float(rating) if rating is not None else None,
                reviews_count=int(review_count) if review_count is not None else None,
                availability=availability,
                is_prime=bool(is_prime) if is_prime is not None else None,
                free_returns=bool(free_returns) if free_returns is not None else None,
                categories=categories,
                browse_node_ids=browse_ids,
                features=list(features) if isinstance(features, list) else [],
                marketplace=marketplace,
                brand=brand,
            )
        except Exception as exc:  # pragma: no cover
            logger.debug("paapi.map_failed %s", exc)
            return None

    def _cache_key(
        self,
        browse_nodes: Optional[Sequence[int]],
        keywords: Optional[Sequence[str]],
        page: int,
        price_min: Optional[float],
        price_max: Optional[float],
        marketplace: str,
    ) -> str:
        kw = "|".join(sorted(k for k in (keywords or []) if k))
        bn = ",".join(str(b) for b in sorted(browse_nodes or []))
        return "::".join([
            bn,
            kw,
            str(page),
            str(price_min) if price_min is not None else "",
            str(price_max) if price_max is not None else "",
            marketplace,
        ])

    def _sign_headers(
        self,
        payload: Dict[str, object],
        *,
        target: str = "com.amazon.paapi5.v1.ProductAdvertisingAPIv1.SearchItems",
        path: str = "/paapi5/searchitems",
    ) -> Dict[str, str]:
        host = self.settings.paapi_host
        region = self.settings.paapi_region
        service = "ProductAdvertisingAPI"
        content_type = "application/json; charset=utf-8"
        amz_date = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        datestamp = amz_date[:8]
        canonical_uri = path
        payload_json = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
        payload_hash = hashlib.sha256(payload_json.encode("utf-8")).hexdigest()
        canonical_headers = (
            f"content-type:{content_type}\n"
            f"host:{host}\n"
            f"x-amz-date:{amz_date}\n"
            f"x-amz-target:{target}\n"
        )
        signed_headers = "content-type;host;x-amz-date;x-amz-target"
        canonical_request = (
            "POST\n"
            + canonical_uri
            + "\n\n"
            + canonical_headers
            + "\n"
            + signed_headers
            + "\n"
            + payload_hash
        )
        algorithm = "AWS4-HMAC-SHA256"
        credential_scope = f"{datestamp}/{region}/{service}/aws4_request"
        string_to_sign = (
            f"{algorithm}\n{amz_date}\n{credential_scope}\n"
            + hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()
        )
        signing_key = self._signing_key(datestamp, region, service)
        signature = hmac.new(signing_key, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
        authorization_header = (
            f"{algorithm} Credential={self.settings.paapi_access_key}/{credential_scope}, "
            f"SignedHeaders={signed_headers}, Signature={signature}"
        )
        return {
            "Content-Type": content_type,
            "Host": host,
            "X-Amz-Date": amz_date,
            "X-Amz-Target": target,
            "Authorization": authorization_header,
        }

    def _signing_key(self, datestamp: str, region: str, service: str) -> bytes:
        secret = self.settings.paapi_secret or ""
        key = ("AWS4" + secret).encode("utf-8")
        k_date = hmac.new(key, datestamp.encode("utf-8"), hashlib.sha256).digest()
        k_region = hmac.new(k_date, region.encode("utf-8"), hashlib.sha256).digest()
        k_service = hmac.new(k_region, service.encode("utf-8"), hashlib.sha256).digest()
        return hmac.new(k_service, b"aws4_request", hashlib.sha256).digest()

    def _marketplace_domain(self, marketplace: str) -> str:
        mapping = {
            "US": "www.amazon.com",
            "FR": "www.amazon.fr",
            "DE": "www.amazon.de",
            "IT": "www.amazon.it",
            "ES": "www.amazon.es",
            "UK": "www.amazon.co.uk",
            "CA": "www.amazon.ca",
            "JP": "www.amazon.co.jp",
        }
        return mapping.get(marketplace.upper(), "www.amazon.fr")

    def _deduplicate(self, products: Iterable[Product]) -> List[Product]:
        seen: Dict[str, Product] = {}
        for product in products:
            if product.asin not in seen:
                seen[product.asin] = product
        return list(seen.values())

    def _simulate_from_fixtures(
        self,
        keywords: Optional[Sequence[str]],
        min_price: Optional[float],
        max_price: Optional[float],
        marketplace: str,
        page: int,
    ) -> List[Product]:
        records = self._load_fixture_rows()
        if not records:
            return []
        tokens = {normalize_text(k) for k in (keywords or []) if k}
        results: List[Product] = []
        for row in records:
            try:
                product = Product(**row)
            except Exception:
                continue
            if tokens:
                blob = normalize_text(" ".join(product.categories + product.features + [product.title]))
                if not any(tok in blob for tok in tokens):
                    continue
            if min_price is not None and (product.price or 0) < min_price:
                continue
            if max_price is not None and (product.price or 0) > max_price:
                continue
            results.append(product)
        start = (page - 1) * 10
        end = start + 10
        return results[start:end]

    def build_affiliate_url(self, asin: str, marketplace: Optional[str]) -> Optional[str]:
        if not asin or not self.settings.associate_tag:
            return None
        domain = self._marketplace_domain(marketplace or "FR")
        return f"https://{domain}/dp/{asin}/?tag={self.settings.associate_tag}"


__all__ = ["AmazonPAAPIClient"]
