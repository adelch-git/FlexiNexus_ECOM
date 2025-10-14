"""Base adapter interfaces and utilities."""

from .adapter_interface import (
    BaseAdapter,
    AdapterMetrics,
    PlatformCapabilities,
    SearchFilters,
    ProductData,
    AdapterError,
    AuthenticationError,
    RateLimitError,
    PlatformError
)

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