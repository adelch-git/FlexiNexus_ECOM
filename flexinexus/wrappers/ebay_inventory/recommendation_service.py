"""
eBay Inventory Mapping - Recommendation Service.

Service layer that adapts the recommendation engine to the router's interface.
Handles data fetching, candidate generation, and result transformation.

Week 4 Enhancements:
- Caching (L1 + L2 Redis)
- Metrics tracking
- Performance optimization
"""

from __future__ import annotations

import logging
import time
from typing import List, Optional

from .recommendation_engine import (
    EbayMappingRecommendationEngine,
    ProductMatch,
    MappingRecommendationResult,
    get_ebay_recommendation_engine,
)
from .ebay_graphql_client import (
    create_ebay_inventory_mapping_client,
    EbayInventoryMappingGraphQLClient,
)
from .cache import get_ebay_inventory_cache, EbayInventoryCache
from .metrics import get_ebay_inventory_metrics, EbayInventoryMetrics
from .ebay_item_client import EbayItemClient

logger = logging.getLogger("app.wrappers.ebay_inventory.recommendation_service")

# ============================================================================
# RECOMMENDATION SERVICE
# ============================================================================

class RecommendationService:
    """
    Service layer for generating mapping recommendations.
    
    Coordinates between:
    - eBay API (fetch item data)
    - Target marketplace APIs (fetch candidate products)
    - Recommendation engine (generate recommendations)
    """
    
    def __init__(
        self,
        recommendation_engine: EbayMappingRecommendationEngine,
        ebay_client: Optional[EbayInventoryMappingGraphQLClient] = None,
        cache: Optional[EbayInventoryCache] = None,
        metrics: Optional[EbayInventoryMetrics] = None,
        ebay_item_client: Optional[EbayItemClient] = None,
    ):
        """
        Initialize recommendation service.

        Args:
            recommendation_engine: Recommendation engine instance
            ebay_client: eBay GraphQL client (optional, will be created if not provided)
            cache: Cache instance (optional, will be created if not provided)
            metrics: Metrics instance (optional, will be created if not provided)
        """
        self.recommendation_engine = recommendation_engine
        self.ebay_client = ebay_client

        # Initialize cache (Week 4)
        self.cache = cache or get_ebay_inventory_cache()

        # Initialize metrics (Week 4)
        self.metrics = metrics or get_ebay_inventory_metrics()

        # Initialize real eBay Browse API client
        self.ebay_item_client = ebay_item_client or EbayItemClient()

        logger.info("Initialized RecommendationService (with caching, metrics, and real eBay client)")
    
    async def generate_recommendations(
        self,
        ebay_item_id: str,
        target_marketplace: str,
        limit: int = 10,
        min_confidence: float = 0.7
    ) -> List[MappingRecommendationResult]:
        """
        Generate mapping recommendations for an eBay item.

        Week 4 Enhancements:
        - Check cache before generating recommendations
        - Track metrics (duration, confidence, count)
        - Cache results for future requests

        Args:
            ebay_item_id: eBay item ID
            target_marketplace: Target marketplace (AMAZON, SHOPIFY, etc.)
            limit: Maximum number of recommendations
            min_confidence: Minimum confidence threshold

        Returns:
            List of mapping recommendations
        """
        start_time = time.time()

        try:
            logger.info(
                f"Generating recommendations: item={ebay_item_id}, "
                f"marketplace={target_marketplace}, limit={limit}"
            )

            # ================================================================
            # WEEK 4: CHECK CACHE FIRST
            # ================================================================
            cached_recommendations = self.cache.get_recommendations(
                ebay_item_id=ebay_item_id,
                target_marketplace=target_marketplace,
                limit=limit,
                min_confidence=min_confidence
            )

            if cached_recommendations is not None:
                logger.info(f"Cache hit for recommendations: {ebay_item_id}")
                self.metrics.track_cache_operation("recommendations", hit=True)

                # Convert from dict to Pydantic models
                recommendations = [
                    MappingRecommendationResult(**rec)
                    for rec in cached_recommendations
                ]

                # Track metrics
                duration = time.time() - start_time
                if recommendations:
                    avg_confidence = sum(r.confidence_score for r in recommendations) / len(recommendations)
                    self.metrics.track_recommendation(
                        target_marketplace=target_marketplace,
                        confidence=avg_confidence,
                        duration=duration,
                        count=len(recommendations)
                    )

                return recommendations

            # Cache miss - generate recommendations
            logger.info(f"Cache miss for recommendations: {ebay_item_id}")
            self.metrics.track_cache_operation("recommendations", hit=False)
            
            # Step 1: Fetch eBay item data
            ebay_item = await self._fetch_ebay_item(ebay_item_id)
            
            if not ebay_item:
                logger.warning(f"eBay item {ebay_item_id} not found")
                return []
            
            # Step 2: Fetch candidate products from target marketplace
            candidates = await self._fetch_candidate_products(
                ebay_item,
                target_marketplace
            )
            
            if not candidates:
                logger.warning(
                    f"No candidate products found for {ebay_item_id} "
                    f"in {target_marketplace}"
                )
                return []
            
            logger.info(f"Found {len(candidates)} candidate products")
            
            # Step 3: Generate recommendations using recommendation engine
            recommendations = await self.recommendation_engine.get_recommendations(
                ebay_item_id=ebay_item_id,
                ebay_item_title=ebay_item["title"],
                ebay_item_price=ebay_item["price"],
                target_marketplace=target_marketplace,
                candidate_products=candidates,
                ebay_item_category=ebay_item.get("category"),
                ebay_item_brand=ebay_item.get("brand"),
                ebay_item_identifiers=ebay_item.get("identifiers"),
                max_recommendations=limit
            )
            
            # Step 4: Filter by minimum confidence
            filtered_recommendations = [
                rec for rec in recommendations
                if rec.confidence_score >= min_confidence
            ]

            logger.info(
                f"Generated {len(filtered_recommendations)} recommendations "
                f"(filtered from {len(recommendations)} by min_confidence={min_confidence})"
            )

            # ================================================================
            # WEEK 4: CACHE RESULTS
            # ================================================================
            if filtered_recommendations:
                # Convert to dict for caching
                recommendations_dict = [
                    rec.model_dump() for rec in filtered_recommendations
                ]

                self.cache.set_recommendations(
                    ebay_item_id=ebay_item_id,
                    target_marketplace=target_marketplace,
                    limit=limit,
                    min_confidence=min_confidence,
                    recommendations=recommendations_dict,
                    ttl=1800  # 30 minutes
                )

                logger.info(f"Cached {len(filtered_recommendations)} recommendations")

            # ================================================================
            # WEEK 4: TRACK METRICS
            # ================================================================
            duration = time.time() - start_time

            if filtered_recommendations:
                avg_confidence = sum(r.confidence_score for r in filtered_recommendations) / len(filtered_recommendations)
                self.metrics.track_recommendation(
                    target_marketplace=target_marketplace,
                    confidence=avg_confidence,
                    duration=duration,
                    count=len(filtered_recommendations)
                )

            return filtered_recommendations

        except Exception as e:
            logger.error(f"Failed to generate recommendations: {e}", exc_info=True)

            # Track error metric
            duration = time.time() - start_time
            self.metrics.track_http_error(
                method="POST",
                endpoint="/recommend",
                error_type=type(e).__name__
            )

            raise
    
    async def _fetch_ebay_item(self, ebay_item_id: str) -> Optional[dict]:
        """
        Fetch eBay item data from real eBay Browse API.
        """
        logger.debug(f"Fetching eBay item {ebay_item_id} via Browse API")
        item = await self.ebay_item_client.get_item_by_id(ebay_item_id)
        if item and item.get("not_found"):
            logger.info("eBay item %s not found (status=%s)", ebay_item_id, item.get("status_code"))
            return None
        return item
    
    async def _fetch_candidate_products(
        self,
        ebay_item: dict,
        target_marketplace: str
    ) -> List[ProductMatch]:
        """
        Fetch candidate products from target marketplace.
        
        For now, returns mock data. In production, this would call marketplace APIs.
        
        Args:
            ebay_item: eBay item data
            target_marketplace: Target marketplace
        
        Returns:
            List of candidate products
        """
        # TODO: Implement real marketplace API calls
        # For now, return mock candidates for testing
        logger.debug(
            f"Fetching candidates from {target_marketplace} "
            f"for '{ebay_item['title']}' (using mock data)"
        )
        
        # Generate mock candidates with varying similarity
        candidates = [
            ProductMatch(
                product_id="B0CHX1W1XY",
                product_title="Apple iPhone 15 Pro Max 256GB Natural Titanium",
                product_description="Latest iPhone with A17 Pro chip, titanium design, and advanced camera system.",
                price=1199.99,
                currency="USD",
                category="Cell Phones & Smartphones",
                brand="Apple",
                upc="195949038864",
                mpn="MU773LL/A",
                availability_status="IN_STOCK"
            ),
            ProductMatch(
                product_id="B0CHX2W2YZ",
                product_title="Apple iPhone 15 Pro Max 512GB Natural Titanium",
                product_description="iPhone 15 Pro Max with 512GB storage.",
                price=1399.99,
                currency="USD",
                category="Cell Phones & Smartphones",
                brand="Apple",
                mpn="MU774LL/A",
                availability_status="IN_STOCK"
            ),
            ProductMatch(
                product_id="B0CHX3W3ZA",
                product_title="Apple iPhone 15 Pro 256GB Natural Titanium",
                product_description="iPhone 15 Pro (not Max) with 256GB storage.",
                price=999.99,
                currency="USD",
                category="Cell Phones & Smartphones",
                brand="Apple",
                availability_status="IN_STOCK"
            ),
            ProductMatch(
                product_id="B0CHX4W4AB",
                product_title="Apple iPhone 14 Pro Max 256GB Deep Purple",
                product_description="Previous generation iPhone 14 Pro Max.",
                price=899.99,
                currency="USD",
                category="Cell Phones & Smartphones",
                brand="Apple",
                availability_status="IN_STOCK"
            ),
            ProductMatch(
                product_id="B0CHX5W5BC",
                product_title="Samsung Galaxy S24 Ultra 256GB Titanium Gray",
                product_description="Samsung flagship phone with titanium design.",
                price=1199.99,
                currency="USD",
                category="Cell Phones & Smartphones",
                brand="Samsung",
                availability_status="IN_STOCK"
            ),
        ]
        
        return candidates


# ============================================================================
# FACTORY FUNCTION
# ============================================================================

async def get_recommendation_service() -> RecommendationService:
    """
    Get or create recommendation service (singleton).
    
    Returns:
        RecommendationService instance
    """
    global _recommendation_service
    
    if _recommendation_service is None:
        # Get recommendation engine
        engine = await get_ebay_recommendation_engine()
        
        # Create eBay client (optional)
        try:
            ebay_client = await create_ebay_inventory_mapping_client()
        except Exception as e:
            logger.warning(f"Failed to create eBay client: {e}")
            ebay_client = None
        
        # Create service
        _recommendation_service = RecommendationService(
            recommendation_engine=engine,
            ebay_client=ebay_client
        )
        
        logger.info("Created RecommendationService")
    
    return _recommendation_service


# Global singleton instance
_recommendation_service: Optional[RecommendationService] = None


__all__ = [
    "RecommendationService",
    "get_recommendation_service",
]

