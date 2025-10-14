from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional

from ..models.products import Product


@dataclass(frozen=True)
class ScoreWeights:
    intent_match: float = 0.35
    senior_fit: float = 0.20
    evidence: float = 0.20
    price_fit: float = 0.15
    availability: float = 0.10
    max_score: float = 5.0


def weights_for_platform(platform: str | None) -> ScoreWeights:
    """Return platform-tuned score weights without breaking defaults.

    Rationale:
    - eBay présente souvent peu d'indices de qualité (rating/reviews), on valorise un peu plus le prix/disponibilité.
    - Amazon conserve le mix par défaut (beaucoup d'évidence disponible).
    - Shopify (boutiques) valorise davantage l'intent (tags/collections) et la disponibilité.
    """
    plat = (platform or "").lower()
    if plat == "ebay":
        return ScoreWeights(
            intent_match=0.33,
            senior_fit=0.18,
            evidence=0.12,   # abaisse evidence car souvent manquante
            price_fit=0.25,  # budget et prix plus discriminants
            availability=0.12,
            max_score=5.0,
        )
    if plat == "shopify":
        return ScoreWeights(
            intent_match=0.40,
            senior_fit=0.18,
            evidence=0.15,
            price_fit=0.15,
            availability=0.12,
            max_score=5.0,
        )
    # default (amazon et autres)
    return ScoreWeights()


def _intent_match(product: Product, interests: Optional[List[str]]) -> float:
    if not interests:
        return 0.4
    blob = (" ".join(product.categories + product.features + [product.title])).lower()
    hits = sum(1 for i in interests if i.lower() in blob)
    if hits == 0:
        return 0.1
    return min(1.0, 0.5 + 0.3 * hits)


def _senior_fit(
    product: Product,
    persona: Optional[str],
    persona_prefs: Optional[List[str]],
    max_weight_kg: Optional[float],
) -> float:
    if persona != "senior":
        return 0.0
    score = 0.0
    if max_weight_kg is not None and product.weight_kg is not None:
        if product.weight_kg <= max_weight_kg:
            score += 0.6
        else:
            score -= 0.2
    prefs = [p.lower() for p in (persona_prefs or [])]
    blob = (" ".join(product.features + [product.title])).lower()
    hits = sum(1 for p in prefs if p in blob)
    if hits:
        score += min(0.4, 0.2 * hits)
    return max(0.0, min(1.0, score))


def _evidence(product: Product) -> float:
    rating = product.rating or 0.0
    reviews = product.reviews_count or 0
    r = max(0.0, min(1.0, rating / 5.0))
    rv = 0.0 if reviews <= 0 else min(1.0, math.log(1 + reviews) / 8.5)
    base = max(0.0, min(1.0, 0.6 * r + 0.4 * rv))
    # eBay often lacks product ratings; use robust proxies as fallback
    if (product.marketplace or "").upper().startswith("EBAY") and rating == 0.0 and reviews == 0:
        proxy = 0.5
        # Presence of brand -> slight boost
        if product.brand:
            proxy += 0.15
        # Free returns / prime-like hints -> availability already scores, but give a small nudge here
        if product.free_returns:
            proxy += 0.1
        return max(0.0, min(1.0, proxy))
    return base


def _price_fit(product: Product, budget_min: Optional[float], budget_max: Optional[float]) -> float:
    if product.price is None:
        return 0.2
    center: Optional[float] = None
    if budget_min is not None and budget_max is not None:
        center = 0.5 * (budget_min + budget_max)
    elif budget_max is not None:
        center = budget_max
    elif budget_min is not None:
        center = budget_min
    if center is None or center <= 0:
        return 0.6
    sigma = max(10.0, 0.25 * center)
    score = math.exp(-((product.price - center) ** 2) / (2 * sigma ** 2))
    if budget_max is not None and product.price <= budget_max:
        score = max(score, 0.7)
    return max(0.0, min(1.0, score))


def _availability(product: Product) -> float:
    score = 0.1 if product.availability == "in_stock" else 0.0
    if product.is_prime:
        score += 0.6
    if product.free_returns:
        score += 0.2
    return max(0.0, min(1.0, score))


def score_product(
    product: Product,
    interests: Optional[List[str]],
    weights: ScoreWeights | None = None,
    persona: Optional[str] = None,
    persona_prefs: Optional[List[str]] = None,
    max_weight_kg: Optional[float] = None,
    budget_min: Optional[float] = None,
    budget_max: Optional[float] = None,
) -> float:
    w = weights or weights_for_platform(product.marketplace)
    s_intent = _intent_match(product, interests)
    s_senior = _senior_fit(product, persona, persona_prefs, max_weight_kg)
    s_evid = _evidence(product)
    s_price = _price_fit(product, budget_min, budget_max)
    s_avail = _availability(product)
    final = (
        w.intent_match * s_intent
        + w.senior_fit * s_senior
        + w.evidence * s_evid
        + w.price_fit * s_price
        + w.availability * s_avail
    )
    return round(min(w.max_score, final * w.max_score), 3)


def make_reason(product: Product, relation: Optional[str], interests: Optional[List[str]], language: str) -> str:
    lang = (language or "fr").lower()
    interest_text = ", ".join(interests) if interests else None
    relation_text = relation

    if lang.startswith("fr"):
        parts: List[str] = []
        if relation_text and interest_text:
            parts.append(f"Idee pour {relation_text} fan de {interest_text}.")
        elif relation_text:
            parts.append(f"Bonne option pour {relation_text}.")
        elif interest_text:
            parts.append(f"Adapte a {interest_text}.")
        if product.features:
            parts.append(f"Atouts: {', '.join(product.features[:2])}.")
        if product.rating:
            parts.append(f"Note {product.rating}/5.")
        return " ".join(parts)

    parts_en: List[str] = []
    if relation_text and interest_text:
        parts_en.append(f"Great for {relation_text} into {interest_text}.")
    elif relation_text:
        parts_en.append(f"Good pick for {relation_text}.")
    elif interest_text:
        parts_en.append(f"Relevant to {interest_text}.")
    if product.features:
        parts_en.append(f"Highlights: {', '.join(product.features[:2])}.")
    if product.rating:
        parts_en.append(f"Rated {product.rating}/5.")
    return " ".join(parts_en)


def make_reason_bullets(
    product: Product,
    language: str,
    persona: Optional[str] = None,
    budget_max: Optional[float] = None,
    max_items: int = 2,
) -> List[str]:
    bullets: List[str] = []
    lang_fr = (language or "fr").lower().startswith("fr")
    if product.rating is not None and product.reviews_count is not None:
        label = "avis" if lang_fr else "reviews"
        bullets.append(f"{product.rating}/5 - {product.reviews_count} {label}")
    if product.price is not None and product.currency:
        bullets.append(f"{product.price:.2f} {product.currency}")
        if budget_max is not None and product.price <= budget_max:
            bullets.append("Sous budget" if lang_fr else "Under budget")
    if persona == "senior":
        bullets.append("Adapted senior" if lang_fr else "Senior-friendly")
    return bullets[:max_items]


__all__ = [
    "ScoreWeights",
    "score_product",
    "make_reason",
    "make_reason_bullets",
]
