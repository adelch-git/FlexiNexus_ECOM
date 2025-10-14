
from __future__ import annotations

import logging
from typing import Iterable

from ..config import Settings
from ..models.products import Product
from ..models.slots import SlotResponse
from ..services.catalog_cache import CatalogCache
from ..services.ontology import default_ontology, map_slots_to_amazon
from ..services.paapi_client import AmazonPAAPIClient

log = logging.getLogger("app.preheat")


def _concept_slot(concept: str) -> SlotResponse:
    return SlotResponse(
        relation="autre",
        interests=[concept],
        occasion="none",
        mode="gift",
    )


def preheat_concept(
    settings: Settings,
    concept: str,
    *,
    platform: str | None = None,
    limit: int | None = None,
    dry_run: bool = False,
) -> dict:
    platform = platform or settings.catalog_platform
    limit = limit or settings.preheat_top_n

    ontology = default_ontology()
    slots = _concept_slot(concept)
    mapped = map_slots_to_amazon(slots, ontology)
    keywords_inc = mapped.get("keywords_inc", []) or [concept]
    browse_nodes = mapped.get("browse_nodes", []) or None

    paapi = AmazonPAAPIClient(settings)
    products: list[Product] = paapi.search_products(
        browse_nodes=browse_nodes,
        keywords=keywords_inc,
        max_pages=settings.paapi_max_pages,
    )

    if limit:
        products = products[:limit]

    stored = 0
    if products and not dry_run:
        cache = CatalogCache(settings)
        stored = cache.store_products(
            platform=platform,
            concept=concept,
            products=products,
            category_ttl=settings.category_cache_ttl_seconds,
            product_ttl=settings.product_cache_ttl_seconds,
        )

    result = {
        "concept": concept,
        "platform": platform,
        "fetched": len(products),
        "stored": stored,
        "dry_run": dry_run,
    }

    log.info(
        "preheat_concept",
        extra={
            "concept": concept,
            "platform": platform,
            "fetched": len(products),
            "stored": stored,
            "dry_run": dry_run,
        },
    )

    return result


def preheat_many(
    settings: Settings,
    concepts: Iterable[str],
    *,
    platform: str | None = None,
    limit: int | None = None,
    dry_run: bool = False,
) -> list[dict]:
    results: list[dict] = []
    for concept in concepts:
        results.append(
            preheat_concept(
                settings,
                concept,
                platform=platform,
                limit=limit,
                dry_run=dry_run,
            )
        )
    return results


__all__ = ["preheat_concept", "preheat_many"]
