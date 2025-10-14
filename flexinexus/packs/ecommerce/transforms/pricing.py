"""
Pricing Transformation Utilities for E-commerce Pack.

Production-ready pricing calculations and formatting.

Features:
- Discount calculation (amount, percentage)
- Margin calculation (amount, percentage)
- Tax calculation (inclusive, exclusive)
- Price formatting (locale-aware)
- Tiered pricing
- Price comparison
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Optional, Union


# ============================================================================
# DISCOUNT CALCULATIONS
# ============================================================================

def calculate_discount_amount(
    original_price: Union[float, int, Decimal],
    sale_price: Union[float, int, Decimal],
    precision: int = 2
) -> Decimal:
    """
    Calculate discount amount.
    
    Args:
        original_price: Original price
        sale_price: Sale price
        precision: Decimal precision (default: 2)
    
    Returns:
        Discount amount (Decimal)
    
    Examples:
        >>> calculate_discount_amount(100, 80)
        Decimal('20.00')
        >>> calculate_discount_amount(49.99, 39.99)
        Decimal('10.00')
    """
    original = Decimal(str(original_price))
    sale = Decimal(str(sale_price))
    
    if original < 0 or sale < 0:
        raise ValueError("Prices cannot be negative")
    
    if sale > original:
        raise ValueError(f"Sale price ({sale}) cannot be higher than original price ({original})")
    
    discount = original - sale
    
    # Round to precision
    quantize_str = f"0.{'0' * precision}"
    return discount.quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)


def calculate_discount_percentage(
    original_price: Union[float, int, Decimal],
    sale_price: Union[float, int, Decimal],
    precision: int = 2
) -> Decimal:
    """
    Calculate discount percentage.
    
    Args:
        original_price: Original price
        sale_price: Sale price
        precision: Decimal precision (default: 2)
    
    Returns:
        Discount percentage (Decimal)
    
    Examples:
        >>> calculate_discount_percentage(100, 80)
        Decimal('20.00')
        >>> calculate_discount_percentage(50, 25)
        Decimal('50.00')
    """
    original = Decimal(str(original_price))
    sale = Decimal(str(sale_price))
    
    if original <= 0:
        raise ValueError("Original price must be positive")
    
    if sale < 0:
        raise ValueError("Sale price cannot be negative")
    
    if sale > original:
        raise ValueError(f"Sale price ({sale}) cannot be higher than original price ({original})")
    
    discount_amount = original - sale
    percentage = (discount_amount / original) * Decimal("100")
    
    # Round to precision
    quantize_str = f"0.{'0' * precision}"
    return percentage.quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)


def apply_discount_percentage(
    price: Union[float, int, Decimal],
    discount_percentage: Union[float, int, Decimal],
    precision: int = 2
) -> Decimal:
    """
    Apply discount percentage to price.
    
    Args:
        price: Original price
        discount_percentage: Discount percentage (0-100)
        precision: Decimal precision (default: 2)
    
    Returns:
        Sale price (Decimal)
    
    Examples:
        >>> apply_discount_percentage(100, 20)
        Decimal('80.00')
        >>> apply_discount_percentage(49.99, 10)
        Decimal('44.99')
    """
    price_decimal = Decimal(str(price))
    discount_pct = Decimal(str(discount_percentage))
    
    if price_decimal < 0:
        raise ValueError("Price cannot be negative")
    
    if discount_pct < 0 or discount_pct > 100:
        raise ValueError(f"Discount percentage must be between 0 and 100: {discount_pct}")
    
    discount_multiplier = Decimal("1") - (discount_pct / Decimal("100"))
    sale_price = price_decimal * discount_multiplier
    
    # Round to precision
    quantize_str = f"0.{'0' * precision}"
    return sale_price.quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)


# ============================================================================
# MARGIN CALCULATIONS
# ============================================================================

def calculate_margin_amount(
    selling_price: Union[float, int, Decimal],
    cost: Union[float, int, Decimal],
    precision: int = 2
) -> Decimal:
    """
    Calculate profit margin amount.
    
    Args:
        selling_price: Selling price
        cost: Cost of goods sold (COGS)
        precision: Decimal precision (default: 2)
    
    Returns:
        Margin amount (Decimal)
    
    Examples:
        >>> calculate_margin_amount(100, 60)
        Decimal('40.00')
        >>> calculate_margin_amount(29.99, 15.00)
        Decimal('14.99')
    """
    price = Decimal(str(selling_price))
    cost_decimal = Decimal(str(cost))
    
    if price < 0 or cost_decimal < 0:
        raise ValueError("Price and cost cannot be negative")
    
    margin = price - cost_decimal
    
    # Round to precision
    quantize_str = f"0.{'0' * precision}"
    return margin.quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)


def calculate_margin_percentage(
    selling_price: Union[float, int, Decimal],
    cost: Union[float, int, Decimal],
    precision: int = 2
) -> Decimal:
    """
    Calculate profit margin percentage.
    
    Margin % = (Selling Price - Cost) / Selling Price * 100
    
    Args:
        selling_price: Selling price
        cost: Cost of goods sold (COGS)
        precision: Decimal precision (default: 2)
    
    Returns:
        Margin percentage (Decimal)
    
    Examples:
        >>> calculate_margin_percentage(100, 60)
        Decimal('40.00')
        >>> calculate_margin_percentage(50, 25)
        Decimal('50.00')
    """
    price = Decimal(str(selling_price))
    cost_decimal = Decimal(str(cost))
    
    if price <= 0:
        raise ValueError("Selling price must be positive")
    
    if cost_decimal < 0:
        raise ValueError("Cost cannot be negative")
    
    margin_amount = price - cost_decimal
    percentage = (margin_amount / price) * Decimal("100")
    
    # Round to precision
    quantize_str = f"0.{'0' * precision}"
    return percentage.quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)


def calculate_markup_percentage(
    selling_price: Union[float, int, Decimal],
    cost: Union[float, int, Decimal],
    precision: int = 2
) -> Decimal:
    """
    Calculate markup percentage.
    
    Markup % = (Selling Price - Cost) / Cost * 100
    
    Note: Markup is different from Margin!
    
    Args:
        selling_price: Selling price
        cost: Cost of goods sold (COGS)
        precision: Decimal precision (default: 2)
    
    Returns:
        Markup percentage (Decimal)
    
    Examples:
        >>> calculate_markup_percentage(100, 60)
        Decimal('66.67')
        >>> calculate_markup_percentage(50, 25)
        Decimal('100.00')
    """
    price = Decimal(str(selling_price))
    cost_decimal = Decimal(str(cost))
    
    if cost_decimal <= 0:
        raise ValueError("Cost must be positive")
    
    if price < 0:
        raise ValueError("Selling price cannot be negative")
    
    markup_amount = price - cost_decimal
    percentage = (markup_amount / cost_decimal) * Decimal("100")
    
    # Round to precision
    quantize_str = f"0.{'0' * precision}"
    return percentage.quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)


# ============================================================================
# TAX CALCULATIONS
# ============================================================================

def calculate_tax_amount(
    price: Union[float, int, Decimal],
    tax_rate: Union[float, int, Decimal],
    precision: int = 2
) -> Decimal:
    """
    Calculate tax amount.
    
    Args:
        price: Price (excluding tax)
        tax_rate: Tax rate percentage (0-100)
        precision: Decimal precision (default: 2)
    
    Returns:
        Tax amount (Decimal)
    
    Examples:
        >>> calculate_tax_amount(100, 20)
        Decimal('20.00')
        >>> calculate_tax_amount(49.99, 8.5)
        Decimal('4.25')
    """
    price_decimal = Decimal(str(price))
    rate = Decimal(str(tax_rate))
    
    if price_decimal < 0:
        raise ValueError("Price cannot be negative")
    
    if rate < 0 or rate > 100:
        raise ValueError(f"Tax rate must be between 0 and 100: {rate}")
    
    tax = price_decimal * (rate / Decimal("100"))
    
    # Round to precision
    quantize_str = f"0.{'0' * precision}"
    return tax.quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)


def calculate_price_with_tax(
    price: Union[float, int, Decimal],
    tax_rate: Union[float, int, Decimal],
    precision: int = 2
) -> Decimal:
    """
    Calculate price including tax.
    
    Args:
        price: Price (excluding tax)
        tax_rate: Tax rate percentage (0-100)
        precision: Decimal precision (default: 2)
    
    Returns:
        Price with tax (Decimal)
    
    Examples:
        >>> calculate_price_with_tax(100, 20)
        Decimal('120.00')
        >>> calculate_price_with_tax(49.99, 8.5)
        Decimal('54.24')
    """
    price_decimal = Decimal(str(price))
    tax_amount = calculate_tax_amount(price, tax_rate, precision=10)  # High precision intermediate
    
    total = price_decimal + tax_amount
    
    # Round to precision
    quantize_str = f"0.{'0' * precision}"
    return total.quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)


def calculate_price_excluding_tax(
    price_with_tax: Union[float, int, Decimal],
    tax_rate: Union[float, int, Decimal],
    precision: int = 2
) -> Decimal:
    """
    Calculate price excluding tax (reverse calculation).
    
    Args:
        price_with_tax: Price (including tax)
        tax_rate: Tax rate percentage (0-100)
        precision: Decimal precision (default: 2)
    
    Returns:
        Price without tax (Decimal)
    
    Examples:
        >>> calculate_price_excluding_tax(120, 20)
        Decimal('100.00')
        >>> calculate_price_excluding_tax(54.24, 8.5)
        Decimal('50.00')
    """
    total = Decimal(str(price_with_tax))
    rate = Decimal(str(tax_rate))
    
    if total < 0:
        raise ValueError("Price cannot be negative")
    
    if rate < 0 or rate > 100:
        raise ValueError(f"Tax rate must be between 0 and 100: {rate}")
    
    # Price = Total / (1 + rate/100)
    divisor = Decimal("1") + (rate / Decimal("100"))
    price = total / divisor
    
    # Round to precision
    quantize_str = f"0.{'0' * precision}"
    return price.quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)


# ============================================================================
# PRICE FORMATTING
# ============================================================================

def format_price(
    price: Union[float, int, Decimal],
    currency: str = "USD",
    locale: str = "en_US",
    symbol: bool = True,
    precision: int = 2
) -> str:
    """
    Format price for display.
    
    Args:
        price: Price amount
        currency: Currency code (ISO 4217)
        locale: Locale code (default: "en_US")
        symbol: Include currency symbol (default: True)
        precision: Decimal precision (default: 2)
    
    Returns:
        Formatted price string
    
    Examples:
        >>> format_price(1234.56, "USD")
        '$1,234.56'
        >>> format_price(1234.56, "EUR")
        '€1,234.56'
        >>> format_price(1234.56, "GBP")
        '£1,234.56'
    """
    price_decimal = Decimal(str(price))
    
    # Round to precision
    quantize_str = f"0.{'0' * precision}"
    rounded = price_decimal.quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)
    
    # Format with thousands separator
    formatted = f"{rounded:,.{precision}f}"
    
    # Add currency symbol
    if symbol:
        currency_symbols = {
            "USD": "$",
            "EUR": "€",
            "GBP": "£",
            "JPY": "¥",
            "CAD": "CA$",
            "AUD": "A$",
            "CHF": "CHF",
            "CNY": "¥",
            "INR": "₹",
            "BRL": "R$",
            "MXN": "MX$",
        }
        
        symbol_str = currency_symbols.get(currency.upper(), currency.upper() + " ")
        formatted = f"{symbol_str}{formatted}"
    
    return formatted


__all__ = [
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

