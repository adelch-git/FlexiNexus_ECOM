from __future__ import annotations

import os
import time
import logging
from typing import Any, Dict, List, Optional, Set

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from ..config import get_settings

logger = logging.getLogger("app.ebay_client")

EBAY_OAUTH_URL = {
    "sandbox": "https://api.sandbox.ebay.com/identity/v1/oauth2/token",
    "prod": "https://api.ebay.com/identity/v1/oauth2/token",
}
EBAY_BROWSE_URL = {
    "sandbox": "https://api.sandbox.ebay.com/buy/browse/v1",
    "prod": "https://api.ebay.com/buy/browse/v1",
}
EBAY_TAXONOMY_URL = {
    "sandbox": "https://api.sandbox.ebay.com/commerce/taxonomy/v1",
    "prod": "https://api.ebay.com/commerce/taxonomy/v1",
}
EBAY_METADATA_URL = {
    "sandbox": "https://api.sandbox.ebay.com/buy/marketplace_insights/v1_beta",
    "prod": "https://api.ebay.com/buy/marketplace_insights/v1_beta",
}


class EbayClient:
    """Enhanced eBay client for Browse API, Taxonomy API, and marketplace insights."""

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
        self._categories_cache: Optional[Dict[str, Any]] = None
        self._aspects_cache: Dict[str, Dict[str, Any]] = {}
        self.default_marketplace = "EBAY_US"  # Changed to US for better API support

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

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def search_items(
        self,
        q: Optional[str],
        *,
        category_id: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
        price_min: Optional[float] = None,
        price_max: Optional[float] = None,
        condition: Optional[str] = None,
        location: Optional[str] = None,
        sort: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Enhanced search with advanced filters."""
        token = self._auth()
        params: Dict[str, Any] = {"limit": min(limit, 50), "offset": max(0, offset)}

        # eBay Browse API rejects q="*". When category_id is provided, q is optional.
        if q and q.strip() and q.strip() != "*":
            params["q"] = q

        if category_id:
            params["category_ids"] = category_id
        if price_min is not None:
            params["filter"] = params.get("filter", "") + f"price:[{price_min}..]"
        if price_max is not None:
            if "price:" in params.get("filter", ""):
                params["filter"] = params["filter"].replace("]]", f"..{price_max}]")
            else:
                params["filter"] = params.get("filter", "") + f"price:[..{price_max}]"
        if condition:
            params["filter"] = params.get("filter", "") + f",conditionIds:{{{condition}}}"
        if location:
            params["filter"] = params.get("filter", "") + f",itemLocationCountry:{location}"
        if sort:
            params["sort"] = sort

        base_url = EBAY_BROWSE_URL.get("prod" if self.env == "prod" else "sandbox")
        url = f"{base_url}/item_summary/search"

        try:
            resp = httpx.get(
                url,
                params=params,
                headers={"Authorization": f"Bearer {token}"},
                timeout=30,
            )
            resp.raise_for_status()
            data = resp.json()
            items = data.get("itemSummaries", [])

            logger.info(f"eBay search: q='{q}', category={category_id}, found {len(items)} items")
            return items if isinstance(items, list) else []

        except httpx.HTTPError as e:
            logger.error(f"eBay search failed: {e}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def get_item_details(self, item_id: str) -> Optional[Dict[str, Any]]:
        """Get complete item details including aspects and specifications."""
        token = self._auth()
        base_url = EBAY_BROWSE_URL.get("prod" if self.env == "prod" else "sandbox")
        url = f"{base_url}/item/{item_id}"

        try:
            resp = httpx.get(
                url,
                headers={"Authorization": f"Bearer {token}"},
                timeout=30,
            )
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPError as e:
            logger.warning(f"Failed to get item details for {item_id}: {e}")
            return None

    @retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=2, max=8))
    def get_categories(self, marketplace_id: Optional[str] = None) -> Dict[str, Any]:
        """Get complete category taxonomy from eBay via default tree id."""
        if self._categories_cache:
            return self._categories_cache

        if marketplace_id is None:
            marketplace_id = self.default_marketplace

        token = self._auth()
        base_url = EBAY_TAXONOMY_URL.get("prod" if self.env == "prod" else "sandbox")

        # Resolve default category tree id for marketplace
        try:
            resp_id = httpx.get(
                f"{base_url}/get_default_category_tree_id",
                params={"marketplace_id": marketplace_id},
                headers={"Authorization": f"Bearer {token}"},
                timeout=20,
            )
            resp_id.raise_for_status()
            tree_id = resp_id.json().get("categoryTreeId")
        except httpx.HTTPError as e:
            logger.error(f"Failed to resolve default category tree id for {marketplace_id}: {e}")
            tree_id = None

        if not tree_id:
            return {
                "categoryTreeId": marketplace_id,
                "rootCategoryNode": {"category": {}, "childCategoryTreeNodes": []},
            }

        url = f"{base_url}/category_tree/{tree_id}"
        try:
            resp = httpx.get(
                url,
                headers={"Authorization": f"Bearer {token}"},
                timeout=45,
            )
            resp.raise_for_status()
            data = resp.json()
            self._categories_cache = data
            logger.info(f"Retrieved eBay category tree for {marketplace_id} (tree {tree_id})")
            return data
        except httpx.HTTPError as e:
            logger.error(f"Failed to get categories: {e}")
            return {"categoryTreeId": tree_id, "rootCategoryNode": {"category": {}, "childCategoryTreeNodes": []}}

    @retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=2, max=8))
    def get_category_aspects(self, category_id: str) -> Dict[str, Any]:
        """Get category-specific aspects/attributes from eBay."""
        if category_id in self._aspects_cache:
            return self._aspects_cache[category_id]

        token = self._auth()
        base_url = EBAY_TAXONOMY_URL.get("prod" if self.env == "prod" else "sandbox")

        # Resolve default category tree id
        try:
            resp_id = httpx.get(
                f"{base_url}/get_default_category_tree_id",
                params={"marketplace_id": self.default_marketplace},
                headers={"Authorization": f"Bearer {token}"},
                timeout=20,
            )
            resp_id.raise_for_status()
            tree_id = resp_id.json().get("categoryTreeId")
        except httpx.HTTPError as e:
            logger.warning(f"Failed to resolve tree id for aspects: {e}")
            tree_id = None

        if not tree_id:
            return {"categoryAspects": []}

        url = f"{base_url}/category_tree/{tree_id}/get_category_aspects"

        try:
            resp = httpx.get(
                url,
                params={"category_ids": category_id},
                headers={"Authorization": f"Bearer {token}"},
                timeout=30,
            )
            resp.raise_for_status()
            data = resp.json()
            self._aspects_cache[category_id] = data
            logger.debug(f"Retrieved aspects for category {category_id}")
            return data
        except httpx.HTTPError as e:
            logger.warning(f"Failed to get aspects for category {category_id}: {e}")
            return {"categoryAspects": []}

    def extract_category_hierarchy(self) -> List[Dict[str, Any]]:
        """Extract flattened category hierarchy with metadata."""
        categories_data = self.get_categories()
        hierarchy = []

        def traverse_node(node: Dict[str, Any], level: int = 0, parent_path: str = "") -> None:
            if "category" not in node:
                return

            category = node["category"]
            category_id = category.get("categoryId")
            category_name = category.get("categoryName", "")

            if category_id:
                path = f"{parent_path}/{category_name}" if parent_path else category_name
                hierarchy.append({
                    "categoryId": category_id,
                    "categoryName": category_name,
                    "level": level,
                    "path": path,
                    "leaf": node.get("leafCategoryTreeNode", False)
                })

                # Traverse children
                for child in node.get("childCategoryTreeNodes", []):
                    traverse_node(child, level + 1, path)

        root_node = categories_data.get("rootCategoryNode", {})
        if "childCategoryTreeNodes" in root_node:
            for child in root_node["childCategoryTreeNodes"]:
                traverse_node(child, 0)

        logger.info(f"Extracted {len(hierarchy)} categories from eBay taxonomy")
        return hierarchy

    def get_popular_categories_with_items(self, min_items: int = 100) -> List[Dict[str, Any]]:
        """Get categories with significant item counts for ontology generation.

        Fast-mode controls via environment variables (optional):
        - EBAY_MAX_CATEGORY_CHECKS: cap on number of leaf categories to probe
        - EBAY_MAX_ACTIVE_CATEGORIES: stop after this many active categories found
        - EBAY_POPCAT_TIME_BUDGET: time budget in seconds for probing
        """
        hierarchy = self.extract_category_hierarchy()
        popular_categories: List[Dict[str, Any]] = []

        # Fast mode parameters (0 disables the guard)
        max_checks = 0
        max_active = 0
        time_budget = 0.0
        try:
            max_checks = int(os.getenv("EBAY_MAX_CATEGORY_CHECKS", "0") or "0")
        except Exception:
            max_checks = 0
        try:
            max_active = int(os.getenv("EBAY_MAX_ACTIVE_CATEGORIES", "0") or "0")
        except Exception:
            max_active = 0
        try:
            time_budget = float(os.getenv("EBAY_POPCAT_TIME_BUDGET", "0") or "0")
        except Exception:
            time_budget = 0.0

        if max_checks or max_active or time_budget:
            logger.info(
                "popular_categories.fast_mode enabled checks=%s active=%s budget_s=%s",
                max_checks or "-",
                max_active or "-",
                time_budget or "-",
            )

        start_ts = time.perf_counter()
        checks = 0
        # Focus on leaf categories at reasonable depth levels (2-4)
        for idx, cat in enumerate(hierarchy):
            if max_checks and checks >= max_checks:
                break
            if max_active and len(popular_categories) >= max_active:
                break
            if time_budget and (time.perf_counter() - start_ts) >= time_budget:
                break
            if not (cat.get("leaf") and 2 <= cat.get("level", 0) <= 4):
                continue
            try:
                # Probe category with a minimal search (q omitted, category-only)
                test_results = self.search_items(
                    q=None,
                    category_id=cat.get("categoryId"),
                    limit=1,
                )
                checks += 1
                if test_results:  # category considered active
                    popular_categories.append({
                        **cat,
                        "estimated_active": True,
                    })
            except Exception:
                checks += 1
                continue  # Skip categories that fail search

        logger.info(
            "Found %d active leaf categories (probed=%d, total_hierarchy=%d)",
            len(popular_categories),
            checks,
            len(hierarchy),
        )
        return popular_categories[:50]  # Limit to top 50 for processing

    def analyze_category_attributes(self, category_id: str, sample_size: int = 20) -> Dict[str, Any]:
        """Analyze common attributes and patterns in a category."""
        try:
            # Get sample items from category
            items = self.search_items(q="*", category_id=category_id, limit=sample_size)

            # Get category aspects
            aspects_data = self.get_category_aspects(category_id)

            # Analyze item attributes
            attribute_frequency: Dict[str, int] = {}
            value_patterns: Dict[str, Set[str]] = {}

            for item in items:
                # Analyze item specifications if available
                if "localizedAspects" in item:
                    for aspect in item["localizedAspects"]:
                        name = aspect.get("name", "")
                        value = aspect.get("value", "")

                        if name:
                            attribute_frequency[name] = attribute_frequency.get(name, 0) + 1
                            if name not in value_patterns:
                                value_patterns[name] = set()
                            if value:
                                value_patterns[name].add(value)

            return {
                "category_id": category_id,
                "sample_size": len(items),
                "common_attributes": dict(sorted(attribute_frequency.items(), key=lambda x: x[1], reverse=True)),
                "value_patterns": {k: list(v)[:10] for k, v in value_patterns.items()},  # Top 10 values
                "category_aspects": aspects_data
            }
        except Exception as e:
            logger.error(f"Failed to analyze category {category_id}: {e}")
            return {"category_id": category_id, "error": str(e)}


__all__ = ["EbayClient"]
