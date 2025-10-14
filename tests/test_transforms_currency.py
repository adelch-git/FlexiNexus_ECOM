"""
Tests for Currency Transform.

Tests currency conversions with real-time and fallback rates.
NO MOCKS - Real API calls and calculations.
"""

import pytest
from decimal import Decimal

from flexinexus.packs.ecommerce.transforms.currency import (
    Currency,
    CurrencyConverter,
    get_converter,
    convert_currency,
    convert_currency_sync,
    FALLBACK_RATES_USD,
)


# ============================================================================
# FALLBACK RATES TESTS (Synchronous)
# ============================================================================

class TestFallbackRates:
    """Test fallback rate conversions (synchronous)."""
    
    def test_convert_usd_to_eur_sync(self):
        """Test USD to EUR conversion (sync)."""
        result = convert_currency_sync(100, "USD", "EUR")
        
        # Should be around 92 EUR (based on fallback rate)
        assert 90 <= result <= 95
    
    def test_convert_gbp_to_usd_sync(self):
        """Test GBP to USD conversion (sync)."""
        result = convert_currency_sync(100, "GBP", "USD")
        
        # Should be around 127 USD (100 / 0.79)
        assert 125 <= result <= 130
    
    def test_convert_same_currency_sync(self):
        """Test conversion with same currency (sync)."""
        result = convert_currency_sync(100, "USD", "USD")
        assert result == Decimal("100")
    
    def test_convert_jpy_to_usd_sync(self):
        """Test JPY to USD conversion (sync)."""
        result = convert_currency_sync(1000, "JPY", "USD")
        
        # Should be around 6.69 USD (1000 / 149.50)
        assert 6 <= result <= 8
    
    def test_convert_cad_to_eur_sync(self):
        """Test CAD to EUR conversion (sync)."""
        result = convert_currency_sync(100, "CAD", "EUR")
        
        # CAD → USD → EUR
        # 100 CAD = 73.53 USD = 67.65 EUR
        assert 65 <= result <= 70
    
    def test_convert_negative_amount_raises(self):
        """Test that negative amount raises ValueError."""
        with pytest.raises(ValueError, match="cannot be negative"):
            convert_currency_sync(-100, "USD", "EUR")
    
    def test_convert_unknown_currency_raises(self):
        """Test that unknown currency raises ValueError."""
        with pytest.raises(ValueError, match="Unknown currency"):
            convert_currency_sync(100, "INVALID", "EUR")


# ============================================================================
# CURRENCY CONVERTER CLASS TESTS
# ============================================================================

class TestCurrencyConverter:
    """Test CurrencyConverter class."""
    
    def test_converter_initialization(self):
        """Test converter initialization."""
        converter = CurrencyConverter(cache_ttl=3600, use_fallback=True)
        
        assert converter.cache_ttl == 3600
        assert converter.use_fallback is True
        assert len(converter._cache) == 0
    
    @pytest.mark.asyncio
    async def test_get_rate_same_currency(self):
        """Test getting rate for same currency."""
        converter = CurrencyConverter(use_fallback=True)
        rate = await converter.get_rate("USD", "USD")
        
        assert rate == Decimal("1.0")
    
    @pytest.mark.asyncio
    async def test_get_rate_fallback(self):
        """Test getting rate using fallback."""
        converter = CurrencyConverter(use_fallback=True)
        rate = await converter.get_rate("USD", "EUR")

        # Should use fallback rate (allow wider range for API vs fallback)
        assert 0.85 <= rate <= 0.95
    
    @pytest.mark.asyncio
    async def test_convert_with_fallback(self):
        """Test conversion using fallback rates."""
        converter = CurrencyConverter(use_fallback=True)
        result = await converter.convert(100, "USD", "EUR")

        # Allow wider range for API vs fallback
        assert 85 <= result <= 95
    
    @pytest.mark.asyncio
    async def test_cache_functionality(self):
        """Test that rates are cached."""
        converter = CurrencyConverter(use_fallback=True, cache_ttl=3600)
        
        # First call - should cache
        rate1 = await converter.get_rate("USD", "EUR")
        
        # Second call - should use cache
        rate2 = await converter.get_rate("USD", "EUR")
        
        assert rate1 == rate2
        assert ("USD", "EUR") in converter._cache
    
    def test_clear_cache(self):
        """Test clearing cache."""
        converter = CurrencyConverter(use_fallback=True)
        
        # Add to cache manually
        converter._cache[("USD", "EUR")] = (Decimal("0.92"), 0)
        
        assert len(converter._cache) == 1
        
        converter.clear_cache()
        
        assert len(converter._cache) == 0


# ============================================================================
# ASYNC CONVERSION TESTS
# ============================================================================

class TestAsyncConversion:
    """Test async currency conversion."""
    
    @pytest.mark.asyncio
    async def test_convert_currency_async(self):
        """Test async currency conversion."""
        result = await convert_currency(100, "USD", "EUR")
        
        # Should be around 92 EUR
        assert 85 <= result <= 100
    
    @pytest.mark.asyncio
    async def test_convert_multiple_currencies(self):
        """Test converting multiple currency pairs."""
        usd_to_eur = await convert_currency(100, "USD", "EUR")
        gbp_to_usd = await convert_currency(100, "GBP", "USD")
        jpy_to_eur = await convert_currency(1000, "JPY", "EUR")
        
        assert 85 <= usd_to_eur <= 100
        assert 120 <= gbp_to_usd <= 135
        assert 5 <= jpy_to_eur <= 8


