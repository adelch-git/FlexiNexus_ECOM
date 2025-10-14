"""
Production Amazon PA-API 5.0 client with signature v4 authentication.
Fully compliant with Amazon's latest requirements.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import logging
import time
import urllib.parse
from datetime import datetime
from typing import Any, Dict, List, Optional
import httpx
import json
from flexinexus.packs.ecommerce.observability.tracing import create_span

logger = logging.getLogger("app.adapters.amazon.paapi5")


class PAAPI5Error(Exception):
    """PA-API 5.0 specific error."""
    pass


class PAAPI5RateLimitError(PAAPI5Error):
    """PA-API rate limit exceeded."""
    pass


class PAAPI5AuthenticationError(PAAPI5Error):
    """PA-API authentication failed."""
    pass


class PAAPI5Client:
    """
    Production Amazon Product Advertising API 5.0 client.

    Features:
    - AWS Signature Version 4 authentication
    - Automatic request throttling
    - Comprehensive error handling
    - Support for all PA-API 5.0 operations
    - Production-ready with no mocks
    """

    def __init__(
        self,
        access_key: str,
        secret_key: str,
        partner_tag: str,
        partner_type: str = "Associates",
        marketplace: str = "www.amazon.com",
        region: str = "us-east-1"
    ):
        self.access_key = access_key
        self.secret_key = secret_key
        self.partner_tag = partner_tag
        self.partner_type = partner_type
        self.marketplace = marketplace
        self.region = region

        # Service and endpoint configuration
        self.service = "ProductAdvertisingAPI"
        self.host = "webservices.amazon.com"
        self.endpoint = f"https://{self.host}/paapi5"

        # Configure marketplace-specific settings
        self.marketplace_config = self._get_marketplace_config(marketplace)

        # HTTP client
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(30.0),
            limits=httpx.Limits(max_keepalive_connections=5, max_connections=20)
        )

        # Rate limiting
        self._last_request_time = 0
        self._request_count = 0
        self._request_window_start = time.time()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()

    def _get_marketplace_config(self, marketplace: str) -> Dict[str, str]:
        """Get marketplace-specific configuration."""
        configs = {
            "www.amazon.com": {"region": "us-east-1", "country": "US"},
            "www.amazon.co.uk": {"region": "eu-west-1", "country": "UK"},
            "www.amazon.de": {"region": "eu-west-1", "country": "DE"},
            "www.amazon.fr": {"region": "eu-west-1", "country": "FR"},
            "www.amazon.it": {"region": "eu-west-1", "country": "IT"},
            "www.amazon.es": {"region": "eu-west-1", "country": "ES"},
            "www.amazon.ca": {"region": "us-east-1", "country": "CA"},
            "www.amazon.co.jp": {"region": "us-west-2", "country": "JP"},
            "www.amazon.com.au": {"region": "us-west-2", "country": "AU"},
            "www.amazon.in": {"region": "eu-west-1", "country": "IN"},
            "www.amazon.com.br": {"region": "us-east-1", "country": "BR"},
            "www.amazon.com.mx": {"region": "us-east-1", "country": "MX"}
        }

        config = configs.get(marketplace, configs["www.amazon.com"])
        self.region = config["region"]
        return config

    async def _rate_limit(self) -> None:
        """Implement rate limiting according to PA-API guidelines."""
        current_time = time.time()

        # Reset request count every second
        if current_time - self._request_window_start >= 1.0:
            self._request_count = 0
            self._request_window_start = current_time

        # Limit to 1 request per second for Associates
        if self._request_count >= 1:
            wait_time = 1.0 - (current_time - self._request_window_start)
            if wait_time > 0:
                logger.debug(f"Rate limiting: waiting {wait_time:.2f}s")
                await asyncio.sleep(wait_time)
                self._request_count = 0
                self._request_window_start = time.time()

        self._request_count += 1

    def _create_signature(
        self,
        method: str,
        uri: str,
        query_string: str,
        headers: Dict[str, str],
        payload: str,
        timestamp: str
    ) -> str:
        """Create AWS Signature Version 4."""
        # Step 1: Create canonical request
        canonical_headers = []
        signed_headers = []

        for key in sorted(headers.keys()):
            canonical_headers.append(f"{key.lower()}:{headers[key].strip()}")
            signed_headers.append(key.lower())

        canonical_headers_str = "\n".join(canonical_headers)
        signed_headers_str = ";".join(signed_headers)

        # Hash the payload
        payload_hash = hashlib.sha256(payload.encode('utf-8')).hexdigest()

        canonical_request = "\n".join([
            method,
            uri,
            query_string,
            canonical_headers_str,
            "",
            signed_headers_str,
            payload_hash
        ])

        # Step 2: Create string to sign
        algorithm = "AWS4-HMAC-SHA256"
        credential_scope = f"{timestamp[:8]}/{self.region}/{self.service}/aws4_request"
        string_to_sign = "\n".join([
            algorithm,
            timestamp,
            credential_scope,
            hashlib.sha256(canonical_request.encode('utf-8')).hexdigest()
        ])

        # Step 3: Calculate signature
        def sign(key: bytes, msg: str) -> bytes:
            return hmac.new(key, msg.encode('utf-8'), hashlib.sha256).digest()

        k_date = sign(f"AWS4{self.secret_key}".encode('utf-8'), timestamp[:8])
        k_region = sign(k_date, self.region)
        k_service = sign(k_region, self.service)
        k_signing = sign(k_service, "aws4_request")

        signature = hmac.new(k_signing, string_to_sign.encode('utf-8'), hashlib.sha256).hexdigest()

        return signature

    async def _make_request(self, operation: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Make authenticated request to PA-API 5.0."""
        await self._rate_limit()

        # Prepare request
        method = "POST"
        uri = "/paapi5/" + operation.lower()
        query_string = ""

        # Create timestamp
        timestamp = datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')

        # Prepare payload
        request_payload = {
            "PartnerTag": self.partner_tag,
            "PartnerType": self.partner_type,
            "Marketplace": self.marketplace,
            **payload
        }

        payload_json = json.dumps(request_payload, separators=(',', ':'))

        # Create headers
        headers = {
            "Content-Type": "application/json; charset=utf-8",
            "Host": self.host,
            "X-Amz-Date": timestamp,
            "X-Amz-Target": f"com.amazon.paapi5.v1.ProductAdvertisingAPIv1.{operation}"
        }

        # Create signature
        signature = self._create_signature(
            method, uri, query_string, headers, payload_json, timestamp
        )

        # Add authorization header
        credential = f"{self.access_key}/{timestamp[:8]}/{self.region}/{self.service}/aws4_request"
        signed_headers = ";".join(sorted(headers.keys(), key=str.lower))
        auth_header = (
            f"AWS4-HMAC-SHA256 Credential={credential}, "
            f"SignedHeaders={signed_headers}, Signature={signature}"
        )
        headers["Authorization"] = auth_header

        # Make request
        url = f"{self.endpoint}/{operation.lower()}"

        try:
            with create_span(
                "adapter.amazon.paapi.http",
                {"operation": operation, "host": self.host, "marketplace": self.marketplace},
            ) as span:
                response = await self.client.post(
                    url,
                    content=payload_json,
                    headers=headers
                )
                try:
                    span.set_attribute("http.status_code", int(response.status_code))
                    for hk in ("x-amzn-RateLimit-Limit", "x-amzn-RequestId"):
                        val = response.headers.get(hk)
                        if val:
                            span.set_attribute(f"http.header.{hk.lower()}", val)
                except Exception:
                    pass

            # Handle response
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 429:
                raise PAAPI5RateLimitError("PA-API rate limit exceeded")
            elif response.status_code in [401, 403]:
                error_detail = response.text
                raise PAAPI5AuthenticationError(f"Authentication failed: {error_detail}")
            else:
                error_detail = response.text
                raise PAAPI5Error(f"PA-API request failed ({response.status_code}): {error_detail}")

        except httpx.RequestError as e:
            raise PAAPI5Error(f"Request failed: {e}")

    async def search_items(
        self,
        keywords: Optional[str] = None,
        search_index: str = "All",
        browse_node_id: Optional[str] = None,
        brand: Optional[str] = None,
        condition: str = "New",
        delivery_flags: Optional[List[str]] = None,
        item_count: int = 10,
        item_page: int = 1,
        max_price: Optional[int] = None,
        min_price: Optional[int] = None,
        min_reviews_rating: Optional[int] = None,
        min_saving_percent: Optional[int] = None,
        sort_by: Optional[str] = None,
        title: Optional[str] = None,
        resources: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Search for items using PA-API 5.0 SearchItems operation.

        Args:
            keywords: Search keywords
            search_index: Product category to search in
            browse_node_id: Browse node ID to search within
            brand: Brand to filter by
            condition: Item condition (New, Used, Collectible, Refurbished)
            delivery_flags: Delivery options (AmazonGlobal, FreeShipping, FulfilledByAmazon, Prime)
            item_count: Number of items to return (1-10)
            item_page: Page number (1-10)
            max_price: Maximum price in cents
            min_price: Minimum price in cents
            min_reviews_rating: Minimum review rating (1-5)
            min_saving_percent: Minimum discount percentage
            sort_by: Sort order
            title: Search by title
            resources: Additional resources to include

        Returns:
            Search results from PA-API
        """
        if not keywords and not title and not browse_node_id:
            raise ValueError("Must provide keywords, title, or browse_node_id")

        payload = {
            "ItemCount": min(max(item_count, 1), 10),
            "ItemPage": min(max(item_page, 1), 10),
            "Resources": resources or [
                "Images.Primary.Medium",
                "ItemInfo.Title",
                "ItemInfo.Features",
                "ItemInfo.ProductInfo",
                "Offers.Listings.Price",
                "Offers.Listings.Availability.Message",
                "ParentASIN"
            ]
        }

        if keywords:
            payload["Keywords"] = keywords

        if title:
            payload["Title"] = title

        if search_index != "All":
            payload["SearchIndex"] = search_index

        if browse_node_id:
            payload["BrowseNodeId"] = browse_node_id

        if brand:
            payload["Brand"] = brand

        if condition != "New":
            payload["Condition"] = condition

        if delivery_flags:
            payload["DeliveryFlags"] = delivery_flags

        if max_price is not None:
            payload["MaxPrice"] = max_price

        if min_price is not None:
            payload["MinPrice"] = min_price

        if min_reviews_rating is not None:
            payload["MinReviewsRating"] = min_reviews_rating

        if min_saving_percent is not None:
            payload["MinSavingPercent"] = min_saving_percent

        if sort_by:
            payload["SortBy"] = sort_by

        return await self._make_request("SearchItems", payload)

    async def get_items(
        self,
        item_ids: List[str],
        resources: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Get detailed information for specific items.

        Args:
            item_ids: List of ASINs (up to 10)
            resources: Additional resources to include

        Returns:
            Item details from PA-API
        """
        if not item_ids:
            raise ValueError("Must provide at least one item ID")

        if len(item_ids) > 10:
            raise ValueError("Cannot request more than 10 items at once")

        payload = {
            "ItemIds": item_ids,
            "Resources": resources or [
                "Images.Primary.Large",
                "Images.Variants.Large",
                "ItemInfo.Title",
                "ItemInfo.Features",
                "ItemInfo.ProductInfo",
                "ItemInfo.TechnicalInfo",
                "ItemInfo.ManufactureInfo",
                "Offers.Listings.Price",
                "Offers.Listings.ProgramEligibility.IsPrimeExclusive",
                "Offers.Listings.ProgramEligibility.IsPrimePantry",
                "Offers.Listings.Promotions",
                "Offers.Listings.Availability.Message",
                "Offers.Listings.Condition",
                "Offers.Listings.DeliveryInfo.IsAmazonFulfilled",
                "Offers.Listings.DeliveryInfo.IsFreeShippingEligible",
                "Offers.Listings.DeliveryInfo.IsPrimePantry",
                "Offers.Listings.MerchantInfo",
                "ParentASIN",
                "RentalOffers.Listings.Availability.Message",
                "RentalOffers.Listings.BasePrice",
                "RentalOffers.Listings.Condition",
                "RentalOffers.Listings.DeliveryInfo.IsAmazonFulfilled",
                "RentalOffers.Listings.MerchantInfo"
            ]
        }

        return await self._make_request("GetItems", payload)

    async def get_variations(
        self,
        asin: str,
        resources: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Get product variations for a parent ASIN.

        Args:
            asin: Parent ASIN
            resources: Additional resources to include

        Returns:
            Variations from PA-API
        """
        payload = {
            "ASIN": asin,
            "Resources": resources or [
                "Images.Primary.Medium",
                "ItemInfo.Title",
                "Offers.Listings.Price",
                "VariationSummary.Price.HighestPrice",
                "VariationSummary.Price.LowestPrice",
                "VariationSummary.VariationDimension"
            ]
        }

        return await self._make_request("GetVariations", payload)

    async def get_browse_nodes(
        self,
        browse_node_ids: List[str],
        resources: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Get browse node information.

        Args:
            browse_node_ids: List of browse node IDs (up to 10)
            resources: Additional resources to include

        Returns:
            Browse node information from PA-API
        """
        if not browse_node_ids:
            raise ValueError("Must provide at least one browse node ID")

        if len(browse_node_ids) > 10:
            raise ValueError("Cannot request more than 10 browse nodes at once")

        payload = {
            "BrowseNodeIds": browse_node_ids,
            "Resources": resources or [
                "BrowseNodes.Ancestor",
                "BrowseNodes.Children"
            ]
        }

        return await self._make_request("GetBrowseNodes", payload)

    def get_search_indices(self) -> List[str]:
        """Get available search indices for the marketplace."""
        # Common search indices across marketplaces
        common_indices = [
            "All", "AmazonVideo", "Apparel", "Appliances", "ArtsAndCrafts",
            "Automotive", "Baby", "Beauty", "Books", "CDs", "Collectibles",
            "Computers", "DigitalMusic", "Electronics", "EverythingElse",
            "Fashion", "GiftCards", "GroceryAndGourmetFood", "Handmade",
            "HealthAndPersonalCare", "HomeAndGarden", "HomeAndKitchen",
            "Industrial", "Jewelry", "KindleStore", "Kitchen", "LawnAndGarden",
            "Luggage", "Magazines", "Movies", "Music", "MusicalInstruments",
            "OfficeProducts", "PetSupplies", "Photo", "Shoes", "Software",
            "SportsAndOutdoors", "ToolsAndHomeImprovement", "Toys", "VHS",
            "Video", "VideoGames", "Watches"
        ]

        # Add marketplace-specific indices
        marketplace_specific = {
            "www.amazon.com": ["PCHardware", "Wireless"],
            "www.amazon.co.uk": ["DVD"],
            "www.amazon.de": ["ForeignBooks"],
            "www.amazon.fr": ["ForeignBooks"],
            "www.amazon.it": ["ForeignBooks"],
            "www.amazon.es": ["ForeignBooks"],
            "www.amazon.ca": ["PCHardware"],
            "www.amazon.co.jp": ["Hobbies", "Classical"],
            "www.amazon.com.au": [],
            "www.amazon.in": ["LocalServices"],
            "www.amazon.com.br": [],
            "www.amazon.com.mx": []
        }

        specific_indices = marketplace_specific.get(self.marketplace, [])
        return sorted(common_indices + specific_indices)

    def validate_configuration(self) -> Dict[str, Any]:
        """Validate PA-API configuration."""
        validation = {
            "valid": True,
            "errors": [],
            "warnings": [],
            "configuration": {
                "marketplace": self.marketplace,
                "region": self.region,
                "partner_type": self.partner_type,
                "search_indices_available": len(self.get_search_indices())
            }
        }

        # Check required fields
        if not self.access_key:
            validation["errors"].append("Access key is required")
            validation["valid"] = False

        if not self.secret_key:
            validation["errors"].append("Secret key is required")
            validation["valid"] = False

        if not self.partner_tag:
            validation["errors"].append("Partner tag (Associate ID) is required")
            validation["valid"] = False

        # Check marketplace
        if self.marketplace not in self.marketplace_config:
            validation["warnings"].append(f"Unusual marketplace: {self.marketplace}")

        return validation


__all__ = [
    "PAAPI5Client",
    "PAAPI5Error",
    "PAAPI5RateLimitError",
    "PAAPI5AuthenticationError"
]
