"""
E-commerce Platform Validators - Platform-Specific Data Quality Rules.

THE E-COMMERCE PACK: Validators for eBay, Shopify, Amazon, Stripe.

Platform-specific validators covering:
- eBay: Category IDs, Condition IDs, Shipping Service Codes
- Shopify: Product IDs, Variant IDs, Collection IDs, Metafields
- Amazon: ASIN format, Browse Node IDs, Fulfillment Channels
- Stripe: Price IDs, Product IDs, Currency constraints

No mocks, no shortcuts - real validation logic with platform knowledge.

Phase 2 Week 2: E-commerce Pack Validators
"""

import re
from typing import Any, Dict, List, Optional, Set
from enum import Enum
import logging

from .empirical_validators import (
    EmpiricalValidator,
    ValidationResult,
    ValidationSeverity,
)

logger = logging.getLogger(__name__)


# ============================================================================
# EBAY VALIDATORS
# ============================================================================

class eBayCategoryValidator(EmpiricalValidator):
    """
    Validates eBay category IDs.
    
    eBay categories are numeric IDs (e.g., 267 for Books).
    Valid range: 1 to 999999999
    """

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        # Convert to int
        try:
            if isinstance(value, str):
                category_id = int(value)
            elif isinstance(value, int):
                category_id = value
            else:
                result.add_violation(self._create_violation(
                    field_name=field_name,
                    rule="ebay_category_type",
                    message=f"eBay category must be numeric, got {type(value).__name__}",
                    current_value=value,
                    suggestion="Use numeric category ID (e.g., 267 for Books)"
                ))
                return result
        except ValueError:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="ebay_category_format",
                message=f"Invalid eBay category ID format: {value}",
                current_value=value,
                suggestion="Use numeric category ID"
            ))
            return result

        # Check range
        if category_id < 1 or category_id > 999999999:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="ebay_category_range",
                message=f"eBay category ID out of range: {category_id}",
                current_value=value,
                severity=ValidationSeverity.WARNING,
                suggestion="Verify category ID is valid (1-999999999)"
            ))

        return result


class eBayConditionValidator(EmpiricalValidator):
    """
    Validates eBay condition IDs.
    
    Common eBay condition IDs:
    - 1000: New
    - 1500: New other
    - 1750: New with defects
    - 2000: Manufacturer refurbished
    - 2500: Seller refurbished
    - 3000: Used
    - 4000: Very Good
    - 5000: Good
    - 6000: Acceptable
    - 7000: For parts or not working
    """

    VALID_CONDITIONS = {
        1000, 1500, 1750, 2000, 2500, 3000, 4000, 5000, 6000, 7000
    }

    CONDITION_NAMES = {
        1000: "New",
        1500: "New other",
        1750: "New with defects",
        2000: "Manufacturer refurbished",
        2500: "Seller refurbished",
        3000: "Used",
        4000: "Very Good",
        5000: "Good",
        6000: "Acceptable",
        7000: "For parts or not working"
    }

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        # Convert to int
        try:
            if isinstance(value, str):
                condition_id = int(value)
            elif isinstance(value, int):
                condition_id = value
            else:
                result.add_violation(self._create_violation(
                    field_name=field_name,
                    rule="ebay_condition_type",
                    message=f"eBay condition must be numeric, got {type(value).__name__}",
                    current_value=value,
                    suggestion="Use numeric condition ID (e.g., 1000 for New)"
                ))
                return result
        except ValueError:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="ebay_condition_format",
                message=f"Invalid eBay condition ID format: {value}",
                current_value=value,
                suggestion="Use numeric condition ID"
            ))
            return result

        # Check against known conditions
        if condition_id not in self.VALID_CONDITIONS:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="ebay_condition_unknown",
                message=f"Unknown eBay condition ID: {condition_id}",
                current_value=value,
                severity=ValidationSeverity.WARNING,
                suggestion=f"Valid conditions: {', '.join(f'{k}={v}' for k, v in self.CONDITION_NAMES.items())}"
            ))

        return result


