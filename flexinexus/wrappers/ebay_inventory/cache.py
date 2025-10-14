"""
eBay Inventory Mapping - Caching Layer.

Production-ready two-level caching (L1: Memory + L2: Redis) for:
- Recommendations (30 min TTL)
- eBay item data (15 min TTL)
- Candidate products (10 min TTL)

Architecture: L1 (fast, in-memory) → L2 (persistent, Redis)
Quality: Production-ready, graceful fallback, comprehensive metrics
"""

from __future__ import annotations

import logging
import json
import hashlib
from typing import Optional, Dict, Any, List
from datetime import datetime

from flexinexus.core.utils.cache import TTLCache

from .config import get_ebay_inventory_config

logger = logging.getLogger("app.wrappers.ebay_inventory.cache")

# Try to import Redis (optional dependency)
try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis not available - using memory-only cache")

# ============================================================================
# CACHE KEYS
# ============================================================================

def _make_cache_key(prefix: str, *args: Any) -> str:
    """
    Generate cache key from prefix and arguments.
    
    Args:
        prefix: Key prefix (e.g., "rec", "ebay", "cand")
        *args: Arguments to hash
    
    Returns:
        Cache key string
    """
    # Create stable hash from arguments
    key_data = json.dumps(args, sort_keys=True, default=str)
    key_hash = hashlib.md5(key_data.encode()).hexdigest()[:16]
    return f"ebay_inv:{prefix}:{key_hash}"


# ============================================================================
# TWO-LEVEL CACHE
# ============================================================================

