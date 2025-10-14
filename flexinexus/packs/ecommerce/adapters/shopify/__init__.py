"""Shopify adapter module with REST, GraphQL support and Registry integration."""

from .adapter import ShopifyAdapter, ShopifySearchFilters, ShopifyProductData
from .graphql_client import ShopifyGraphQLClient, GraphQLResponse, PaginationInfo

# Lazy registration - register when first accessed, not at module load
def _ensure_registered():
    """Lazy registration to avoid circular import at module level."""
    from ...core.registry import get_registry
    registry = get_registry()
    if not registry.get("shopify"):
        registry.register(
            name="shopify",
            adapter_class=ShopifyAdapter,
            version="2.0.0",
            domains=["ecommerce", "retail"],
            metadata={
                "author": "Gift Genie Team",
                "description": "Production Shopify adapter with Admin API and GraphQL support"
            },
            is_builtin=True
        )

__all__ = [
    "ShopifyAdapter",
    "ShopifySearchFilters",
    "ShopifyProductData",
    "ShopifyGraphQLClient",
    "GraphQLResponse",
    "PaginationInfo",
    "_ensure_registered"
]