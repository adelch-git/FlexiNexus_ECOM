from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Dict, List

import httpx

from ..config import Settings
from ..adapters.shopify import ShopifyAdapter
from ..services.catalog_cache import CatalogCache
from ..utils.normalizer import slugify
from ..models.products import Product

log = logging.getLogger("app.shopify.bulk")


SEASONAL_TAGS = {"christmas", "noel", "xmas", "gift", "bundle", "festive", "stocking", "advent"}


def _product_from_bulk(entry: Dict[str, Any], shop_domain: str, default_currency: str) -> Product | None:
    try:
        pid = entry.get("id") or entry.get("legacyResourceId") or entry.get("handle")
        if not pid:
            return None
        handle = entry.get("handle")
        url = f"https://{shop_domain}/products/{handle}" if handle and shop_domain else None
        v0 = None
        variants = entry.get("variants") or []
        if isinstance(variants, list) and variants:
            v0 = variants[0]
        price = None
        compare_at = None
        if isinstance(v0, dict):
            try:
                price = float(v0.get("price")) if v0.get("price") is not None else None
            except Exception:
                pass
            try:
                compare_at = float(v0.get("compareAtPrice") or v0.get("compare_at_price")) if (v0.get("compareAtPrice") or v0.get("compare_at_price")) is not None else None
            except Exception:
                pass
        image = None
        images = entry.get("images") or []
        if isinstance(images, list) and images:
            node0 = images[0] or {}
            image = node0.get("url") or node0.get("src")
        pt = entry.get("productType") or entry.get("product_type")
        tags = entry.get("tags") or []
        if isinstance(tags, str):
            tags = [t.strip() for t in tags.split(",") if t.strip()]
        return Product(
            asin=str(pid),
            title=entry.get("title") or "Produit",
            url=url,
            price=price,
            compare_at_price=compare_at,
            currency=entry.get("currency") or default_currency,
            image=image,
            rating=None,
            reviews_count=None,
            availability=None,
            categories=[pt] if pt else [],
            features=tags if isinstance(tags, list) else [],
            marketplace="SHOPIFY",
            brand=entry.get("vendor"),
        )
    except Exception:
        return None


async def run_shopify_bulk_sync(adapter: ShopifyAdapter, settings: Settings, *, seasonal_bias: bool = True) -> Dict[str, Any]:
    """Run a Shopify Bulk GraphQL operation to prefill the catalogue cache."""
    bulk_query = (
        """
        {
          products(first: 250) {
            edges {
              node {
                id
                title
                handle
                productType
                vendor
                tags
                variants(first: 1) { edges { node { price compareAtPrice availableForSale } } }
                images(first: 1) { edges { node { url } } }
              }
            }
          }
        }
        """
    )

    url = await adapter.graphql_client.bulk_operation(bulk_query)
    if not url:
        return {"started": True, "download": False, "stored": 0}

    stored = 0
    concepts_stored: dict[str, int] = {}
    cache = CatalogCache(settings)

    async with httpx.AsyncClient(timeout=httpx.Timeout(60.0)) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        # Bulk returns NDJSON; parse line by line
        for line in resp.text.splitlines():
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            # Bulk result format may nest under "id"/"title" directly
            entry = obj.get("node") if isinstance(obj, dict) and "node" in obj else obj
            product = _product_from_bulk(entry, f"{adapter.shop_domain}.myshopify.com", settings.default_currency)
            if not product or not product.asin:
                continue
            # Determine concepts (product_type slug + seasonal if any)
            concepts: list[str] = []
            if product.categories:
                pt = product.categories[0]
                concepts.append(slugify(pt))
            tags = set((entry.get("tags") or [])) if isinstance(entry, dict) else set()
            tag_slugs = {slugify(t) for t in tags}
            if seasonal_bias and tag_slugs.intersection(SEASONAL_TAGS):
                concepts.append("noel")
            # Store under each concept
            for concept in concepts or ["shopify"]:
                stored += cache.store_products("shopify", concept, [product])
                concepts_stored[concept] = concepts_stored.get(concept, 0) + 1

    return {"started": True, "download": True, "stored": stored, "by_concept": concepts_stored}

