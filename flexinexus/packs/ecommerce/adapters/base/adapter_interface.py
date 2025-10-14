"""
Base adapter interface for all platform adapters.
Production-ready interface without mocks or simulations.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Protocol, runtime_checkable
from datetime import datetime

# Import exceptions from core (no duplication)
from flexinexus.core.exceptions import (
    AdapterError,
    AuthenticationError,
    RateLimitError,
    PlatformError
)

logger = logging.getLogger("app.adapters.base")


@dataclass
class AdapterMetrics:
    """Metrics for adapter performance monitoring."""
    requests_total: int = 0
    requests_successful: int = 0
    requests_failed: int = 0
    average_response_time: float = 0.0
    cache_hit_rate: float = 0.0
    last_error: Optional[str] = None
    last_updated: Optional[datetime] = None


@dataclass
class PlatformCapabilities:
    """Platform-specific capabilities."""
    supports_search: bool = True
    supports_categories: bool = True
    supports_details: bool = True
    supports_batch: bool = False
    supports_real_time: bool = False
    max_results_per_request: int = 100
    rate_limit_per_minute: int = 1000
    authentication_type: str = "api_key"


@runtime_checkable
class SearchFilters(Protocol):
    """Protocol for search filters."""
    query: str
    category_id: Optional[str] = None
    price_min: Optional[float] = None
    price_max: Optional[float] = None
    limit: int = 20
    offset: int = 0


@runtime_checkable
class ProductData(Protocol):
    """Protocol for normalized product data."""
    id: str
    platform: str
    title: str
    price: Optional[float]
    currency: Optional[str]
    image: Optional[str]
    url: Optional[str]
    categories: Optional[List[str]]
    brand: Optional[str]
    rating: Optional[float]
    reviews_count: Optional[int]


class BaseAdapter(ABC):
    """
    Base adapter interface for all e-commerce platforms.

    This interface defines the contract that all adapters must implement
    for seamless integration with the Gift Genie engine.
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.metrics = AdapterMetrics()
        self.capabilities = self._get_capabilities()
        self._authenticated = False

    @property
    @abstractmethod
    def platform_name(self) -> str:
        """Platform identifier (e.g., 'ebay', 'shopify', 'amazon')."""
        pass

    @abstractmethod
    def _get_capabilities(self) -> PlatformCapabilities:
        """Return platform-specific capabilities."""
        pass

    @abstractmethod
    async def authenticate(self) -> bool:
        """
        Authenticate with the platform API.

        Returns:
            bool: True if authentication successful, False otherwise
        """
        pass

    @abstractmethod
    async def test_connection(self) -> bool:
        """
        Test connection to platform API.

        Returns:
            bool: True if connection is healthy, False otherwise
        """
        pass

    @abstractmethod
    async def extract_taxonomy(self) -> Dict[str, Any]:
        """
        Extract complete platform taxonomy/category structure.

        Returns:
            Dict containing hierarchical category structure with metadata
        """
        pass

    @abstractmethod
    async def search_products(
        self,
        filters: SearchFilters,
        **kwargs: Any
    ) -> List[Dict[str, Any]]:
        """
        Search for products using platform-specific filters.

        Args:
            filters: SearchFilters object with query parameters
            **kwargs: Additional platform-specific parameters

        Returns:
            List of raw product data from platform API
        """
        pass

    @abstractmethod
    async def get_product_details(self, product_id: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed product information.

        Args:
            product_id: Platform-specific product identifier

        Returns:
            Detailed product data or None if not found
        """
        pass

    @abstractmethod
    def normalize_product(self, raw_product: Dict[str, Any]) -> ProductData:
        """
        Normalize raw platform data to standard format.

        Args:
            raw_product: Raw product data from platform API

        Returns:
            ProductData object in standardized format
        """
        pass

    async def batch_search(
        self,
        queries: List[SearchFilters],
        **kwargs: Any
    ) -> List[List[Dict[str, Any]]]:
        """
        Perform batch search operations if supported by platform.

        Args:
            queries: List of SearchFilters objects
            **kwargs: Additional parameters

        Returns:
            List of result lists corresponding to each query
        """
        if not self.capabilities.supports_batch:
            # Fallback to sequential searches
            results = []
            for query in queries:
                result = await self.search_products(query, **kwargs)
                results.append(result)
            return results

        return await self._batch_search_implementation(queries, **kwargs)

    @abstractmethod
    async def _batch_search_implementation(
        self,
        queries: List[SearchFilters],
        **kwargs: Any
    ) -> List[List[Dict[str, Any]]]:
        """Platform-specific batch search implementation."""
        pass

    async def get_category_insights(self, category_id: str) -> Dict[str, Any]:
        """
        Get insights about a specific category (optional).

        Args:
            category_id: Platform-specific category identifier

        Returns:
            Category insights including popular products, attributes, etc.
        """
        return {
            "category_id": category_id,
            "insights_available": False,
            "message": f"Category insights not implemented for {self.platform_name}"
        }

    def get_metrics(self) -> AdapterMetrics:
        """Get adapter performance metrics."""
        return self.metrics

    def get_capabilities(self) -> PlatformCapabilities:
        """Get platform capabilities."""
        return self.capabilities

    def is_healthy(self) -> bool:
        """Check if adapter is in healthy state."""
        return (
            self._authenticated and
            self.metrics.requests_failed < self.metrics.requests_total * 0.1
        )

    def _update_metrics(
        self,
        success: bool,
        response_time: float,
        error: Optional[str] = None
    ) -> None:
        """Update adapter metrics."""
        self.metrics.requests_total += 1
        if success:
            self.metrics.requests_successful += 1
        else:
            self.metrics.requests_failed += 1
            self.metrics.last_error = error

        # Update rolling average
        total_requests = self.metrics.requests_total
        current_avg = self.metrics.average_response_time
        self.metrics.average_response_time = (
            (current_avg * (total_requests - 1) + response_time) / total_requests
        )
        self.metrics.last_updated = datetime.now()


# NOTE: Exceptions are imported from flexinexus.core.exceptions (no duplication)
# They are re-exported here for backward compatibility


__all__ = [
    "BaseAdapter",
    "AdapterMetrics",
    "PlatformCapabilities",
    "SearchFilters",
    "ProductData",
    "AdapterError",
    "AuthenticationError",
    "RateLimitError",
    "PlatformError"
]