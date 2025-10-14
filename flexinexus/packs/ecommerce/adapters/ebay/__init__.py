"""eBay adapter module with production-ready features and Registry support."""

from .adapter import EbayAdapter, EbaySearchFilters, EbayProductData
from .client import EbayAPIClient
from .markets import EbayMarket, EbayMarketManager, EBAY_MARKETS

# Lazy registration - register when first accessed, not at module load
def _ensure_registered():
    """Lazy registration to avoid circular import at module level."""
    from ...core.registry import get_registry
    registry = get_registry()
    if not registry.get("ebay"):
        registry.register(
            name="ebay",
            adapter_class=EbayAdapter,
            version="2.0.0",
            domains=["ecommerce", "retail", "marketplace"],
            metadata={
                "author": "Gift Genie Team",
                "description": "Production eBay adapter with multi-market support"
            },
            is_builtin=True
        )

__all__ = [
    "EbayAdapter",
    "EbaySearchFilters",
    "EbayProductData",
    "EbayAPIClient",
    "EbayMarket",
    "EbayMarketManager",
    "EBAY_MARKETS",
    "_ensure_registered"
]