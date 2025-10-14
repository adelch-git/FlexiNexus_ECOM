"""
Platform-Specific Transformers - eBay, Shopify, Amazon, Stripe.

This module implements platform-specific transformers that handle the unique
data formats and conventions of each e-commerce platform.

Each transformer:
1. Knows platform-specific field names and structures
2. Handles platform-specific data types and formats
3. Integrates with platform validators
4. Tracks lossy conversions
5. Provides bidirectional consistency

Platforms:
- eBay: Browse API format
- Shopify: REST Admin API format
- Amazon: Product Advertising API format
- Stripe: Prices/Products API format
"""

from __future__ import annotations

import logging
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .bidirectional_transforms import (
    BaseTransformer,
    TransformDirection,
    TransformResult,
    LossType,
)

logger = logging.getLogger(__name__)


# ============================================================================
# EBAY TRANSFORMER
# ============================================================================

class EbayTransformer(BaseTransformer):
    """
    eBay Browse API transformer.
    
    Handles eBay-specific formats:
    - itemId (string)
    - price.value + price.currency
    - image.imageUrl
    - categories array
    - condition (enum)
    - seller info
    """
    
    def __init__(self):
        super().__init__("ebay")
        
        # Field mappings: API → Universal
        self._field_mappings = {
            "itemId": "id",
            "title": "title",
            "price.value": "price.amount",
            "price.currency": "price.currency",
            "image.imageUrl": "image_url",
            "itemWebUrl": "url",
            "condition": "condition",
            "seller.username": "seller.name",
            "seller.feedbackPercentage": "seller.rating",
        }
        
        # Reverse mappings: Universal → API
        self._reverse_mappings = {v: k for k, v in self._field_mappings.items()}
    
    def api_to_universal(self, api_data: Dict[str, Any]) -> TransformResult:
        """Transform eBay API format to Universal format."""
        result = TransformResult(
            data={},
            direction=TransformDirection.API_TO_UNIVERSAL,
            platform=self.platform_name
        )
        
        try:
            universal = {}
            
            # Core fields
            universal["id"] = self._map_field(
                api_data, "itemId", "id", result, required=True
            )
            
            universal["platform"] = "ebay"
            
            universal["title"] = self._map_field(
                api_data, "title", "title", result, required=True
            )
            
            # Price (nested structure)
            price_value = self._map_field(api_data, "price.value", "price.amount", result)
            price_currency = self._map_field(api_data, "price.currency", "price.currency", result)
            
            if price_value is not None:
                universal["price"] = {
                    "amount": self._coerce_type(price_value, float, "price.amount", result),
                    "currency": price_currency or "USD"
                }
            
            # Image
            image_url = self._map_field(api_data, "image.imageUrl", "image_url", result)
            if image_url:
                universal["image_url"] = image_url
            
            # URL
            url = self._map_field(api_data, "itemWebUrl", "url", result)
            if url:
                universal["url"] = url
            
            # Categories
            categories = api_data.get("categories", [])
            if categories:
                universal["categories"] = [
                    cat.get("categoryName", "") for cat in categories
                    if isinstance(cat, dict)
                ]
            
            # Condition
            condition = self._map_field(api_data, "condition", "condition", result)
            if condition:
                universal["condition"] = condition
            
            # Seller info
            seller_username = self._map_field(api_data, "seller.username", "seller.name", result)
            seller_rating = self._map_field(api_data, "seller.feedbackPercentage", "seller.rating", result)
            
            if seller_username or seller_rating:
                universal["seller"] = {}
                if seller_username:
                    universal["seller"]["name"] = seller_username
                if seller_rating:
                    universal["seller"]["rating"] = self._coerce_type(
                        seller_rating, float, "seller.rating", result
                    )
            
            # Track dropped fields
            api_fields = set(self._flatten_keys(api_data))
            universal_fields = set(self._flatten_keys(universal))
            mapped_api_fields = set(self._field_mappings.keys())
            
            dropped_fields = api_fields - mapped_api_fields
            if dropped_fields:
                for field in dropped_fields:
                    result.add_loss(
                        LossType.FIELD_DROPPED,
                        field,
                        self._get_nested_value(api_data, field),
                        None,
                        f"eBay field {field} not mapped to Universal schema",
                        "info"
                    )
            
            result.data = universal
            result.success = not result.has_errors
            
            return result
            
        except Exception as e:
            logger.error(f"eBay API→Universal transform failed: {e}", exc_info=True)
            result.success = False
            result.errors.append(f"Transform exception: {str(e)}")
            return result
    
    def universal_to_api(self, universal_data: Dict[str, Any]) -> TransformResult:
        """Transform Universal format to eBay API format."""
        result = TransformResult(
            data={},
            direction=TransformDirection.UNIVERSAL_TO_API,
            platform=self.platform_name
        )
        
        try:
            api_data = {}
            
            # Core fields
            api_data["itemId"] = self._map_field(
                universal_data, "id", "itemId", result, required=True
            )
            
            api_data["title"] = self._map_field(
                universal_data, "title", "title", result, required=True
            )
            
            # Price (nested structure)
            price = universal_data.get("price", {})
            if price:
                api_data["price"] = {
                    "value": str(price.get("amount", 0)),  # eBay expects string
                    "currency": price.get("currency", "USD")
                }
                
                # Track type coercion
                if isinstance(price.get("amount"), (int, float)):
                    result.add_loss(
                        LossType.TYPE_COERCION,
                        "price.value",
                        price.get("amount"),
                        str(price.get("amount")),
                        "eBay API expects price as string",
                        "info"
                    )
            
            # Image
            image_url = self._map_field(universal_data, "image_url", "image.imageUrl", result)
            if image_url:
                api_data["image"] = {"imageUrl": image_url}
            
            # URL
            url = self._map_field(universal_data, "url", "itemWebUrl", result)
            if url:
                api_data["itemWebUrl"] = url
            
            # Categories
            categories = universal_data.get("categories", [])
            if categories:
                api_data["categories"] = [
                    {"categoryName": cat} for cat in categories
                ]
            
            # Condition
            condition = self._map_field(universal_data, "condition", "condition", result)
            if condition:
                api_data["condition"] = condition
            
            # Seller info
            seller = universal_data.get("seller", {})
            if seller:
                api_data["seller"] = {}
                if "name" in seller:
                    api_data["seller"]["username"] = seller["name"]
                if "rating" in seller:
                    api_data["seller"]["feedbackPercentage"] = str(seller["rating"])
            
            result.data = api_data
            result.success = not result.has_errors
            
            return result
            
        except Exception as e:
            logger.error(f"eBay Universal→API transform failed: {e}", exc_info=True)
            result.success = False
            result.errors.append(f"Transform exception: {str(e)}")
            return result
    
    def _flatten_keys(self, d: Dict[str, Any], parent_key: str = "") -> List[str]:
        """Flatten nested dictionary keys to dot notation."""
        keys = []
        for k, v in d.items():
            new_key = f"{parent_key}.{k}" if parent_key else k
            keys.append(new_key)
            if isinstance(v, dict):
                keys.extend(self._flatten_keys(v, new_key))
        return keys


