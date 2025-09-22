from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

import httpx

from ..config import get_settings

EBAY_OAUTH_URL = {
    "sandbox": "https://api.sandbox.ebay.com/identity/v1/oauth2/token",
    "prod": "https://api.ebay.com/identity/v1/oauth2/token",
}
EBAY_BROWSE_URL = {
    "sandbox": "https://api.sandbox.ebay.com/buy/browse/v1",
    "prod": "https://api.ebay.com/buy/browse/v1",
}


class EbayClient:
    """Minimal client around the eBay Browse API (application access)."""

    def __init__(
        self,
        *,
        env: Optional[str] = None,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ) -> None:
        settings = get_settings()
        self.env = (env or settings.ebay_env).lower()
        self.client_id = client_id or settings.ebay_client_id
        self.client_secret = client_secret or settings.ebay_client_secret
        self._token: Optional[str] = None
        self._token_exp: float = 0.0

    def _auth(self) -> str:
        if not self.client_id or not self.client_secret:
            raise RuntimeError("eBay credentials missing")
        if self._token and time.time() < self._token_exp - 60:
            return self._token

        auth = (self.client_id, self.client_secret)
        data = {
            "grant_type": "client_credentials",
            "scope": "https://api.ebay.com/oauth/api_scope",
        }
        target = EBAY_OAUTH_URL.get("prod" if self.env == "prod" else "sandbox")
        resp = httpx.post(
            target,
            auth=auth,
            data=data,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=20,
        )
        resp.raise_for_status()
        payload = resp.json()
        self._token = payload["access_token"]
        self._token_exp = time.time() + int(payload.get("expires_in", 7200))
        return self._token

    def search_items(
        self,
        q: str,
        *,
        category_id: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        token = self._auth()
        params = {"q": q, "limit": min(limit, 50), "offset": max(0, offset)}
        if category_id:
            params["category_ids"] = category_id
        base_url = EBAY_BROWSE_URL.get("prod" if self.env == "prod" else "sandbox")
        url = f"{base_url}/item_summary/search"
        resp = httpx.get(
            url,
            params=params,
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        items = data.get("itemSummaries")
        if isinstance(items, list):
            return items
        return []


__all__ = ["EbayClient"]
