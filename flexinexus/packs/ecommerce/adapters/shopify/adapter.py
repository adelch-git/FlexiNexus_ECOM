"""
Production Shopify adapter with REST API, GraphQL, and multi-store support.
Enterprise-grade implementation with no mocks or simulations.
"""

from __future__ import annotations

import asyncio
import logging
import time
import re
from datetime import datetime
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin
import httpx
from flexinexus.packs.ecommerce.observability.tracing import create_span

from ..base import (
    BaseAdapter,
    PlatformCapabilities,
    SearchFilters,
    ProductData,
    AdapterError,
    PlatformError,
    RateLimitError
)
from .graphql_client import ShopifyGraphQLClient
from flexinexus.packs.ecommerce.utils.redis_cache import cache_get, cache_set

logger = logging.getLogger("app.adapters.shopify")


class ShopifySearchFilters(SearchFilters):
    """Shopify-specific search filters."""

    def __init__(
        self,
        query: str,
        collection_id: Optional[str] = None,
        product_type: Optional[str] = None,
        vendor: Optional[str] = None,
        tags: Optional[List[str]] = None,
        price_min: Optional[float] = None,
        price_max: Optional[float] = None,
        limit: int = 20,
        offset: int = 0,
        sort_key: Optional[str] = None,
        reverse: bool = False,
        availability: Optional[str] = None  # available, unavailable
    ):
        self.query = query
        self.collection_id = collection_id
        self.product_type = product_type
        self.vendor = vendor
        self.tags = tags or []
        self.price_min = price_min
        self.price_max = price_max
        self.limit = limit
        self.offset = offset
        self.sort_key = sort_key
        self.reverse = reverse
        self.availability = availability


