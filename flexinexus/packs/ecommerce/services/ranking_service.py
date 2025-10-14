"""
E-commerce Pack - Product Ranking Service

Provides composite scoring and ranking algorithms for e-commerce products.
Extracted from Gift Genie wrapper, now available for all e-commerce wrappers.

Usage:
    from flexinexus.packs.ecommerce.services import apply_composite_scores, rank_products

    # Apply composite scoring
    scored_recommendations = apply_composite_scores(
        recommendations,
        weights=CompositeWeights(semantic=0.6, quality=0.2, persona=0.1, budget=0.1),
        persona="senior",
        budget_min=20.0,
        budget_max=100.0
    )

    # Or use ProductRanker for more control
    ranker = ProductRanker(weights=custom_weights)
    ranked = ranker.rank(recommendations, context={'persona': 'senior'})
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any

from flexinexus.core.models.response import Recommendation

logger = logging.getLogger(__name__)


# ============================================================================
# Configuration
# ============================================================================

@dataclass
class CompositeWeights:
    """
    Weights for composite product scoring.

    Attributes:
        semantic: Weight for semantic/relevance score (from search/ontology)
        quality: Weight for product quality score (rating, reviews)
        persona: Weight for persona/target audience fit
        budget: Weight for price/budget fit
        popularity: Weight for popularity/trending score
        availability: Weight for availability/stock status

    Note:
        Weights should sum to 1.0 for normalized scoring,
        but this is not enforced to allow for weighted importance.
    """
    semantic: float = 0.5
    quality: float = 0.2
    persona: float = 0.1
    budget: float = 0.1
    popularity: float = 0.05
    availability: float = 0.05

    def __post_init__(self):
        """Validate weights are non-negative."""
        for field_name, value in self.__dict__.items():
            if value < 0:
                raise ValueError(f"Weight {field_name} must be non-negative, got {value}")

    @property
    def total_weight(self) -> float:
        """Calculate total weight sum."""
        return sum(self.__dict__.values())

    def normalize(self) -> CompositeWeights:
        """Return a normalized copy where weights sum to 1.0."""
        total = self.total_weight
        if total == 0:
            raise ValueError("Cannot normalize zero weights")

        return CompositeWeights(
            semantic=self.semantic / total,
            quality=self.quality / total,
            persona=self.persona / total,
            budget=self.budget / total,
            popularity=self.popularity / total,
            availability=self.availability / total,
        )


# ============================================================================
# Scoring Functions
# ============================================================================

def clamp(value: float, min_val: float = 0.0, max_val: float = 1.0) -> float:
    """
    Clamp a value between min and max.

    Args:
        value: Value to clamp
        min_val: Minimum value (default: 0.0)
        max_val: Maximum value (default: 1.0)

    Returns:
        Clamped value
    """
    return max(min_val, min(max_val, value))


def score_quality(recommendation: Recommendation) -> float:
    """
    Score product quality based on rating and reviews count.

    Algorithm:
        - Base score from rating (0-5 → 0-1)
        - Adjust by review count confidence:
          - 100+ reviews: full confidence (1.0)
          - 20-99 reviews: medium confidence (0.7)
          - < 20 reviews: low confidence (0.4)

    Args:
        recommendation: Product recommendation

    Returns:
        Quality score between 0.0 and 1.0
    """
    product = recommendation.product
    rating = product.rating or 0.0
    reviews_count = product.reviews_count or 0

    # Normalize rating to 0-1 scale
    base_score = clamp(rating / 5.0, 0.0, 1.0)

    # Adjust by review count confidence
    if reviews_count >= 100:
        confidence = 1.0
    elif reviews_count >= 20:
        confidence = 0.7
    else:
        confidence = 0.4

    return base_score * confidence


def score_persona(
    recommendation: Recommendation,
    persona: Optional[str] = None,
    persona_hints: Optional[Dict[str, List[str]]] = None
) -> float:
    """
    Score product fit for target persona/audience.

    Args:
        recommendation: Product recommendation
        persona: Target persona (e.g., "senior", "teenager", "professional")
        persona_hints: Dictionary mapping persona names to keyword hints

    Returns:
        Persona fit score between 0.0 and 1.0

    Example:
        >>> persona_hints = {
        ...     "senior": ["lightweight", "ergonomic", "simple", "comfortable"],
        ...     "teenager": ["trendy", "gaming", "social", "tech"],
        ... }
        >>> score_persona(rec, "senior", persona_hints)
        0.75
    """
    if not persona:
        return 0.5  # Neutral score if no persona specified

    # Default hints if none provided
    if persona_hints is None:
        persona_hints = {
            "senior": ["lightweight", "ergonomic", "simple", "comfortable", "easy"],
            "teenager": ["trendy", "gaming", "social", "tech", "cool"],
            "professional": ["business", "professional", "office", "executive"],
            "child": ["kid", "child", "educational", "fun", "safe"],
        }

    hints = persona_hints.get(persona.lower(), [])
    if not hints:
        return 0.5  # Neutral if persona not recognized

    # Build searchable text from product
    product = recommendation.product
    searchable_text = " ".join([
        product.title,
        *product.features,
        *product.categories,
    ]).lower()

    # Count matching hints
    matches = sum(1 for hint in hints if hint.lower() in searchable_text)

    # Return normalized score
    if matches == 0:
        return 0.0
    elif matches >= len(hints) / 2:  # 50%+ matches
        return 1.0
    else:
        return matches / len(hints)


def score_budget(
    recommendation: Recommendation,
    budget_min: Optional[float] = None,
    budget_max: Optional[float] = None
) -> float:
    """
    Score product fit within budget constraints.

    Scoring logic:
        - Within budget: 1.0
        - Below minimum: 0.5 (might be too cheap/low quality)
        - Above maximum: 0.2 (too expensive)
        - No price available: 0.3 (neutral/unknown)

    Args:
        recommendation: Product recommendation
        budget_min: Minimum acceptable price
        budget_max: Maximum acceptable price

    Returns:
        Budget fit score between 0.0 and 1.0
    """
    price = recommendation.product.price

    if price is None:
        return 0.3  # Neutral if price unknown

    # Within budget
    if (budget_min is None or price >= budget_min) and \
       (budget_max is None or price <= budget_max):
        return 1.0

    # Below minimum budget
    if budget_min is not None and price < budget_min:
        return 0.5  # Might be suspiciously cheap

    # Above maximum budget
    if budget_max is not None and price > budget_max:
        # Graceful degradation based on how far over budget
        over_by_percent = (price - budget_max) / budget_max
        if over_by_percent < 0.1:  # Within 10% over budget
            return 0.7
        elif over_by_percent < 0.25:  # Within 25% over budget
            return 0.4
        else:
            return 0.2  # Too expensive

    return 0.3  # Fallback


def score_popularity(recommendation: Recommendation) -> float:
    """
    Score product popularity based on reviews count.

    Args:
        recommendation: Product recommendation

    Returns:
        Popularity score between 0.0 and 1.0
    """
    reviews_count = recommendation.product.reviews_count or 0

    # Logarithmic scale for popularity
    # 0 reviews → 0.0
    # 10 reviews → 0.4
    # 100 reviews → 0.7
    # 1000+ reviews → 1.0

    if reviews_count == 0:
        return 0.0
    elif reviews_count >= 1000:
        return 1.0
    else:
        import math
        return min(1.0, math.log10(reviews_count) / 3.0)


def score_availability(recommendation: Recommendation) -> float:
    """
    Score product availability.

    Args:
        recommendation: Product recommendation

    Returns:
        Availability score between 0.0 and 1.0
    """
    # For now, simple heuristic based on product URL presence
    # Future: check actual stock status from marketplace API
    product = recommendation.product

    if product.url and product.price:
        return 1.0  # Available for purchase
    elif product.url:
        return 0.7  # Listed but price unknown
    else:
        return 0.3  # May not be available


# ============================================================================
# ProductRanker Class
# ============================================================================

class ProductRanker:
    """
    Product ranking engine with composite scoring.

    Provides flexible product ranking with configurable weights
    and multiple scoring strategies.

    Example:
        >>> ranker = ProductRanker(
        ...     weights=CompositeWeights(semantic=0.5, quality=0.3, budget=0.2)
        ... )
        >>> context = {'persona': 'senior', 'budget_min': 20, 'budget_max': 100}
        >>> ranked = ranker.rank(recommendations, context)
    """

    def __init__(
        self,
        weights: Optional[CompositeWeights] = None,
        normalize_weights: bool = True,
        persona_hints: Optional[Dict[str, List[str]]] = None
    ):
        """
        Initialize product ranker.

        Args:
            weights: Composite weights for scoring
            normalize_weights: Whether to normalize weights to sum to 1.0
            persona_hints: Custom persona hints dictionary
        """
        self.weights = weights or CompositeWeights()
        if normalize_weights and self.weights.total_weight != 1.0:
            self.weights = self.weights.normalize()

        self.persona_hints = persona_hints
        logger.info(f"ProductRanker initialized with weights: {self.weights}")

    def rank(
        self,
        recommendations: List[Recommendation],
        context: Optional[Dict[str, Any]] = None
    ) -> List[Recommendation]:
        """
        Rank products using composite scoring.

        Args:
            recommendations: List of product recommendations
            context: Ranking context with optional keys:
                - persona: Target persona
                - budget_min: Minimum budget
                - budget_max: Maximum budget

        Returns:
            Ranked list of recommendations (descending by score)
        """
        context = context or {}

        scored_recommendations = []

        for rec in recommendations:
            # Compute individual scores
            semantic_score = rec.score  # Original score from search/ontology
            quality_score = score_quality(rec)
            persona_score = score_persona(
                rec,
                context.get('persona'),
                self.persona_hints
            )
            budget_score = score_budget(
                rec,
                context.get('budget_min'),
                context.get('budget_max')
            )
            popularity_score = score_popularity(rec)
            availability_score = score_availability(rec)

            # Compute composite score
            composite_score = (
                semantic_score * self.weights.semantic +
                quality_score * self.weights.quality +
                persona_score * self.weights.persona +
                budget_score * self.weights.budget +
                popularity_score * self.weights.popularity +
                availability_score * self.weights.availability
            )

            # Update recommendation score
            rec.score = composite_score
            scored_recommendations.append(rec)

            logger.debug(
                f"Scored {rec.product.title[:50]}: "
                f"composite={composite_score:.3f} "
                f"(sem={semantic_score:.2f}, qual={quality_score:.2f}, "
                f"pers={persona_score:.2f}, budg={budget_score:.2f})"
            )

        # Sort by score (descending)
        ranked = sorted(scored_recommendations, key=lambda r: r.score, reverse=True)

        if ranked:
            logger.info(
                f"Ranked {len(ranked)} recommendations. "
                f"Top score: {ranked[0].score:.3f}, Bottom score: {ranked[-1].score:.3f}"
            )
        else:
            logger.info("Ranked 0 recommendations (empty list)")

        return ranked


# ============================================================================
# Convenience Functions
# ============================================================================

def apply_composite_scores(
    recommendations: List[Recommendation],
    *,
    weights: Optional[CompositeWeights] = None,
    persona: Optional[str] = None,
    budget_min: Optional[float] = None,
    budget_max: Optional[float] = None,
    persona_hints: Optional[Dict[str, List[str]]] = None
) -> List[Recommendation]:
    """
    Apply composite scores to recommendations (in-place).

    This is a convenience function that updates scores without reordering.
    For ranking, use rank_products() instead.

    Args:
        recommendations: List of recommendations to score
        weights: Composite weights (default: balanced weights)
        persona: Target persona
        budget_min: Minimum budget
        budget_max: Maximum budget
        persona_hints: Custom persona hints

    Returns:
        Same list with updated scores (not sorted)
    """
    ranker = ProductRanker(weights=weights, persona_hints=persona_hints)
    context = {
        'persona': persona,
        'budget_min': budget_min,
        'budget_max': budget_max,
    }

    for rec in recommendations:
        # Compute individual scores
        semantic_score = rec.score
        quality_score = score_quality(rec)
        persona_score = score_persona(rec, persona, persona_hints)
        budget_score = score_budget(rec, budget_min, budget_max)
        popularity_score = score_popularity(rec)
        availability_score = score_availability(rec)

        # Compute composite
        w = ranker.weights
        composite = (
            semantic_score * w.semantic +
            quality_score * w.quality +
            persona_score * w.persona +
            budget_score * w.budget +
            popularity_score * w.popularity +
            availability_score * w.availability
        )

        rec.score = composite

    return recommendations


def rank_products(
    recommendations: List[Recommendation],
    *,
    weights: Optional[CompositeWeights] = None,
    persona: Optional[str] = None,
    budget_min: Optional[float] = None,
    budget_max: Optional[float] = None,
    persona_hints: Optional[Dict[str, List[str]]] = None
) -> List[Recommendation]:
    """
    Rank products using composite scoring.

    This is the primary entry point for product ranking.

    Args:
        recommendations: List of recommendations to rank
        weights: Composite weights (default: balanced weights)
        persona: Target persona
        budget_min: Minimum budget
        budget_max: Maximum budget
        persona_hints: Custom persona hints

    Returns:
        Sorted list of recommendations (descending by score)

    Example:
        >>> ranked = rank_products(
        ...     recommendations,
        ...     weights=CompositeWeights(semantic=0.6, quality=0.3, budget=0.1),
        ...     persona="senior",
        ...     budget_min=20.0,
        ...     budget_max=100.0
        ... )
    """
    ranker = ProductRanker(weights=weights, persona_hints=persona_hints)
    context = {
        'persona': persona,
        'budget_min': budget_min,
        'budget_max': budget_max,
    }
    return ranker.rank(recommendations, context)


__all__ = [
    "CompositeWeights",
    "ProductRanker",
    "clamp",
    "score_quality",
    "score_persona",
    "score_budget",
    "score_popularity",
    "score_availability",
    "apply_composite_scores",
    "rank_products",
]