class EbayInventoryCache:
    """
    Two-level cache for eBay Inventory Mapping.
    
    L1: In-memory TTL cache (fast, limited size)
    L2: Redis cache (persistent, larger capacity)
    
    Features:
    - Automatic fallback to L1 if Redis unavailable
    - Configurable TTLs per data type
    - JSON serialization
    - Cache statistics
    - Graceful degradation
    """
    
    def __init__(
        self,
        redis_url: Optional[str] = None,
        redis_ssl: bool = False,
        l1_max_items: int = 1000,
    ):
        """
        Initialize two-level cache.
        
        Args:
            redis_url: Redis URL (optional)
            redis_ssl: Enable SSL for Redis
            l1_max_items: Maximum items in L1 cache
        """
        # L1: In-memory cache
        self.l1_recommendations = TTLCache[str, Dict[str, Any]](
            default_ttl=1800.0,  # 30 minutes
            max_items=l1_max_items
        )
        self.l1_ebay_items = TTLCache[str, Dict[str, Any]](
            default_ttl=900.0,  # 15 minutes
            max_items=l1_max_items
        )
        self.l1_candidates = TTLCache[str, List[Dict[str, Any]]](
            default_ttl=600.0,  # 10 minutes
            max_items=l1_max_items
        )
        
        # L2: Redis cache (optional)
        self.redis_client: Optional[redis.Redis] = None
        self.redis_enabled = False
        
        if redis_url and REDIS_AVAILABLE:
            try:
                self.redis_client = redis.from_url(
                    redis_url,
                    decode_responses=True,
                    ssl=redis_ssl,
                    socket_connect_timeout=2,
                    socket_timeout=2,
                )
                # Test connection
                self.redis_client.ping()
                self.redis_enabled = True
                logger.info(f"Redis cache enabled: {redis_url}")
            except Exception as e:
                logger.warning(f"Redis connection failed: {e} - using memory-only cache")
                self.redis_client = None
                self.redis_enabled = False
        
        # Statistics
        self.stats = {
            "l1_hits": 0,
            "l2_hits": 0,
            "misses": 0,
            "sets": 0,
            "errors": 0,
        }
        
        logger.info(
            f"EbayInventoryCache initialized "
            f"(L1: {l1_max_items} items, L2: {'enabled' if self.redis_enabled else 'disabled'})"
        )
    
    def _serialize(self, value: Any) -> str:
        """Serialize value to JSON string."""
        return json.dumps(value, default=str)
    
    def _deserialize(self, value: str) -> Any:
        """Deserialize JSON string to value."""
        return json.loads(value)
    
    # ========================================================================
    # RECOMMENDATIONS CACHE
    # ========================================================================
    
    def get_recommendations(
        self,
        ebay_item_id: str,
        target_marketplace: str,
        limit: int,
        min_confidence: float
    ) -> Optional[List[Dict[str, Any]]]:
        """
        Get cached recommendations.
        
        Args:
            ebay_item_id: eBay item ID
            target_marketplace: Target marketplace
            limit: Max recommendations
            min_confidence: Min confidence threshold
        
        Returns:
            Cached recommendations or None
        """
        key = _make_cache_key("rec", ebay_item_id, target_marketplace, limit, min_confidence)
        
        # Try L1 cache
        value = self.l1_recommendations.get(key)
        if value is not None:
            self.stats["l1_hits"] += 1
            logger.debug(f"L1 cache hit: {key}")
            return value
        
        # Try L2 cache (Redis)
        if self.redis_enabled and self.redis_client:
            try:
                value_str = self.redis_client.get(key)
                if value_str:
                    value = self._deserialize(value_str)
                    # Populate L1 cache
                    self.l1_recommendations.set(key, value)
                    self.stats["l2_hits"] += 1
                    logger.debug(f"L2 cache hit: {key}")
                    return value
            except Exception as e:
                logger.warning(f"Redis get failed: {e}")
                self.stats["errors"] += 1
        
        self.stats["misses"] += 1
        return None
    
    def set_recommendations(
        self,
        ebay_item_id: str,
        target_marketplace: str,
        limit: int,
        min_confidence: float,
        recommendations: List[Dict[str, Any]],
        ttl: int = 1800
    ):
        """
        Cache recommendations.
        
        Args:
            ebay_item_id: eBay item ID
            target_marketplace: Target marketplace
            limit: Max recommendations
            min_confidence: Min confidence threshold
            recommendations: Recommendations to cache
            ttl: Time to live in seconds (default: 30 min)
        """
        key = _make_cache_key("rec", ebay_item_id, target_marketplace, limit, min_confidence)
        
        # Set in L1 cache
        self.l1_recommendations.set(key, recommendations, ttl=float(ttl))
        
        # Set in L2 cache (Redis)
        if self.redis_enabled and self.redis_client:
            try:
                value_str = self._serialize(recommendations)
                self.redis_client.setex(key, ttl, value_str)
            except Exception as e:
                logger.warning(f"Redis set failed: {e}")
                self.stats["errors"] += 1
        
        self.stats["sets"] += 1
        logger.debug(f"Cached recommendations: {key} (TTL: {ttl}s)")
    
    # ========================================================================
    # EBAY ITEM CACHE
    # ========================================================================
    
    def get_ebay_item(self, ebay_item_id: str) -> Optional[Dict[str, Any]]:
        """Get cached eBay item data."""
        key = _make_cache_key("ebay", ebay_item_id)
        
        # Try L1
        value = self.l1_ebay_items.get(key)
        if value is not None:
            self.stats["l1_hits"] += 1
            return value
        
        # Try L2
        if self.redis_enabled and self.redis_client:
            try:
                value_str = self.redis_client.get(key)
                if value_str:
                    value = self._deserialize(value_str)
                    self.l1_ebay_items.set(key, value)
                    self.stats["l2_hits"] += 1
                    return value
            except Exception as e:
                logger.warning(f"Redis get failed: {e}")
                self.stats["errors"] += 1
        
        self.stats["misses"] += 1
        return None
    
    def set_ebay_item(self, ebay_item_id: str, item_data: Dict[str, Any], ttl: int = 900):
        """Cache eBay item data (default: 15 min)."""
        key = _make_cache_key("ebay", ebay_item_id)
        
        self.l1_ebay_items.set(key, item_data, ttl=float(ttl))
        
        if self.redis_enabled and self.redis_client:
            try:
                self.redis_client.setex(key, ttl, self._serialize(item_data))
            except Exception as e:
                logger.warning(f"Redis set failed: {e}")
                self.stats["errors"] += 1
        
        self.stats["sets"] += 1
    
    # ========================================================================
    # CANDIDATE PRODUCTS CACHE
    # ========================================================================
    
    def get_candidates(
        self,
        ebay_item_title: str,
        target_marketplace: str
    ) -> Optional[List[Dict[str, Any]]]:
        """Get cached candidate products."""
        key = _make_cache_key("cand", ebay_item_title, target_marketplace)
        
        # Try L1
        value = self.l1_candidates.get(key)
        if value is not None:
            self.stats["l1_hits"] += 1
            return value
        
        # Try L2
        if self.redis_enabled and self.redis_client:
            try:
                value_str = self.redis_client.get(key)
                if value_str:
                    value = self._deserialize(value_str)
                    self.l1_candidates.set(key, value)
                    self.stats["l2_hits"] += 1
                    return value
            except Exception as e:
                logger.warning(f"Redis get failed: {e}")
                self.stats["errors"] += 1
        
        self.stats["misses"] += 1
        return None
    
    def set_candidates(
        self,
        ebay_item_title: str,
        target_marketplace: str,
        candidates: List[Dict[str, Any]],
        ttl: int = 600
    ):
        """Cache candidate products (default: 10 min)."""
        key = _make_cache_key("cand", ebay_item_title, target_marketplace)
        
        self.l1_candidates.set(key, candidates, ttl=float(ttl))
        
        if self.redis_enabled and self.redis_client:
            try:
                self.redis_client.setex(key, ttl, self._serialize(candidates))
            except Exception as e:
                logger.warning(f"Redis set failed: {e}")
                self.stats["errors"] += 1
        
        self.stats["sets"] += 1
    
    # ========================================================================
    # CACHE MANAGEMENT
    # ========================================================================
    
    def clear(self):
        """Clear all caches."""
        self.l1_recommendations.clear()
        self.l1_ebay_items.clear()
        self.l1_candidates.clear()
        
        if self.redis_enabled and self.redis_client:
            try:
                # Delete all keys with our prefix
                keys = self.redis_client.keys("ebay_inv:*")
                if keys:
                    self.redis_client.delete(*keys)
            except Exception as e:
                logger.warning(f"Redis clear failed: {e}")
        
        logger.info("Cache cleared")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        total_requests = self.stats["l1_hits"] + self.stats["l2_hits"] + self.stats["misses"]
        hit_rate = (
            (self.stats["l1_hits"] + self.stats["l2_hits"]) / total_requests
            if total_requests > 0 else 0.0
        )
        
        return {
            **self.stats,
            "total_requests": total_requests,
            "hit_rate": round(hit_rate, 3),
            "redis_enabled": self.redis_enabled,
        }


# ============================================================================
# FACTORY FUNCTION
# ============================================================================

_cache_instance: Optional[EbayInventoryCache] = None


def get_ebay_inventory_cache() -> EbayInventoryCache:
    """
    Get or create eBay inventory cache (singleton).
    
    Returns:
        EbayInventoryCache instance
    """
    global _cache_instance
    
    if _cache_instance is None:
        try:
            config = get_ebay_inventory_config()
            _cache_instance = EbayInventoryCache(
                redis_url=config.redis_url,
                redis_ssl=config.redis_ssl,
                l1_max_items=1000,
            )
        except Exception:
            # Fallback to memory-only cache
            _cache_instance = EbayInventoryCache(
                redis_url=None,
                redis_ssl=False,
                l1_max_items=1000,
            )
        
        logger.info("Created EbayInventoryCache instance")
    
    return _cache_instance


__all__ = [
    "EbayInventoryCache",
    "get_ebay_inventory_cache",
]