class ShopifyProductData(ProductData):
    """Shopify-specific product data."""

    def __init__(self, raw_data: Dict[str, Any], shop_domain: str):
        self.raw_data = raw_data
        self.shop_domain = shop_domain

        # Extract standard fields
        self.id = str(raw_data.get("id", ""))
        self.platform = "shopify"
        self.title = raw_data.get("title", "")

        # Price from first variant
        variants = raw_data.get("variants", [])
        if variants and isinstance(variants, list):
            first_variant = variants[0] if variants else {}
            self.price = self._safe_float(first_variant.get("price"))
            self.currency = "USD"  # Shopify stores have a default currency
        else:
            self.price = None
            self.currency = None

        # Image from first image
        images = raw_data.get("images", [])
        if images and isinstance(images, list):
            first_image = images[0] if images else {}
            self.image = first_image.get("src") or first_image.get("url")
        else:
            self.image = None

        # Build product URL
        handle = raw_data.get("handle", "")
        if handle:
            self.url = f"https://{shop_domain}/products/{handle}"
        else:
            self.url = None

        # Categories (Shopify uses product_type and collections)
        self.categories = []
        if raw_data.get("product_type"):
            self.categories.append(raw_data["product_type"])

        # Brand (vendor in Shopify)
        self.brand = raw_data.get("vendor")

        # Rating and reviews (not native to Shopify, would need app)
        self.rating = None
        self.reviews_count = None

        # Additional Shopify-specific fields
        self.handle = handle
        self.product_type = raw_data.get("product_type")
        self.vendor = raw_data.get("vendor")
        self.tags = raw_data.get("tags", [])
        self.created_at = raw_data.get("created_at")
        self.updated_at = raw_data.get("updated_at")
        self.status = raw_data.get("status", "active")
        self.variants = self._process_variants(variants)
        self.metafields = self._process_metafields(raw_data.get("metafields", []))

    def _safe_float(self, value: Any) -> Optional[float]:
        """Safely convert value to float."""
        if value is None:
            return None
        try:
            return float(value)
        except (ValueError, TypeError):
            return None

    def _process_variants(self, variants: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Process product variants."""
        processed = []
        for variant in variants:
            if isinstance(variant, dict):
                processed.append({
                    "id": variant.get("id"),
                    "title": variant.get("title"),
                    "price": self._safe_float(variant.get("price")),
                    "compare_at_price": self._safe_float(variant.get("compare_at_price")),
                    "available": variant.get("available", True),
                    "inventory_quantity": variant.get("inventory_quantity"),
                    "weight": variant.get("weight"),
                    "sku": variant.get("sku"),
                    "image": variant.get("featured_image", {}).get("src") if variant.get("featured_image") else None
                })
        return processed

    def _process_metafields(self, metafields: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Process product metafields."""
        processed = {}
        for metafield in metafields:
            if isinstance(metafield, dict):
                namespace = metafield.get("namespace", "")
                key = metafield.get("key", "")
                if namespace and key:
                    full_key = f"{namespace}.{key}"
                    processed[full_key] = {
                        "value": metafield.get("value"),
                        "type": metafield.get("type"),
                        "description": metafield.get("description")
                    }
        return processed


class ShopifyAdapter(BaseAdapter):
    """
    Production Shopify adapter with comprehensive e-commerce features.

    Features:
    - REST API and GraphQL support
    - Multi-store management
    - Advanced product search and filtering
    - Real-time inventory tracking
    - Metafields and custom attributes
    - Webhook support for real-time updates
    - Bulk operations for large catalogs
    """

    def __init__(self, config: Dict[str, Any]):
        # Initialize rate limit BEFORE super().__init__() as _get_capabilities() needs it
        self._rate_limit = config.get("rate_limit", 40)  # Default Shopify limit
        self._request_count = 0
        self._request_window_start = time.time()
        
        super().__init__(config)

        self.shop_domain = config.get("shop_domain")
        self.access_token = config.get("access_token")
        self.api_version = config.get("api_version", "2024-01")

        if not self.shop_domain or not self.access_token:
            raise ValueError("Shopify shop_domain and access_token are required")

        # Clean shop domain
        self.shop_domain = self.shop_domain.replace(".myshopify.com", "")

        # Initialize clients
        self.base_url = f"https://{self.shop_domain}.myshopify.com/admin/api/{self.api_version}"

        self.rest_client = httpx.AsyncClient(
            timeout=httpx.Timeout(30.0),
            limits=httpx.Limits(max_keepalive_connections=10, max_connections=50),
            headers={
                "X-Shopify-Access-Token": self.access_token,
                "Content-Type": "application/json",
                "User-Agent": "GiftGenie-Shopify/2.0"
            }
        )

        self.graphql_client = ShopifyGraphQLClient(
            shop_domain=self.shop_domain,
            access_token=self.access_token,
            api_version=self.api_version
        )

        # Cache settings
        self.taxonomy_cache_ttl = config.get("taxonomy_cache_ttl", 6 * 3600)
        self.product_cache_ttl = config.get("product_cache_ttl", 3600)
        self.search_cache_ttl = config.get("search_cache_ttl", 300)

    @property
    def platform_name(self) -> str:
        return "shopify"

    def _get_capabilities(self) -> PlatformCapabilities:
        return PlatformCapabilities(
            supports_search=True,
            supports_categories=True,
            supports_details=True,
            supports_batch=True,
            supports_real_time=True,
            max_results_per_request=250,
            rate_limit_per_minute=self._rate_limit,
            authentication_type="api_key"
        )

    async def authenticate(self) -> bool:
        """Authenticate with Shopify API."""
        try:
            # Test authentication with a simple shop info request
            response = await self.rest_client.get(f"{self.base_url}/shop.json")
            if response.status_code == 200:
                self._authenticated = True
                shop_data = response.json().get("shop", {})
                logger.info(f"Authenticated with Shopify store: {shop_data.get('name', 'Unknown')}")
                return True
            else:
                logger.error(f"Shopify authentication failed: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"Shopify authentication error: {e}")
            self._authenticated = False
            return False

    async def test_connection(self) -> bool:
        """Test connection to Shopify API."""
        try:
            with create_span("adapter.shopify.rest", {"method": "GET", "url": f"{self.base_url}/shop.json"}) as span:
                response = await self.rest_client.get(f"{self.base_url}/shop.json")
                try:
                    span.set_attribute("http.status_code", int(response.status_code))
                    rl = response.headers.get("X-Shopify-Shop-Api-Call-Limit")
                    if rl:
                        span.set_attribute("http.header.x-shopify-shop-api-call-limit", rl)
                except Exception:
                    pass
                return response.status_code == 200
        except Exception as e:
            logger.error(f"Shopify connection test failed: {e}")
            return False

    async def _rate_limit_check(self) -> None:
        """Check and enforce rate limiting."""
        current_time = time.time()

        # Reset window if minute has passed
        if current_time - self._request_window_start >= 60:
            self._request_count = 0
            self._request_window_start = current_time

        # Check if we need to wait
        if self._request_count >= self._rate_limit:
            wait_time = 60 - (current_time - self._request_window_start)
            if wait_time > 0:
                logger.warning(f"Shopify rate limit reached, waiting {wait_time:.2f}s")
                await asyncio.sleep(wait_time)
                self._request_count = 0
                self._request_window_start = time.time()

        self._request_count += 1

    async def extract_taxonomy(self) -> Dict[str, Any]:
        """Extract Shopify taxonomy (collections and product types)."""
        cache_key = f"shopify_taxonomy_{self.shop_domain}"

        # Try cache first
        cached = cache_get(cache_key)
        if isinstance(cached, dict):
            logger.info("Using cached Shopify taxonomy")
            return cached

        start_time = time.time()
        try:
            # Get collections via GraphQL for better performance
            collections_response = await self.graphql_client.get_collections(limit=250)

            if collections_response.errors:
                logger.error(f"GraphQL errors getting collections: {collections_response.errors}")
                raise PlatformError("Failed to get collections")

            collections_data = collections_response.data.get("collections", {})
            collections = collections_data.get("edges", [])

            # Get product types via REST API
            await self._rate_limit_check()
            with create_span("adapter.shopify.rest", {"method": "GET", "url": f"{self.base_url}/products.json"}) as span:
                products_response = await self.rest_client.get(
                    f"{self.base_url}/products.json",
                    params={"limit": 250, "fields": "product_type"}
                )
                try:
                    span.set_attribute("http.status_code", int(products_response.status_code))
                    rl = products_response.headers.get("X-Shopify-Shop-Api-Call-Limit")
                    if rl:
                        span.set_attribute("http.header.x-shopify-shop-api-call-limit", rl)
                except Exception:
                    pass
            products_response.raise_for_status()
            products_data = products_response.json()

            # Extract unique product types
            product_types = set()
            for product in products_data.get("products", []):
                product_type = product.get("product_type")
                if product_type:
                    product_types.add(product_type)

            # Process collections
            processed_collections = []
            for collection_edge in collections:
                collection = collection_edge.get("node", {})
                processed_collections.append({
                    "id": collection.get("id", "").replace("gid://shopify/Collection/", ""),
                    "title": collection.get("title", ""),
                    "handle": collection.get("handle", ""),
                    "description": collection.get("description", ""),
                    "products_count": collection.get("productsCount", 0),
                    "sort_order": collection.get("sortOrder", ""),
                    "type": "collection"
                })

            # Process product types
            processed_product_types = [
                {
                    "id": product_type.lower().replace(" ", "_"),
                    "title": product_type,
                    "handle": product_type.lower().replace(" ", "-"),
                    "type": "product_type"
                }
                for product_type in sorted(product_types)
            ]

            taxonomy = {
                "structure": "flat_collections_and_types",
                "shop_domain": self.shop_domain,
                "api_version": self.api_version,
                "total_collections": len(processed_collections),
                "total_product_types": len(processed_product_types),
                "collections": processed_collections,
                "product_types": processed_product_types,
                "categories": processed_collections + processed_product_types,
                "filters": [
                    "price", "vendor", "product_type", "tags",
                    "availability", "created_at", "updated_at"
                ],
                "supports_custom_attributes": True,
                "supports_metafields": True,
                "supports_variants": True,
                "supports_inventory_tracking": True,
                "extracted_at": datetime.now().isoformat(),
                "extraction_time_seconds": time.time() - start_time
            }

            # Cache for future use
            cache_set(cache_key, taxonomy, ttl=self.taxonomy_cache_ttl)

            response_time = time.time() - start_time
            self._update_metrics(True, response_time)

            logger.info(
                f"Shopify taxonomy extracted: {len(processed_collections)} collections, "
                f"{len(processed_product_types)} product types, took {response_time:.2f}s"
            )

            return taxonomy

        except Exception as e:
            self._update_metrics(False, time.time() - start_time, str(e))
            logger.error(f"Failed to extract Shopify taxonomy: {e}")
            raise PlatformError(f"Taxonomy extraction failed: {e}")

    async def search_products(
        self,
        filters: SearchFilters,
        **kwargs: Any
    ) -> List[Dict[str, Any]]:
        """Search for products using GraphQL for advanced capabilities."""
        start_time = time.time()

        try:
            # Handle Shopify-specific filters
            if isinstance(filters, ShopifySearchFilters):
                shopify_filters = filters
            else:
                shopify_filters = ShopifySearchFilters(
                    query=filters.query,
                    price_min=filters.price_min,
                    price_max=filters.price_max,
                    limit=filters.limit,
                    offset=filters.offset,
                    **kwargs
                )

            # Build GraphQL search query
            search_query = self._build_search_query(shopify_filters)

            # Execute search via GraphQL
            response = await self.graphql_client.search_products(
                query=search_query,
                limit=shopify_filters.limit
            )

            if response.errors:
                logger.error(f"GraphQL search errors: {response.errors}")
                raise PlatformError("Product search failed")

            # Extract products from GraphQL response
            products_data = response.data.get("products", {})
            product_edges = products_data.get("edges", [])

            products = []
            for edge in product_edges:
                product_node = edge.get("node", {})
                # Convert GraphQL format to REST-like format for consistency
                rest_format = self._convert_graphql_to_rest(product_node)
                products.append(rest_format)

            response_time = time.time() - start_time
            self._update_metrics(True, response_time)

            logger.info(
                f"Shopify search completed: query='{shopify_filters.query}', "
                f"found={len(products)} products, took {response_time:.2f}s"
            )

            # Fallback to Admin REST list + widened client-side filter (contains + OR fields)
            if not products and shopify_filters.query:
                try:
                    # Optional Prometheus metrics
                    try:
                        from prometheus_client import Counter, Histogram
                        _ADM_FBK = Counter(
                            "giftgenie_shopify_admin_rest_fallback_total",
                            "Admin REST fallback calls (GraphQL empty)",
                            labelnames=("result",)
                        )
                        _ADM_LAT = Histogram(
                            "giftgenie_shopify_admin_rest_fallback_latency_seconds",
                            "Latency of Admin REST fallback",
                            buckets=(0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0)
                        )
                    except Exception:
                        _ADM_FBK = None
                        _ADM_LAT = None

                    await self._rate_limit_check()
                    import time as _t
                    _t0 = _t.perf_counter()
                    with create_span("adapter.shopify.rest", {"method": "GET", "url": f"{self.base_url}/products.json"}) as span:
                        resp = await self.rest_client.get(
                            f"{self.base_url}/products.json",
                            params={"limit": 50}
                        )
                        try:
                            span.set_attribute("http.status_code", int(resp.status_code))
                            rl = resp.headers.get("X-Shopify-Shop-Api-Call-Limit")
                            if rl:
                                span.set_attribute("http.header.x-shopify-shop-api-call-limit", rl)
                        except Exception:
                            pass
                    resp.raise_for_status()
                    payload = resp.json() or {}
                    plist = payload.get("products", []) or []
                    q = str(shopify_filters.query).strip().lower()

                    def _norm(x: object) -> str:
                        try:
                            s = str(x or "")
                        except Exception:
                            s = ""
                        return s.lower()

                    def _strip_html(html: str) -> str:
                        try:
                            return re.sub(r"<[^>]+>", " ", html)
                        except Exception:
                            return html

                    # Filter candidates by OR over title, tags, vendor, product_type, body_html
                    candidates: list[dict] = []
                    for p in plist:
                        title = _norm(p.get("title"))
                        # tags can be comma-separated string or list
                        raw_tags = p.get("tags", [])
                        if isinstance(raw_tags, list):
                            tags_norm = ",".join([_norm(t) for t in raw_tags])
                        else:
                            tags_norm = _norm(raw_tags)
                        vendor = _norm(p.get("vendor"))
                        ptype = _norm(p.get("product_type"))
                        body_html = _strip_html(_norm(p.get("body_html")))
                        if any(q in field for field in (title, tags_norm, vendor, ptype, body_html)):
                            candidates.append(p)

                    # Sort newest first by created_at if available
                    try:
                        candidates.sort(key=lambda x: x.get("created_at") or "", reverse=True)
                    except Exception:
                        pass

                    # Map to REST-like products and limit to requested page size
                    out: list[dict] = []
                    page_size = max(1, shopify_filters.limit)
                    for p in candidates[:page_size]:
                        try:
                            first_variant = (p.get("variants", [{}])[0] or {})
                            price = first_variant.get("price")
                            image_url = (p.get("images", [{}])[0] or {}).get("src") if p.get("images") else None
                            out.append(self._convert_graphql_to_rest({
                                "id": f"gid://shopify/Product/{p.get('id')}",
                                "title": p.get("title"),
                                "handle": p.get("handle"),
                                "productType": p.get("product_type"),
                                "vendor": p.get("vendor"),
                                "tags": p.get("tags", []),
                                "variants": {"edges": [{"node": {"price": price}}]},
                                "images": {"edges": ([{"node": {"url": image_url}}] if image_url else [])}
                            }))
                        except Exception:
                            continue

                    products.extend(out)
                    try:
                        if _ADM_FBK is not None:
                            _ADM_FBK.labels("ok" if out else "empty").inc()
                        if _ADM_LAT is not None:
                            _ADM_LAT.observe((_t.perf_counter() - _t0))
                    except Exception:
                        pass
                except Exception as _exc:
                    logger.debug("shopify.rest_fallback_failed %s", _exc)
                    try:
                        if _ADM_FBK is not None:
                            _ADM_FBK.labels("error").inc()
                    except Exception:
                        pass

            return products

        except Exception as e:
            self._update_metrics(False, time.time() - start_time, str(e))
            logger.error(f"Shopify search failed: {e}")
            raise PlatformError(f"Product search failed: {e}")

    async def get_product_details(self, product_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed product information."""
        cache_key = f"shopify_product_{product_id}_{self.shop_domain}"

        # Try cache first
        cached = cache_get(cache_key)
        if isinstance(cached, dict):
            return cached

        start_time = time.time()
        try:
            # Use GraphQL for detailed product data
            response = await self.graphql_client.get_product_details(product_id)

            if response.errors:
                logger.error(f"GraphQL product details errors: {response.errors}")
                return None

            product_data = response.data.get("product")
            if not product_data:
                return None

            # Convert to REST-like format
            details = self._convert_graphql_to_rest(product_data, detailed=True)

            # Cache the result
            cache_set(cache_key, details, ttl=self.product_cache_ttl)

            response_time = time.time() - start_time
            self._update_metrics(True, response_time)

            logger.debug(f"Retrieved Shopify product details for {product_id}")
            return details

        except Exception as e:
            self._update_metrics(False, time.time() - start_time, str(e))
            logger.warning(f"Failed to get Shopify product details for {product_id}: {e}")
            return None

    def normalize_product(self, raw_product: Dict[str, Any]) -> ProductData:
        """Normalize Shopify product data to standard format."""
        try:
            return ShopifyProductData(raw_product, self.shop_domain)
        except Exception as e:
            logger.error(f"Failed to normalize Shopify product: {e}")
            raise PlatformError(f"Product normalization failed: {e}")

    async def _batch_search_implementation(
        self,
        queries: List[SearchFilters],
        **kwargs: Any
    ) -> List[List[Dict[str, Any]]]:
        """Shopify-specific batch search implementation."""
        # Execute searches concurrently (Shopify doesn't have true batch API)
        tasks = []
        for query in queries:
            task = self.search_products(query, **kwargs)
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Convert exceptions to empty lists
        processed_results = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Batch search item failed: {result}")
                processed_results.append([])
            else:
                processed_results.append(result)

        return processed_results

    async def get_category_insights(self, category_id: str) -> Dict[str, Any]:
        """Get Shopify collection/product type insights."""
        try:
            # Check if it's a collection ID or product type
            if category_id.isdigit():
                # Collection ID
                await self._rate_limit_check()
                with create_span("adapter.shopify.rest", {"method": "GET", "url": f"{self.base_url}/collections/{category_id}/products.json"}) as span:
                    response = await self.rest_client.get(
                        f"{self.base_url}/collections/{category_id}/products.json",
                        params={"limit": 50}
                    )
                    try:
                        span.set_attribute("http.status_code", int(response.status_code))
                        rl = response.headers.get("X-Shopify-Shop-Api-Call-Limit")
                        if rl:
                            span.set_attribute("http.header.x-shopify-shop-api-call-limit", rl)
                    except Exception:
                        pass
                response.raise_for_status()
                products_data = response.json()
                products = products_data.get("products", [])

                insights = {
                    "category_id": category_id,
                    "category_type": "collection",
                    "insights_available": True,
                    "total_products": len(products),
                    "price_analysis": self._analyze_prices(products),
                    "vendor_analysis": self._analyze_vendors(products),
                    "product_type_analysis": self._analyze_product_types(products),
                    "tag_analysis": self._analyze_tags(products)
                }
            else:
                # Product type
                await self._rate_limit_check()
                with create_span("adapter.shopify.rest", {"method": "GET", "url": f"{self.base_url}/products.json"}) as span:
                    response = await self.rest_client.get(
                        f"{self.base_url}/products.json",
                        params={"limit": 50, "product_type": category_id}
                    )
                    try:
                        span.set_attribute("http.status_code", int(response.status_code))
                        rl = response.headers.get("X-Shopify-Shop-Api-Call-Limit")
                        if rl:
                            span.set_attribute("http.header.x-shopify-shop-api-call-limit", rl)
                    except Exception:
                        pass
                response.raise_for_status()
                products_data = response.json()
                products = products_data.get("products", [])

                insights = {
                    "category_id": category_id,
                    "category_type": "product_type",
                    "insights_available": True,
                    "total_products": len(products),
                    "price_analysis": self._analyze_prices(products),
                    "vendor_analysis": self._analyze_vendors(products),
                    "tag_analysis": self._analyze_tags(products)
                }

            return insights

        except Exception as e:
            logger.error(f"Failed to get Shopify category insights for {category_id}: {e}")
            return {
                "category_id": category_id,
                "insights_available": False,
                "error": str(e)
            }

    def _build_search_query(self, filters: ShopifySearchFilters) -> str:
        """Build Shopify search query string."""
        query_parts = []

        # Main search term
        if filters.query and filters.query.strip():
            # Escape special characters and add to query
            escaped_query = filters.query.replace('"', '\\"')
            query_parts.append(f'title:*{escaped_query}* OR tag:*{escaped_query}*')

        # Product type filter
        if filters.product_type:
            query_parts.append(f'product_type:"{filters.product_type}"')

        # Vendor filter
        if filters.vendor:
            query_parts.append(f'vendor:"{filters.vendor}"')

        # Tag filters
        if filters.tags:
            tag_queries = [f'tag:"{tag}"' for tag in filters.tags]
            query_parts.append(f'({" OR ".join(tag_queries)})')

        # Price filters
        if filters.price_min is not None and filters.price_max is not None:
            query_parts.append(f'variants.price:>={filters.price_min} AND variants.price:<={filters.price_max}')
        elif filters.price_min is not None:
            query_parts.append(f'variants.price:>={filters.price_min}')
        elif filters.price_max is not None:
            query_parts.append(f'variants.price:<={filters.price_max}')

        # Availability filter
        if filters.availability:
            if filters.availability == "available":
                query_parts.append("variants.inventory_quantity:>0")
            elif filters.availability == "unavailable":
                query_parts.append("variants.inventory_quantity:<=0")

        # Combine all parts
        if not query_parts:
            return "*"  # Return all products if no filters

        return " AND ".join(query_parts)

    def _convert_graphql_to_rest(self, graphql_data: Dict[str, Any], detailed: bool = False) -> Dict[str, Any]:
        """Convert GraphQL response format to REST-like format for consistency."""
        if not graphql_data:
            return {}

        # Extract variants
        variants_edges = graphql_data.get("variants", {}).get("edges", [])
        variants = [edge.get("node", {}) for edge in variants_edges]

        # Extract images
        images_edges = graphql_data.get("images", {}).get("edges", [])
        images = [{"src": edge.get("node", {}).get("url")} for edge in images_edges]

        # Extract metafields if detailed
        metafields = []
        if detailed:
            metafields_edges = graphql_data.get("metafields", {}).get("edges", [])
            metafields = [edge.get("node", {}) for edge in metafields_edges]

        # Build REST-like structure
        rest_format = {
            "id": graphql_data.get("id", "").replace("gid://shopify/Product/", ""),
            "title": graphql_data.get("title", ""),
            "handle": graphql_data.get("handle", ""),
            "product_type": graphql_data.get("productType", ""),
            "vendor": graphql_data.get("vendor", ""),
            "tags": graphql_data.get("tags", []),
            "created_at": graphql_data.get("createdAt", ""),
            "updated_at": graphql_data.get("updatedAt", ""),
            "status": graphql_data.get("status", "active"),
            "variants": variants,
            "images": images
        }

        if detailed:
            rest_format.update({
                "body_html": graphql_data.get("descriptionHtml", ""),
                "metafields": metafields,
                "options": graphql_data.get("options", []),
                "total_inventory": graphql_data.get("totalInventory")
            })

        return rest_format

    def _analyze_prices(self, products: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze price distribution in products."""
        prices = []
        for product in products:
            variants = product.get("variants", [])
            for variant in variants:
                price = variant.get("price")
                if price:
                    try:
                        prices.append(float(price))
                    except (ValueError, TypeError):
                        continue

        if not prices:
            return {"analysis_available": False}

        prices.sort()
        return {
            "analysis_available": True,
            "min_price": min(prices),
            "max_price": max(prices),
            "median_price": prices[len(prices) // 2],
            "average_price": sum(prices) / len(prices),
            "price_ranges": {
                "budget": len([p for p in prices if p < prices[len(prices) // 3]]),
                "mid_range": len([p for p in prices if prices[len(prices) // 3] <= p < prices[2 * len(prices) // 3]]),
                "premium": len([p for p in prices if p >= prices[2 * len(prices) // 3]])
            }
        }

    def _analyze_vendors(self, products: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze vendor distribution."""
        vendor_count = {}
        for product in products:
            vendor = product.get("vendor", "")
            if vendor:
                vendor_count[vendor] = vendor_count.get(vendor, 0) + 1

        top_vendors = sorted(vendor_count.items(), key=lambda x: x[1], reverse=True)[:10]

        return {
            "total_unique_vendors": len(vendor_count),
            "top_vendors": [{"vendor": vendor, "count": count} for vendor, count in top_vendors],
            "vendor_diversity": len(vendor_count) / max(1, len(products))
        }

    def _analyze_product_types(self, products: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze product type distribution."""
        type_count = {}
        for product in products:
            product_type = product.get("product_type", "")
            if product_type:
                type_count[product_type] = type_count.get(product_type, 0) + 1

        return {
            "types": dict(type_count),
            "most_common_type": max(type_count.items(), key=lambda x: x[1])[0] if type_count else None
        }

    def _analyze_tags(self, products: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze tag distribution."""
        tag_count = {}
        for product in products:
            tags = product.get("tags", [])
            if isinstance(tags, str):
                tags = [tag.strip() for tag in tags.split(",")]
            for tag in tags:
                if tag:
                    tag_count[tag] = tag_count.get(tag, 0) + 1

        top_tags = sorted(tag_count.items(), key=lambda x: x[1], reverse=True)[:20]

        return {
            "total_unique_tags": len(tag_count),
            "top_tags": [{"tag": tag, "count": count} for tag, count in top_tags],
            "tag_diversity": len(tag_count) / max(1, len(products))
        }

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.rest_client.aclose()
        await self.graphql_client.__aexit__(exc_type, exc_val, exc_tb)

    # ========================================================================
    # ADVANCED FEATURES (NEW)
    # ========================================================================

    async def register_webhook(self, topic: str, address: str) -> Dict[str, Any]:
        """
        Register a webhook for real-time events.

        Args:
            topic: Webhook topic (e.g., "products/create", "orders/create")
            address: Webhook callback URL

        Returns:
            Webhook registration info
        """
        try:
            url = f"{self.base_url}/webhooks.json"

            payload = {
                "webhook": {
                    "topic": topic,
                    "address": address,
                    "format": "json"
                }
            }

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    headers=self.headers,
                    json=payload,
                    timeout=30.0
                )
                response.raise_for_status()
                data = response.json()

            webhook = data.get("webhook", {})

            logger.info(f"Registered webhook: {topic} → {address}")
            return {
                "id": webhook.get("id"),
                "topic": webhook.get("topic"),
                "address": webhook.get("address"),
                "created_at": webhook.get("created_at")
            }

        except Exception as e:
            logger.error(f"Failed to register webhook {topic}: {e}")
            raise PlatformError(f"Webhook registration failed: {e}")

    async def list_webhooks(self) -> List[Dict[str, Any]]:
        """
        List all registered webhooks.

        Returns:
            List of webhooks
        """
        try:
            url = f"{self.base_url}/webhooks.json"

            async with httpx.AsyncClient() as client:
                response = await client.get(
                    url,
                    headers=self.headers,
                    timeout=30.0
                )
                response.raise_for_status()
                data = response.json()

            webhooks = data.get("webhooks", [])

            return [
                {
                    "id": wh.get("id"),
                    "topic": wh.get("topic"),
                    "address": wh.get("address"),
                    "created_at": wh.get("created_at")
                }
                for wh in webhooks
            ]

        except Exception as e:
            logger.error(f"Failed to list webhooks: {e}")
            return []

    async def delete_webhook(self, webhook_id: str) -> bool:
        """
        Delete a webhook.

        Args:
            webhook_id: Webhook ID

        Returns:
            True if deleted successfully
        """
        try:
            url = f"{self.base_url}/webhooks/{webhook_id}.json"

            async with httpx.AsyncClient() as client:
                response = await client.delete(
                    url,
                    headers=self.headers,
                    timeout=30.0
                )
                response.raise_for_status()

            logger.info(f"Deleted webhook: {webhook_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to delete webhook {webhook_id}: {e}")
            return False

    async def get_metafields(self, product_id: str) -> List[Dict[str, Any]]:
        """
        Get metafields for a product.

        Args:
            product_id: Product ID

        Returns:
            List of metafields
        """
        try:
            url = f"{self.base_url}/products/{product_id}/metafields.json"

            async with httpx.AsyncClient() as client:
                response = await client.get(
                    url,
                    headers=self.headers,
                    timeout=30.0
                )
                response.raise_for_status()
                data = response.json()

            metafields = data.get("metafields", [])

            return [
                {
                    "id": mf.get("id"),
                    "namespace": mf.get("namespace"),
                    "key": mf.get("key"),
                    "value": mf.get("value"),
                    "type": mf.get("type")
                }
                for mf in metafields
            ]

        except Exception as e:
            logger.error(f"Failed to get metafields for product {product_id}: {e}")
            return []

    async def create_metafield(
        self,
        product_id: str,
        namespace: str,
        key: str,
        value: str,
        value_type: str = "string"
    ) -> Dict[str, Any]:
        """
        Create a metafield for a product.

        Args:
            product_id: Product ID
            namespace: Metafield namespace
            key: Metafield key
            value: Metafield value
            value_type: Value type (default: "string")

        Returns:
            Created metafield info
        """
        try:
            url = f"{self.base_url}/products/{product_id}/metafields.json"

            payload = {
                "metafield": {
                    "namespace": namespace,
                    "key": key,
                    "value": value,
                    "type": value_type
                }
            }

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    headers=self.headers,
                    json=payload,
                    timeout=30.0
                )
                response.raise_for_status()
                data = response.json()

            metafield = data.get("metafield", {})

            logger.info(f"Created metafield: {namespace}.{key} for product {product_id}")
            return {
                "id": metafield.get("id"),
                "namespace": metafield.get("namespace"),
                "key": metafield.get("key"),
                "value": metafield.get("value"),
                "type": metafield.get("type")
            }

        except Exception as e:
            logger.error(f"Failed to create metafield for product {product_id}: {e}")
            raise PlatformError(f"Metafield creation failed: {e}")

    async def bulk_operation(self, query: str) -> Dict[str, Any]:
        """
        Execute a GraphQL bulk operation.

        Args:
            query: GraphQL bulk query

        Returns:
            Bulk operation info
        """
        try:
            if not self.graphql_client:
                raise PlatformError("GraphQL client not initialized")

            # Start bulk operation
            mutation = f"""
            mutation {{
                bulkOperationRunQuery(
                    query: \"\"\"
                    {query}
                    \"\"\"
                ) {{
                    bulkOperation {{
                        id
                        status
                        createdAt
                    }}
                    userErrors {{
                        field
                        message
                    }}
                }}
            }}
            """

            result = await self.graphql_client.execute(mutation)

            bulk_op = result.get("data", {}).get("bulkOperationRunQuery", {}).get("bulkOperation", {})
            errors = result.get("data", {}).get("bulkOperationRunQuery", {}).get("userErrors", [])

            if errors:
                error_messages = [e.get("message") for e in errors]
                raise PlatformError(f"Bulk operation errors: {', '.join(error_messages)}")

            logger.info(f"Started bulk operation: {bulk_op.get('id')}")
            return {
                "id": bulk_op.get("id"),
                "status": bulk_op.get("status"),
                "created_at": bulk_op.get("createdAt")
            }

        except Exception as e:
            logger.error(f"Bulk operation failed: {e}")
            raise PlatformError(f"Bulk operation failed: {e}")

    async def get_bulk_operation_status(self, operation_id: str) -> Dict[str, Any]:
        """
        Get status of a bulk operation.

        Args:
            operation_id: Bulk operation ID

        Returns:
            Operation status
        """
        try:
            if not self.graphql_client:
                raise PlatformError("GraphQL client not initialized")

            query = f"""
            {{
                node(id: "{operation_id}") {{
                    ... on BulkOperation {{
                        id
                        status
                        errorCode
                        createdAt
                        completedAt
                        objectCount
                        fileSize
                        url
                    }}
                }}
            }}
            """

            result = await self.graphql_client.execute(query)

            operation = result.get("data", {}).get("node", {})

            return {
                "id": operation.get("id"),
                "status": operation.get("status"),
                "error_code": operation.get("errorCode"),
                "created_at": operation.get("createdAt"),
                "completed_at": operation.get("completedAt"),
                "object_count": operation.get("objectCount"),
                "file_size": operation.get("fileSize"),
                "url": operation.get("url")
            }

        except Exception as e:
            logger.error(f"Failed to get bulk operation status: {e}")
            return {
                "id": operation_id,
                "status": "ERROR",
                "error_code": str(e)
            }


__all__ = ["ShopifyAdapter", "ShopifySearchFilters", "ShopifyProductData"]