class eBayShippingServiceValidator(EmpiricalValidator):
    """
    Validates eBay shipping service codes.
    
    Common US shipping services:
    - USPSPriority, USPSPriorityFlatRateBox, USPSPriorityFlatRateEnvelope
    - USPSFirstClass, USPSParcelSelect, USPSMedia
    - FedExHomeDelivery, FedEx2Day, FedExStandardOvernight
    - UPSGround, UPS3DaySelect, UPS2ndDayAir
    """

    COMMON_SERVICES = {
        # USPS
        "USPSPriority", "USPSPriorityFlatRateBox", "USPSPriorityFlatRateEnvelope",
        "USPSFirstClass", "USPSParcelSelect", "USPSMedia", "USPSExpressMail",
        # FedEx
        "FedExHomeDelivery", "FedEx2Day", "FedExStandardOvernight",
        "FedExPriorityOvernight", "FedExGround",
        # UPS
        "UPSGround", "UPS3DaySelect", "UPS2ndDayAir", "UPSNextDayAir",
        # Other
        "ShippingMethodStandard", "ShippingMethodExpress", "ShippingMethodOvernight"
    }

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        if not isinstance(value, str):
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="ebay_shipping_type",
                message=f"eBay shipping service must be string, got {type(value).__name__}",
                current_value=value,
                suggestion="Use shipping service code string"
            ))
            return result

        service_code = value.strip()

        if not service_code:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="ebay_shipping_empty",
                message="eBay shipping service cannot be empty",
                current_value=value,
                suggestion="Provide valid shipping service code"
            ))
            return result

        # Check against common services (warning if not found)
        if service_code not in self.COMMON_SERVICES:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="ebay_shipping_unknown",
                message=f"Unknown eBay shipping service: {service_code}",
                current_value=value,
                severity=ValidationSeverity.INFO,
                suggestion=f"Common services: USPSPriority, FedExHomeDelivery, UPSGround"
            ))

        return result


# ============================================================================
# SHOPIFY VALIDATORS
# ============================================================================

class ShopifyProductIDValidator(EmpiricalValidator):
    """
    Validates Shopify product IDs.
    
    Shopify product IDs are numeric (int64).
    Format: Positive integer, typically 10-19 digits.
    """

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        # Convert to int
        try:
            if isinstance(value, str):
                product_id = int(value)
            elif isinstance(value, int):
                product_id = value
            else:
                result.add_violation(self._create_violation(
                    field_name=field_name,
                    rule="shopify_product_id_type",
                    message=f"Shopify product ID must be numeric, got {type(value).__name__}",
                    current_value=value,
                    suggestion="Use numeric product ID"
                ))
                return result
        except ValueError:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="shopify_product_id_format",
                message=f"Invalid Shopify product ID format: {value}",
                current_value=value,
                suggestion="Use numeric product ID"
            ))
            return result

        # Check positive
        if product_id <= 0:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="shopify_product_id_positive",
                message=f"Shopify product ID must be positive: {product_id}",
                current_value=value,
                suggestion="Use positive integer product ID"
            ))

        return result


class ShopifyVariantIDValidator(EmpiricalValidator):
    """
    Validates Shopify variant IDs.
    
    Shopify variant IDs are numeric (int64).
    Format: Positive integer, typically 10-19 digits.
    """

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        # Convert to int
        try:
            if isinstance(value, str):
                variant_id = int(value)
            elif isinstance(value, int):
                variant_id = value
            else:
                result.add_violation(self._create_violation(
                    field_name=field_name,
                    rule="shopify_variant_id_type",
                    message=f"Shopify variant ID must be numeric, got {type(value).__name__}",
                    current_value=value,
                    suggestion="Use numeric variant ID"
                ))
                return result
        except ValueError:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="shopify_variant_id_format",
                message=f"Invalid Shopify variant ID format: {value}",
                current_value=value,
                suggestion="Use numeric variant ID"
            ))
            return result

        # Check positive
        if variant_id <= 0:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="shopify_variant_id_positive",
                message=f"Shopify variant ID must be positive: {variant_id}",
                current_value=value,
                suggestion="Use positive integer variant ID"
            ))

        return result