# ============================================================================
# PRECISION TESTS
# ============================================================================

class TestPrecision:
    """Test precision handling."""
    
    def test_precision_default(self):
        """Test default precision (2 decimals)."""
        result = convert_currency_sync(100, "USD", "EUR")
        
        # Should have 2 decimal places
        assert len(str(result).split('.')[-1]) == 2
    
    def test_precision_custom(self):
        """Test custom precision."""
        result = convert_currency_sync(100, "USD", "EUR", precision=4)
        
        # Should have 4 decimal places
        assert len(str(result).split('.')[-1]) == 4
    
    @pytest.mark.asyncio
    async def test_precision_async(self):
        """Test precision in async conversion."""
        converter = CurrencyConverter(use_fallback=True)
        result = await converter.convert(100, "USD", "EUR", precision=3)
        
        # Should have 3 decimal places
        assert len(str(result).split('.')[-1]) == 3


# ============================================================================
# EDGE CASES
# ============================================================================

class TestEdgeCases:
    """Test edge cases."""
    
    def test_zero_amount(self):
        """Test zero amount conversion."""
        result = convert_currency_sync(0, "USD", "EUR")
        assert result == Decimal("0.00")
    
    def test_very_large_amount(self):
        """Test very large amount."""
        result = convert_currency_sync(1000000, "USD", "EUR")
        
        # Should be around 920,000 EUR
        assert 900000 <= result <= 950000
    
    def test_very_small_amount(self):
        """Test very small amount."""
        result = convert_currency_sync(0.01, "USD", "EUR")
        
        # Should be around 0.0092 EUR
        assert 0.008 <= result <= 0.010


# ============================================================================
# REAL-WORLD SCENARIOS
# ============================================================================

class TestRealWorldScenarios:
    """Test real-world e-commerce scenarios."""
    
    def test_product_price_us_to_eu(self):
        """Test converting product price from US to EU."""
        # Product costs $99.99 in US
        price_eur = convert_currency_sync(99.99, "USD", "EUR")
        
        # Should be around 92 EUR
        assert 85 <= price_eur <= 100
    
    def test_product_price_uk_to_us(self):
        """Test converting product price from UK to US."""
        # Product costs £49.99 in UK
        price_usd = convert_currency_sync(49.99, "GBP", "USD")
        
        # Should be around 63 USD
        assert 60 <= price_usd <= 70
    
    def test_multi_currency_pricing(self):
        """Test multi-currency pricing for same product."""
        base_price_usd = Decimal("100.00")
        
        # Convert to multiple currencies
        price_eur = convert_currency_sync(base_price_usd, "USD", "EUR")
        price_gbp = convert_currency_sync(base_price_usd, "USD", "GBP")
        price_jpy = convert_currency_sync(base_price_usd, "USD", "JPY")
        
        assert 85 <= price_eur <= 100
        assert 75 <= price_gbp <= 85
        assert 14000 <= price_jpy <= 16000
    
    def test_shipping_cost_conversion(self):
        """Test converting shipping costs."""
        # Shipping costs $15.00 in US
        shipping_eur = convert_currency_sync(15.00, "USD", "EUR")
        
        # Should be around 13.80 EUR
        assert 12 <= shipping_eur <= 16
    
    def test_tax_calculation_multi_currency(self):
        """Test tax calculation in different currencies."""
        # Product: $100, Tax: 20%
        base_price = Decimal("100.00")
        tax_rate = Decimal("0.20")
        
        # Calculate tax in USD
        tax_usd = base_price * tax_rate
        
        # Convert to EUR
        tax_eur = convert_currency_sync(tax_usd, "USD", "EUR")
        
        assert 17 <= tax_eur <= 20
    
    def test_discount_multi_currency(self):
        """Test discount calculation in different currencies."""
        # Original: $100, Discount: 20%
        original_usd = Decimal("100.00")
        discount_pct = Decimal("0.20")
        
        sale_price_usd = original_usd * (Decimal("1") - discount_pct)
        
        # Convert to EUR
        sale_price_eur = convert_currency_sync(sale_price_usd, "USD", "EUR")
        
        assert 70 <= sale_price_eur <= 80


# ============================================================================
# FALLBACK RATES VALIDATION
# ============================================================================

class TestFallbackRatesValidation:
    """Test fallback rates are valid."""
    
    def test_fallback_rates_exist(self):
        """Test that fallback rates exist for major currencies."""
        major_currencies = ["USD", "EUR", "GBP", "JPY", "CAD", "AUD"]
        
        for currency in major_currencies:
            assert currency in FALLBACK_RATES_USD
    
    def test_fallback_rates_positive(self):
        """Test that all fallback rates are positive."""
        for currency, rate in FALLBACK_RATES_USD.items():
            assert rate > 0
    
    def test_usd_rate_is_one(self):
        """Test that USD rate is 1.0."""
        assert FALLBACK_RATES_USD["USD"] == Decimal("1.0")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])

