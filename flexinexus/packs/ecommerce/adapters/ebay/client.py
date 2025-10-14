"""
Production-ready eBay API client with multi-market support.
Implements circuit breaker, retry logic, and comprehensive error handling.
"""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import httpx
from flexinexus.packs.ecommerce.observability.tracing import create_span
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)

from .markets import EbayMarket, EbayMarketManager
from ..base import AdapterError, AuthenticationError, RateLimitError, PlatformError

logger = logging.getLogger("app.adapters.ebay.client")


class CircuitBreaker:
    """Circuit breaker for eBay API calls."""

    def __init__(self, failure_threshold: int = 5, timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN

    def call(self, func, *args, **kwargs):
        """Execute function with circuit breaker protection."""
        if self.state == "OPEN":
            if self._should_attempt_reset():
                self.state = "HALF_OPEN"
            else:
                raise PlatformError("Circuit breaker is OPEN")

        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise e

    def _should_attempt_reset(self) -> bool:
        """Check if circuit breaker should attempt reset."""
        if self.last_failure_time is None:
            return True
        return datetime.now() - self.last_failure_time > timedelta(seconds=self.timeout)

    def _on_success(self):
        """Handle successful call."""
        self.failure_count = 0
        self.state = "CLOSED"

    def _on_failure(self):
        """Handle failed call."""
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"


class EbayAPIClient:
    """
    Production eBay API client with enterprise features.

    Features:
    - Multi-market support
    - Circuit breaker pattern
    - Automatic retries with exponential backoff
    - Rate limiting compliance
    - Comprehensive error handling
    - Performance monitoring
    """

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        environment: str = "prod",
        default_market: str = "US"
    ):
        self.client_id = client_id
        self.client_secret = client_secret
        self.environment = environment
        self.market_manager = EbayMarketManager(environment)
        self.default_market = self.market_manager.get_market(default_market)

        if not self.default_market:
            raise ValueError(f"Unsupported market: {default_market}")

        # Authentication tokens by market
        self._tokens: Dict[str, str] = {}
        self._token_expiry: Dict[str, float] = {}

        # Circuit breakers by market
        self._circuit_breakers: Dict[str, CircuitBreaker] = {}

        # HTTP client with optimized settings
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(30.0, connect=10.0),
            limits=httpx.Limits(max_keepalive_connections=20, max_connections=100),
            headers={
                "User-Agent": "GiftGenie-eBay/2.0",
                "Accept": "application/json",
                "Content-Type": "application/json"
            }
        )

        # Rate limiting
        self._last_request_time: Dict[str, float] = {}
        self._request_count: Dict[str, int] = {}

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self._client.aclose()

    def _get_circuit_breaker(self, market_code: str) -> CircuitBreaker:
        """Get or create circuit breaker for market."""
        if market_code not in self._circuit_breakers:
            self._circuit_breakers[market_code] = CircuitBreaker()
        return self._circuit_breakers[market_code]

    async def _rate_limit(self, market: EbayMarket) -> None:
        """Implement rate limiting for market."""
        market_code = market.marketplace_id
        current_time = time.time()

        # Reset counter every minute
        if market_code not in self._last_request_time:
            self._last_request_time[market_code] = current_time
            self._request_count[market_code] = 0

        time_diff = current_time - self._last_request_time[market_code]
        if time_diff >= 60:
            self._last_request_time[market_code] = current_time
            self._request_count[market_code] = 0

        # Check rate limit
        if self._request_count[market_code] >= market.rate_limit_per_minute:
            wait_time = 60 - time_diff
            if wait_time > 0:
                logger.warning(f"Rate limit reached for {market_code}, waiting {wait_time:.2f}s")
                await asyncio.sleep(wait_time)
                self._last_request_time[market_code] = time.time()
                self._request_count[market_code] = 0

        self._request_count[market_code] += 1

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.HTTPError, RateLimitError))
    )
    async def _authenticate(self, market: EbayMarket) -> str:
        """Authenticate with eBay API for specific market."""
        market_code = market.marketplace_id

        # Check if existing token is still valid
        if (market_code in self._tokens and
            market_code in self._token_expiry and
            time.time() < self._token_expiry[market_code] - 60):
            return self._tokens[market_code]

        try:
            auth_data = {
                "grant_type": "client_credentials",
                "scope": "https://api.ebay.com/oauth/api_scope"
            }

            with create_span(
                "adapter.ebay.auth",
                {"market": market.marketplace_id, "url": market.oauth_url},
            ) as span:
                response = await self._client.post(
                    market.oauth_url,
                    auth=(self.client_id, self.client_secret),
                    data=auth_data,
                    headers={"Content-Type": "application/x-www-form-urlencoded"}
                )
                try:
                    span.set_attribute("http.status_code", int(response.status_code))
                    # capture a few useful headers if present
                    rid = response.headers.get("X-EBAY-C-REQUEST-ID") or response.headers.get("x-request-id")
                    if rid:
                        span.set_attribute("ebay.request_id", rid)
                except Exception:
                    pass

            if response.status_code == 429:
                raise RateLimitError("Authentication rate limit exceeded")

            response.raise_for_status()
            token_data = response.json()

            access_token = token_data["access_token"]
            expires_in = token_data.get("expires_in", 7200)

            self._tokens[market_code] = access_token
            self._token_expiry[market_code] = time.time() + expires_in

            logger.info(f"Successfully authenticated with eBay {market_code}")
            return access_token

        except httpx.HTTPError as e:
            logger.error(f"eBay authentication failed for {market_code}: {e}")
            raise AuthenticationError(f"Failed to authenticate with eBay {market_code}")

    async def _make_request(
        self,
        method: str,
        url: str,
        market: EbayMarket,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Make authenticated request to eBay API."""
        circuit_breaker = self._get_circuit_breaker(market.marketplace_id)

        try:
            return await circuit_breaker.call(
                self._execute_request, method, url, market, params, data
            )
        except Exception as e:
            if isinstance(e, (httpx.HTTPError, AuthenticationError)):
                raise PlatformError(f"eBay API error: {e}") from e
            raise

    async def _execute_request(
        self,
        method: str,
        url: str,
        market: EbayMarket,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Execute HTTP request with authentication and rate limiting."""
        await self._rate_limit(market)

        # Get authentication token
        token = await self._authenticate(market)

        headers = {
            "Authorization": f"Bearer {token}",
            "X-EBAY-C-MARKETPLACE-ID": market.marketplace_id
        }

        try:
            if method.upper() == "GET":
                with create_span("adapter.ebay.http", {"method": "GET", "url": url, "market": market.marketplace_id}) as span:
                    response = await self._client.get(url, params=params, headers=headers)
                    try:
                        span.set_attribute("http.status_code", int(response.status_code))
                        # Some eBay headers (may vary by API)
                        for hk in ("X-EBAY-C-REQUEST-ID", "X-EBAY-C-APICALL-LIMITS", "X-Ratelimit-Remaining", "X-Ratelimit-Limit"):
                            val = response.headers.get(hk)
                            if val:
                                span.set_attribute(f"http.header.{hk.lower()}", val)
                    except Exception:
                        pass
            elif method.upper() == "POST":
                with create_span("adapter.ebay.http", {"method": "POST", "url": url, "market": market.marketplace_id}) as span:
                    response = await self._client.post(url, json=data, headers=headers)
                    try:
                        span.set_attribute("http.status_code", int(response.status_code))
                        for hk in ("X-EBAY-C-REQUEST-ID", "X-EBAY-C-APICALL-LIMITS", "X-Ratelimit-Remaining", "X-Ratelimit-Limit"):
                            val = response.headers.get(hk)
                            if val:
                                span.set_attribute(f"http.header.{hk.lower()}", val)
                    except Exception:
                        pass
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            if response.status_code == 429:
                try:
                    from ...metrics.prometheus import inc_adapter_failure
                    inc_adapter_failure("ebay", "429", "request")
                except Exception:
                    pass
                raise RateLimitError("API rate limit exceeded")
            elif response.status_code == 401:
                # Token might be expired, clear and retry
                market_code = market.marketplace_id
                if market_code in self._tokens:
                    del self._tokens[market_code]
                raise AuthenticationError("Authentication token expired")

            response.raise_for_status()
            return response.json()

        except httpx.HTTPError as e:
            logger.error(f"eBay API request failed: {e}")
            try:
                code = str(getattr(getattr(e, 'response', None), 'status_code', 'httpx'))
                from ...metrics.prometheus import inc_adapter_failure
                inc_adapter_failure("ebay", code, "request")
            except Exception:
                pass
            raise

    async def search_items(
        self,
        query: str,
        market: Optional[EbayMarket] = None,
        category_id: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Search for items in eBay marketplace."""
        if market is None:
            market = self.default_market

        params = {
            "q": query,
            "limit": min(limit, market.max_results_per_request),
            "offset": offset
        }

        if category_id:
            params["category_ids"] = category_id

        if filters:
            filter_parts = []
            for key, value in filters.items():
                if key == "price_range" and isinstance(value, dict):
                    min_price = value.get("min")
                    max_price = value.get("max")
                    if min_price is not None and max_price is not None:
                        filter_parts.append(f"price:[{min_price}..{max_price}]")
                    elif min_price is not None:
                        filter_parts.append(f"price:[{min_price}..]")
                    elif max_price is not None:
                        filter_parts.append(f"price:[..{max_price}]")
                elif key == "condition" and value:
                    filter_parts.append(f"conditionIds:{{{value}}}")
                elif key == "location" and value:
                    filter_parts.append(f"itemLocationCountry:{value}")

            if filter_parts:
                params["filter"] = ",".join(filter_parts)

        url = f"{market.browse_url}/item_summary/search"

        try:
            response_data = await self._make_request("GET", url, market, params)
            items = list(response_data.get("itemSummaries", []) or [])

            # Follow 'next' link up to required limit (cap pages: 5)
            next_url = response_data.get("next") or response_data.get("href")
            pages = 0
            while next_url and len(items) < limit and pages < 5:
                try:
                    nxt = await self._make_request("GET", next_url, market)
                    more = nxt.get("itemSummaries", []) or []
                    if not more:
                        break
                    items.extend(more)
                    next_url = nxt.get("next")
                    pages += 1
                except Exception:
                    break

            items = items[:limit]
            logger.info(
                f"eBay search completed: query='{query}', market={market.marketplace_id}, found={len(items)} items"
            )
            return items

        except Exception as e:
            logger.error(f"eBay search failed: {e}")
            raise

    async def get_item_details(
        self,
        item_id: str,
        market: Optional[EbayMarket] = None
    ) -> Optional[Dict[str, Any]]:
        """Get detailed item information."""
        if market is None:
            market = self.default_market

        url = f"{market.browse_url}/item/{item_id}"

        try:
            return await self._make_request("GET", url, market)
        except PlatformError:
            logger.warning(f"Failed to get item details for {item_id}")
            return None

    async def get_categories(
        self,
        market: Optional[EbayMarket] = None
    ) -> Dict[str, Any]:
        """Get category tree for marketplace."""
        if market is None:
            market = self.default_market

        url = f"{market.taxonomy_url}/category_tree/{market.marketplace_id}"

        try:
            return await self._make_request("GET", url, market)
        except Exception as e:
            logger.error(f"Failed to get categories for {market.marketplace_id}: {e}")
            return {
                "categoryTreeId": market.marketplace_id,
                "rootCategoryNode": {"category": {}, "childCategoryTreeNodes": []}
            }

    async def get_category_aspects(
        self,
        category_id: str,
        market: Optional[EbayMarket] = None
    ) -> Dict[str, Any]:
        """Get category aspects/attributes."""
        if market is None:
            market = self.default_market

        url = f"{market.taxonomy_url}/category_tree/{market.marketplace_id}/get_category_aspects"
        params = {"category_ids": category_id}

        try:
            return await self._make_request("GET", url, market, params)
        except Exception as e:
            logger.error(f"Failed to get aspects for category {category_id}: {e}")
            return {"categoryAspects": []}

    async def batch_search(
        self,
        queries: List[Dict[str, Any]],
        market: Optional[EbayMarket] = None
    ) -> List[List[Dict[str, Any]]]:
        """Perform batch search operations."""
        if market is None:
            market = self.default_market

        # eBay doesn't support true batch operations, so we'll do concurrent searches
        tasks = []
        for query_params in queries:
            task = self.search_items(market=market, **query_params)
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Convert exceptions to empty lists
        processed_results = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Batch search item failed: {result}")
                processed_results.append([])
            else:
                processed_results.append(result)

        return processed_results

    def get_health_status(self) -> Dict[str, Any]:
        """Get health status of all markets."""
        status = {}
        for market_code, circuit_breaker in self._circuit_breakers.items():
            status[market_code] = {
                "state": circuit_breaker.state,
                "failure_count": circuit_breaker.failure_count,
                "authenticated": market_code in self._tokens
            }
        return status


__all__ = ["EbayAPIClient", "CircuitBreaker"]
