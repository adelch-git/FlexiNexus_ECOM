"""
Transform Engine - Bidirectional API ↔ Universal transformations.

This module provides production-ready bidirectional transformations between
platform-specific API formats and the Universal schema.

Features:
- API → Universal (normalization)
- Universal → API (denormalization)
- Lossy conversion detection
- Type coercion & unit conversion
- Field mapping registry
- Validation integration
- Performance optimization

Architecture:
    API Format → Transform Engine → Universal Format
    Universal Format → Transform Engine → API Format

Philosophy:
- Bidirectional consistency (round-trip preservation)
- Lossy conversion detection (track information loss)
- Type safety (automatic coercion with validation)
- Performance (< 1ms per transformation)
- Extensibility (easy to add new platforms)
"""

from .bidirectional_transforms import (
    TransformDirection,
    TransformResult,
    LossType,
    LossyConversion,
    BaseTransformer,
    TransformEngine,
)

from .platform_transforms import (
    EbayTransformer,
    ShopifyTransformer,
    AmazonTransformer,
    StripeTransformer,
    get_platform_transformer,
)

from .transform_registry import (
    TransformRegistry,
    get_transform_registry,
)

__all__ = [
    # Core
    "TransformDirection",
    "TransformResult",
    "LossType",
    "LossyConversion",
    "BaseTransformer",
    "TransformEngine",
    
    # Platform transformers
    "EbayTransformer",
    "ShopifyTransformer",
    "AmazonTransformer",
    "StripeTransformer",
    "get_platform_transformer",
    
    # Registry
    "TransformRegistry",
    "get_transform_registry",
]