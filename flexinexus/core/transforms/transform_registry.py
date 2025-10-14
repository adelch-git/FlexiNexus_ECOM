"""
Transform Registry - Centralized transform management.

This module provides a centralized registry for managing all transformers
and performing bulk transformations with caching and optimization.

Features:
1. **Auto-registration**: Automatically register all platform transformers
2. **Bulk operations**: Transform multiple items efficiently
3. **Caching**: Cache transformation results for performance
4. **Statistics**: Track transformation metrics
5. **Validation**: Integrate with validators during transformation
6. **Error handling**: Graceful degradation on errors

Usage:
    registry = get_transform_registry()
    result = registry.transform(data, "ebay", TransformDirection.API_TO_UNIVERSAL)
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta

from .bidirectional_transforms import (
    BaseTransformer,
    TransformDirection,
    TransformResult,
    TransformEngine,
    get_transform_engine,
)
from .platform_transforms import get_platform_transformer

logger = logging.getLogger(__name__)


# ============================================================================
# TRANSFORM REGISTRY
# ============================================================================

class TransformRegistry:
    """
    Centralized registry for managing all transformers.
    
    This registry provides:
    - Auto-registration of platform transformers
    - Bulk transformation operations
    - Caching for performance
    - Statistics tracking
    - Validation integration
    """
    
    def __init__(self):
        self._engine = get_transform_engine()
        self._cache: Dict[str, TransformResult] = {}
        self._cache_ttl = timedelta(minutes=5)
        self._cache_hits = 0
        self._cache_misses = 0
        
        # Auto-register all platform transformers
        self._auto_register()
    
    def _auto_register(self) -> None:
        """Auto-register all platform transformers."""
        platforms = ["ebay", "shopify", "amazon", "stripe"]
        
        for platform in platforms:
            transformer = get_platform_transformer(platform)
            if transformer:
                self._engine.register_transformer(platform, transformer)
                logger.info(f"✅ Registered transformer: {platform}")
            else:
                logger.warning(f"⚠️ Failed to register transformer: {platform}")
    
    def transform(
        self,
        data: Dict[str, Any],
        platform: str,
        direction: TransformDirection,
        use_cache: bool = True
    ) -> TransformResult:
        """
        Transform data for a specific platform and direction.
        
        Args:
            data: Data to transform
            platform: Platform name
            direction: Transform direction
            use_cache: Whether to use cache
            
        Returns:
            TransformResult
        """
        # Check cache
        if use_cache:
            cache_key = self._make_cache_key(data, platform, direction)
            cached = self._get_from_cache(cache_key)
            if cached:
                self._cache_hits += 1
                return cached
            self._cache_misses += 1
        
        # Perform transformation
        result = self._engine.transform(data, platform, direction)
        
        # Cache result
        if use_cache and result.success:
            cache_key = self._make_cache_key(data, platform, direction)
            self._add_to_cache(cache_key, result)
        
        return result
    
    def bulk_transform(
        self,
        data_list: List[Dict[str, Any]],
        platform: str,
        direction: TransformDirection,
        use_cache: bool = True
    ) -> List[TransformResult]:
        """
        Transform multiple data items in bulk.
        
        Args:
            data_list: List of data items to transform
            platform: Platform name
            direction: Transform direction
            use_cache: Whether to use cache
            
        Returns:
            List of TransformResults
        """
        results = []
        
        for data in data_list:
            result = self.transform(data, platform, direction, use_cache)
            results.append(result)
        
        return results
    
    def transform_with_validation(
        self,
        data: Dict[str, Any],
        platform: str,
        direction: TransformDirection,
        validate: bool = True
    ) -> TransformResult:
        """
        Transform data with optional validation.
        
        Args:
            data: Data to transform
            platform: Platform name
            direction: Transform direction
            validate: Whether to validate after transformation
            
        Returns:
            TransformResult with validation results
        """
        # Perform transformation
        result = self.transform(data, platform, direction, use_cache=False)
        
        if not result.success:
            return result
        
        # Validate if requested
        if validate:
            try:
                from ..validation.empirical_validators import ValidatorRegistry
                from ..validation.ecommerce_validators import (
                    eBayCategoryValidator,
                    ShopifyProductIDValidator,
                    AmazonASINValidator,
                    StripePriceIDValidator,
                )
                
                # Get appropriate validators for platform
                validators = []
                
                if platform == "ebay":
                    validators.append(eBayCategoryValidator())
                elif platform == "shopify":
                    validators.append(ShopifyProductIDValidator())
                elif platform == "amazon":
                    validators.append(AmazonASINValidator())
                elif platform == "stripe":
                    validators.append(StripePriceIDValidator())
                
                # Validate transformed data
                for validator in validators:
                    validation_result = validator.validate(result.data)
                    
                    if not validation_result.is_valid:
                        for violation in validation_result.violations:
                            result.warnings.append(
                                f"Validation: {violation.field} - {violation.message}"
                            )
                
            except Exception as e:
                logger.warning(f"Validation failed: {e}")
                result.warnings.append(f"Validation error: {str(e)}")
        
        return result
    
    def validate_round_trip(
        self,
        data: Dict[str, Any],
        platform: str,
        direction: TransformDirection
    ) -> Tuple[bool, List[str]]:
        """
        Validate round-trip transformation consistency.
        
        Args:
            data: Original data to test
            platform: Platform name
            direction: Starting direction
            
        Returns:
            Tuple of (is_consistent, differences)
        """
        transformer = self._engine.get_transformer(platform)
        
        if not transformer:
            return False, [f"No transformer for platform: {platform}"]
        
        return transformer.validate_round_trip(data, direction)
    
    def get_stats(self, platform: Optional[str] = None) -> Dict[str, Any]:
        """
        Get transformation statistics.
        
        Args:
            platform: Optional platform name (None for all)
            
        Returns:
            Statistics dictionary
        """
        stats = self._engine.get_stats(platform)
        
        # Add cache stats
        stats["cache"] = {
            "hits": self._cache_hits,
            "misses": self._cache_misses,
            "hit_rate": (
                self._cache_hits / (self._cache_hits + self._cache_misses)
                if (self._cache_hits + self._cache_misses) > 0
                else 0.0
            ),
            "size": len(self._cache)
        }
        
        return stats
    
    def clear_cache(self) -> None:
        """Clear transformation cache."""
        self._cache.clear()
        logger.info("Transform cache cleared")
    
    def list_platforms(self) -> List[str]:
        """List all registered platforms."""
        return self._engine.list_platforms()
    
    # ========================================================================
    # CACHE HELPERS
    # ========================================================================
    
    def _make_cache_key(
        self,
        data: Dict[str, Any],
        platform: str,
        direction: TransformDirection
    ) -> str:
        """Create cache key from data, platform, and direction."""
        import hashlib
        import json
        
        # Create deterministic string representation
        data_str = json.dumps(data, sort_keys=True)
        key_str = f"{platform}:{direction.value}:{data_str}"
        
        # Hash for compact key
        return hashlib.md5(key_str.encode()).hexdigest()
    
    def _get_from_cache(self, key: str) -> Optional[TransformResult]:
        """Get result from cache if not expired."""
        if key not in self._cache:
            return None
        
        result, timestamp = self._cache[key]
        
        # Check expiration
        if datetime.now() - timestamp > self._cache_ttl:
            del self._cache[key]
            return None
        
        return result
    
    def _add_to_cache(self, key: str, result: TransformResult) -> None:
        """Add result to cache with timestamp."""
        self._cache[key] = (result, datetime.now())
        
        # Limit cache size (LRU-like)
        if len(self._cache) > 1000:
            # Remove oldest 10%
            sorted_items = sorted(
                self._cache.items(),
                key=lambda x: x[1][1]
            )
            for old_key, _ in sorted_items[:100]:
                del self._cache[old_key]


# ============================================================================
# SINGLETON INSTANCE
# ============================================================================

_transform_registry: Optional[TransformRegistry] = None


def get_transform_registry() -> TransformRegistry:
    """Get singleton transform registry instance."""
    global _transform_registry
    if _transform_registry is None:
        _transform_registry = TransformRegistry()
        logger.info("✅ Transform registry initialized")
    return _transform_registry


__all__ = [
    "TransformRegistry",
    "get_transform_registry",
]