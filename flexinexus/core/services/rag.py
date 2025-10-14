from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from ..config import Settings
from ..utils.cache import TTLCache

_REVIEWS_CACHE: Optional[Dict[str, List[str]]] = None


def _load_reviews() -> Dict[str, List[str]]:
    global _REVIEWS_CACHE
    if _REVIEWS_CACHE is not None:
        return _REVIEWS_CACHE
    base = None
    here = Path(__file__).resolve()
    for parent in list(here.parents)[:6]:
        candidate = parent / "fixtures" / "product_reviews_sample.json"
        if candidate.exists():
            base = candidate
            break
    if base is None:
        _REVIEWS_CACHE = {}
        return _REVIEWS_CACHE
    try:
        raw = json.loads(base.read_text(encoding="utf-8"))
    except Exception:
        _REVIEWS_CACHE = {}
        return _REVIEWS_CACHE
    corpus: Dict[str, List[str]] = {}
    for entry in raw:
        asin = entry.get("asin")
        reviews = entry.get("reviews") or []
        if not asin:
            continue
        cleaned = [str(review).strip() for review in reviews if str(review).strip()]
        if cleaned:
            corpus[str(asin)] = cleaned
    _REVIEWS_CACHE = corpus
    return _REVIEWS_CACHE


@dataclass
class ReviewRAG:
    settings: Settings
    _cache: TTLCache[str, List[str]] = field(default_factory=lambda: TTLCache(default_ttl=1800, max_items=2048))

    def highlights_for(self, asin: str, max_items: int = 2) -> List[str]:
        if not asin:
            return []
        key = f"{asin}:{max_items}"
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        reviews = _load_reviews().get(asin) or []
        highlights = self._summarize(reviews, max_items)
        self._cache.set(key, highlights, ttl=self.settings.suggestions_cache_ttl_seconds)
        return highlights

    def batch_highlights(self, asins: Sequence[str], max_items: int = 2) -> Dict[str, List[str]]:
        results: Dict[str, List[str]] = {}
        for asin in asins:
            if not asin:
                continue
            bullets = self.highlights_for(asin, max_items)
            if bullets:
                results[asin] = bullets
        return results

    def _summarize(self, reviews: Sequence[str], max_items: int) -> List[str]:
        highlights: List[str] = []
        seen: set[str] = set()
        for review in reviews:
            snippet = " ".join(str(review).strip().split())
            if not snippet:
                continue
            fingerprint = snippet.lower()
            if fingerprint in seen:
                continue
            seen.add(fingerprint)
            if len(snippet) > 140:
                trimmed = snippet[:140]
                if " " in trimmed:
                    trimmed = trimmed.rsplit(" ", 1)[0]
                snippet = trimmed.rstrip(".") + "..."
            highlights.append(snippet)
            if len(highlights) >= max_items:
                break
        return highlights


__all__ = ["ReviewRAG"]
