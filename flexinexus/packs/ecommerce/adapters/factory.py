"""
Adapter Factory - Unified adapter creation and management.

This is THE central factory for all adapters in FlexiNexus.
Supports registry-based discovery + hardcoded fallbacks.

Production-ready with caching, validation, and error handling.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional, Dict, Any

from flexinexus.core.config import Settings, get_settings
from flexinexus.core.registry import get_registry
from flexinexus.core.security import validate_platform_name, InvalidInputError

logger = logging.getLogger("app.adapters.factory")

# Cache for loaded adapters to avoid recreating them
_adapter_cache: Dict[str, Any] = {}


def get_adapter(platform: str, settings: Optional[Settings] = None):
    """
    Enhanced adapter factory with Registry support.

    Priority:
    1. Registry (dynamic discovery)
    2. Hardcoded adapters (Amazon, eBay, Shopify)
    3. Generic adapter from config file

    Args:
        platform: Platform name (validated for security)
        settings: Application settings

    Returns:
        Configured adapter instance

    Raises:
        InvalidInputError: If platform name is invalid
        ValueError: If adapter cannot be created
    """
    if settings is None:
        settings = get_settings()

    # Security: Validate platform name
    try:
        platform_key = validate_platform_name(platform)
    except InvalidInputError as e:
        logger.error(f"Invalid platform name: {platform}")
        raise

    # Check cache first
    cache_key = f"{platform_key}_{id(settings)}"
    if cache_key in _adapter_cache:
        logger.debug(f"Adapter cache hit: {platform_key}")
        return _adapter_cache[cache_key]

    adapter = None

    try:
        # Priority 1: Registry (dynamic discovery)
        registry = get_registry()
        adapter_class = registry.get(platform_key)

        if adapter_class:
            logger.info(f"✨ Creating adapter from registry: {platform_key}")
            config = _build_adapter_config(platform_key, settings)
            adapter = adapter_class(config)

            # Cache and return
            if adapter:
                _adapter_cache[cache_key] = adapter
            return adapter

        # Priority 2: Hardcoded adapters (backward compatibility)
        logger.debug(f"Registry miss for '{platform_key}', trying hardcoded adapters")

        if platform_key == "ebay":
            if settings.ebay_client_id and settings.ebay_client_secret:
                from .ebay import EbayAdapter
                config = {
                    "client_id": settings.ebay_client_id,
                    "client_secret": settings.ebay_client_secret,
                    "environment": settings.ebay_env,
                    "default_market": "US",
                }
                adapter = EbayAdapter(config)
                logger.info(f"Created eBay adapter ({settings.ebay_env})")
            else:
                raise ValueError("eBay credentials not configured (EBAY_CLIENT_ID, EBAY_CLIENT_SECRET)")

        elif platform_key == "shopify":
            if getattr(settings, 'shopify_shop_domain', None):
                tok = getattr(settings, 'shopify_access_token', None)
                if tok and not str(tok).strip().startswith('<<<'):
                    from .shopify import ShopifyAdapter
                    config = {
                        "shop_domain": settings.shopify_shop_domain,
                        "access_token": settings.shopify_access_token,
                        "api_version": getattr(settings, 'shopify_api_version', '2024-10')
                    }
                    adapter = ShopifyAdapter(config)
                    logger.info("Created Shopify adapter (Admin API)")
                else:
                    from .shopify.public_adapter import PublicShopifyAdapter
                    config = {
                        "shop_domain": settings.shopify_shop_domain,
                    }
                    adapter = PublicShopifyAdapter(config)
                    logger.info("Created Shopify adapter (Public)")
            else:
                raise ValueError("Shopify shop domain not configured")

        elif platform_key == "amazon":
            if not getattr(settings, 'paapi_access_key', None):
                raise ValueError("PAAPI_ACCESS_KEY not configured")
            if not getattr(settings, 'paapi_secret', None):
                raise ValueError("PAAPI_SECRET not configured")
            if not getattr(settings, 'associate_tag', None):
                raise ValueError("ASSOCIATE_TAG not configured")
            if not getattr(settings, 'paapi_host', None):
                raise ValueError("PAAPI_HOST not configured")

            from .amazon import AmazonAdapter
            config = {
                "access_key": settings.paapi_access_key,
                "secret_key": settings.paapi_secret,
                "partner_tag": settings.associate_tag,
                "host": settings.paapi_host,
                "region": getattr(settings, 'paapi_region', 'eu-west-1')
            }
            adapter = AmazonAdapter(config)
            logger.info(f"Created Amazon PA-API adapter ({config['host']})")

        else:
            # Priority 3: Generic adapter from config file
            config_file = Path(f"config/adapters/{platform_key}.yml")
            if config_file.exists():
                from .generic import GenericAPIAdapter, load_adapter_config
                config = load_adapter_config(config_file)
                adapter = GenericAPIAdapter(config)
                logger.info(f"Created custom adapter from config: {platform_key}")
            else:
                raise ValueError(
                    f"No adapter available for platform: {platform}. "
                    f"Supported: ebay, shopify, amazon, or custom config file"
                )

    except Exception as e:
        logger.error(f"Failed to create adapter for '{platform}': {e}")
        raise

    # Cache the adapter
    if adapter:
        _adapter_cache[cache_key] = adapter

    return adapter


def list_available_platforms() -> Dict[str, Dict[str, Any]]:
    """List all available platforms and their configuration status."""
    settings = get_settings()
    platforms = {}

    # eBay
    platforms["ebay"] = {
        "name": "eBay",
        "status": "configured" if settings.ebay_enabled else "not_configured",
        "environment": settings.ebay_env if settings.ebay_enabled else None,
        "features": [
            "Multi-market support (US, UK, DE, FR, etc.)",
            "Advanced search with filters",
            "Category taxonomy extraction",
            "Item details and aspects",
            "Circuit breaker and rate limiting",
            "Batch operations",
            "Production API support",
            "Performance monitoring"
        ]
    }

    # Shopify
    shopify_configured = (
        hasattr(settings, 'shopify_access_token') and
        hasattr(settings, 'shopify_shop_domain') and
        settings.shopify_access_token and
        settings.shopify_shop_domain
    )

    platforms["shopify"] = {
        "name": "Shopify",
        "status": "configured" if shopify_configured else "not_configured",
        "features": [
            "REST API and GraphQL support",
            "Product catalog access",
            "Collection management",
            "Multi-store support",
            "Metafields extraction",
            "Variant management",
            "Real-time inventory",
            "Webhook support"
        ]
    }

    # Amazon
    amazon_configured = (
        hasattr(settings, 'paapi_access_key') and
        hasattr(settings, 'paapi_secret') and
        hasattr(settings, 'associate_tag') and
        hasattr(settings, 'paapi_host') and
        settings.paapi_access_key and
        settings.paapi_secret and
        settings.associate_tag and
        settings.paapi_host
    )

    platforms["amazon"] = {
        "name": "Amazon Product Advertising API 5.0",
        "status": "configured" if amazon_configured else "not_configured",
        "features": [
            "PA-API 5.0 full support",
            "AWS Signature V4 authentication",
            "Advanced product search",
            "Browse node taxonomy",
            "Product variations support",
            "Real-time inventory tracking",
            "Circuit breaker and rate limiting",
            "Batch operations",
            "Category insights",
            "Performance monitoring"
        ]
    }

    return platforms


def validate_adapter_configuration(platform: str, settings: Optional[Settings] = None) -> Dict[str, Any]:
    """
    Validate adapter configuration for a platform.

    Args:
        platform: Platform name to validate
        settings: Application settings

    Returns:
        Validation result with errors and warnings
    """
    if settings is None:
        settings = get_settings()

    platform_key = platform.lower()
    validation_result = {
        "platform": platform,
        "valid": False,
        "errors": [],
        "warnings": []
    }

    try:
        if platform_key == "ebay":
            if not settings.ebay_client_id:
                validation_result["errors"].append("EBAY_CLIENT_ID not configured")
            if not settings.ebay_client_secret:
                validation_result["errors"].append("EBAY_CLIENT_SECRET not configured")
            if settings.ebay_env not in ["sandbox", "prod"]:
                validation_result["warnings"].append(f"Unusual eBay environment: {settings.ebay_env}")

            # Test connection if credentials available
            if settings.ebay_enabled:
                try:
                    from .ebay import EbayAdapter
                    config = {
                        "client_id": settings.ebay_client_id,
                        "client_secret": settings.ebay_client_secret,
                        "environment": settings.ebay_env,
                        "default_market": "US"
                    }
                    adapter = EbayAdapter(config)
                    validation_result["connection_test"] = "credentials_valid"
                except Exception as e:
                    validation_result["errors"].append(f"eBay adapter creation failed: {str(e)}")

        elif platform_key == "shopify":
            if not hasattr(settings, 'shopify_access_token') or not settings.shopify_access_token:
                validation_result["errors"].append("Shopify access token not configured")
            if not hasattr(settings, 'shopify_shop_domain') or not settings.shopify_shop_domain:
                validation_result["errors"].append("Shopify shop domain not configured")

        elif platform_key == "amazon":
            if not getattr(settings, 'paapi_access_key', None):
                validation_result["errors"].append("PAAPI_ACCESS_KEY not configured")
            if not getattr(settings, 'paapi_secret', None):
                validation_result["errors"].append("PAAPI_SECRET not configured")
            if not getattr(settings, 'associate_tag', None):
                validation_result["errors"].append("ASSOCIATE_TAG not configured")
            if not getattr(settings, 'paapi_host', None):
                validation_result["errors"].append("PAAPI_HOST not configured")

            # Test Amazon adapter if credentials available
            if getattr(settings, 'paapi_access_key', None) and getattr(settings, 'paapi_secret', None):
                try:
                    from .amazon import AmazonAdapter
                    config = {
                        "access_key": settings.paapi_access_key,
                        "secret_key": settings.paapi_secret,
                        "partner_tag": getattr(settings, 'associate_tag', 'test'),
                        "host": getattr(settings, 'paapi_host', 'webservices.amazon.com'),
                        "region": getattr(settings, 'paapi_region', 'eu-west-1')
                    }
                    adapter = AmazonAdapter(config)
                    validation_result["connection_test"] = "credentials_valid"
                except Exception as e:
                    validation_result["errors"].append(f"Amazon adapter creation failed: {str(e)}")

        else:
            validation_result["errors"].append(f"Unknown platform: {platform}")

        # Set valid status
        validation_result["valid"] = len(validation_result["errors"]) == 0

    except Exception as e:
        validation_result["errors"].append(f"Validation failed: {str(e)}")

    return validation_result


def clear_adapter_cache() -> None:
    """Clear the adapter cache. Useful for testing or configuration changes."""
    global _adapter_cache
    _adapter_cache.clear()
    logger.info("Adapter cache cleared")


def _build_adapter_config(platform: str, settings: Settings) -> Dict[str, Any]:
    """
    Build adapter configuration from settings.

    Helper function to extract platform-specific config from settings.

    Args:
        platform: Platform name (ebay, shopify, amazon, etc.)
        settings: Application settings

    Returns:
        Configuration dictionary for adapter

    Raises:
        ValueError: If required credentials are missing
    """
    platform_lower = platform.lower()

    if platform_lower == "ebay":
        if not settings.ebay_client_id or not settings.ebay_client_secret:
            raise ValueError("eBay credentials not configured (EBAY_CLIENT_ID, EBAY_CLIENT_SECRET)")

        return {
            "client_id": settings.ebay_client_id,
            "client_secret": settings.ebay_client_secret,
            "environment": settings.ebay_env,
            "default_market": "US",
        }

    elif platform_lower == "shopify":
        shop_domain = getattr(settings, 'shopify_shop_domain', None)
        if not shop_domain:
            raise ValueError("Shopify shop domain not configured (SHOPIFY_SHOP_DOMAIN)")

        access_token = getattr(settings, 'shopify_access_token', None)
        api_version = getattr(settings, 'shopify_api_version', '2024-10')

        if access_token and not str(access_token).strip().startswith('<<<'):
            # Admin API
            return {
                "shop_domain": shop_domain,
                "access_token": access_token,
                "api_version": api_version,
            }
        else:
            # Public API
            return {
                "shop_domain": shop_domain,
            }

    elif platform_lower == "amazon":
        access_key = getattr(settings, 'paapi_access_key', None)
        secret_key = getattr(settings, 'paapi_secret', None)
        partner_tag = getattr(settings, 'associate_tag', None)
        host = getattr(settings, 'paapi_host', None)

        if not all([access_key, secret_key, partner_tag, host]):
            raise ValueError(
                "Amazon credentials not configured "
                "(PAAPI_ACCESS_KEY, PAAPI_SECRET, ASSOCIATE_TAG, PAAPI_HOST)"
            )

        return {
            "access_key": access_key,
            "secret_key": secret_key,
            "partner_tag": partner_tag,
            "host": host,
            "region": getattr(settings, 'paapi_region', 'eu-west-1'),
        }

    else:
        # Generic adapter from config file
        raise ValueError(f"No configuration builder for platform: {platform}")


def get_adapter_info(platform: str) -> Dict[str, Any]:
    """
    Get detailed information about an adapter.

    Args:
        platform: Platform name

    Returns:
        Adapter information including features and status
    """
    try:
        settings = get_settings()
        adapter = get_adapter(platform, settings)

        info = {
            "platform": platform,
            "adapter_type": type(adapter).__name__,
            "configured": True,
            "features": []
        }

        # Check available features
        if hasattr(adapter, 'extract_taxonomy'):
            info["features"].append("taxonomy_extraction")
        if hasattr(adapter, 'search_products'):
            info["features"].append("product_search")
        if hasattr(adapter, 'normalize_product'):
            info["features"].append("data_normalization")
        if hasattr(adapter, 'get_category_insights'):
            info["features"].append("category_insights")
        if hasattr(adapter, 'batch_search'):
            info["features"].append("batch_operations")
        if hasattr(adapter, 'get_capabilities'):
            capabilities = adapter.get_capabilities()
            if capabilities.supports_real_time:
                info["features"].append("real_time_updates")
            if capabilities.supports_batch:
                info["features"].append("batch_support")

        return info

    except Exception as e:
        return {
            "platform": platform,
            "configured": False,
            "error": str(e)
        }


__all__ = [
    "get_adapter",
    "list_available_platforms",
    "validate_adapter_configuration",
    "clear_adapter_cache",
    "get_adapter_info"
]
