"""
FlexiNexus E-commerce Pack.

Domain-specific components for e-commerce platforms:
- Product, Price, Inventory, Variant, Category, Brand, Review entities
- Shopify, eBay, Amazon, Etsy adapters
- E-commerce validation rules (price > 0, SKU format, stock >= 0)
- Product data transformations

This pack works with FlexiNexus Core to provide seamless e-commerce integrations.
"""

from .ontology import (
    ECOMMERCE_ONTOLOGY,
    ProductEntity,
    PriceEntity,
    InventoryEntity,
    VariantEntity,
)

__all__ = [
    "ECOMMERCE_ONTOLOGY",
    "ProductEntity",
    "PriceEntity",
    "InventoryEntity",
    "VariantEntity",
]