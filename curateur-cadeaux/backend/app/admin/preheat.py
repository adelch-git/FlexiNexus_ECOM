from __future__ import annotations

from typing import List, Optional

from ..config import get_settings
from ..services.ebay_client import EbayClient
from ..utils.redis_cache import cache_sadd, cache_set


def preheat_ebay(
    concept: str,
    keywords: List[str],
    category_ids: Optional[List[str]],
    top_n: int,
    *,
    dry_run: bool = False,
) -> int:
    settings = get_settings()
    ttl = settings.product_cache_ttl_seconds
    client = EbayClient()
    query = " ".join(keywords).strip()
    seen = 0
    offset = 0
    while seen < top_n:
        limit = min(50, top_n - seen)
        category = category_ids[0] if category_ids else None
        page = client.search_items(q=query or concept, category_id=category, limit=limit, offset=offset)
        if not page:
            break
        for item in page:
            item_id = item.get("itemId") or item.get("itemIdStr") or item.get("legacyItemId")
            if not item_id:
                continue
            if not dry_run:
                cache_set(f"prod:ebay:{item_id}", item, ttl)
                cache_sadd(f"cat:ebay:{concept}", item_id)
            seen += 1
            if seen >= top_n:
                break
        offset += len(page)
        if len(page) < 1:
            break
    return seen


__all__ = ["preheat_ebay"]
