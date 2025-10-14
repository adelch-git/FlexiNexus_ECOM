"""
EbayItemClient - Real eBay Browse API client for item details.

Production-grade client with OAuth app token, retries, and circuit breaker.
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from time import monotonic
from typing import Any, Dict, Optional

import httpx

from .config import get_ebay_inventory_config
from .oauth import OAuthClient, OAuthConfig
# Local no-op metrics incrementer; wired into real metrics later
def _inc(_name: str, _value: int = 1) -> None:
    return

logger = logging.getLogger(__name__)


@dataclass
class _CircuitBreaker:
    failures: int = 0
    opened_at: float = 0.0
    threshold: int = 5
    reset_timeout_sec: int = 60

    def allow(self) -> bool:
        if self.failures < self.threshold:
            return True
        # open state
        if monotonic() - self.opened_at > self.reset_timeout_sec:
            # half-open: allow one attempt
            return True
        return False

    def record_success(self) -> None:
        self.failures = 0
        self.opened_at = 0.0

    def record_failure(self) -> None:
        self.failures += 1
        if self.failures >= self.threshold:
            self.opened_at = monotonic()


class EbayItemClient:
    """Client for eBay Browse API: GET /buy/browse/v1/item/{item_id}."""

    def __init__(self, *, timeout: float = 10.0) -> None:
        self._config = get_ebay_inventory_config()
        self._oauth = OAuthClient(
            OAuthConfig(
                client_id=self._config.ebay_client_id,
                client_secret=self._config.ebay_client_secret,
                redirect_uri=self._config.ebay_redirect_uri,
                scopes=self._config.ebay_scopes,
                environment=self._config.ebay_environment,
            )
        )
        self._timeout = timeout
        self._breaker = _CircuitBreaker()
        self._base_url = (
            f"{self._config.ebay_api_base_url}/buy/browse/v1"
        )

    async def _get_app_token(self) -> str:
        token = await self._oauth.get_application_token()
        return token.access_token

    async def get_item_by_id(self, item_id: str) -> Dict[str, Any]:
        """
        Fetch an item by ID using eBay Browse API.

        Raises httpx.HTTPStatusError on non-404 errors; returns structured 404 case.
        """
        if not item_id:
            raise ValueError("item_id is required")

        if not self._breaker.allow():
            _inc("ebay_item_client_breaker_open", 1)
            raise RuntimeError("EbayItemClient circuit breaker is open")

        backoffs = [0.5, 1.0, 2.0]
        last_exc: Optional[Exception] = None

        for attempt, backoff in enumerate([0.0] + backoffs, start=1):
            if backoff:
                await asyncio.sleep(backoff)

            try:
                access_token = await self._get_app_token()
                headers = {
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "application/json",
                }
                url = f"{self._base_url}/item/{item_id}"

                async with httpx.AsyncClient(timeout=self._timeout) as client:
                    resp = await client.get(url, headers=headers)
                if resp.status_code == 404 or resp.status_code == 410:
                    self._breaker.record_success()
                    _inc("ebay_item_client_http_404", 1)
                    return {
                        "item_id": item_id,
                        "not_found": True,
                        "status_code": resp.status_code,
                        "raw": resp.json() if resp.headers.get("content-type", "").startswith("application/json") else resp.text,
                    }

                resp.raise_for_status()
                data = resp.json()

                # Map eBay response to our DTO keys used elsewhere in the wrapper
                price_info = (data.get("price") or {})
                item = {
                    "item_id": data.get("itemId", item_id),
                    "title": data.get("title"),
                    "price": float(price_info.get("value") or 0.0),
                    "currency": price_info.get("currency") or "USD",
                    "category": (data.get("categoryPath") or "").split("|")[-1] if data.get("categoryPath") else None,
                    "brand": (data.get("brand") or None),
                    "identifiers": {
                        "upc": (data.get("gtin") or None),
                        "mpn": (data.get("mpn") or None),
                        "ean": None,
                        "isbn": None,
                    },
                    "description": data.get("shortDescription") or data.get("description") or None,
                    "condition": data.get("condition") or "UNKNOWN",
                    "quantity": int(data.get("estimatedAvailabilities", [{}])[0].get("availabilityThreshold", 0) or 0),
                    "image_url": (data.get("image", {}) or {}).get("imageUrl"),
                    "image_urls": [img.get("imageUrl") for img in (data.get("additionalImages") or []) if img.get("imageUrl")],
                }
                self._breaker.record_success()
                _inc("ebay_item_client_http_200", 1)
                return item

            except httpx.HTTPStatusError as e:
                last_exc = e
                code = e.response.status_code if e.response is not None else -1
                if code in (429, 500, 502, 503, 504):
                    _inc("ebay_item_client_http_retryable", 1)
                    self._breaker.record_failure()
                    logger.warning(
                        "Retryable eBay error (attempt %s, code %s): %s", attempt, code, str(e)
                    )
                    continue
                _inc("ebay_item_client_http_error", 1)
                self._breaker.record_failure()
                logger.error("Non-retryable eBay error (code %s): %s", code, str(e))
                raise
            except (httpx.ConnectError, httpx.ReadTimeout, httpx.NetworkError) as e:  # type: ignore[attr-defined]
                last_exc = e
                _inc("ebay_item_client_transport_error", 1)
                self._breaker.record_failure()
                logger.warning("Transport error (attempt %s): %s", attempt, str(e))
                continue
            except Exception as e:
                last_exc = e
                _inc("ebay_item_client_unexpected_error", 1)
                self._breaker.record_failure()
                logger.exception("Unexpected error in EbayItemClient: %s", e)
                break

        # Exhausted retries
        assert last_exc is not None
        raise last_exc

