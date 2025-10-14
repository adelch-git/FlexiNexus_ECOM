"""Amazon Product Advertising API 5.0 adapter with Registry integration."""

from .adapter import AmazonAdapter, AmazonSearchFilters
from .paapi5_client import PAAPI5Client

# Lazy registration - register when first accessed, not at module load
def _ensure_registered():
    """Lazy registration to avoid circular import at module level."""
    from ...core.registry import get_registry
    registry = get_registry()
    if not registry.get("amazon"):
        registry.register(
            name="amazon",
            adapter_class=AmazonAdapter,
            version="2.0.0",
            domains=["ecommerce", "retail"],
            metadata={
                "author": "Gift Genie Team",
                "description": "Production Amazon PA-API 5.0 adapter with AWS Signature V4"
            },
            is_builtin=True
        )

__all__ = [
    "AmazonAdapter",
    "AmazonSearchFilters",
    "PAAPI5Client",
    "_ensure_registered"
]