# ============================================================================
# SHOPIFY TRANSFORMER
# ============================================================================

class ShopifyTransformer(BaseTransformer):
    """
    Shopify REST Admin API transformer.
    
    Handles Shopify-specific formats:
    - id (int64)
    - variants array
    - images array
    - product_type, vendor
    - inventory_policy
    """
    
    def __init__(self):
        super().__init__("shopify")
        
        self._field_mappings = {
            "id": "id",
            "title": "title",
            "body_html": "description",
            "vendor": "brand",
            "product_type": "category",
            "handle": "slug",
            "published_at": "published_date",
            "created_at": "created_date",
            "updated_at": "updated_date",
        }
        
        self._reverse_mappings = {v: k for k, v in self._field_mappings.items()}
    
    def api_to_universal(self, api_data: Dict[str, Any]) -> TransformResult:
        """Transform Shopify API format to Universal format."""
        result = TransformResult(
            data={},
            direction=TransformDirection.API_TO_UNIVERSAL,
            platform=self.platform_name
        )
        
        try:
            universal = {}
            
            # Core fields
            universal["id"] = str(self._map_field(
                api_data, "id", "id", result, required=True
            ))  # Convert int64 to string
            
            universal["platform"] = "shopify"
            
            universal["title"] = self._map_field(
                api_data, "title", "title", result, required=True
            )
            
            # Description (HTML)
            description = self._map_field(api_data, "body_html", "description", result)
            if description:
                universal["description"] = description
                result.add_loss(
                    LossType.FORMAT_CHANGE,
                    "description",
                    description,
                    description,
                    "HTML description preserved (may need stripping)",
                    "info"
                )
            
            # Brand
            vendor = self._map_field(api_data, "vendor", "brand", result)
            if vendor:
                universal["brand"] = vendor
            
            # Category
            product_type = self._map_field(api_data, "product_type", "category", result)
            if product_type:
                universal["categories"] = [product_type]
            
            # Variants (first variant for price)
            variants = api_data.get("variants", [])
            if variants and len(variants) > 0:
                first_variant = variants[0]
                price = first_variant.get("price")
                if price:
                    universal["price"] = {
                        "amount": self._coerce_type(price, float, "price.amount", result),
                        "currency": "USD"  # Shopify doesn't always include currency
                    }
                
                # SKU
                sku = first_variant.get("sku")
                if sku:
                    universal["sku"] = sku
            
            # Images (first image)
            images = api_data.get("images", [])
            if images and len(images) > 0:
                first_image = images[0]
                image_src = first_image.get("src")
                if image_src:
                    universal["image_url"] = image_src
            
            # URL (construct from handle)
            handle = self._map_field(api_data, "handle", "slug", result)
            if handle:
                universal["url"] = f"https://shop.example.com/products/{handle}"
                result.add_loss(
                    LossType.FORMAT_CHANGE,
                    "url",
                    handle,
                    universal["url"],
                    "URL constructed from handle (shop domain unknown)",
                    "warning"
                )
            
            result.data = universal
            result.success = not result.has_errors
            
            return result
            
        except Exception as e:
            logger.error(f"Shopify API→Universal transform failed: {e}", exc_info=True)
            result.success = False
            result.errors.append(f"Transform exception: {str(e)}")
            return result
    
    def universal_to_api(self, universal_data: Dict[str, Any]) -> TransformResult:
        """Transform Universal format to Shopify API format."""
        result = TransformResult(
            data={},
            direction=TransformDirection.UNIVERSAL_TO_API,
            platform=self.platform_name
        )
        
        try:
            api_data = {}
            
            # Core fields
            id_value = self._map_field(universal_data, "id", "id", result, required=True)
            api_data["id"] = self._coerce_type(id_value, int, "id", result)
            
            api_data["title"] = self._map_field(
                universal_data, "title", "title", result, required=True
            )
            
            # Description
            description = self._map_field(universal_data, "description", "body_html", result)
            if description:
                api_data["body_html"] = description
            
            # Brand
            brand = self._map_field(universal_data, "brand", "vendor", result)
            if brand:
                api_data["vendor"] = brand
            
            # Category
            categories = universal_data.get("categories", [])
            if categories:
                api_data["product_type"] = categories[0]
            
            # Price (create variant)
            price = universal_data.get("price", {})
            if price:
                api_data["variants"] = [{
                    "price": str(price.get("amount", 0)),
                    "sku": universal_data.get("sku", "")
                }]
            
            # Image
            image_url = self._map_field(universal_data, "image_url", "images", result)
            if image_url:
                api_data["images"] = [{"src": image_url}]
            
            result.data = api_data
            result.success = not result.has_errors
            
            return result
            
        except Exception as e:
            logger.error(f"Shopify Universal→API transform failed: {e}", exc_info=True)
            result.success = False
            result.errors.append(f"Transform exception: {str(e)}")
            return result


