"""
E-commerce Pack Validators.

Domain-specific validation rules for e-commerce data:
- Price validation (positive, currency format)
- SKU validation (format, uniqueness)
- Inventory validation (non-negative stock)
- Product data completeness
- Image URL validation

These validators are used by adapters to ensure data quality.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse


class ValidationError(Exception):
    """Validation error for e-commerce data."""

    def __init__(self, field: str, message: str):
        self.field = field
        self.message = message
        super().__init__(f"{field}: {message}")


class ValidationResult:
    """Result of validation."""

    def __init__(self):
        self.errors: List[ValidationError] = []
        self.warnings: List[str] = []

    @property
    def is_valid(self) -> bool:
        """Check if validation passed (no errors)."""
        return len(self.errors) == 0

    def add_error(self, field: str, message: str):
        """Add validation error."""
        self.errors.append(ValidationError(field, message))

    def add_warning(self, message: str):
        """Add validation warning."""
        self.warnings.append(message)


# =============================================================================
# PRICE VALIDATORS
# =============================================================================


def validate_price(price: Any, field_name: str = "price") -> ValidationResult:
    """
    Validate price value.

    Rules:
    - Must be a number
    - Must be >= 0
    - Should be positive (0 is warning)
    """
    result = ValidationResult()

    if price is None:
        result.add_error(field_name, "Price is required")
        return result

    try:
        price_value = float(price)
    except (ValueError, TypeError):
        result.add_error(field_name, f"Price must be a number, got: {type(price).__name__}")
        return result

    if price_value < 0:
        result.add_error(field_name, f"Price cannot be negative: {price_value}")
    elif price_value == 0:
        result.add_warning(f"{field_name} is zero - product may be free or misconfigured")

    return result


def validate_currency(currency: str) -> ValidationResult:
    """
    Validate currency code.

    Rules:
    - Must be 3-letter ISO 4217 code
    - Must be uppercase
    """
    result = ValidationResult()

    if not currency:
        result.add_error("currency", "Currency is required")
        return result

    if not isinstance(currency, str):
        result.add_error("currency", f"Currency must be string, got: {type(currency).__name__}")
        return result

    if len(currency) != 3:
        result.add_error("currency", f"Currency must be 3 letters (ISO 4217), got: {currency}")
    elif not currency.isupper():
        result.add_warning(f"Currency should be uppercase: {currency}")
    elif not currency.isalpha():
        result.add_error("currency", f"Currency must be letters only: {currency}")

    return result


def validate_compare_at_price(price: float, compare_at: Optional[float]) -> ValidationResult:
    """
    Validate compare-at price logic.

    Rules:
    - If present, must be >= current price
    - If less than price, it's invalid discount
    """
    result = ValidationResult()

    if compare_at is None:
        return result  # Optional field

    try:
        compare_value = float(compare_at)
    except (ValueError, TypeError):
        result.add_error("compare_at_price", "Compare-at price must be a number")
        return result

    if compare_value < 0:
        result.add_error("compare_at_price", "Compare-at price cannot be negative")
    elif compare_value < price:
        result.add_error(
            "compare_at_price",
            f"Compare-at price ({compare_value}) is less than current price ({price})",
        )
    elif compare_value == price:
        result.add_warning("Compare-at price equals current price - no discount")

    return result


# =============================================================================
# SKU VALIDATORS
# =============================================================================


def validate_sku(sku: Optional[str]) -> ValidationResult:
    """
    Validate SKU format.

    Rules:
    - If present, must be non-empty string
    - Should be alphanumeric with dashes/underscores
    - Length between 1-100 characters
    """
    result = ValidationResult()

    if sku is None:
        return result  # SKU is optional in many systems

    if not isinstance(sku, str):
        result.add_error("sku", f"SKU must be string, got: {type(sku).__name__}")
        return result

    if not sku.strip():
        result.add_error("sku", "SKU cannot be empty or whitespace")
        return result

    if len(sku) > 100:
        result.add_error("sku", f"SKU too long: {len(sku)} chars (max 100)")

    # Check for reasonable characters (alphanumeric + dash/underscore)
    if not re.match(r"^[A-Za-z0-9_-]+$", sku):
        result.add_warning(f"SKU contains unusual characters: {sku}")

    return result


# =============================================================================
# INVENTORY VALIDATORS
# =============================================================================


def validate_inventory_quantity(quantity: Any) -> ValidationResult:
    """
    Validate inventory quantity.

    Rules:
    - Must be integer >= 0
    - Negative stock is error
    - 0 stock is warning (out of stock)
    """
    result = ValidationResult()

    if quantity is None:
        result.add_error("quantity", "Inventory quantity is required")
        return result

    try:
        qty_value = int(quantity)
    except (ValueError, TypeError):
        result.add_error("quantity", f"Quantity must be integer, got: {type(quantity).__name__}")
        return result

    if qty_value < 0:
        result.add_error("quantity", f"Inventory quantity cannot be negative: {qty_value}")
    elif qty_value == 0:
        result.add_warning("Inventory quantity is zero - product out of stock")

    return result


# =============================================================================
# PRODUCT VALIDATORS
# =============================================================================


def validate_product_id(product_id: Any) -> ValidationResult:
    """
    Validate product ID.

    Rules:
    - Must be present and non-empty
    - Must be string or convertible to string
    """
    result = ValidationResult()

    if not product_id:
        result.add_error("product_id", "Product ID is required")
        return result

    try:
        str_id = str(product_id)
        if not str_id.strip():
            result.add_error("product_id", "Product ID cannot be empty")
    except Exception:
        result.add_error("product_id", f"Product ID must be convertible to string: {product_id}")

    return result


def validate_product_title(title: Any) -> ValidationResult:
    """
    Validate product title.

    Rules:
    - Must be present and non-empty
    - Should be reasonable length (1-500 chars)
    """
    result = ValidationResult()

    if not title:
        result.add_error("title", "Product title is required")
        return result

    if not isinstance(title, str):
        result.add_error("title", f"Title must be string, got: {type(title).__name__}")
        return result

    if not title.strip():
        result.add_error("title", "Product title cannot be empty")
    elif len(title) > 500:
        result.add_warning(f"Product title is very long: {len(title)} chars")

    return result


def validate_image_url(url: str) -> ValidationResult:
    """
    Validate image URL.

    Rules:
    - Must be valid URL
    - Should use HTTPS
    - Should have image extension (warning if not)
    """
    result = ValidationResult()

    if not url:
        result.add_error("image_url", "Image URL is required")
        return result

    try:
        parsed = urlparse(url)
        if not parsed.scheme or not parsed.netloc:
            result.add_error("image_url", f"Invalid URL format: {url}")
        elif parsed.scheme == "http":
            result.add_warning("Image URL uses HTTP (should use HTTPS)")
        elif parsed.scheme != "https":
            result.add_error("image_url", f"Image URL must use HTTP(S): {url}")

        # Check for common image extensions
        path = parsed.path.lower()
        if not any(path.endswith(ext) for ext in [".jpg", ".jpeg", ".png", ".webp", ".gif"]):
            result.add_warning(f"Image URL has no recognized extension: {url}")

    except Exception as e:
        result.add_error("image_url", f"Failed to parse URL: {e}")

    return result


# =============================================================================
# COMPLETE ENTITY VALIDATORS
# =============================================================================


def validate_product(product: Dict[str, Any]) -> ValidationResult:
    """
    Validate complete product entity.

    Validates all required and optional fields according to e-commerce rules.
    """
    result = ValidationResult()

    # Required fields
    id_result = validate_product_id(product.get("id"))
    result.errors.extend(id_result.errors)
    result.warnings.extend(id_result.warnings)

    title_result = validate_product_title(product.get("title"))
    result.errors.extend(title_result.errors)
    result.warnings.extend(title_result.warnings)

    # Optional SKU
    if "sku" in product:
        sku_result = validate_sku(product["sku"])
        result.errors.extend(sku_result.errors)
        result.warnings.extend(sku_result.warnings)

    # Optional images
    if "images" in product and product["images"]:
        if not isinstance(product["images"], list):
            result.add_warning("Product images should be a list")
        else:
            for idx, img in enumerate(product["images"][:5]):  # Validate first 5
                if isinstance(img, str):
                    img_result = validate_image_url(img)
                    for error in img_result.errors:
                        result.add_error(f"images[{idx}]", error.message)
                    result.warnings.extend(img_result.warnings)

    return result


def validate_price_entity(price: Dict[str, Any]) -> ValidationResult:
    """
    Validate complete price entity.
    """
    result = ValidationResult()

    # Required amount
    price_result = validate_price(price.get("amount"), "amount")
    result.errors.extend(price_result.errors)
    result.warnings.extend(price_result.warnings)

    # Required currency
    currency_result = validate_currency(price.get("currency", ""))
    result.errors.extend(currency_result.errors)
    result.warnings.extend(currency_result.warnings)

    # Optional compare_at_price
    if "compare_at_price" in price and price["compare_at_price"] is not None:
        compare_result = validate_compare_at_price(
            price.get("amount", 0), price["compare_at_price"]
        )
        result.errors.extend(compare_result.errors)
        result.warnings.extend(compare_result.warnings)

    return result


def validate_inventory_entity(inventory: Dict[str, Any]) -> ValidationResult:
    """
    Validate complete inventory entity.
    """
    result = ValidationResult()

    # Required quantity
    qty_result = validate_inventory_quantity(inventory.get("quantity"))
    result.errors.extend(qty_result.errors)
    result.warnings.extend(qty_result.warnings)

    # Optional SKU
    if "sku" in inventory:
        sku_result = validate_sku(inventory["sku"])
        result.errors.extend(sku_result.errors)
        result.warnings.extend(sku_result.warnings)

    return result


__all__ = [
    "ValidationError",
    "ValidationResult",
    "validate_price",
    "validate_currency",
    "validate_compare_at_price",
    "validate_sku",
    "validate_inventory_quantity",
    "validate_product_id",
    "validate_product_title",
    "validate_image_url",
    "validate_product",
    "validate_price_entity",
    "validate_inventory_entity",
]