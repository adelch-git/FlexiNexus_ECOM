"""
E-commerce Pack Ontology.

Defines universal e-commerce entities, fields, and mapping patterns.
Production-ready ontology used by all e-commerce adapters (Shopify, eBay, Amazon, Etsy).

This ontology is the "pivot" schema that all platform-specific schemas map to/from.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class EntityType(str, Enum):
    """E-commerce entity types."""

    PRODUCT = "product"
    PRICE = "price"
    INVENTORY = "inventory"
    VARIANT = "variant"
    CATEGORY = "category"
    BRAND = "brand"
    IMAGE = "image"
    REVIEW = "review"
    ORDER = "order"
    CUSTOMER = "customer"


@dataclass
class FieldDefinition:
    """Universal field definition."""

    name: str
    type: str  # "string", "number", "boolean", "array", "object"
    required: bool = False
    description: str = ""
    examples: List[str] = field(default_factory=list)
    patterns: List[str] = field(default_factory=list)  # Alternative field names
    validation_rules: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EntityDefinition:
    """Universal entity definition."""

    name: str
    type: EntityType
    description: str
    fields: List[FieldDefinition]
    required_fields: List[str] = field(default_factory=list)


# =============================================================================
# PRODUCT ENTITY
# =============================================================================

ProductEntity = EntityDefinition(
    name="Product",
    type=EntityType.PRODUCT,
    description="Universal product entity across all e-commerce platforms",
    fields=[
        FieldDefinition(
            name="id",
            type="string",
            required=True,
            description="Unique product identifier",
            patterns=["product_id", "productId", "id", "sku", "item_id"],
        ),
        FieldDefinition(
            name="title",
            type="string",
            required=True,
            description="Product title/name",
            patterns=["title", "name", "product_name", "productName", "item_name"],
        ),
        FieldDefinition(
            name="description",
            type="string",
            required=False,
            description="Product description",
            patterns=["description", "body_html", "details", "product_description"],
        ),
        FieldDefinition(
            name="sku",
            type="string",
            required=False,
            description="Stock Keeping Unit",
            patterns=["sku", "SKU", "item_sku", "product_sku"],
            validation_rules={"min_length": 1, "max_length": 100},
        ),
        FieldDefinition(
            name="brand",
            type="string",
            required=False,
            description="Product brand/manufacturer",
            patterns=["brand", "vendor", "manufacturer", "maker"],
        ),
        FieldDefinition(
            name="category",
            type="string",
            required=False,
            description="Product category",
            patterns=[
                "category",
                "product_type",
                "productType",
                "collection",
                "categoryPath",
            ],
        ),
        FieldDefinition(
            name="tags",
            type="array",
            required=False,
            description="Product tags for search/filtering",
            patterns=["tags", "keywords", "labels"],
        ),
        FieldDefinition(
            name="images",
            type="array",
            required=False,
            description="Product image URLs",
            patterns=["images", "image_url", "photos", "pictures"],
        ),
        FieldDefinition(
            name="url",
            type="string",
            required=False,
            description="Product page URL",
            patterns=["url", "product_url", "link", "web_url"],
        ),
        FieldDefinition(
            name="created_at",
            type="string",
            required=False,
            description="Product creation timestamp",
            patterns=["created_at", "createdAt", "creation_date", "date_created"],
        ),
        FieldDefinition(
            name="updated_at",
            type="string",
            required=False,
            description="Product last update timestamp",
            patterns=["updated_at", "updatedAt", "last_modified", "date_modified"],
        ),
    ],
    required_fields=["id", "title"],
)


# =============================================================================
# PRICE ENTITY
# =============================================================================

PriceEntity = EntityDefinition(
    name="Price",
    type=EntityType.PRICE,
    description="Universal price entity with currency and comparison pricing",
    fields=[
        FieldDefinition(
            name="amount",
            type="number",
            required=True,
            description="Price amount",
            patterns=["price", "amount", "cost", "value"],
            validation_rules={"min": 0},
        ),
        FieldDefinition(
            name="currency",
            type="string",
            required=True,
            description="Currency code (ISO 4217)",
            patterns=["currency", "currency_code", "currencyCode"],
            validation_rules={"length": 3},
            examples=["USD", "EUR", "GBP", "CAD"],
        ),
        FieldDefinition(
            name="compare_at_price",
            type="number",
            required=False,
            description="Original price before discount",
            patterns=[
                "compare_at_price",
                "compareAtPrice",
                "original_price",
                "list_price",
                "msrp",
            ],
            validation_rules={"min": 0},
        ),
        FieldDefinition(
            name="on_sale",
            type="boolean",
            required=False,
            description="Whether product is on sale",
            patterns=["on_sale", "onSale", "is_sale", "discounted"],
        ),
    ],
    required_fields=["amount", "currency"],
)


# =============================================================================
# INVENTORY ENTITY
# =============================================================================

InventoryEntity = EntityDefinition(
    name="Inventory",
    type=EntityType.INVENTORY,
    description="Universal inventory/stock entity",
    fields=[
        FieldDefinition(
            name="quantity",
            type="number",
            required=True,
            description="Available stock quantity",
            patterns=[
                "quantity",
                "stock",
                "inventory_quantity",
                "available",
                "qty",
            ],
            validation_rules={"min": 0},
        ),
        FieldDefinition(
            name="in_stock",
            type="boolean",
            required=False,
            description="Whether item is in stock",
            patterns=["in_stock", "inStock", "available", "is_available"],
        ),
        FieldDefinition(
            name="sku",
            type="string",
            required=False,
            description="Stock Keeping Unit",
            patterns=["sku", "SKU", "item_sku"],
        ),
        FieldDefinition(
            name="location",
            type="string",
            required=False,
            description="Warehouse/location identifier",
            patterns=["location", "warehouse", "location_id"],
        ),
    ],
    required_fields=["quantity"],
)


# =============================================================================
# VARIANT ENTITY
# =============================================================================

VariantEntity = EntityDefinition(
    name="Variant",
    type=EntityType.VARIANT,
    description="Product variant (size, color, etc.)",
    fields=[
        FieldDefinition(
            name="id",
            type="string",
            required=True,
            description="Variant unique identifier",
            patterns=["id", "variant_id", "variantId"],
        ),
        FieldDefinition(
            name="product_id",
            type="string",
            required=True,
            description="Parent product identifier",
            patterns=["product_id", "productId", "parent_id"],
        ),
        FieldDefinition(
            name="title",
            type="string",
            required=False,
            description="Variant title (e.g., 'Large / Red')",
            patterns=["title", "name", "variant_title"],
        ),
        FieldDefinition(
            name="sku",
            type="string",
            required=False,
            description="Variant SKU",
            patterns=["sku", "SKU"],
        ),
        FieldDefinition(
            name="price",
            type="number",
            required=False,
            description="Variant price",
            patterns=["price", "amount"],
            validation_rules={"min": 0},
        ),
        FieldDefinition(
            name="option1",
            type="string",
            required=False,
            description="First option value (e.g., size)",
            patterns=["option1", "size", "color"],
        ),
        FieldDefinition(
            name="option2",
            type="string",
            required=False,
            description="Second option value (e.g., color)",
            patterns=["option2", "color", "style"],
        ),
        FieldDefinition(
            name="option3",
            type="string",
            required=False,
            description="Third option value",
            patterns=["option3", "material"],
        ),
    ],
    required_fields=["id", "product_id"],
)


# =============================================================================
# CATEGORY ENTITY
# =============================================================================

CategoryEntity = EntityDefinition(
    name="Category",
    type=EntityType.CATEGORY,
    description="Product category/collection",
    fields=[
        FieldDefinition(
            name="id",
            type="string",
            required=True,
            description="Category identifier",
            patterns=["id", "category_id", "collection_id"],
        ),
        FieldDefinition(
            name="name",
            type="string",
            required=True,
            description="Category name",
            patterns=["name", "title", "category_name"],
        ),
        FieldDefinition(
            name="parent_id",
            type="string",
            required=False,
            description="Parent category ID for hierarchies",
            patterns=["parent_id", "parentId", "parent_category_id"],
        ),
        FieldDefinition(
            name="path",
            type="string",
            required=False,
            description="Full category path",
            patterns=["path", "category_path", "breadcrumb"],
        ),
    ],
    required_fields=["id", "name"],
)


# =============================================================================
# IMAGE ENTITY
# =============================================================================

ImageEntity = EntityDefinition(
    name="Image",
    type=EntityType.IMAGE,
    description="Product image",
    fields=[
        FieldDefinition(
            name="url",
            type="string",
            required=True,
            description="Image URL",
            patterns=["url", "src", "image_url", "link"],
        ),
        FieldDefinition(
            name="alt",
            type="string",
            required=False,
            description="Alt text for accessibility",
            patterns=["alt", "alt_text", "description"],
        ),
        FieldDefinition(
            name="width",
            type="number",
            required=False,
            description="Image width in pixels",
            patterns=["width", "w"],
        ),
        FieldDefinition(
            name="height",
            type="number",
            required=False,
            description="Image height in pixels",
            patterns=["height", "h"],
        ),
    ],
    required_fields=["url"],
)


# =============================================================================
# ONTOLOGY REGISTRY
# =============================================================================

ECOMMERCE_ONTOLOGY = {
    EntityType.PRODUCT: ProductEntity,
    EntityType.PRICE: PriceEntity,
    EntityType.INVENTORY: InventoryEntity,
    EntityType.VARIANT: VariantEntity,
    EntityType.CATEGORY: CategoryEntity,
    EntityType.IMAGE: ImageEntity,
}


def get_entity_definition(entity_type: EntityType) -> Optional[EntityDefinition]:
    """Get entity definition by type."""
    return ECOMMERCE_ONTOLOGY.get(entity_type)


def get_field_patterns(entity_type: EntityType, field_name: str) -> List[str]:
    """
    Get all possible field name patterns for a given entity field.

    This is used for fuzzy matching when mapping platform-specific fields
    to universal fields.

    Args:
        entity_type: The entity type (PRODUCT, PRICE, etc.)
        field_name: The universal field name

    Returns:
        List of alternative field names that map to this field
    """
    entity_def = get_entity_definition(entity_type)
    if not entity_def:
        return []

    for field_def in entity_def.fields:
        if field_def.name == field_name:
            return [field_def.name] + field_def.patterns

    return []


__all__ = [
    "EntityType",
    "FieldDefinition",
    "EntityDefinition",
    "ProductEntity",
    "PriceEntity",
    "InventoryEntity",
    "VariantEntity",
    "CategoryEntity",
    "ImageEntity",
    "ECOMMERCE_ONTOLOGY",
    "get_entity_definition",
    "get_field_patterns",
]