# ============================================================================
# AMAZON TRANSFORMER
# ============================================================================

class AmazonTransformer(BaseTransformer):
    """
    Amazon Product Advertising API transformer.
    
    Handles Amazon-specific formats:
    - ASIN (10-char alphanumeric)
    - ItemInfo structure
    - Offers structure
    - Images structure
    - BrowseNodeInfo
    """
    
    def __init__(self):
        super().__init__("amazon")
        
        self._field_mappings = {
            "ASIN": "id",
            "ItemInfo.Title.DisplayValue": "title",
            "ItemInfo.ByLineInfo.Brand.DisplayValue": "brand",
            "Offers.Listings.0.Price.Amount": "price.amount",
            "Offers.Listings.0.Price.Currency": "price.currency",
            "Images.Primary.Large.URL": "image_url",
            "DetailPageURL": "url",
        }
        
        self._reverse_mappings = {v: k for k, v in self._field_mappings.items()}
    
    def api_to_universal(self, api_data: Dict[str, Any]) -> TransformResult:
        """Transform Amazon API format to Universal format."""
        result = TransformResult(
            data={},
            direction=TransformDirection.API_TO_UNIVERSAL,
            platform=self.platform_name
        )
        
        try:
            universal = {}
            
            # ASIN
            universal["id"] = self._map_field(
                api_data, "ASIN", "id", result, required=True
            )
            
            universal["platform"] = "amazon"
            
            # Title
            universal["title"] = self._map_field(
                api_data, "ItemInfo.Title.DisplayValue", "title", result, required=True
            )
            
            # Brand
            brand = self._map_field(api_data, "ItemInfo.ByLineInfo.Brand.DisplayValue", "brand", result)
            if brand:
                universal["brand"] = brand
            
            # Price
            price_amount = self._map_field(api_data, "Offers.Listings.0.Price.Amount", "price.amount", result)
            price_currency = self._map_field(api_data, "Offers.Listings.0.Price.Currency", "price.currency", result)
            
            if price_amount is not None:
                universal["price"] = {
                    "amount": self._coerce_type(price_amount, float, "price.amount", result),
                    "currency": price_currency or "USD"
                }
            
            # Image
            image_url = self._map_field(api_data, "Images.Primary.Large.URL", "image_url", result)
            if image_url:
                universal["image_url"] = image_url
            
            # URL
            url = self._map_field(api_data, "DetailPageURL", "url", result)
            if url:
                universal["url"] = url
            
            # Browse nodes (categories)
            browse_nodes = self._get_nested_value(api_data, "BrowseNodeInfo.BrowseNodes")
            if browse_nodes:
                universal["categories"] = [
                    node.get("DisplayName", "") for node in browse_nodes
                    if isinstance(node, dict)
                ]
            
            result.data = universal
            result.success = not result.has_errors
            
            return result
            
        except Exception as e:
            logger.error(f"Amazon API→Universal transform failed: {e}", exc_info=True)
            result.success = False
            result.errors.append(f"Transform exception: {str(e)}")
            return result
    
    def universal_to_api(self, universal_data: Dict[str, Any]) -> TransformResult:
        """Transform Universal format to Amazon API format."""
        result = TransformResult(
            data={},
            direction=TransformDirection.UNIVERSAL_TO_API,
            platform=self.platform_name
        )
        
        try:
            api_data = {}
            
            # ASIN
            api_data["ASIN"] = self._map_field(
                universal_data, "id", "ASIN", result, required=True
            )
            
            # Title
            title = self._map_field(universal_data, "title", "ItemInfo.Title.DisplayValue", result, required=True)
            if title:
                self._set_nested_value(api_data, "ItemInfo.Title.DisplayValue", title)
            
            # Brand
            brand = self._map_field(universal_data, "brand", "ItemInfo.ByLineInfo.Brand.DisplayValue", result)
            if brand:
                self._set_nested_value(api_data, "ItemInfo.ByLineInfo.Brand.DisplayValue", brand)
            
            # Price
            price = universal_data.get("price", {})
            if price:
                self._set_nested_value(api_data, "Offers.Listings.0.Price.Amount", price.get("amount", 0))
                self._set_nested_value(api_data, "Offers.Listings.0.Price.Currency", price.get("currency", "USD"))
            
            # Image
            image_url = self._map_field(universal_data, "image_url", "Images.Primary.Large.URL", result)
            if image_url:
                self._set_nested_value(api_data, "Images.Primary.Large.URL", image_url)
            
            # URL
            url = self._map_field(universal_data, "url", "DetailPageURL", result)
            if url:
                api_data["DetailPageURL"] = url
            
            result.data = api_data
            result.success = not result.has_errors
            
            return result
            
        except Exception as e:
            logger.error(f"Amazon Universal→API transform failed: {e}", exc_info=True)
            result.success = False
            result.errors.append(f"Transform exception: {str(e)}")
            return result


