"""
eBay marketplace configuration and multi-market support.
Production-ready configuration for global eBay markets.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class EbayMarket:
    """eBay marketplace configuration."""
    site_id: int
    marketplace_id: str
    country_code: str
    currency: str
    language: str
    base_url: str
    oauth_url: str
    browse_url: str
    taxonomy_url: str
    supported_categories: List[str]
    rate_limit_per_minute: int = 5000
    max_results_per_request: int = 200


# Production eBay marketplace configurations
EBAY_MARKETS: Dict[str, EbayMarket] = {
    "US": EbayMarket(
        site_id=0,
        marketplace_id="EBAY_US",
        country_code="US",
        currency="USD",
        language="en-US",
        base_url="https://api.ebay.com",
        oauth_url="https://api.ebay.com/identity/v1/oauth2/token",
        browse_url="https://api.ebay.com/buy/browse/v1",
        taxonomy_url="https://api.ebay.com/commerce/taxonomy/v1",
        supported_categories=["all"],
        rate_limit_per_minute=5000
    ),
    "UK": EbayMarket(
        site_id=3,
        marketplace_id="EBAY_GB",
        country_code="GB",
        currency="GBP",
        language="en-GB",
        base_url="https://api.ebay.com",
        oauth_url="https://api.ebay.com/identity/v1/oauth2/token",
        browse_url="https://api.ebay.com/buy/browse/v1",
        taxonomy_url="https://api.ebay.com/commerce/taxonomy/v1",
        supported_categories=["all"]
    ),
    "DE": EbayMarket(
        site_id=77,
        marketplace_id="EBAY_DE",
        country_code="DE",
        currency="EUR",
        language="de-DE",
        base_url="https://api.ebay.com",
        oauth_url="https://api.ebay.com/identity/v1/oauth2/token",
        browse_url="https://api.ebay.com/buy/browse/v1",
        taxonomy_url="https://api.ebay.com/commerce/taxonomy/v1",
        supported_categories=["all"]
    ),
    "FR": EbayMarket(
        site_id=71,
        marketplace_id="EBAY_FR",
        country_code="FR",
        currency="EUR",
        language="fr-FR",
        base_url="https://api.ebay.com",
        oauth_url="https://api.ebay.com/identity/v1/oauth2/token",
        browse_url="https://api.ebay.com/buy/browse/v1",
        taxonomy_url="https://api.ebay.com/commerce/taxonomy/v1",
        supported_categories=["all"]
    ),
    "CA": EbayMarket(
        site_id=2,
        marketplace_id="EBAY_CA",
        country_code="CA",
        currency="CAD",
        language="en-CA",
        base_url="https://api.ebay.com",
        oauth_url="https://api.ebay.com/identity/v1/oauth2/token",
        browse_url="https://api.ebay.com/buy/browse/v1",
        taxonomy_url="https://api.ebay.com/commerce/taxonomy/v1",
        supported_categories=["all"]
    ),
    "AU": EbayMarket(
        site_id=15,
        marketplace_id="EBAY_AU",
        country_code="AU",
        currency="AUD",
        language="en-AU",
        base_url="https://api.ebay.com",
        oauth_url="https://api.ebay.com/identity/v1/oauth2/token",
        browse_url="https://api.ebay.com/buy/browse/v1",
        taxonomy_url="https://api.ebay.com/commerce/taxonomy/v1",
        supported_categories=["all"]
    ),
    "IT": EbayMarket(
        site_id=101,
        marketplace_id="EBAY_IT",
        country_code="IT",
        currency="EUR",
        language="it-IT",
        base_url="https://api.ebay.com",
        oauth_url="https://api.ebay.com/identity/v1/oauth2/token",
        browse_url="https://api.ebay.com/buy/browse/v1",
        taxonomy_url="https://api.ebay.com/commerce/taxonomy/v1",
        supported_categories=["all"]
    ),
    "ES": EbayMarket(
        site_id=186,
        marketplace_id="EBAY_ES",
        country_code="ES",
        currency="EUR",
        language="es-ES",
        base_url="https://api.ebay.com",
        oauth_url="https://api.ebay.com/identity/v1/oauth2/token",
        browse_url="https://api.ebay.com/buy/browse/v1",
        taxonomy_url="https://api.ebay.com/commerce/taxonomy/v1",
        supported_categories=["all"]
    )
}

# Sandbox URLs for development
SANDBOX_MARKETS: Dict[str, EbayMarket] = {
    market_code: EbayMarket(
        site_id=market.site_id,
        marketplace_id=market.marketplace_id,
        country_code=market.country_code,
        currency=market.currency,
        language=market.language,
        base_url="https://api.sandbox.ebay.com",
        oauth_url="https://api.sandbox.ebay.com/identity/v1/oauth2/token",
        browse_url="https://api.sandbox.ebay.com/buy/browse/v1",
        taxonomy_url="https://api.sandbox.ebay.com/commerce/taxonomy/v1",
        supported_categories=market.supported_categories,
        rate_limit_per_minute=1000  # Lower for sandbox
    )
    for market_code, market in EBAY_MARKETS.items()
}


class EbayMarketManager:
    """Manager for eBay marketplace operations."""

    def __init__(self, environment: str = "prod"):
        self.environment = environment
        self.markets = EBAY_MARKETS if environment == "prod" else SANDBOX_MARKETS

    def get_market(self, market_code: str) -> Optional[EbayMarket]:
        """Get market configuration by code."""
        return self.markets.get(market_code.upper())

    def get_default_market(self) -> EbayMarket:
        """Get default market (US)."""
        return self.markets["US"]

    def get_market_by_currency(self, currency: str) -> List[EbayMarket]:
        """Get markets that support a specific currency."""
        return [
            market for market in self.markets.values()
            if market.currency == currency.upper()
        ]

    def get_market_by_language(self, language: str) -> List[EbayMarket]:
        """Get markets that support a specific language."""
        lang_code = language.lower()
        return [
            market for market in self.markets.values()
            if market.language.lower().startswith(lang_code)
        ]

    def get_all_markets(self) -> Dict[str, EbayMarket]:
        """Get all available markets."""
        return self.markets.copy()

    def is_market_supported(self, market_code: str) -> bool:
        """Check if market is supported."""
        return market_code.upper() in self.markets

    def get_optimal_market_for_user(
        self,
        user_country: Optional[str] = None,
        user_currency: Optional[str] = None,
        user_language: Optional[str] = None
    ) -> EbayMarket:
        """
        Get optimal market for user based on preferences.

        Args:
            user_country: User's country code
            user_currency: User's preferred currency
            user_language: User's preferred language

        Returns:
            Best matching EbayMarket
        """
        # Try exact country match first
        if user_country and user_country.upper() in self.markets:
            return self.markets[user_country.upper()]

        # Try currency match
        if user_currency:
            currency_markets = self.get_market_by_currency(user_currency)
            if currency_markets:
                return currency_markets[0]

        # Try language match
        if user_language:
            language_markets = self.get_market_by_language(user_language)
            if language_markets:
                return language_markets[0]

        # Default to US market
        return self.get_default_market()


__all__ = [
    "EbayMarket",
    "EbayMarketManager",
    "EBAY_MARKETS",
    "SANDBOX_MARKETS"
]