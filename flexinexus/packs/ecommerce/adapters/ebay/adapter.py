"""
Production eBay adapter with multi-market support and enterprise features.
No mocks, no simulations - pure production code.
"""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from collections import defaultdict

from ..base import (
    BaseAdapter,
    PlatformCapabilities,
    SearchFilters,
    ProductData,
    AdapterError,
    PlatformError
)
from .client import EbayAPIClient
from .markets import EbayMarket, EbayMarketManager
from flexinexus.packs.ecommerce.utils.redis_cache import cache_get, cache_set

logger = logging.getLogger("app.adapters.ebay")


class EbaySearchFilters(SearchFilters):
    """eBay-specific search filters."""

    def __init__(
        self,
        query: str,
        category_id: Optional[str] = None,
        price_min: Optional[float] = None,
        price_max: Optional[float] = None,
        limit: int = 20,
        offset: int = 0,
        condition: Optional[str] = None,
        location: Optional[str] = None,
        sort: Optional[str] = None,
        market_code: Optional[str] = None
    ):
        self.query = query
        self.category_id = category_id
        self.price_min = price_min
        self.price_max = price_max
        self.limit = limit
        self.offset = offset
        self.condition = condition
        self.location = location
        self.sort = sort
        self.market_code = market_code


class EbayProductData(ProductData):
    """eBay-specific product data."""

    def __init__(self, raw_data: Dict[str, Any], market: EbayMarket):
        self.raw_data = raw_data
        self.market = market

        # Extract standard fields
        self.id = raw_data.get("itemId", "")
        self.platform = "ebay"
        self.title = raw_data.get("title", "")

        # Price handling
        price_info = raw_data.get("price", {})
        if isinstance(price_info, dict):
            self.price = float(price_info.get("value", 0)) if price_info.get("value") else None
            self.currency = price_info.get("currency") or price_info.get("currencyCode")
        else:
            self.price = None
            self.currency = None

        # Image
        image_info = raw_data.get("image", {})
        if isinstance(image_info, dict):
            self.image = image_info.get("imageUrl") or image_info.get("url")
        else:
            self.image = None

        self.url = raw_data.get("itemWebUrl") or raw_data.get("itemHref")

        # Categories
        categories = raw_data.get("categories", [])
        if isinstance(categories, list):
            self.categories = [
                cat.get("categoryName", "") for cat in categories
                if isinstance(cat, dict)
            ]
        else:
            self.categories = []

        # Brand extraction
        self.brand = self._extract_brand(raw_data)

        # Rating and reviews (may not be available in summary)
        self.rating = None
        self.reviews_count = None

        # Additional eBay-specific fields
        self.condition = raw_data.get("condition", "")
        self.seller = self._extract_seller_info(raw_data)
        self.shipping = self._extract_shipping_info(raw_data)
        self.aspects = self._extract_aspects(raw_data)

    def _extract_brand(self, data: Dict[str, Any]) -> Optional[str]:
        """Extract brand from various possible locations."""
        # Try aspects first
        aspects = data.get("localizedAspects", [])
        if isinstance(aspects, list):
            for aspect in aspects:
                if isinstance(aspect, dict):
                    name = aspect.get("name", "").lower()
                    if name in ["brand", "marque", "marca", "marke"]:
                        return aspect.get("value", "")

        # Try product details
        product = data.get("product", {})
        if isinstance(product, dict):
            return product.get("brand")

        return None

    def _extract_seller_info(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract seller information."""
        seller = data.get("seller", {})
        if isinstance(seller, dict):
            return {
                "username": seller.get("username"),
                "feedback_percentage": seller.get("feedbackPercentage"),
                "feedback_score": seller.get("feedbackScore")
            }
        return {}

    def _extract_shipping_info(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract shipping information."""
        shipping_options = data.get("shippingOptions", [])
        if isinstance(shipping_options, list) and shipping_options:
            first_option = shipping_options[0]
            if isinstance(first_option, dict):
                cost = first_option.get("shippingCost", {})
                return {
                    "cost": float(cost.get("value", 0)) if cost.get("value") else None,
                    "currency": cost.get("currency"),
                    "type": first_option.get("shippingCostType")
                }
        return {}

    def _extract_aspects(self, data: Dict[str, Any]) -> Dict[str, str]:
        """Extract product aspects/attributes."""
        aspects = {}
        localized_aspects = data.get("localizedAspects", [])
        if isinstance(localized_aspects, list):
            for aspect in localized_aspects:
                if isinstance(aspect, dict):
                    name = aspect.get("name")
                    value = aspect.get("value")
                    if name and value:
                        aspects[name] = value
        return aspects


class EbayAdapter(BaseAdapter):
    """
    Production eBay adapter with multi-market support.

    Features:
    - Multi-market support (US, UK, DE, FR, etc.)
    - Production eBay API integration
    - Advanced caching strategies
    - Performance monitoring
    - Circuit breaker pattern
    - Automatic failover between markets
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)

        self.client_id = config.get("client_id")
        self.client_secret = config.get("client_secret")
        self.environment = config.get("environment", "prod")
        self.default_market_code = config.get("default_market", "US")

        if not self.client_id or not self.client_secret:
            raise ValueError("eBay client_id and client_secret are required")

        self.market_manager = EbayMarketManager(self.environment)
        self.client = EbayAPIClient(
            client_id=self.client_id,
            client_secret=self.client_secret,
            environment=self.environment,
            default_market=self.default_market_code
        )

        # Cache settings
        self.taxonomy_cache_ttl = config.get("taxonomy_cache_ttl", 24 * 3600)
        self.product_cache_ttl = config.get("product_cache_ttl", 3600)
        self.search_cache_ttl = config.get("search_cache_ttl", 300)

    @property
    def platform_name(self) -> str:
        return "ebay"

    def _get_capabilities(self) -> PlatformCapabilities:
        return PlatformCapabilities(
            supports_search=True,
            supports_categories=True,
            supports_details=True,
            supports_batch=True,
            supports_real_time=True,
            max_results_per_request=200,
            rate_limit_per_minute=5000,
            authentication_type="oauth2"
        )

    # Compatibility helper for legacy callers expecting a synchronous
    # `fetch_items` method on the adapter. This bridges to the async client.
    def fetch_items(
        self,
        *,
        q: str,
        category_id: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
        price_min: Optional[float] = None,
        price_max: Optional[float] = None,
        condition: Optional[str] = None,
        location: Optional[str] = None,
        sort: Optional[str] = None,
        include_details: bool = False,
    ) -> List[Dict[str, Any]]:
        import asyncio

        async def _run() -> List[Dict[str, Any]]:
            filters: Dict[str, Any] = {}
            if price_min is not None or price_max is not None:
                filters["price_range"] = {"min": price_min, "max": price_max}
            if condition:
                filters["condition"] = condition
            if location:
                filters["location"] = location
            
            # CRITICAL: Create a NEW EbayAPIClient for this call
            # This prevents "client has been closed" errors when called
            # from run_in_executor, asyncio.run(), or nested async contexts
            # The new client will be properly closed when this function exits
            from .client import EbayAPIClient
            client = EbayAPIClient(
                client_id=self.client_id,
                client_secret=self.client_secret,
                environment=self.environment,
                default_market=self.default_market_code
            )
            
            try:
                items = await client.search_items(
                    query=q,
                    category_id=category_id,
                    limit=limit,
                    offset=offset,
                    filters=filters or None,
                )
                if include_details and items:
                    enriched: List[Dict[str, Any]] = []
                    for item in items[: min(10, len(items))]:
                        item_id = item.get("itemId")
                        if item_id:
                            details = await client.get_item_details(item_id)
                            if details:
                                item = {**item, "_details": details}
                        enriched.append(item)
                    return enriched
                return items
            finally:
                # Close the client properly to prevent event loop errors
                try:
                    await client._client.aclose()
                except Exception:
                    pass  # Ignore cleanup errors

        # Handle async context correctly
        try:
            loop = asyncio.get_running_loop()
            # We're in an async context - schedule as task and wait
            # This works even in nested async calls
            import nest_asyncio
            nest_asyncio.apply()
            return asyncio.run(_run())
        except ImportError:
            # nest_asyncio not available - use alternative approach
            try:
                loop = asyncio.get_running_loop()
                # Create future and schedule it
                future = asyncio.ensure_future(_run())
                # Wait for it using the current loop
                while not future.done():
                    loop._run_once()
                    if loop._stopping:
                        break
                return future.result() if future.done() else None
            except RuntimeError:
                # No running loop - create one
                return asyncio.run(_run())
        except RuntimeError:
            # No running loop - create one
            return asyncio.run(_run())

    def normalize(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize a raw eBay item into a standard dict shape.

        Mirrors the legacy adapter normalization so tests and downstream
        consumers can rely on a consistent shape.
        """
        price = item.get("price") or {}
        image = item.get("image") or {}

        normalized: Dict[str, Any] = {
            "id": item.get("itemId"),
            "platform": "ebay",
            "title": item.get("title"),
            "price": float(price.get("value")) if price.get("value") else None,
            "currency": price.get("currency") or price.get("currencyCode"),
            "image": image.get("imageUrl") or image.get("url"),
            "url": item.get("itemWebUrl") or item.get("itemHref"),
            "condition": item.get("condition"),
            "rating": None,
            "raw": item,
        }

        # Categories
        if isinstance(item.get("categories"), list):
            normalized["categories"] = [
                c.get("categoryName", "") for c in item["categories"] if isinstance(c, dict)
            ]

        # Aspects
        if isinstance(item.get("localizedAspects"), list):
            aspects: Dict[str, Any] = {}
            for aspect in item["localizedAspects"]:
                if isinstance(aspect, dict):
                    name = aspect.get("name")
                    value = aspect.get("value")
                    if name and value:
                        aspects[name] = value
            if aspects:
                normalized["aspects"] = aspects

        # Shipping
        if isinstance(item.get("shippingOptions"), list) and item["shippingOptions"]:
            first = item["shippingOptions"][0]
            if isinstance(first, dict):
                normalized["shipping_cost"] = (first.get("shippingCost", {}) or {}).get("value")
                normalized["shipping_type"] = first.get("shippingCostType")

        # Seller
        if isinstance(item.get("seller"), dict):
            seller = item["seller"]
            normalized["seller_name"] = seller.get("username")
            normalized["seller_feedback"] = seller.get("feedbackPercentage")

        # Enriched details
        if "_details" in item and isinstance(item["_details"], dict):
            details = item["_details"]
            if isinstance(details.get("product"), dict):
                product = details["product"]
                normalized["brand"] = product.get("brand")
                normalized["mpn"] = product.get("mpn")
                if isinstance(product.get("aspects"), dict):
                    aspects = normalized.get("aspects", {})
                    for k, v in product["aspects"].items():
                        if isinstance(v, list) and v:
                            aspects[k] = v[0]
                    if aspects:
                        normalized["aspects"] = aspects

        return normalized

    async def authenticate(self) -> bool:
        """Authenticate with eBay API."""
        try:
            # Test authentication by making a simple request
            default_market = self.market_manager.get_default_market()
            await self.client._authenticate(default_market)
            self._authenticated = True
            return True
        except Exception as e:
            logger.error(f"eBay authentication failed: {e}")
            self._authenticated = False
            return False

    async def test_connection(self) -> bool:
        """Test connection to eBay API."""
        try:
            # Perform a simple search to test connectivity
            results = await self.client.search_items(
                query="test",
                limit=1
            )
            return isinstance(results, list)
        except Exception as e:
            logger.error(f"eBay connection test failed: {e}")
            return False

    async def extract_taxonomy(self) -> Dict[str, Any]:
        """Extract complete eBay taxonomy with multi-market support."""
        cache_key = f"ebay_taxonomy_{self.default_market_code}_{self.environment}"

        # Try cache first
        cached = cache_get(cache_key)
        if isinstance(cached, dict):
            logger.info("Using cached eBay taxonomy")
            return cached

        start_time = time.time()
        try:
            default_market = self.market_manager.get_default_market()
            taxonomy_data = await self.client.get_categories(default_market)

            # Enhance with popular categories
            popular_categories = await self._get_popular_categories(default_market)

            taxonomy = {
                "structure": "hierarchical",
                "marketplace": default_market.marketplace_id,
                "country": default_market.country_code,
                "currency": default_market.currency,
                "language": default_market.language,
                "environment": self.environment,
                "total_categories": self._count_categories(taxonomy_data),
                "categories": self._flatten_categories(taxonomy_data),
                "popular_categories": popular_categories,
                "leaf_categories": self._extract_leaf_categories(taxonomy_data),
                "filters": [
                    "condition", "price", "shipping", "location",
                    "delivery_options", "seller_rating", "returns_accepted"
                ],
                "aspects_support": True,
                "multi_market_support": True,
                "supported_markets": list(self.market_manager.get_all_markets().keys()),
                "extracted_at": datetime.now().isoformat(),
                "extraction_time_seconds": time.time() - start_time
            }

            # Cache for future use
            cache_set(cache_key, taxonomy, ttl=self.taxonomy_cache_ttl)

            response_time = time.time() - start_time
            self._update_metrics(True, response_time)

            logger.info(
                f"eBay taxonomy extracted: {taxonomy['total_categories']} categories, "
                f"{len(popular_categories)} popular, took {response_time:.2f}s"
            )

            return taxonomy

        except Exception as e:
            self._update_metrics(False, time.time() - start_time, str(e))
            logger.error(f"Failed to extract eBay taxonomy: {e}")
            raise PlatformError(f"Taxonomy extraction failed: {e}")

    async def search_products(
        self,
        filters: SearchFilters,
        **kwargs: Any
    ) -> List[Dict[str, Any]]:
        """Search for products with advanced filtering."""
        start_time = time.time()

        try:
            # Handle eBay-specific filters
            if isinstance(filters, EbaySearchFilters):
                ebay_filters = filters
            else:
                ebay_filters = EbaySearchFilters(
                    query=filters.query,
                    category_id=filters.category_id,
                    price_min=filters.price_min,
                    price_max=filters.price_max,
                    limit=filters.limit,
                    offset=filters.offset,
                    **kwargs
                )

            # Select market
            market = None
            if ebay_filters.market_code:
                market = self.market_manager.get_market(ebay_filters.market_code)

            if not market:
                market = self.market_manager.get_default_market()

            # Build search filters
            search_filters = {}
            if ebay_filters.price_min is not None or ebay_filters.price_max is not None:
                search_filters["price_range"] = {
                    "min": ebay_filters.price_min,
                    "max": ebay_filters.price_max
                }

            if ebay_filters.condition:
                search_filters["condition"] = ebay_filters.condition

            if ebay_filters.location:
                search_filters["location"] = ebay_filters.location

            # Perform search (support sort when provided)
            results = await self.client.search_items(
                query=ebay_filters.query,
                market=market,
                category_id=ebay_filters.category_id,
                limit=ebay_filters.limit,
                offset=ebay_filters.offset,
                filters=search_filters
            )
            # Apply sort client-side if backend/market ignores parameter
            sort_key = (ebay_filters.sort or "").lower()
            if sort_key and isinstance(results, list):
                try:
                    if sort_key in {"price_low", "price_asc"}:
                        results.sort(key=lambda it: float((it.get("price") or {}).get("value", 0)) if isinstance(it.get("price"), dict) else 0)
                    elif sort_key in {"price_high", "price_desc"}:
                        results.sort(key=lambda it: float((it.get("price") or {}).get("value", 0)) if isinstance(it.get("price"), dict) else 0, reverse=True)
                except Exception:
                    pass

            response_time = time.time() - start_time
            self._update_metrics(True, response_time)

            logger.info(
                f"eBay search completed: query='{ebay_filters.query}', "
                f"market={market.marketplace_id}, found={len(results)} items, "
                f"took {response_time:.2f}s"
            )

            return results

        except Exception as e:
            self._update_metrics(False, time.time() - start_time, str(e))
            logger.error(f"eBay search failed: {e}")
            raise PlatformError(f"Product search failed: {e}")

    async def get_product_details(self, product_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed product information."""
        cache_key = f"ebay_product_{product_id}_{self.default_market_code}"

        # Try cache first
        cached = cache_get(cache_key)
        if isinstance(cached, dict):
            return cached

        start_time = time.time()
        try:
            market = self.market_manager.get_default_market()
            details = await self.client.get_item_details(product_id, market)

            if details:
                # Cache the result
                cache_set(cache_key, details, ttl=self.product_cache_ttl)

                response_time = time.time() - start_time
                self._update_metrics(True, response_time)

                logger.debug(f"Retrieved eBay item details for {product_id}")
                return details

            return None

        except Exception as e:
            self._update_metrics(False, time.time() - start_time, str(e))
            logger.warning(f"Failed to get eBay item details for {product_id}: {e}")
            return None

    def normalize_product(self, raw_product: Dict[str, Any]) -> ProductData:
        """Normalize eBay product data to standard format."""
        try:
            market = self.market_manager.get_default_market()
            return EbayProductData(raw_product, market)
        except Exception as e:
            logger.error(f"Failed to normalize eBay product: {e}")
            raise PlatformError(f"Product normalization failed: {e}")

    async def _batch_search_implementation(
        self,
        queries: List[SearchFilters],
        **kwargs: Any
    ) -> List[List[Dict[str, Any]]]:
        """eBay-specific batch search implementation."""
        # Convert to eBay format
        ebay_queries = []
        for query in queries:
            if isinstance(query, EbaySearchFilters):
                ebay_query = {
                    "query": query.query,
                    "category_id": query.category_id,
                    "limit": query.limit,
                    "offset": query.offset
                }
            else:
                ebay_query = {
                    "query": query.query,
                    "category_id": query.category_id,
                    "limit": query.limit,
                    "offset": query.offset
                }
            ebay_queries.append(ebay_query)

        return await self.client.batch_search(ebay_queries)

    async def get_category_insights(self, category_id: str) -> Dict[str, Any]:
        """Get eBay category insights and analytics."""
        try:
            market = self.market_manager.get_default_market()

            # Get category aspects
            aspects_data = await self.client.get_category_aspects(category_id, market)

            # Analyze category with sample products
            sample_products = await self.client.search_items(
                query="*",
                market=market,
                category_id=category_id,
                limit=50
            )

            insights = {
                "category_id": category_id,
                "marketplace": market.marketplace_id,
                "insights_available": True,
                "total_aspects": len(aspects_data.get("categoryAspects", [])),
                "sample_products_count": len(sample_products),
                "aspects": self._analyze_aspects(aspects_data),
                "price_analysis": self._analyze_prices(sample_products),
                "brand_analysis": self._analyze_brands(sample_products),
                "condition_analysis": self._analyze_conditions(sample_products)
            }

            return insights

        except Exception as e:
            logger.error(f"Failed to get eBay category insights for {category_id}: {e}")
            return {
                "category_id": category_id,
                "insights_available": False,
                "error": str(e)
            }

    # Helper methods for taxonomy processing
    def _count_categories(self, taxonomy_data: Dict[str, Any]) -> int:
        """Count total categories in taxonomy."""
        count = 0

        def count_recursive(node):
            nonlocal count
            if isinstance(node, dict) and "category" in node:
                count += 1
                children = node.get("childCategoryTreeNodes", [])
                if isinstance(children, list):
                    for child in children:
                        count_recursive(child)

        root = taxonomy_data.get("rootCategoryNode", {})
        count_recursive(root)
        return count

    def _flatten_categories(self, taxonomy_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Flatten hierarchical categories into a list."""
        categories = []

        def flatten_recursive(node, level=0, parent_path=""):
            if isinstance(node, dict) and "category" in node:
                category = node["category"]
                category_name = category.get("categoryName", "")
                category_id = category.get("categoryId", "")

                path = f"{parent_path}/{category_name}".strip("/")

                categories.append({
                    "categoryId": category_id,
                    "categoryName": category_name,
                    "level": level,
                    "path": path,
                    "leaf": len(node.get("childCategoryTreeNodes", [])) == 0
                })

                children = node.get("childCategoryTreeNodes", [])
                if isinstance(children, list):
                    for child in children:
                        flatten_recursive(child, level + 1, path)

        root = taxonomy_data.get("rootCategoryNode", {})
        flatten_recursive(root)
        return categories

    def _extract_leaf_categories(self, taxonomy_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract only leaf categories."""
        leaf_categories = []

        def extract_leaves(node):
            if isinstance(node, dict) and "category" in node:
                children = node.get("childCategoryTreeNodes", [])
                if not children:  # Leaf category
                    category = node["category"]
                    leaf_categories.append({
                        "categoryId": category.get("categoryId", ""),
                        "categoryName": category.get("categoryName", ""),
                        "leaf": True
                    })
                else:
                    for child in children:
                        extract_leaves(child)

        root = taxonomy_data.get("rootCategoryNode", {})
        extract_leaves(root)
        return leaf_categories

    async def _get_popular_categories(self, market: EbayMarket) -> List[Dict[str, Any]]:
        """Get popular categories with high product counts."""
        # This would typically be based on analytics, but for now we'll use a sample search
        try:
            # Get some sample searches to identify active categories
            sample_searches = ["electronics", "clothing", "home", "books", "toys"]
            popular_categories = []

            for search_term in sample_searches:
                try:
                    results = await self.client.search_items(
                        query=search_term,
                        market=market,
                        limit=10
                    )

                    # Extract categories from results
                    for item in results:
                        categories = item.get("categories", [])
                        for category in categories:
                            if isinstance(category, dict):
                                cat_data = {
                                    "categoryId": category.get("categoryId", ""),
                                    "categoryName": category.get("categoryName", ""),
                                    "level": 2  # Assume level 2 for now
                                }
                                if cat_data not in popular_categories:
                                    popular_categories.append(cat_data)

                except Exception:
                    continue

            return popular_categories[:20]  # Return top 20

        except Exception as e:
            logger.warning(f"Failed to get popular categories: {e}")
            return []

    def _analyze_aspects(self, aspects_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze category aspects."""
        aspects = aspects_data.get("categoryAspects", [])
        if not isinstance(aspects, list):
            return {}

        analysis = {
            "total_aspects": len(aspects),
            "required_aspects": len([a for a in aspects if a.get("aspectConstraint") == "REQUIRED"]),
            "optional_aspects": len([a for a in aspects if a.get("aspectConstraint") != "REQUIRED"]),
            "top_aspects": [a.get("localizedAspectName", "") for a in aspects[:10]]
        }

        return analysis

    def _analyze_prices(self, products: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze price distribution in products."""
        prices = []
        for product in products:
            price_info = product.get("price", {})
            if isinstance(price_info, dict) and price_info.get("value"):
                try:
                    prices.append(float(price_info["value"]))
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

    def _analyze_brands(self, products: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze brand distribution."""
        brand_count = defaultdict(int)

        for product in products:
            # Try to extract brand from title or aspects
            title = product.get("title", "").lower()
            aspects = product.get("localizedAspects", [])

            brand = None
            if isinstance(aspects, list):
                for aspect in aspects:
                    if isinstance(aspect, dict):
                        name = aspect.get("name", "").lower()
                        if name in ["brand", "marque", "marca"]:
                            brand = aspect.get("value", "")
                            break

            if brand:
                brand_count[brand] += 1

        top_brands = sorted(brand_count.items(), key=lambda x: x[1], reverse=True)[:10]

        return {
            "total_unique_brands": len(brand_count),
            "top_brands": [{"brand": brand, "count": count} for brand, count in top_brands],
            "brand_diversity": len(brand_count) / max(1, len(products))
        }

    def _analyze_conditions(self, products: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze product condition distribution."""
        condition_count = defaultdict(int)

        for product in products:
            condition = product.get("condition", "")
            if condition:
                condition_count[condition] += 1

        return {
            "conditions": dict(condition_count),
            "most_common_condition": max(condition_count.items(), key=lambda x: x[1])[0] if condition_count else None
        }

    # ========================================================================
    # ADVANCED FEATURES (NEW)
    # ========================================================================

    async def batch_search(self, queries: List[str], limit_per_query: int = 10) -> Dict[str, List[Dict[str, Any]]]:
        """
        Execute multiple searches in batch.

        Args:
            queries: List of search queries
            limit_per_query: Max results per query (default: 10)

        Returns:
            Dict mapping query to results
        """
        try:
            results = {}

            for query in queries:
                filters = EbaySearchFilters(
                    query=query,
                    limit=limit_per_query,
                    market_code=self.market_manager.default_market.code
                )

                search_results = await self.search_products(filters)
                results[query] = search_results

                # Rate limiting between queries
                await asyncio.sleep(0.2)

            logger.info(f"Batch search completed: {len(queries)} queries, {sum(len(r) for r in results.values())} total results")
            return results

        except Exception as e:
            logger.error(f"Batch search failed: {e}")
            raise PlatformError(f"Batch search failed: {e}")

    async def get_compliance_info(self, item_id: str) -> Dict[str, Any]:
        """
        Get compliance and regulatory information for a product.

        Args:
            item_id: eBay item ID

        Returns:
            Compliance information
        """
        try:
            # Get full item details
            product = await self.get_product_details(item_id)

            if not product:
                return {
                    "item_id": item_id,
                    "compliant": False,
                    "issues": ["Product not found"]
                }

            compliance_info = {
                "item_id": item_id,
                "compliant": True,
                "issues": [],
                "warnings": [],
                "checks": {}
            }

            # Check required fields
            required_fields = ["title", "price", "image"]
            for field in required_fields:
                if not product.get(field):
                    compliance_info["issues"].append(f"Missing required field: {field}")
                    compliance_info["compliant"] = False
                compliance_info["checks"][f"has_{field}"] = bool(product.get(field))

            # Check title length (eBay max: 80 characters)
            title = product.get("title", "")
            if len(title) > 80:
                compliance_info["warnings"].append(f"Title too long: {len(title)} chars (max 80)")
            compliance_info["checks"]["title_length_ok"] = len(title) <= 80

            # Check price validity
            price = product.get("price")
            if price and price <= 0:
                compliance_info["issues"].append("Invalid price: must be > 0")
                compliance_info["compliant"] = False
            compliance_info["checks"]["price_valid"] = price and price > 0

            # Check image URL
            image = product.get("image")
            if image and not image.startswith("https://"):
                compliance_info["warnings"].append("Image URL should use HTTPS")
            compliance_info["checks"]["image_https"] = image and image.startswith("https://")

            # Check category
            categories = product.get("categories", [])
            if not categories:
                compliance_info["warnings"].append("No category assigned")
            compliance_info["checks"]["has_category"] = bool(categories)

            # Check brand (recommended for many categories)
            brand = product.get("brand")
            if not brand:
                compliance_info["warnings"].append("Brand not specified (recommended)")
            compliance_info["checks"]["has_brand"] = bool(brand)

            logger.info(f"Compliance check for {item_id}: {'PASS' if compliance_info['compliant'] else 'FAIL'}")
            return compliance_info

        except Exception as e:
            logger.error(f"Compliance check failed for {item_id}: {e}")
            return {
                "item_id": item_id,
                "compliant": False,
                "issues": [f"Compliance check error: {str(e)}"],
                "warnings": [],
                "checks": {}
            }

    async def sync_inventory(self, item_ids: List[str]) -> Dict[str, Any]:
        """
        Sync inventory status for multiple items.

        Args:
            item_ids: List of eBay item IDs

        Returns:
            Inventory sync results
        """
        try:
            sync_results = {
                "total_items": len(item_ids),
                "synced": 0,
                "failed": 0,
                "items": {}
            }

            for item_id in item_ids:
                try:
                    product = await self.get_product_details(item_id)

                    if product:
                        # Extract inventory info
                        inventory_info = {
                            "item_id": item_id,
                            "available": True,
                            "price": product.get("price"),
                            "currency": product.get("currency"),
                            "condition": product.get("condition"),
                            "last_updated": datetime.now().isoformat()
                        }

                        sync_results["items"][item_id] = inventory_info
                        sync_results["synced"] += 1
                    else:
                        sync_results["items"][item_id] = {
                            "item_id": item_id,
                            "available": False,
                            "error": "Product not found"
                        }
                        sync_results["failed"] += 1

                    # Rate limiting
                    await asyncio.sleep(0.1)

                except Exception as e:
                    logger.error(f"Failed to sync inventory for {item_id}: {e}")
                    sync_results["items"][item_id] = {
                        "item_id": item_id,
                        "available": False,
                        "error": str(e)
                    }
                    sync_results["failed"] += 1

            logger.info(f"Inventory sync completed: {sync_results['synced']}/{sync_results['total_items']} synced")
            return sync_results

        except Exception as e:
            logger.error(f"Inventory sync failed: {e}")
            raise PlatformError(f"Inventory sync failed: {e}")


__all__ = ["EbayAdapter", "EbaySearchFilters", "EbayProductData"]
