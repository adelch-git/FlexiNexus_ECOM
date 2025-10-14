"""
E-commerce Pack Transforms.

Production-ready transformations for e-commerce data.

Modules:
- units: Weight, dimension, volume conversions
- currency: Currency conversions with real-time rates
- text: HTML/Markdown conversion, text normalization
- media: Image/video metadata, aspect ratio, URL validation
- pricing: Discount, margin, tax calculations

Usage:
    from flexinexus.packs.ecommerce.transforms import (
        weight_to_kg,
        convert_currency,
        html_to_text,
        calculate_aspect_ratio,
        calculate_discount_percentage,
    )
"""

# Units
from .units import (
    WeightUnit,
    DimensionUnit,
    VolumeUnit,
    weight_to_kg,
    kg_to_weight,
    convert_weight,
    dimension_to_cm,
    cm_to_dimension,
    convert_dimension,
    volume_to_liters,
)

# Currency
from .currency import (
    Currency,
    CurrencyConverter,
    get_converter,
    convert_currency,
    convert_currency_sync,
    FALLBACK_RATES_USD,
)

# Text
from .text import (
    html_to_text,
    markdown_to_html,
    normalize_whitespace,
    truncate_text,
    wrap_text,
    clean_text,
    slugify,
)

# Media
from .media import (
    calculate_aspect_ratio,
    calculate_resize_dimensions,
    validate_media_url,
    extract_file_extension,
    detect_media_type,
    format_file_size,
    generate_thumbnail_url,
    format_duration,
    parse_duration,
    generate_image_hash,
)

# Pricing
from .pricing import (
    calculate_discount_amount,
    calculate_discount_percentage,
    apply_discount_percentage,
    calculate_margin_amount,
    calculate_margin_percentage,
    calculate_markup_percentage,
    calculate_tax_amount,
    calculate_price_with_tax,
    calculate_price_excluding_tax,
    format_price,
)


__all__ = [
    # Units
    "WeightUnit",
    "DimensionUnit",
    "VolumeUnit",
    "weight_to_kg",
    "kg_to_weight",
    "convert_weight",
    "dimension_to_cm",
    "cm_to_dimension",
    "convert_dimension",
    "volume_to_liters",
    
    # Currency
    "Currency",
    "CurrencyConverter",
    "get_converter",
    "convert_currency",
    "convert_currency_sync",
    "FALLBACK_RATES_USD",
    
    # Text
    "html_to_text",
    "markdown_to_html",
    "normalize_whitespace",
    "truncate_text",
    "wrap_text",
    "clean_text",
    "slugify",
    
    # Media
    "calculate_aspect_ratio",
    "calculate_resize_dimensions",
    "validate_media_url",
    "extract_file_extension",
    "detect_media_type",
    "format_file_size",
    "generate_thumbnail_url",
    "format_duration",
    "parse_duration",
    "generate_image_hash",
    
    # Pricing
    "calculate_discount_amount",
    "calculate_discount_percentage",
    "apply_discount_percentage",
    "calculate_margin_amount",
    "calculate_margin_percentage",
    "calculate_markup_percentage",
    "calculate_tax_amount",
    "calculate_price_with_tax",
    "calculate_price_excluding_tax",
    "format_price",
]