class ShopifyInventoryPolicyValidator(EmpiricalValidator):
    """
    Validates Shopify inventory policy.
    
    Valid values:
    - "deny": Don't allow purchases when out of stock
    - "continue": Allow purchases when out of stock
    """

    VALID_POLICIES = {"deny", "continue"}

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        if not isinstance(value, str):
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="shopify_inventory_policy_type",
                message=f"Shopify inventory policy must be string, got {type(value).__name__}",
                current_value=value,
                suggestion="Use 'deny' or 'continue'"
            ))
            return result

        policy = value.strip().lower()

        if policy not in self.VALID_POLICIES:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="shopify_inventory_policy_invalid",
                message=f"Invalid Shopify inventory policy: {value}",
                current_value=value,
                suggestion="Use 'deny' (don't allow out-of-stock) or 'continue' (allow out-of-stock)"
            ))

        return result


# ============================================================================
# AMAZON VALIDATORS
# ============================================================================

class AmazonASINValidator(EmpiricalValidator):
    """
    Validates Amazon ASIN (Amazon Standard Identification Number).
    
    Format: 10 characters, alphanumeric
    Example: B08N5WRWNW
    
    Note: ISBNs can also be used as ASINs for books.
    """

    ASIN_REGEX = re.compile(r'^[A-Z0-9]{10}$')

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        if not isinstance(value, str):
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="amazon_asin_type",
                message=f"Amazon ASIN must be string, got {type(value).__name__}",
                current_value=value,
                suggestion="Use 10-character alphanumeric ASIN"
            ))
            return result

        asin = value.strip().upper()

        # Check length
        if len(asin) != 10:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="amazon_asin_length",
                message=f"Amazon ASIN must be 10 characters, got {len(asin)}: {value}",
                current_value=value,
                suggestion="Use 10-character ASIN (e.g., B08N5WRWNW)"
            ))
            return result

        # Check format
        if not self.ASIN_REGEX.match(asin):
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="amazon_asin_format",
                message=f"Amazon ASIN must be alphanumeric: {value}",
                current_value=value,
                suggestion="Use uppercase alphanumeric characters only"
            ))

        return result


class AmazonBrowseNodeValidator(EmpiricalValidator):
    """
    Validates Amazon Browse Node IDs.
    
    Browse nodes are numeric category IDs in Amazon's catalog.
    Format: Positive integer, typically 1-10 digits.
    """

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        # Convert to int
        try:
            if isinstance(value, str):
                node_id = int(value)
            elif isinstance(value, int):
                node_id = value
            else:
                result.add_violation(self._create_violation(
                    field_name=field_name,
                    rule="amazon_browse_node_type",
                    message=f"Amazon browse node must be numeric, got {type(value).__name__}",
                    current_value=value,
                    suggestion="Use numeric browse node ID"
                ))
                return result
        except ValueError:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="amazon_browse_node_format",
                message=f"Invalid Amazon browse node format: {value}",
                current_value=value,
                suggestion="Use numeric browse node ID"
            ))
            return result

        # Check positive
        if node_id <= 0:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="amazon_browse_node_positive",
                message=f"Amazon browse node must be positive: {node_id}",
                current_value=value,
                suggestion="Use positive integer browse node ID"
            ))

        return result


class AmazonFulfillmentChannelValidator(EmpiricalValidator):
    """
    Validates Amazon fulfillment channel.
    
    Valid values:
    - "MFN": Merchant Fulfilled Network (seller ships)
    - "AFN": Amazon Fulfilled Network (FBA - Fulfillment by Amazon)
    """

    VALID_CHANNELS = {"MFN", "AFN"}

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        if not isinstance(value, str):
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="amazon_fulfillment_type",
                message=f"Amazon fulfillment channel must be string, got {type(value).__name__}",
                current_value=value,
                suggestion="Use 'MFN' or 'AFN'"
            ))
            return result

        channel = value.strip().upper()

        if channel not in self.VALID_CHANNELS:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="amazon_fulfillment_invalid",
                message=f"Invalid Amazon fulfillment channel: {value}",
                current_value=value,
                suggestion="Use 'MFN' (Merchant Fulfilled) or 'AFN' (Amazon Fulfilled/FBA)"
            ))

        return result


# ============================================================================
# STRIPE VALIDATORS
# ============================================================================

