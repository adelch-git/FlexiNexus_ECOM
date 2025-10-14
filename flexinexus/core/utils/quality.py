from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Set

from ..models.response import Recommendation

DEFAULT_MIN_SCORE = 2.5
DEFAULT_MIN_RATING = 4.2
DEFAULT_MIN_REVIEWS = 50


def _category_of(rec: Recommendation) -> str:
    cats = rec.product.categories or []
    return cats[0].lower() if cats else "_none"


def deduplicate_by_asin(recs: Iterable[Recommendation]) -> List[Recommendation]:
    seen: Set[str] = set()
    unique: List[Recommendation] = []
    for rec in recs:
        asin = rec.product.asin
        if asin and asin in seen:
            continue
        if asin:
            seen.add(asin)
        unique.append(rec)
    return unique


def filter_low_quality(
    recs: Iterable[Recommendation],
    min_score: float = DEFAULT_MIN_SCORE,
    min_rating: float = DEFAULT_MIN_RATING,
    min_reviews: int = DEFAULT_MIN_REVIEWS,
    blacklist_terms: Optional[List[str]] = None,
    whitelist_brands: Optional[List[str]] = None,
) -> List[Recommendation]:
    blacklist = [t.lower() for t in (blacklist_terms or [])]
    whitelist = [t.lower() for t in (whitelist_brands or [])]

    out: List[Recommendation] = []
    for rec in recs:
        if (rec.score or 0.0) < min_score:
            continue
        pr = rec.product.rating or 0.0
        pv = rec.product.reviews_count or 0
        if pr < min_rating or pv < min_reviews:
            continue
        blob = (" ".join(rec.product.features + rec.product.categories + [rec.product.title])).lower()
        if any(term in blob for term in blacklist):
            continue
        if whitelist and not any(brand in (rec.product.brand or "").lower() or brand in blob for brand in whitelist):
            continue
        out.append(rec)
    return out


def ensure_diversity(recs: List[Recommendation], min_categories: int = 2) -> List[Recommendation]:
    if not recs:
        return recs
    diverse: List[Recommendation] = []
    seen: Set[str] = set()
    for rec in recs:
        cat = _category_of(rec)
        if cat not in seen and len(seen) < min_categories:
            diverse.append(rec)
            seen.add(cat)
    for rec in recs:
        if rec not in diverse:
            diverse.append(rec)
    return diverse


def assess_recommendations(
    recs: List[Recommendation],
    budget_min: Optional[float] = None,
    budget_max: Optional[float] = None,
) -> Dict[str, object]:
    if not recs:
        return {
            "count": 0,
            "avg_score": None,
            "p90_score": None,
            "diversity_categories": 0,
            "price_coverage": None,
        }

    scores = [rec.score for rec in recs]
    avg_score = sum(scores) / len(scores)
    sorted_scores = sorted(scores)
    p90 = sorted_scores[int(0.9 * (len(sorted_scores) - 1))]
    categories = {_category_of(rec) for rec in recs}

    prices = [rec.product.price for rec in recs if rec.product.price is not None]
    in_budget = 0
    if budget_min is not None or budget_max is not None:
        for price in prices:
            if budget_min is not None and price < budget_min:
                continue
            if budget_max is not None and price > budget_max:
                continue
            in_budget += 1
    price_coverage = (in_budget / len(prices)) if prices else None

    return {
        "count": len(recs),
        "avg_score": round(avg_score, 3),
        "p90_score": round(p90, 3),
        "diversity_categories": len(categories),
        "price_coverage": price_coverage,
    }


__all__ = [
    "filter_low_quality",
    "ensure_diversity",
    "deduplicate_by_asin",
    "assess_recommendations",
]