# ============================================================================
# STRIPE TRANSFORMER
# ============================================================================

class StripeTransformer(BaseTransformer):
    """
    Stripe Prices/Products API transformer.
    
    Handles Stripe-specific formats:
    - Prefixed IDs (price_*, prod_*)
    - unit_amount (cents)
    - currency (lowercase)
    - metadata object
    """
    
    def __init__(self):
        super().__init__("stripe")
        
        self._field_mappings = {
            "id": "id",
            "product": "product_id",
            "unit_amount": "price.amount",
            "currency": "price.currency",
            "nickname": "title",
            "metadata.description": "description",
        }
        
        self._reverse_mappings = {v: k for k, v in self._field_mappings.items()}
    
    def api_to_universal(self, api_data: Dict[str, Any]) -> TransformResult:
        """Transform Stripe API format to Universal format."""
        result = TransformResult(
            data={},
            direction=TransformDirection.API_TO_UNIVERSAL,
            platform=self.platform_name
        )
        
        try:
            universal = {}
            
            # ID
            universal["id"] = self._map_field(
                api_data, "id", "id", result, required=True
            )
            
            universal["platform"] = "stripe"
            
            # Title (from nickname or product name)
            title = self._map_field(api_data, "nickname", "title", result)
            if not title:
                # Fallback to product ID
                title = self._map_field(api_data, "product", "title", result)
            if title:
                universal["title"] = title
            
            # Price (convert from cents to dollars)
            unit_amount = self._map_field(api_data, "unit_amount", "price.amount", result)
            currency = self._map_field(api_data, "currency", "price.currency", result)
            
            if unit_amount is not None:
                # Stripe stores amounts in cents
                amount_dollars = float(unit_amount) / 100.0
                universal["price"] = {
                    "amount": amount_dollars,
                    "currency": currency.upper() if currency else "USD"
                }
                
                result.add_loss(
                    LossType.FORMAT_CHANGE,
                    "price.amount",
                    unit_amount,
                    amount_dollars,
                    "Converted from cents to dollars",
                    "info"
                )
                
                # Track currency case change
                if currency and currency.islower():
                    result.add_loss(
                        LossType.FORMAT_CHANGE,
                        "price.currency",
                        currency,
                        currency.upper(),
                        "Converted currency to uppercase",
                        "info"
                    )
            
            # Description (from metadata)
            description = self._map_field(api_data, "metadata.description", "description", result)
            if description:
                universal["description"] = description
            
            # Product ID
            product_id = self._map_field(api_data, "product", "product_id", result)
            if product_id:
                universal["product_id"] = product_id
            
            result.data = universal
            result.success = not result.has_errors
            
            return result
            
        except Exception as e:
            logger.error(f"Stripe API→Universal transform failed: {e}", exc_info=True)
            result.success = False
            result.errors.append(f"Transform exception: {str(e)}")
            return result
    
    def universal_to_api(self, universal_data: Dict[str, Any]) -> TransformResult:
        """Transform Universal format to Stripe API format."""
        result = TransformResult(
            data={},
            direction=TransformDirection.UNIVERSAL_TO_API,
            platform=self.platform_name
        )
        
        try:
            api_data = {}
            
            # ID
            api_data["id"] = self._map_field(
                universal_data, "id", "id", result, required=True
            )
            
            # Title
            title = self._map_field(universal_data, "title", "nickname", result)
            if title:
                api_data["nickname"] = title
            
            # Price (convert from dollars to cents)
            price = universal_data.get("price", {})
            if price:
                amount_dollars = price.get("amount", 0)
                amount_cents = int(amount_dollars * 100)
                api_data["unit_amount"] = amount_cents
                
                result.add_loss(
                    LossType.FORMAT_CHANGE,
                    "unit_amount",
                    amount_dollars,
                    amount_cents,
                    "Converted from dollars to cents",
                    "info"
                )
                
                # Currency (lowercase)
                currency = price.get("currency", "USD")
                api_data["currency"] = currency.lower()
                
                if currency.isupper():
                    result.add_loss(
                        LossType.FORMAT_CHANGE,
                        "currency",
                        currency,
                        currency.lower(),
                        "Converted currency to lowercase",
                        "info"
                    )
            
            # Description (to metadata)
            description = self._map_field(universal_data, "description", "metadata.description", result)
            if description:
                api_data["metadata"] = {"description": description}
            
            # Product ID
            product_id = self._map_field(universal_data, "product_id", "product", result)
            if product_id:
                api_data["product"] = product_id
            
            result.data = api_data
            result.success = not result.has_errors
            
            return result
            
        except Exception as e:
            logger.error(f"Stripe Universal→API transform failed: {e}", exc_info=True)
            result.success = False
            result.errors.append(f"Transform exception: {str(e)}")
            return result


# ============================================================================
# FACTORY FUNCTION
# ============================================================================

def get_platform_transformer(platform: str) -> Optional[BaseTransformer]:
    """
    Get transformer for a specific platform.
    
    Args:
        platform: Platform name (ebay, shopify, amazon, stripe)
        
    Returns:
        Platform transformer or None if not found
    """
    transformers = {
        "ebay": EbayTransformer,
        "shopify": ShopifyTransformer,
        "amazon": AmazonTransformer,
        "stripe": StripeTransformer,
    }
    
    transformer_class = transformers.get(platform.lower())
    if transformer_class:
        return transformer_class()
    
    logger.warning(f"No transformer found for platform: {platform}")
    return None


__all__ = [
    "EbayTransformer",
    "ShopifyTransformer",
    "AmazonTransformer",
    "StripeTransformer",
    "get_platform_transformer",
]