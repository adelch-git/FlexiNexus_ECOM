"""
E-Commerce Domain Pack.

Specializes Core Universal for e-commerce APIs:
- Product (extends Asset)
- Price (extends MonetaryAmount)
- Image (extends Asset.media)
- Category (extends Core.category)
- Brand (extends Party.organization)
- Inventory (extends Asset.status)

This pack works with:
- Shopify, Amazon, eBay, Etsy
- Generic product catalogs
- Shopping carts, wishlists
- Order/fulfillment systems
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Set

logger = logging.getLogger(__name__)


# ============================================================================
# E-COMMERCE SEMANTICS
# ============================================================================

class ECommerceSemantic(str, Enum):
    """E-commerce specific semantic types."""
    
    # Product core
    PRODUCT_ID = "product_id"
    PRODUCT_TITLE = "product_title"
    PRODUCT_DESCRIPTION = "product_description"
    
    # Pricing
    PRICE = "price"
    COMPARE_AT_PRICE = "compare_at_price"
    DISCOUNT = "discount"
    CURRENCY = "currency"
    
    # Media
    IMAGE = "image"
    IMAGE_URL = "image_url"
    THUMBNAIL = "thumbnail"
    VIDEO = "video"
    
    # Taxonomy
    CATEGORY = "category"
    CATEGORY_ID = "category_id"
    PRODUCT_TYPE = "product_type"
    TAGS = "tags"
    
    # Brand
    BRAND = "brand"
    VENDOR = "vendor"
    MANUFACTURER = "manufacturer"
    
    # Quality indicators
    RATING = "rating"
    REVIEW_COUNT = "review_count"
    REVIEWS = "reviews"
    
    # Inventory
    STOCK = "stock"
    QUANTITY = "quantity"
    AVAILABILITY = "availability"
    IN_STOCK = "in_stock"
    
    # Variants
    VARIANT = "variant"
    VARIANT_ID = "variant_id"
    OPTIONS = "options"
    SKU = "sku"
    
    # Links
    URL = "url"
    PRODUCT_URL = "product_url"
    AFFILIATE_URL = "affiliate_url"


# ============================================================================
# E-COMMERCE ENTITIES
# ============================================================================

@dataclass
class ECommerceEntity:
    """E-commerce specific entity definition."""
    
    name: str
    extends_core: str  # Which Core Universal entity it extends
    description: str
    required_patterns: List[str]
    optional_patterns: List[str]
    confidence_base: float = 0.7


ECOMMERCE_ENTITIES = {
    "Product": ECommerceEntity(
        name="Product",
        extends_core="Asset",
        description="Physical or digital product for sale",
        required_patterns=[
            r"(product|item)_?(id|name|title)",
            r"(title|name).*(product|item)",
            r"(price|amount|cost)",
        ],
        optional_patterns=[
            r"(image|photo|picture)",
            r"(description|summary)",
            r"(category|type)",
            r"(brand|vendor|manufacturer)",
            r"(rating|reviews)",
        ],
        confidence_base=0.8,
    ),
    
    "Price": ECommerceEntity(
        name="Price",
        extends_core="MonetaryAmount",
        description="Product pricing information",
        required_patterns=[
            r"(price|amount|cost)",
            r"(currency|unit)",
        ],
        optional_patterns=[
            r"(discount|sale|compare)",
            r"(min|max|range)",
            r"(retail|wholesale)",
        ],
        confidence_base=0.9,  # Strong pattern
    ),
    
    "Category": ECommerceEntity(
        name="Category",
        extends_core="Asset.category",
        description="Product classification or taxonomy",
        required_patterns=[
            r"(category|categories)",
            r"(product_?type|item_?type)",
            r"(classification|taxonomy)",
        ],
        optional_patterns=[
            r"(parent|child|hierarchy)",
            r"(browse_?node|node)",
            r"(path|tree)",
        ],
        confidence_base=0.7,
    ),
    
    "Brand": ECommerceEntity(
        name="Brand",
        extends_core="Party",
        description="Product brand or manufacturer",
        required_patterns=[
            r"(brand|vendor|manufacturer)",
            r"(maker|producer|supplier)",
        ],
        optional_patterns=[
            r"(company|organization)",
            r"(logo|trademark)",
        ],
        confidence_base=0.7,
    ),
    
    "Image": ECommerceEntity(
        name="Image",
        extends_core="Asset",
        description="Product visual media",
        required_patterns=[
            r"(image|photo|picture|img)",
            r"(url|src|href).*(image|photo|img)",
            r"(thumbnail|preview)",
        ],
        optional_patterns=[
            r"(alt|caption|title)",
            r"(width|height|size)",
            r"(gallery|media)",
        ],
        confidence_base=0.8,
    ),
    
    "Inventory": ECommerceEntity(
        name="Inventory",
        extends_core="State",
        description="Product availability and stock",
        required_patterns=[
            r"(stock|inventory|quantity|qty)",
            r"(available|availability|in_?stock)",
        ],
        optional_patterns=[
            r"(warehouse|location)",
            r"(reserved|allocated)",
            r"(low_?stock|out_?of_?stock)",
        ],
        confidence_base=0.8,
    ),
    
    "Variant": ECommerceEntity(
        name="Variant",
        extends_core="Asset",
        description="Product variation (size, color, etc.)",
        required_patterns=[
            r"(variant|variation|option)",
            r"(size|color|style)",
            r"(sku)",
        ],
        optional_patterns=[
            r"(option_?value|selected)",
            r"(price|amount).*(variant|option)",
        ],
        confidence_base=0.7,
    ),
    
    "Review": ECommerceEntity(
        name="Review",
        extends_core="Document",
        description="Customer product review",
        required_patterns=[
            r"(review|rating|feedback)",
            r"(comment|opinion)",
        ],
        optional_patterns=[
            r"(author|reviewer|customer)",
            r"(helpful|verified)",
            r"(date|timestamp)",
        ],
        confidence_base=0.7,
    ),
}


# ============================================================================
# E-COMMERCE FIELD PATTERNS
# ============================================================================

ECOMMERCE_FIELD_PATTERNS = {
    # Product identifiers
    ECommerceSemantic.PRODUCT_ID: [
        r"^product_?id$",
        r"^item_?id$",
        r"^listing_?id$",
        r"^asin$",  # Amazon Standard Identification Number
        r"^ean$",   # European Article Number
        r"^upc$",   # Universal Product Code
        r"^gtin$",  # Global Trade Item Number
        r"^sku$",   # Stock Keeping Unit
        # Note: Generic "id" stays in Core for universality
    ],
    
    ECommerceSemantic.PRODUCT_TITLE: [
        # SPECIFIC e-commerce patterns only - leave generic "title"/"name" to Core
        r"^product_?title$",
        r"^product_?name$",
        r"^item_?title$",
        r"^item_?name$",
        r"^listing_?title$",
        r"^listing_?name$",
    ],
    
    ECommerceSemantic.PRODUCT_DESCRIPTION: [
        # SPECIFIC e-commerce patterns only - leave generic "description" to Core
        r"^product_?description$",
        r"^product_?desc$",
        r"^product_?details$",
        r"^item_?description$",
        r"^item_?desc$",
        r"^listing_?description$",
    ],
    
    # Pricing
    ECommerceSemantic.PRICE: [
        # "price" is e-commerce specific, but "amount"/"value" are generic (Core)
        r"^price$",
        r"^.*_price$",
        r"^cost$",
        r"^unit_?price$",
        r"^sale_?price$",
        r"^retail_?price$",
        r"^selling_?price$",
    ],
    
    ECommerceSemantic.COMPARE_AT_PRICE: [
        r"^compare_?at_?price$",
        r"^original_?price$",
        r"^list_?price$",
        r"^msrp$",
    ],
    
    ECommerceSemantic.DISCOUNT: [
        r"^discount$",
        r"^.*_discount$",
        r"^savings$",
        r"^sale$",
    ],
    
    ECommerceSemantic.CURRENCY: [
        r"^currency$",
        r"^.*_currency$",
        r"^currency_?code$",
    ],
    
    # Media - consolidated for better matching
    ECommerceSemantic.IMAGE: [
        # Product images, thumbnails, URLs
        r"^image$",
        r"^.*_image$",
        r"^.*Image$",
        r"^image_?url$",
        r"^picture$",
        r"^photo$",
        r"^img$",
        r"^thumbnail$",
        r"^.*_thumbnail$",
        r"^thumb$",
        r"^preview$",
        r"^product_?image$",
        r"^item_?image$",
    ],
    
    ECommerceSemantic.IMAGE_URL: [
        # Specific image URL patterns (if IMAGE doesn't match)
        r"^.*_image_?url$",
        r"^src$",
        r"^href$",  # If in image context
    ],
    
    ECommerceSemantic.THUMBNAIL: [
        # Kept for backward compat, but IMAGE should match first
        r"^small_?image$",
        r"^mini_?image$",
    ],
    
    # Taxonomy
    ECommerceSemantic.CATEGORY: [
        r"^category$",
        r"^.*_category$",
        r"^.*Category$",
        r"^categories$",
    ],
    
    ECommerceSemantic.CATEGORY_ID: [
        r"^category_?id$",
        r"^.*_category_?id$",
        r"^browse_?node$",  # Amazon
    ],
    
    ECommerceSemantic.PRODUCT_TYPE: [
        r"^product_?type$",
        r"^item_?type$",
        r"^type$",  # If in product context
    ],
    
    ECommerceSemantic.TAGS: [
        r"^tags?$",
        r"^.*_tags?$",
        r"^keywords$",
    ],
    
    # Brand
    ECommerceSemantic.BRAND: [
        r"^brand$",
        r"^.*_brand$",
        r"^.*Brand$",
    ],
    
    ECommerceSemantic.VENDOR: [
        r"^vendor$",
        r"^.*_vendor$",
        r"^seller$",
    ],
    
    ECommerceSemantic.MANUFACTURER: [
        r"^manufacturer$",
        r"^maker$",
        r"^producer$",
    ],
    
    # Quality
    ECommerceSemantic.RATING: [
        r"^rating$",
        r"^.*_rating$",
        r"^score$",
        r"^stars$",
        r"^average_?rating$",
    ],
    
    ECommerceSemantic.REVIEW_COUNT: [
        r"^review_?count$",
        r"^reviews_?count$",
        r"^num_?reviews$",
        r"^rating_?count$",
    ],
    
    ECommerceSemantic.REVIEWS: [
        r"^reviews$",
        r"^feedback$",
        r"^comments$",
    ],
    
    # Inventory
    ECommerceSemantic.STOCK: [
        r"^stock$",
        r"^.*_stock$",
        r"^inventory$",
    ],
    
    ECommerceSemantic.QUANTITY: [
        r"^quantity$",
        r"^qty$",
        r"^available_?quantity$",
        r"^inventory_?quantity$",
    ],
    
    ECommerceSemantic.AVAILABILITY: [
        r"^availability$",
        r"^.*_availability$",
        r"^available$",
    ],
    
    ECommerceSemantic.IN_STOCK: [
        r"^in_?stock$",
        r"^available_?for_?sale$",
    ],
    
    # Variants
    ECommerceSemantic.VARIANT: [
        r"^variant$",
        r"^.*_variant$",
        r"^variation$",
        r"^option$",
    ],
    
    ECommerceSemantic.VARIANT_ID: [
        r"^variant_?id$",
        r"^variation_?id$",
        r"^option_?id$",
    ],
    
    ECommerceSemantic.SKU: [
        r"^sku$",
        r"^.*_sku$",
    ],
    
    # Links
    ECommerceSemantic.URL: [
        r"^url$",
        r"^link$",
        r"^href$",
    ],
    
    ECommerceSemantic.PRODUCT_URL: [
        r"^product_?url$",
        r"^item_?url$",
        r"^detail_?url$",
        r"^page_?url$",
    ],
    
    ECommerceSemantic.AFFILIATE_URL: [
        r"^affiliate_?url$",
        r"^referral_?url$",
        r"^tracking_?url$",
    ],
}


# ============================================================================
# E-COMMERCE PACK
# ============================================================================

class ECommercePack:
    """
    E-Commerce Domain Pack.
    
    Extends Core Universal with e-commerce specific concepts.
    """
    
    def __init__(self):
        self.entities = ECOMMERCE_ENTITIES
        self.patterns = ECOMMERCE_FIELD_PATTERNS
        self.name = "ecommerce"
    
    def detect_entities(self, fields: Set[str]) -> Dict[str, List[str]]:
        """
        Detect e-commerce entities from field patterns.
        
        Args:
            fields: Set of field names from API
            
        Returns:
            Dict of entity_name -> evidence (matched patterns)
        """
        entity_evidence = {}
        all_fields_str = " ".join(fields).lower()
        
        for entity_name, entity in self.entities.items():
            evidence = []
            
            # Check required patterns
            for pattern in entity.required_patterns:
                if re.search(pattern, all_fields_str, re.IGNORECASE):
                    evidence.append(pattern)
            
            # Check optional patterns (bonus)
            for pattern in entity.optional_patterns:
                if re.search(pattern, all_fields_str, re.IGNORECASE):
                    evidence.append(f"optional:{pattern}")
            
            # Keep if evidence found
            if evidence:
                entity_evidence[entity_name] = evidence
        
        return entity_evidence
    
    def classify_field(self, field_name: str) -> Optional[ECommerceSemantic]:
        """
        Classify field to e-commerce semantic type.
        
        Args:
            field_name: Field name to classify
            
        Returns:
            ECommerceSemantic or None if not matched
        """
        normalized = field_name.split(".")[-1].split("[]")[-1]
        
        for semantic, patterns in self.patterns.items():
            for pattern in patterns:
                if re.match(pattern, normalized, re.IGNORECASE):
                    return semantic
        
        return None
    
    def get_field_mappings(self, fields: Set[str]) -> Dict[str, str]:
        """
        Map fields to e-commerce semantics.
        
        Args:
            fields: Set of field names
            
        Returns:
            Dict of field_name -> semantic_type
        """
        mappings = {}
        
        for field in fields:
            semantic = self.classify_field(field)
            if semantic:
                mappings[field] = semantic.value
        
        return mappings
    
    def generate_concepts(
        self,
        core_concepts: List[Dict[str, Any]],
        field_mappings: Dict[str, str],
        entity_evidence: Dict[str, List[str]],
    ) -> List[Dict[str, Any]]:
        """
        Generate e-commerce specific concepts.
        
        Enhances core concepts with e-commerce specialization.
        
        Args:
            core_concepts: Concepts from Core Universal
            field_mappings: Field semantic mappings
            entity_evidence: Entity detection evidence
            
        Returns:
            List of enhanced concepts
        """
        concepts = []
        
        # Enhance/specialize core concepts
        for entity_name, evidence in entity_evidence.items():
            entity_def = self.entities[entity_name]
            
            # Calculate confidence
            required_matches = sum(1 for e in evidence if not e.startswith("optional:"))
            optional_matches = sum(1 for e in evidence if e.startswith("optional:"))
            
            confidence = entity_def.confidence_base
            if required_matches >= 2:
                confidence += 0.1
            if optional_matches >= 2:
                confidence += 0.05
            
            confidence = min(confidence, 1.0)
            
            concept = {
                "name": entity_def.name,
                "type": "ecommerce_entity",
                "extends_core": entity_def.extends_core,
                "description": entity_def.description,
                "confidence": confidence,
                "evidence": evidence,
                "matched_patterns": len(evidence),
                "pack": "ecommerce",
            }
            concepts.append(concept)
        
        return concepts
    
    def get_llm_prompt_hints(self) -> str:
        """
        Get LLM prompt hints for e-commerce domain.
        
        Returns:
            Prompt hints string
        """
        return """
This API is an e-commerce platform. Focus on:
- Products (items for sale with prices, images, descriptions)
- Categories/taxonomy (product classification)
- Brands/vendors (product manufacturers/sellers)
- Inventory (stock, availability, quantity)
- Pricing (amounts, currency, discounts)
- Reviews/ratings (customer feedback)
- Variants (size, color, style options)

Common e-commerce patterns:
- Product catalogs with search/browse
- Shopping carts and wishlists
- Order management and fulfillment
- Customer accounts and profiles
"""