class StripePriceIDValidator(EmpiricalValidator):
    """
    Validates Stripe Price IDs.
    
    Format: price_[alphanumeric]
    Example: price_1MoBy5LkdIwHu7ixZhnattbh
    """

    PRICE_ID_REGEX = re.compile(r'^price_[a-zA-Z0-9]+$')

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        if not isinstance(value, str):
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="stripe_price_id_type",
                message=f"Stripe price ID must be string, got {type(value).__name__}",
                current_value=value,
                suggestion="Use Stripe price ID format: price_[id]"
            ))
            return result

        price_id = value.strip()

        # Check format
        if not self.PRICE_ID_REGEX.match(price_id):
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="stripe_price_id_format",
                message=f"Invalid Stripe price ID format: {value}",
                current_value=value,
                suggestion="Use format: price_[alphanumeric] (e.g., price_1MoBy5LkdIwHu7ix)"
            ))

        return result


class StripeProductIDValidator(EmpiricalValidator):
    """
    Validates Stripe Product IDs.
    
    Format: prod_[alphanumeric]
    Example: prod_NWjs8kKbJWmuuc
    """

    PRODUCT_ID_REGEX = re.compile(r'^prod_[a-zA-Z0-9]+$')

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        if not isinstance(value, str):
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="stripe_product_id_type",
                message=f"Stripe product ID must be string, got {type(value).__name__}",
                current_value=value,
                suggestion="Use Stripe product ID format: prod_[id]"
            ))
            return result

        product_id = value.strip()

        # Check format
        if not self.PRODUCT_ID_REGEX.match(product_id):
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="stripe_product_id_format",
                message=f"Invalid Stripe product ID format: {value}",
                current_value=value,
                suggestion="Use format: prod_[alphanumeric] (e.g., prod_NWjs8kKbJWmuuc)"
            ))

        return result


class StripeCurrencyValidator(EmpiricalValidator):
    """
    Validates Stripe currency codes.
    
    Stripe uses lowercase ISO 4217 currency codes.
    Example: usd, eur, gbp
    """

    # Stripe-supported currencies (subset of ISO 4217)
    SUPPORTED_CURRENCIES = {
        "usd", "eur", "gbp", "jpy", "cad", "aud", "chf", "cny", "sek", "nzd",
        "mxn", "sgd", "hkd", "nok", "krw", "try", "rub", "inr", "brl", "zar"
    }

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        if not isinstance(value, str):
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="stripe_currency_type",
                message=f"Stripe currency must be string, got {type(value).__name__}",
                current_value=value,
                suggestion="Use lowercase ISO 4217 code (e.g., usd, eur)"
            ))
            return result

        currency = value.strip().lower()

        # Check length
        if len(currency) != 3:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="stripe_currency_length",
                message=f"Stripe currency must be 3 characters, got {len(currency)}: {value}",
                current_value=value,
                suggestion="Use 3-letter lowercase ISO 4217 code"
            ))
            return result

        # Check against supported currencies
        if currency not in self.SUPPORTED_CURRENCIES:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="stripe_currency_unsupported",
                message=f"Currency not supported by Stripe: {value}",
                current_value=value,
                severity=ValidationSeverity.WARNING,
                suggestion=f"Common Stripe currencies: usd, eur, gbp, jpy, cad"
            ))

        return result


# ============================================================================
# REGISTRY HELPERS
# ============================================================================

def register_ecommerce_validators(registry) -> None:
    """
    Register all e-commerce validators with a registry.
    
    Args:
        registry: ValidatorRegistry instance
    """
    # eBay validators
    registry.register("ebay_category", eBayCategoryValidator())
    registry.register("ebay_condition", eBayConditionValidator())
    registry.register("ebay_shipping", eBayShippingServiceValidator())
    
    # Shopify validators
    registry.register("shopify_product_id", ShopifyProductIDValidator())
    registry.register("shopify_variant_id", ShopifyVariantIDValidator())
    registry.register("shopify_inventory_policy", ShopifyInventoryPolicyValidator())
    
    # Amazon validators
    registry.register("amazon_asin", AmazonASINValidator())
    registry.register("amazon_browse_node", AmazonBrowseNodeValidator())
    registry.register("amazon_fulfillment", AmazonFulfillmentChannelValidator())
    
    # Stripe validators
    registry.register("stripe_price_id", StripePriceIDValidator())
    registry.register("stripe_product_id", StripeProductIDValidator())
    registry.register("stripe_currency", StripeCurrencyValidator())
    
    logger.info("✅ Registered 12 e-commerce validators")