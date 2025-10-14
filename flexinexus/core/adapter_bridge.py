"""
Adapter Bridge - Backward compatibility layer.

This module provides a bridge between existing BaseAdapter implementations
and the new UniversalDecisionEngine's DataSourceAdapter protocol.

This allows progressive migration without breaking existing code.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List

from flexinexus.packs.ecommerce.adapters.base.adapter_interface import BaseAdapter
from .types import DataSourceAdapter

logger = logging.getLogger(__name__)


class AdapterBridge:
    """
    Bridge adapter that makes BaseAdapter compatible with DataSourceAdapter.
    
    This is a production-ready adapter pattern that enables:
    - Backward compatibility with existing adapters
    - Progressive migration to new architecture
    - Zero breaking changes
    - Transparent integration
    
    Usage:
        # Existing adapter
        amazon_adapter = get_adapter("amazon")
        
        # Wrap for Universal Engine
        bridge = AdapterBridge(amazon_adapter)
        
        # Use with Universal Engine
        response = await universal_engine.discover(query, bridge)
    """
    
    def __init__(self, base_adapter: BaseAdapter):
        """
        Initialize adapter bridge.
        
        Args:
            base_adapter: Existing BaseAdapter instance to wrap
        """
        self.base_adapter = base_adapter
        self._cached_schema: Dict[str, Any] | None = None
        
        logger.debug(
            f"AdapterBridge created for platform: {base_adapter.platform_name}"
        )
    
    async def retrieve(self, params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Retrieve candidates from data source.
        
        Maps Universal Engine parameters to BaseAdapter search format.
        
        Args:
            params: Search parameters from Universal Engine
                Expected keys: query, filters, limit, offset
        
        Returns:
            List of raw product/item dictionaries
        """
        try:
            # Create SearchFilters for BaseAdapter
            from flexinexus.packs.ecommerce.adapters.base.adapter_interface import SearchFilters
            
            # Build filters object (may need platform-specific logic)
            filters = self._build_search_filters(params)
            
            # Call existing adapter
            raw_results = await self.base_adapter.search_products(
                filters=filters,
                **params.get("kwargs", {})
            )
            
            # Normalize all results
            normalized = []
            for raw in raw_results:
                try:
                    normalized_item = self.base_adapter.normalize_product(raw)
                    # Convert ProductData to dict
                    if hasattr(normalized_item, "__dict__"):
                        normalized.append(vars(normalized_item))
                    else:
                        normalized.append(normalized_item)
                except Exception as e:
                    logger.warning(
                        f"Failed to normalize item {raw.get('id', 'unknown')}: {e}"
                    )
                    # Include raw item as fallback
                    normalized.append(raw)
            
            logger.debug(
                f"Retrieved {len(normalized)} items from {self.base_adapter.platform_name}"
            )
            
            return normalized
            
        except Exception as e:
            logger.error(
                f"Retrieve failed for {self.base_adapter.platform_name}: {e}",
                exc_info=True
            )
            # Return empty list instead of failing
            return []
    
    async def get_schema(self) -> Dict[str, Any]:
        """
        Get data source schema.
        
        Uses cached schema if available, otherwise infers from adapter capabilities.
        
        Returns:
            Schema dictionary describing data structure
        """
        if self._cached_schema is not None:
            return self._cached_schema
        
        try:
            # Try to extract taxonomy (may contain schema info)
            taxonomy = await self.base_adapter.extract_taxonomy()
            
            # Build schema from taxonomy and capabilities
            capabilities = self.base_adapter.get_capabilities()
            
            schema = {
                "platform": self.base_adapter.platform_name,
                "capabilities": {
                    "search": capabilities.supports_search,
                    "categories": capabilities.supports_categories,
                    "details": capabilities.supports_details,
                    "batch": capabilities.supports_batch,
                    "real_time": capabilities.supports_real_time,
                },
                "limits": {
                    "max_results_per_request": capabilities.max_results_per_request,
                    "rate_limit_per_minute": capabilities.rate_limit_per_minute,
                },
                "taxonomy": taxonomy,
            }
            
            # Cache for future use
            self._cached_schema = schema
            
            logger.debug(
                f"Schema generated for {self.base_adapter.platform_name}"
            )
            
            return schema
            
        except Exception as e:
            logger.warning(
                f"Schema extraction failed for {self.base_adapter.platform_name}: {e}"
            )
            # Return minimal schema
            return {
                "platform": self.base_adapter.platform_name,
                "capabilities": {},
                "error": str(e),
            }
    
    def get_metadata(self) -> Dict[str, Any]:
        """
        Get adapter metadata.
        
        Returns metadata useful for domain detection and routing.
        
        Returns:
            Metadata dictionary
        """
        capabilities = self.base_adapter.get_capabilities()
        metrics = self.base_adapter.get_metrics()
        
        return {
            "platform": self.base_adapter.platform_name,
            "api_type": "rest",  # Most adapters are REST
            "authentication": capabilities.authentication_type,
            "healthy": self.base_adapter.is_healthy(),
            "metrics": {
                "requests_total": metrics.requests_total,
                "success_rate": (
                    metrics.requests_successful / metrics.requests_total
                    if metrics.requests_total > 0
                    else 0.0
                ),
                "avg_response_time": metrics.average_response_time,
            },
        }
    
    def _build_search_filters(self, params: Dict[str, Any]) -> Any:
        """
        Build SearchFilters from Universal Engine parameters.
        
        This is a simple implementation. Platform-specific adapters
        may need custom filter building logic.
        
        Args:
            params: Parameters from Universal Engine
        
        Returns:
            SearchFilters object compatible with BaseAdapter
        """
        # Create a simple dataclass-like object for filters
        class SimpleSearchFilters:
            def __init__(self, **kwargs):
                for key, value in kwargs.items():
                    setattr(self, key, value)
        
        filters = SimpleSearchFilters(
            query=params.get("query", ""),
            category_id=params.get("filters", {}).get("category_id"),
            price_min=params.get("filters", {}).get("price_min"),
            price_max=params.get("filters", {}).get("price_max"),
            limit=params.get("limit", 20),
            offset=params.get("offset", 0),
        )
        
        return filters


def create_universal_adapter(base_adapter: BaseAdapter) -> AdapterBridge:
    """
    Factory function to create a Universal Engine compatible adapter.
    
    This is the recommended way to create bridges.
    
    Args:
        base_adapter: Existing BaseAdapter instance
    
    Returns:
        AdapterBridge compatible with UniversalDecisionEngine
    
    Example:
        >>> from flexinexus.packs.ecommerce.adapters.factory import get_adapter
        >>> from flexinexus.core.adapter_bridge import create_universal_adapter
        >>>
        >>> # Get existing adapter
        >>> amazon = get_adapter("amazon")
        >>>
        >>> # Create universal bridge
        >>> universal_amazon = create_universal_adapter(amazon)
        >>>
        >>> # Use with Universal Engine
        >>> response = await engine.discover(query, universal_amazon)
    """
    return AdapterBridge(base_adapter)


__all__ = ["AdapterBridge", "create_universal_adapter"]

