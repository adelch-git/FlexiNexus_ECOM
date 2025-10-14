"""
Tests for Pricing Transform.

Tests discount, margin, tax calculations and price formatting.
NO MOCKS - Real calculations only.
"""

import pytest
from decimal import Decimal

from flexinexus.packs.ecommerce.transforms.pricing import (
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


# ============================================================================
# DISCOUNT CALCULATIONS
# ============================================================================

class TestDiscountCalculations:
    """Test discount calculations."""
    
    def test_discount_amount(self):
        """Test calculating discount amount."""
        result = calculate_discount_amount(100, 80)
        assert result == Decimal("20.00")
    
    def test_discount_amount_decimal(self):
        """Test calculating discount amount with decimals."""
        result = calculate_discount_amount(49.99, 39.99)
        assert result == Decimal("10.00")
    
    def test_discount_percentage(self):
        """Test calculating discount percentage."""
        result = calculate_discount_percentage(100, 80)
        assert result == Decimal("20.00")
    
    def test_discount_percentage_50(self):
        """Test calculating 50% discount."""
        result = calculate_discount_percentage(50, 25)
        assert result == Decimal("50.00")
    
    def test_apply_discount_20_percent(self):
        """Test applying 20% discount."""
        result = apply_discount_percentage(100, 20)
        assert result == Decimal("80.00")
    
    def test_apply_discount_10_percent(self):
        """Test applying 10% discount."""
        result = apply_discount_percentage(49.99, 10)
        assert result == Decimal("44.99")
    
    def test_discount_sale_higher_raises(self):
        """Test that sale price higher than original raises ValueError."""
        with pytest.raises(ValueError, match="cannot be higher"):
            calculate_discount_amount(80, 100)
    
    def test_discount_negative_raises(self):
        """Test that negative prices raise ValueError."""
        with pytest.raises(ValueError, match="cannot be negative"):
            calculate_discount_amount(-100, 80)
    
    def test_apply_discount_invalid_percentage_raises(self):
        """Test that invalid discount percentage raises ValueError."""
        with pytest.raises(ValueError, match="must be between 0 and 100"):
            apply_discount_percentage(100, 150)


# ============================================================================
# MARGIN CALCULATIONS
# ============================================================================

class TestMarginCalculations:
    """Test margin calculations."""
    
    def test_margin_amount(self):
        """Test calculating margin amount."""
        result = calculate_margin_amount(100, 60)
        assert result == Decimal("40.00")
    
    def test_margin_amount_decimal(self):
        """Test calculating margin amount with decimals."""
        result = calculate_margin_amount(29.99, 15.00)
        assert result == Decimal("14.99")
    
    def test_margin_percentage(self):
        """Test calculating margin percentage."""
        result = calculate_margin_percentage(100, 60)
        assert result == Decimal("40.00")
    
    def test_margin_percentage_50(self):
        """Test calculating 50% margin."""
        result = calculate_margin_percentage(50, 25)
        assert result == Decimal("50.00")
    
    def test_markup_percentage(self):
        """Test calculating markup percentage."""
        result = calculate_markup_percentage(100, 60)
        assert result == Decimal("66.67")
    
    def test_markup_percentage_100(self):
        """Test calculating 100% markup."""
        result = calculate_markup_percentage(50, 25)
        assert result == Decimal("100.00")
    
    def test_margin_negative_raises(self):
        """Test that negative values raise ValueError."""
        with pytest.raises(ValueError, match="cannot be negative"):
            calculate_margin_amount(-100, 60)


# ============================================================================
# TAX CALCULATIONS
# ============================================================================

class TestTaxCalculations:
    """Test tax calculations."""
    
    def test_tax_amount_20_percent(self):
        """Test calculating 20% tax."""
        result = calculate_tax_amount(100, 20)
        assert result == Decimal("20.00")
    
    def test_tax_amount_8_5_percent(self):
        """Test calculating 8.5% tax."""
        result = calculate_tax_amount(49.99, 8.5)
        assert result == Decimal("4.25")
    
    def test_price_with_tax_20_percent(self):
        """Test calculating price with 20% tax."""
        result = calculate_price_with_tax(100, 20)
        assert result == Decimal("120.00")
    
    def test_price_with_tax_8_5_percent(self):
        """Test calculating price with 8.5% tax."""
        result = calculate_price_with_tax(49.99, 8.5)
        assert result == Decimal("54.24")
    
    def test_price_excluding_tax_20_percent(self):
        """Test calculating price excluding 20% tax."""
        result = calculate_price_excluding_tax(120, 20)
        assert result == Decimal("100.00")
    
    def test_price_excluding_tax_8_5_percent(self):
        """Test calculating price excluding 8.5% tax."""
        result = calculate_price_excluding_tax(54.24, 8.5)
        # Due to rounding, result is 49.99 instead of 50.00
        assert result == Decimal("49.99")
    
    def test_tax_roundtrip(self):
        """Test tax calculation roundtrip."""
        original = Decimal("100.00")
        with_tax = calculate_price_with_tax(original, 20)
        without_tax = calculate_price_excluding_tax(with_tax, 20)
        
        assert without_tax == original
    
    def test_tax_negative_raises(self):
        """Test that negative price raises ValueError."""
        with pytest.raises(ValueError, match="cannot be negative"):
            calculate_tax_amount(-100, 20)
    
    def test_tax_invalid_rate_raises(self):
        """Test that invalid tax rate raises ValueError."""
        with pytest.raises(ValueError, match="must be between 0 and 100"):
            calculate_tax_amount(100, 150)


# ============================================================================
# PRICE FORMATTING
# ============================================================================

class TestPriceFormatting:
    """Test price formatting."""
    
    def test_format_usd(self):
        """Test formatting USD price."""
        result = format_price(1234.56, "USD")
        assert result == "$1,234.56"
    
    def test_format_eur(self):
        """Test formatting EUR price."""
        result = format_price(1234.56, "EUR")
        assert result == "€1,234.56"
    
    def test_format_gbp(self):
        """Test formatting GBP price."""
        result = format_price(1234.56, "GBP")
        assert result == "£1,234.56"
    
    def test_format_jpy(self):
        """Test formatting JPY price."""
        result = format_price(1234, "JPY")
        assert result == "¥1,234.00"
    
    def test_format_without_symbol(self):
        """Test formatting without currency symbol."""
        result = format_price(1234.56, "USD", symbol=False)
        assert result == "1,234.56"
    
    def test_format_custom_precision(self):
        """Test formatting with custom precision."""
        result = format_price(1234.567, "USD", precision=3)
        assert "1,234.567" in result


# ============================================================================
# PRECISION TESTS
# ============================================================================

class TestPrecision:
    """Test precision handling."""
    
    def test_discount_precision_default(self):
        """Test default precision (2 decimals)."""
        result = calculate_discount_amount(100.123, 80.456)
        assert len(str(result).split('.')[-1]) == 2
    
    def test_margin_precision_default(self):
        """Test default precision (2 decimals)."""
        result = calculate_margin_amount(100.123, 60.456)
        assert len(str(result).split('.')[-1]) == 2
    
    def test_tax_precision_default(self):
        """Test default precision (2 decimals)."""
        result = calculate_tax_amount(100.123, 20)
        assert len(str(result).split('.')[-1]) == 2


# ============================================================================
# EDGE CASES
# ============================================================================

class TestEdgeCases:
    """Test edge cases."""
    
    def test_zero_discount(self):
        """Test zero discount."""
        result = calculate_discount_amount(100, 100)
        assert result == Decimal("0.00")
    
    def test_zero_margin(self):
        """Test zero margin."""
        result = calculate_margin_amount(100, 100)
        assert result == Decimal("0.00")
    
    def test_zero_tax(self):
        """Test zero tax."""
        result = calculate_tax_amount(100, 0)
        assert result == Decimal("0.00")
    
    def test_100_percent_discount(self):
        """Test 100% discount."""
        result = apply_discount_percentage(100, 100)
        assert result == Decimal("0.00")


# ============================================================================
# REAL-WORLD SCENARIOS
# ============================================================================

class TestRealWorldScenarios:
    """Test real-world e-commerce scenarios."""
    
    def test_black_friday_sale(self):
        """Test Black Friday sale calculation."""
        # Original: $99.99, Discount: 30%
        original = Decimal("99.99")
        discount_pct = Decimal("30")
        
        sale_price = apply_discount_percentage(original, discount_pct)
        discount_amount = calculate_discount_amount(original, sale_price)
        
        assert sale_price == Decimal("69.99")
        assert discount_amount == Decimal("30.00")
    
    def test_product_margin_calculation(self):
        """Test product margin calculation."""
        # Selling: $49.99, Cost: $25.00
        selling_price = Decimal("49.99")
        cost = Decimal("25.00")
        
        margin_amount = calculate_margin_amount(selling_price, cost)
        margin_pct = calculate_margin_percentage(selling_price, cost)
        
        assert margin_amount == Decimal("24.99")
        assert margin_pct == Decimal("49.99")
    
    def test_vat_calculation_eu(self):
        """Test VAT calculation (EU)."""
        # Product: €100, VAT: 20%
        price = Decimal("100.00")
        vat_rate = Decimal("20")
        
        vat_amount = calculate_tax_amount(price, vat_rate)
        price_with_vat = calculate_price_with_tax(price, vat_rate)
        
        assert vat_amount == Decimal("20.00")
        assert price_with_vat == Decimal("120.00")
    
    def test_sales_tax_us(self):
        """Test sales tax calculation (US)."""
        # Product: $49.99, Tax: 8.5%
        price = Decimal("49.99")
        tax_rate = Decimal("8.5")
        
        tax_amount = calculate_tax_amount(price, tax_rate)
        total = calculate_price_with_tax(price, tax_rate)
        
        assert tax_amount == Decimal("4.25")
        assert total == Decimal("54.24")
    
    def test_tiered_discount(self):
        """Test tiered discount calculation."""
        # Buy 1: $100, Buy 5: 10% off, Buy 10: 20% off
        unit_price = Decimal("100.00")
        
        # Buy 1
        price_1 = unit_price
        
        # Buy 5 (10% off)
        price_5 = apply_discount_percentage(unit_price, 10) * 5
        
        # Buy 10 (20% off)
        price_10 = apply_discount_percentage(unit_price, 20) * 10
        
        assert price_1 == Decimal("100.00")
        assert price_5 == Decimal("450.00")
        assert price_10 == Decimal("800.00")
    
    def test_price_comparison_display(self):
        """Test price comparison display."""
        # Original: $129.99, Sale: $99.99
        original = Decimal("129.99")
        sale = Decimal("99.99")
        
        discount_pct = calculate_discount_percentage(original, sale)
        
        original_formatted = format_price(original, "USD")
        sale_formatted = format_price(sale, "USD")
        
        assert discount_pct == Decimal("23.08")
        assert original_formatted == "$129.99"
        assert sale_formatted == "$99.99"
    
    def test_multi_currency_pricing(self):
        """Test multi-currency pricing display."""
        price = Decimal("99.99")
        
        usd = format_price(price, "USD")
        eur = format_price(price, "EUR")
        gbp = format_price(price, "GBP")
        
        assert usd == "$99.99"
        assert eur == "€99.99"
        assert gbp == "£99.99"
    
    def test_profit_margin_analysis(self):
        """Test profit margin analysis."""
        # Selling: $100, Cost: $60
        selling = Decimal("100.00")
        cost = Decimal("60.00")
        
        margin_pct = calculate_margin_percentage(selling, cost)
        markup_pct = calculate_markup_percentage(selling, cost)
        
        # Margin: (100-60)/100 = 40%
        # Markup: (100-60)/60 = 66.67%
        assert margin_pct == Decimal("40.00")
        assert markup_pct == Decimal("66.67")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])

