"""
Amazon Product Advertising API 5.0 adapter for Gift Genie.
Production-ready implementation with full PA-API 5.0 support.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass

from ..base.adapter_interface import (
    BaseAdapter,
    PlatformCapabilities,
    SearchFilters,
    ProductData,
    AdapterError,
    AuthenticationError,
    RateLimitError,
    PlatformError
)
from .paapi5_client import PAAPI5Client
from flexinexus.core.utils.circuit_breaker import CircuitBreaker

logger = logging.getLogger("app.adapters.amazon")


@dataclass
class AmazonSearchFilters:
    """Amazon-specific search filters."""
    query: str
    category_id: Optional[str] = None
    price_min: Optional[float] = None
    price_max: Optional[float] = None
    limit: int = 20
    offset: int = 0

    # Amazon-specific filters
    search_index: Optional[str] = None  # All, Books, Electronics, etc.
    brand: Optional[str] = None
    min_reviews_rating: Optional[int] = None
    min_price: Optional[int] = None  # in cents
    max_price: Optional[int] = None  # in cents
    sort_by: Optional[str] = None  # Price:LowToHigh, Price:HighToLow, etc.
    delivery_flags: Optional[List[str]] = None  # AmazonGlobal, FreeShipping, etc.
    browse_node_id: Optional[str] = None


class AmazonAdapter(BaseAdapter):
    """
    Production Amazon Product Advertising API 5.0 adapter.

    Features:
    - Full PA-API 5.0 implementation
    - AWS Signature V4 authentication
    - Rate limiting and circuit breaker
    - Browse node taxonomy extraction
    - Advanced search with multiple indexes
    - Product variation support
    - Real-time inventory tracking
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)

        # Validate required configuration
        # Note: 'host' is automatically determined by 'region' in PAAPI5Client
        required_keys = ['access_key', 'secret_key', 'partner_tag']
        for key in required_keys:
            if key not in config:
                raise ValueError(f"Missing required Amazon configuration: {key}")

        self.client = PAAPI5Client(
            access_key=config['access_key'],
            secret_key=config['secret_key'],
            partner_tag=config['partner_tag'],
            region=config.get('region', 'us-east-1')
        )

        # Circuit breaker for resilience
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=5,
            recovery_timeout=60,
            expected_exception=PlatformError
        )

        # Cache for browse nodes and categories
        self._browse_nodes_cache: Dict[str, Any] = {}
        self._category_cache: Dict[str, Any] = {}
        self._search_indexes_cache: Optional[List[str]] = None

        logger.info(f"Initialized Amazon adapter for {config['host']}")

    @property
    def platform_name(self) -> str:
        return "amazon"

    def _get_capabilities(self) -> PlatformCapabilities:
        return PlatformCapabilities(
            supports_search=True,
            supports_categories=True,
            supports_details=True,
            supports_batch=True,
            supports_real_time=True,
            max_results_per_request=10,  # PA-API 5.0 limit
            rate_limit_per_minute=100,   # PA-API 5.0 limit
            authentication_type="aws_signature_v4"
        )

    async def authenticate(self) -> bool:
        """Test authentication by making a simple API call."""
        try:
            start_time = time.time()

            # Test with a simple search request
            response = await self.circuit_breaker.call(
                self.client.search_items,
                keywords="test",
                search_index="All",
                item_count=1
            )

            response_time = (time.time() - start_time) * 1000

            if response and 'SearchResult' in response:
                self._authenticated = True
                self._update_metrics(True, response_time)
                logger.info("Amazon authentication successful")
                return True

            self._update_metrics(False, response_time, "Authentication failed")
            return False

        except Exception as e:
            logger.error(f"Amazon authentication failed: {e}")
            self._update_metrics(False, 0, str(e))
            return False

    async def test_connection(self) -> bool:
        """Test connection health."""
        try:
            start_time = time.time()

            # Simple API call to test connectivity
            response = await self.circuit_breaker.call(
                self.client.get_browse_nodes,
                browse_node_ids=["1"]  # Root node
            )

            response_time = (time.time() - start_time) * 1000
            success = response is not None

            self._update_metrics(success, response_time)
            return success

        except Exception as e:
            logger.error(f"Amazon connection test failed: {e}")
            self._update_metrics(False, 0, str(e))
            return False

    async def extract_taxonomy(self) -> Dict[str, Any]:
        """
        Extract Amazon's browse node taxonomy.

        Returns comprehensive category structure with metadata.
        """
        try:
            start_time = time.time()

            # Start with root browse nodes
            root_nodes = await self._get_root_browse_nodes()

            taxonomy = {
                "platform": "amazon",
                "version": "pa-api-5.0",
                "extracted_at": time.time(),
                "total_categories": 0,
                "root_categories": [],
                "category_tree": {},
                "search_indexes": await self._get_search_indexes(),
                "metadata": {
                    "supports_variations": True,
                    "supports_bundles": True,
                    "max_depth": 8,
                    "locale": self.client.host.split('.')[1] if '.' in self.client.host else 'com'
                }
            }

            # Build complete taxonomy tree
            category_count = 0
            for root_node in root_nodes:
                root_id = root_node.get('Id', '')
                category_tree, count = await self._build_category_tree(root_id, max_depth=3)

                taxonomy["root_categories"].append({
                    "id": root_id,
                    "name": root_node.get('DisplayName', ''),
                    "path": [root_node.get('DisplayName', '')],
                    "children_count": count,
                    "metadata": {
                        "context_free_name": root_node.get('ContextFreeName', ''),
                        "is_root": True
                    }
                })

                taxonomy["category_tree"][root_id] = category_tree
                category_count += count

            taxonomy["total_categories"] = category_count

            response_time = (time.time() - start_time) * 1000
            self._update_metrics(True, response_time)

            logger.info(f"Extracted Amazon taxonomy: {category_count} categories")
            return taxonomy

        except Exception as e:
            logger.error(f"Failed to extract Amazon taxonomy: {e}")
            response_time = (time.time() - start_time) * 1000
            self._update_metrics(False, response_time, str(e))
            raise PlatformError(f"Taxonomy extraction failed: {e}")

    async def search_products(
        self,
        filters: SearchFilters,
        **kwargs: Any
    ) -> List[Dict[str, Any]]:
        """
        Search Amazon products with advanced filtering.

        Supports multiple search indexes, price ranges, ratings, and more.
        """
        try:
            start_time = time.time()

            # Convert to Amazon-specific filters
            amazon_filters = self._convert_search_filters(filters, **kwargs)

            # Prepare search parameters
            search_params = {
                "keywords": amazon_filters.query,
                "search_index": amazon_filters.search_index or "All",
                "item_count": min(amazon_filters.limit, 10),  # PA-API limit
                "item_page": (amazon_filters.offset // 10) + 1,
                "resources": [
                    "Images.Primary.Medium",
                    "Images.Primary.Large",
                    "ItemInfo.Title",
                    "ItemInfo.Features",
                    "ItemInfo.ProductInfo",
                    "Offers.Listings.Price",
                    "Offers.Listings.DeliveryInfo",
                    "CustomerReviews.StarRating",
                    "CustomerReviews.Count",
                    "BrowseNodeInfo.BrowseNodes"
                ]
            }

            # Add optional parameters
            if amazon_filters.brand:
                search_params["brand"] = amazon_filters.brand

            if amazon_filters.min_price or amazon_filters.max_price:
                search_params["min_price"] = amazon_filters.min_price or 0
                search_params["max_price"] = amazon_filters.max_price or 999999

            if amazon_filters.sort_by:
                search_params["sort_by"] = amazon_filters.sort_by

            if amazon_filters.browse_node_id:
                search_params["browse_node_id"] = amazon_filters.browse_node_id

            if amazon_filters.delivery_flags:
                search_params["delivery_flags"] = amazon_filters.delivery_flags

            # Execute search
            response = await self.circuit_breaker.call(
                self.client.search_items,
                **search_params
            )

            response_time = (time.time() - start_time) * 1000

            if not response or 'SearchResult' not in response:
                self._update_metrics(False, response_time, "Empty search response")
                return []

            # Extract items
            search_result = response['SearchResult']
            items = search_result.get('Items', [])

            # Process and enrich items
            processed_items = []
            for item in items:
                processed_item = await self._process_search_item(item)
                if processed_item:
                    processed_items.append(processed_item)

            self._update_metrics(True, response_time)

            logger.info(f"Amazon search returned {len(processed_items)} items for '{filters.query}'")
            return processed_items

        except Exception as e:
            logger.error(f"Amazon search failed: {e}")
            response_time = (time.time() - start_time) * 1000
            self._update_metrics(False, response_time, str(e))
            raise PlatformError(f"Search failed: {e}")

    async def get_product_details(self, product_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed product information by ASIN."""
        try:
            start_time = time.time()

            response = await self.circuit_breaker.call(
                self.client.get_items,
                item_ids=[product_id],
                resources=[
                    "Images.Primary.Large",
                    "Images.Variants.Large",
                    "ItemInfo.Title",
                    "ItemInfo.Features",
                    "ItemInfo.ProductInfo",
                    "ItemInfo.TechnicalInfo",
                    "ItemInfo.ManufactureInfo",
                    "Offers.Listings.Price",
                    "Offers.Listings.ProgramEligibility",
                    "Offers.Listings.Promotions",
                    "Offers.Listings.DeliveryInfo",
                    "Offers.Listings.MerchantInfo",
                    "Offers.Summaries.HighestPrice",
                    "Offers.Summaries.LowestPrice",
                    "ParentASIN",
                    "CustomerReviews.StarRating",
                    "CustomerReviews.Count",
                    "BrowseNodeInfo.BrowseNodes",
                    "BrowseNodeInfo.WebsiteSalesRank"
                ]
            )

            response_time = (time.time() - start_time) * 1000

            if not response or 'ItemsResult' not in response:
                self._update_metrics(False, response_time, "Product not found")
                return None

            items = response['ItemsResult'].get('Items', [])
            if not items:
                self._update_metrics(False, response_time, "Product not found")
                return None

            item = items[0]
            detailed_item = await self._process_detailed_item(item)

            self._update_metrics(True, response_time)
            return detailed_item

        except Exception as e:
            logger.error(f"Failed to get Amazon product details for {product_id}: {e}")
            response_time = (time.time() - start_time) * 1000
            self._update_metrics(False, response_time, str(e))
            return None

    def normalize_product(self, raw_product: Dict[str, Any]) -> ProductData:
        """Normalize Amazon product data to standard format."""
        try:
            # Extract basic information
            asin = raw_product.get('ASIN', '')
            title = self._extract_title(raw_product)
            price, currency = self._extract_price(raw_product)
            image = self._extract_image(raw_product)
            url = self._extract_url(raw_product)
            categories = self._extract_categories(raw_product)
            brand = self._extract_brand(raw_product)
            rating, reviews_count = self._extract_reviews(raw_product)

            return ProductData(
                id=asin,
                platform="amazon",
                title=title,
                price=price,
                currency=currency,
                image=image,
                url=url,
                categories=categories,
                brand=brand,
                rating=rating,
                reviews_count=reviews_count
            )

        except Exception as e:
            logger.error(f"Failed to normalize Amazon product: {e}")
            # Return minimal data
            return ProductData(
                id=raw_product.get('ASIN', 'unknown'),
                platform="amazon",
                title=str(raw_product.get('ItemInfo', {}).get('Title', {}).get('DisplayValue', 'Unknown')),
                price=None,
                currency=None,
                image=None,
                url=None,
                categories=None,
                brand=None,
                rating=None,
                reviews_count=None
            )

    async def _batch_search_implementation(
        self,
        queries: List[SearchFilters],
        **kwargs: Any
    ) -> List[List[Dict[str, Any]]]:
        """Execute multiple searches concurrently with rate limiting."""
        # Amazon PA-API has strict rate limits, so we use semaphore
        semaphore = asyncio.Semaphore(5)  # Max 5 concurrent requests

        async def search_with_semaphore(filters: SearchFilters) -> List[Dict[str, Any]]:
            async with semaphore:
                return await self.search_products(filters, **kwargs)

        tasks = [search_with_semaphore(query) for query in queries]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Handle exceptions
        processed_results = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Batch search failed: {result}")
                processed_results.append([])
            else:
                processed_results.append(result)

        return processed_results

    async def get_category_insights(self, category_id: str) -> Dict[str, Any]:
        """Get insights about an Amazon browse node."""
        try:
            start_time = time.time()

            # Get browse node details
            response = await self.circuit_breaker.call(
                self.client.get_browse_nodes,
                browse_node_ids=[category_id]
            )

            if not response or 'BrowseNodesResult' not in response:
                return {"category_id": category_id, "insights_available": False}

            browse_nodes = response['BrowseNodesResult'].get('BrowseNodes', [])
            if not browse_nodes:
                return {"category_id": category_id, "insights_available": False}

            node = browse_nodes[0]

            # Get popular products in this category
            popular_products = await self.search_products(
                AmazonSearchFilters(
                    query="",
                    browse_node_id=category_id,
                    sort_by="Relevance",
                    limit=10
                )
            )

            response_time = (time.time() - start_time) * 1000
            self._update_metrics(True, response_time)

            return {
                "category_id": category_id,
                "name": node.get('DisplayName', ''),
                "context_free_name": node.get('ContextFreeName', ''),
                "is_root": node.get('IsRoot', False),
                "children_count": len(node.get('Children', [])),
                "ancestor_count": len(node.get('Ancestor', [])),
                "popular_products": popular_products[:5],
                "total_products_sampled": len(popular_products),
                "insights_available": True
            }

        except Exception as e:
            logger.error(f"Failed to get Amazon category insights: {e}")
            return {
                "category_id": category_id,
                "insights_available": False,
                "error": str(e)
            }

    # Helper methods

    def _convert_search_filters(self, filters: SearchFilters, **kwargs) -> AmazonSearchFilters:
        """Convert generic filters to Amazon-specific filters."""
        return AmazonSearchFilters(
            query=filters.query,
            category_id=filters.category_id,
            price_min=filters.price_min,
            price_max=filters.price_max,
            limit=filters.limit,
            offset=filters.offset,
            search_index=kwargs.get('search_index'),
            brand=kwargs.get('brand'),
            min_reviews_rating=kwargs.get('min_reviews_rating'),
            min_price=int(filters.price_min * 100) if filters.price_min else None,
            max_price=int(filters.price_max * 100) if filters.price_max else None,
            sort_by=kwargs.get('sort_by'),
            delivery_flags=kwargs.get('delivery_flags'),
            browse_node_id=kwargs.get('browse_node_id')
        )

    async def _get_root_browse_nodes(self) -> List[Dict[str, Any]]:
        """Get root level browse nodes."""
        try:
            response = await self.client.get_browse_nodes(browse_node_ids=["1"])
            if response and 'BrowseNodesResult' in response:
                return response['BrowseNodesResult'].get('BrowseNodes', [])
            return []
        except Exception as e:
            logger.error(f"Failed to get root browse nodes: {e}")
            return []

    async def _get_search_indexes(self) -> List[str]:
        """Get available search indexes."""
        if self._search_indexes_cache:
            return self._search_indexes_cache

        # Standard Amazon search indexes
        indexes = [
            "All", "AmazonVideo", "Apparel", "Appliances", "ArtsAndCrafts",
            "Automotive", "Baby", "Beauty", "Books", "Classical", "Collectibles",
            "DigitalMusic", "Electronics", "EverythingElse", "Fashion",
            "GiftCards", "GroceryAndGourmetFood", "Handmade", "HealthPersonalCare",
            "HomeAndKitchen", "Industrial", "Jewelry", "KindleStore", "Luggage",
            "LuxuryBeauty", "Magazines", "MobileAndAccessories", "MobileApps",
            "MoviesAndTV", "Music", "MusicalInstruments", "OfficeProducts",
            "PetSupplies", "Photo", "Shoes", "Software", "SportsAndOutdoors",
            "ToolsAndHomeImprovement", "ToysAndGames", "VHS", "VideoGames",
            "Watches"
        ]

        self._search_indexes_cache = indexes
        return indexes

    async def _build_category_tree(self, node_id: str, max_depth: int, current_depth: int = 0) -> tuple[Dict[str, Any], int]:
        """Recursively build category tree."""
        if current_depth >= max_depth:
            return {}, 0

        try:
            response = await self.client.get_browse_nodes(browse_node_ids=[node_id])
            if not response or 'BrowseNodesResult' not in response:
                return {}, 0

            nodes = response['BrowseNodesResult'].get('BrowseNodes', [])
            if not nodes:
                return {}, 0

            node = nodes[0]
            children = node.get('Children', [])

            tree = {
                "id": node_id,
                "name": node.get('DisplayName', ''),
                "context_free_name": node.get('ContextFreeName', ''),
                "is_root": node.get('IsRoot', False),
                "children": {},
                "metadata": {
                    "depth": current_depth,
                    "children_count": len(children)
                }
            }

            total_count = 1

            # Process children (limit to avoid infinite recursion)
            for child in children[:10]:  # Limit children per node
                child_id = child.get('Id', '')
                if child_id:
                    child_tree, child_count = await self._build_category_tree(
                        child_id, max_depth, current_depth + 1
                    )
                    tree["children"][child_id] = child_tree
                    total_count += child_count

            return tree, total_count

        except Exception as e:
            logger.error(f"Failed to build category tree for node {node_id}: {e}")
            return {}, 0

    async def _process_search_item(self, item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process and enrich a search result item."""
        try:
            processed = {
                "asin": item.get('ASIN', ''),
                "title": self._extract_title(item),
                "price": self._extract_price(item),
                "image": self._extract_image(item),
                "url": self._extract_url(item),
                "brand": self._extract_brand(item),
                "rating": self._extract_rating(item),
                "reviews_count": self._extract_reviews_count(item),
                "categories": self._extract_categories(item),
                "features": self._extract_features(item),
                "availability": self._extract_availability(item),
                "delivery": self._extract_delivery_info(item),
                "raw_data": item  # Keep original for debugging
            }

            return processed

        except Exception as e:
            logger.error(f"Failed to process search item: {e}")
            return None

    async def _process_detailed_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """Process detailed product information."""
        processed = await self._process_search_item(item)
        if not processed:
            return {}

        # Add detailed information
        processed.update({
            "technical_details": self._extract_technical_details(item),
            "product_info": self._extract_product_info(item),
            "manufacture_info": self._extract_manufacture_info(item),
            "variations": self._extract_variations(item),
            "promotions": self._extract_promotions(item),
            "merchant_info": self._extract_merchant_info(item),
            "sales_rank": self._extract_sales_rank(item)
        })

        return processed

    # Data extraction helpers

    def _extract_title(self, item: Dict[str, Any]) -> str:
        """Extract product title."""
        try:
            return item.get('ItemInfo', {}).get('Title', {}).get('DisplayValue', '')
        except:
            return ''

    def _extract_price(self, item: Dict[str, Any]) -> tuple[Optional[float], Optional[str]]:
        """Extract price and currency."""
        try:
            offers = item.get('Offers', {})
            listings = offers.get('Listings', [])
            if listings:
                price_info = listings[0].get('Price', {})
                amount = price_info.get('Amount')
                currency = price_info.get('Currency')
                return (float(amount) if amount else None, currency)
        except:
            pass
        return None, None

    def _extract_image(self, item: Dict[str, Any]) -> Optional[str]:
        """Extract primary image URL."""
        try:
            images = item.get('Images', {})
            primary = images.get('Primary', {})
            medium = primary.get('Medium', {})
            return medium.get('URL')
        except:
            return None

    def _extract_url(self, item: Dict[str, Any]) -> Optional[str]:
        """Extract product detail page URL."""
        try:
            return item.get('DetailPageURL')
        except:
            return None

    def _extract_brand(self, item: Dict[str, Any]) -> Optional[str]:
        """Extract brand name."""
        try:
            return item.get('ItemInfo', {}).get('ByLineInfo', {}).get('Brand', {}).get('DisplayValue')
        except:
            return None

    def _extract_rating(self, item: Dict[str, Any]) -> Optional[float]:
        """Extract customer rating."""
        try:
            rating = item.get('CustomerReviews', {}).get('StarRating', {}).get('Value')
            return float(rating) if rating else None
        except:
            return None

    def _extract_reviews_count(self, item: Dict[str, Any]) -> Optional[int]:
        """Extract number of reviews."""
        try:
            count = item.get('CustomerReviews', {}).get('Count', {}).get('Value')
            return int(count) if count else None
        except:
            return None

    def _extract_reviews(self, item: Dict[str, Any]) -> tuple[Optional[float], Optional[int]]:
        """Extract rating and review count."""
        rating = self._extract_rating(item)
        count = self._extract_reviews_count(item)
        return rating, count

    def _extract_categories(self, item: Dict[str, Any]) -> Optional[List[str]]:
        """Extract category information."""
        try:
            browse_nodes = item.get('BrowseNodeInfo', {}).get('BrowseNodes', [])
            categories = []
            for node in browse_nodes:
                if node.get('DisplayName'):
                    categories.append(node['DisplayName'])
            return categories if categories else None
        except:
            return None

    def _extract_features(self, item: Dict[str, Any]) -> Optional[List[str]]:
        """Extract product features."""
        try:
            features = item.get('ItemInfo', {}).get('Features', {}).get('DisplayValues', [])
            return features if features else None
        except:
            return None

    def _extract_availability(self, item: Dict[str, Any]) -> Optional[str]:
        """Extract availability information."""
        try:
            offers = item.get('Offers', {})
            listings = offers.get('Listings', [])
            if listings:
                availability = listings[0].get('Availability', {}).get('Message')
                return availability
        except:
            pass
        return None

    def _extract_delivery_info(self, item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract delivery information."""
        try:
            offers = item.get('Offers', {})
            listings = offers.get('Listings', [])
            if listings:
                delivery = listings[0].get('DeliveryInfo', {})
                return {
                    "is_prime_eligible": delivery.get('IsPrimeEligible', False),
                    "is_amazon_fulfilled": delivery.get('IsAmazonFulfilled', False),
                    "is_free_shipping_eligible": delivery.get('IsFreeShippingEligible', False)
                }
        except:
            pass
        return None

    def _extract_technical_details(self, item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract technical details."""
        try:
            return item.get('ItemInfo', {}).get('TechnicalInfo', {})
        except:
            return None

    def _extract_product_info(self, item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract product information."""
        try:
            return item.get('ItemInfo', {}).get('ProductInfo', {})
        except:
            return None

    def _extract_manufacture_info(self, item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract manufacturer information."""
        try:
            return item.get('ItemInfo', {}).get('ManufactureInfo', {})
        except:
            return None

    def _extract_variations(self, item: Dict[str, Any]) -> Optional[List[str]]:
        """Extract product variations."""
        try:
            parent_asin = item.get('ParentASIN')
            if parent_asin:
                return [parent_asin]
        except:
            pass
        return None

    def _extract_promotions(self, item: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
        """Extract promotional information."""
        try:
            offers = item.get('Offers', {})
            listings = offers.get('Listings', [])
            if listings:
                promotions = listings[0].get('Promotions', [])
                return promotions if promotions else None
        except:
            pass
        return None

    def _extract_merchant_info(self, item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract merchant information."""
        try:
            offers = item.get('Offers', {})
            listings = offers.get('Listings', [])
            if listings:
                merchant = listings[0].get('MerchantInfo', {})
                return merchant if merchant else None
        except:
            pass
        return None

    def _extract_sales_rank(self, item: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
        """Extract sales rank information."""
        try:
            browse_info = item.get('BrowseNodeInfo', {})
            sales_ranks = browse_info.get('WebsiteSalesRank', {}).get('SalesRanks', [])
            return sales_ranks if sales_ranks else None
        except:
            pass
        return None

    # ========================================================================
    # ADVANCED FEATURES (NEW)
    # ========================================================================

    async def get_variations(self, parent_asin: str) -> List[Dict[str, Any]]:
        """
        Get all variations of a parent product.

        Args:
            parent_asin: Parent ASIN

        Returns:
            List of variation products
        """
        try:
            start_time = time.time()

            # Get parent item with variations
            response = await self.circuit_breaker.call(
                self.client.get_items,
                item_ids=[parent_asin],
                resources=[
                    "ItemInfo.Title",
                    "Images.Primary.Medium",
                    "Offers.Listings.Price",
                    "VariationSummary.VariationDimension",
                    "VariationSummary.PageCount"
                ]
            )

            if not response or 'ItemsResult' not in response:
                return []

            items_result = response['ItemsResult']
            items = items_result.get('Items', [])

            if not items:
                return []

            parent_item = items[0]
            variation_summary = parent_item.get('VariationSummary', {})

            # Extract variation dimensions (e.g., Size, Color)
            dimensions = variation_summary.get('VariationDimension', [])
            page_count = variation_summary.get('PageCount', 1)

            variations = []

            # Get all variation pages
            for page in range(1, min(page_count + 1, 11)):  # Max 10 pages
                page_response = await self.client.get_variations(
                    asin=parent_asin,
                    variation_page=page,
                    resources=[
                        "ItemInfo.Title",
                        "Images.Primary.Medium",
                        "Offers.Listings.Price",
                        "VariationAttributes"
                    ]
                )

                if page_response and 'VariationsResult' in page_response:
                    page_items = page_response['VariationsResult'].get('Items', [])

                    for item in page_items:
                        variation = await self._process_search_item(item)
                        if variation:
                            # Add variation attributes
                            variation['variation_attributes'] = item.get('VariationAttributes', [])
                            variation['parent_asin'] = parent_asin
                            variations.append(variation)

            response_time = (time.time() - start_time) * 1000
            self._update_metrics(True, response_time)

            logger.info(f"Retrieved {len(variations)} variations for {parent_asin}")
            return variations

        except Exception as e:
            logger.error(f"Failed to get variations for {parent_asin}: {e}")
            response_time = (time.time() - start_time) * 1000
            self._update_metrics(False, response_time, str(e))
            return []

    async def batch_get_items(self, asins: List[str]) -> List[Dict[str, Any]]:
        """
        Get multiple items in batch (up to 10 per request).

        Args:
            asins: List of ASINs (max 10 per batch)

        Returns:
            List of product data
        """
        try:
            start_time = time.time()

            # PA-API allows max 10 items per request
            batch_size = 10
            all_items = []

            for i in range(0, len(asins), batch_size):
                batch = asins[i:i + batch_size]

                response = await self.circuit_breaker.call(
                    self.client.get_items,
                    item_ids=batch,
                    resources=[
                        "Images.Primary.Large",
                        "ItemInfo.Title",
                        "ItemInfo.Features",
                        "Offers.Listings.Price",
                        "CustomerReviews.StarRating",
                        "BrowseNodeInfo.BrowseNodes"
                    ]
                )

                if response and 'ItemsResult' in response:
                    items = response['ItemsResult'].get('Items', [])

                    for item in items:
                        processed = await self._process_search_item(item)
                        if processed:
                            all_items.append(processed)

                # Rate limiting between batches
                if i + batch_size < len(asins):
                    await asyncio.sleep(0.1)

            response_time = (time.time() - start_time) * 1000
            self._update_metrics(True, response_time)

            logger.info(f"Batch retrieved {len(all_items)} items from {len(asins)} ASINs")
            return all_items

        except Exception as e:
            logger.error(f"Batch get items failed: {e}")
            response_time = (time.time() - start_time) * 1000
            self._update_metrics(False, response_time, str(e))
            return []

    async def get_inventory_status(self, asin: str) -> Dict[str, Any]:
        """
        Get real-time inventory status for a product.

        Args:
            asin: Product ASIN

        Returns:
            Inventory status information
        """
        try:
            start_time = time.time()

            response = await self.circuit_breaker.call(
                self.client.get_items,
                item_ids=[asin],
                resources=[
                    "Offers.Listings.Availability.Message",
                    "Offers.Listings.Availability.Type",
                    "Offers.Listings.DeliveryInfo.IsAmazonFulfilled",
                    "Offers.Listings.DeliveryInfo.IsPrimeEligible"
                ]
            )

            if not response or 'ItemsResult' not in response:
                return {
                    "asin": asin,
                    "in_stock": False,
                    "availability_message": "Unknown",
                    "availability_type": "Unknown"
                }

            items = response['ItemsResult'].get('Items', [])
            if not items:
                return {
                    "asin": asin,
                    "in_stock": False,
                    "availability_message": "Not found",
                    "availability_type": "Unknown"
                }

            item = items[0]
            offers = item.get('Offers', {})
            listings = offers.get('Listings', [])

            if not listings:
                return {
                    "asin": asin,
                    "in_stock": False,
                    "availability_message": "No offers",
                    "availability_type": "Unknown"
                }

            listing = listings[0]
            availability = listing.get('Availability', {})
            delivery_info = listing.get('DeliveryInfo', {})

            inventory_status = {
                "asin": asin,
                "in_stock": availability.get('Type') == 'Now',
                "availability_message": availability.get('Message', 'Unknown'),
                "availability_type": availability.get('Type', 'Unknown'),
                "is_amazon_fulfilled": delivery_info.get('IsAmazonFulfilled', False),
                "is_prime_eligible": delivery_info.get('IsPrimeEligible', False),
                "timestamp": datetime.now().isoformat()
            }

            response_time = (time.time() - start_time) * 1000
            self._update_metrics(True, response_time)

            return inventory_status

        except Exception as e:
            logger.error(f"Failed to get inventory status for {asin}: {e}")
            response_time = (time.time() - start_time) * 1000
            self._update_metrics(False, response_time, str(e))
            return {
                "asin": asin,
                "in_stock": False,
                "availability_message": f"Error: {str(e)}",
                "availability_type": "Error"
            }


__all__ = ["AmazonAdapter", "AmazonSearchFilters"]