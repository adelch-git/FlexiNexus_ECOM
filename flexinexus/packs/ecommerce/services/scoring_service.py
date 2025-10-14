"""
E-commerce Pack - Product Scoring Service

Provides granular scoring functions for various product attributes.
These functions can be composed to create custom scoring strategies.

Usage:
    from flexinexus.packs.ecommerce.services.scoring_service import ProductScorer

    scorer = ProductScorer()
    quality_score = scorer.score_quality(product)
    price_score = scorer.score_price_competitiveness(product, market_average=50.0)
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Dict, Any, Callable

from flexinexus.core.models.products import Product

logger = logging.getLogger(__name__)


# ============================================================================
# Scoring Strategies
# ============================================================================

class ScoringStrategy(Enum):
    """Available scoring strategies."""
    LINEAR = "linear"
    LOGARITHMIC = "logarithmic"
    SIGMOID = "sigmoid"
    THRESHOLD = "threshold"


# ============================================================================
# Utility Functions
# ============================================================================

def normalize(value: float, min_val: float, max_val: float) -> float:
    """
    Normalize value to 0-1 range.

    Args:
        value: Value to normalize
        min_val: Minimum value in range
        max_val: Maximum value in range

    Returns:
        Normalized value between 0.0 and 1.0
    """
    if max_val == min_val:
        return 0.5  # Neutral if no range

    normalized = (value - min_val) / (max_val - min_val)
    return max(0.0, min(1.0, normalized))


def sigmoid(x: float, midpoint: float = 0.0, steepness: float = 1.0) -> float:
    """
    Sigmoid function for smooth transitions.

    Args:
        x: Input value
        midpoint: Value at which output is 0.5
        steepness: Steepness of the curve

    Returns:
        Value between 0.0 and 1.0
    """
    try:
        return 1.0 / (1.0 + math.exp(-steepness * (x - midpoint)))
    except OverflowError:
        return 0.0 if x < midpoint else 1.0


# ============================================================================
# Core Scoring Functions
# ============================================================================

def score_quality(
    product: Product,
    rating_weight: float = 0.6,
    reviews_weight: float = 0.4,
    min_reviews_for_confidence: int = 20
) -> float:
    """
    Score product quality based on rating and reviews.

    Args:
        product: Product to score
        rating_weight: Weight for rating component (0-1)
        reviews_weight: Weight for reviews confidence (0-1)
        min_reviews_for_confidence: Minimum reviews for full confidence

    Returns:
        Quality score between 0.0 and 1.0

    Algorithm:
        - Rating component: normalized rating / 5.0
        - Reviews confidence: logarithmic scale based on review count
        - Combined score: weighted average
    """
    rating = product.rating or 0.0
    reviews_count = product.reviews_count or 0

    # Rating component (0-5 → 0-1)
    rating_score = min(rating / 5.0, 1.0)

    # Reviews confidence (logarithmic scale)
    if reviews_count == 0:
        reviews_confidence = 0.0
    elif reviews_count >= min_reviews_for_confidence:
        reviews_confidence = 1.0
    else:
        # Logarithmic growth: log(x) / log(min_threshold)
        reviews_confidence = math.log(reviews_count + 1) / math.log(min_reviews_for_confidence + 1)

    # Weighted combination
    quality_score = (rating_score * rating_weight) + (reviews_confidence * reviews_weight)

    return min(quality_score, 1.0)


def score_availability(
    product: Product,
    check_url: bool = True,
    check_price: bool = True,
    check_image: bool = True
) -> float:
    """
    Score product availability and completeness.

    Args:
        product: Product to score
        check_url: Whether to check for URL presence
        check_price: Whether to check for price presence
        check_image: Whether to check for image presence

    Returns:
        Availability score between 0.0 and 1.0

    Algorithm:
        - Each checked field contributes equally to the score
        - More complete products score higher
    """
    checks = []

    if check_url:
        checks.append(1.0 if product.url else 0.0)

    if check_price:
        checks.append(1.0 if product.price and product.price > 0 else 0.0)

    if check_image:
        checks.append(1.0 if product.image else 0.0)

    if not checks:
        return 1.0  # No checks requested, assume available

    return sum(checks) / len(checks)


def score_price_competitiveness(
    product: Product,
    market_average: Optional[float] = None,
    market_min: Optional[float] = None,
    market_max: Optional[float] = None
) -> float:
    """
    Score price competitiveness relative to market.

    Args:
        product: Product to score
        market_average: Market average price
        market_min: Market minimum price
        market_max: Market maximum price

    Returns:
        Price competitiveness score between 0.0 and 1.0

    Algorithm:
        - Prices below market average score higher
        - Prices significantly below minimum are penalized (suspiciously cheap)
        - Prices significantly above maximum are penalized (too expensive)
    """
    price = product.price

    if price is None or price <= 0:
        return 0.3  # Neutral if no price

    # If no market data, neutral score
    if market_average is None and market_min is None and market_max is None:
        return 0.5

    # Score based on market average
    if market_average:
        # Prices below average score higher
        if price <= market_average:
            return 1.0 - (price / market_average) * 0.3  # 0.7-1.0 range
        else:
            # Prices above average score lower
            ratio = price / market_average
            if ratio <= 1.2:  # Within 20% of average
                return 0.7
            elif ratio <= 1.5:  # 20-50% above average
                return 0.4
            else:  # More than 50% above average
                return 0.2

    # Score based on range
    if market_min and market_max:
        if price < market_min * 0.5:
            # Suspiciously cheap
            return 0.3
        elif price < market_min:
            # Below minimum but not suspicious
            return 0.8
        elif market_min <= price <= market_max:
            # Within range - linear score (lower is better)
            return 1.0 - normalize(price, market_min, market_max) * 0.4
        elif price <= market_max * 1.2:
            # Slightly above max
            return 0.5
        else:
            # Too expensive
            return 0.2

    return 0.5  # Fallback


def score_freshness(
    product: Product,
    max_age_days: int = 365,
    optimal_age_days: int = 30
) -> float:
    """
    Score product freshness/recency.

    Args:
        product: Product to score
        max_age_days: Maximum age before product is considered stale
        optimal_age_days: Age below which product gets max score

    Returns:
        Freshness score between 0.0 and 1.0

    Note:
        Requires product to have 'created_at' or 'updated_at' field.
        If not available, returns neutral score.
    """
    # This would require timestamp fields on Product model
    # For now, return neutral score
    # TODO: Implement when Product model has timestamp fields
    logger.debug("Freshness scoring not implemented yet (requires timestamp fields)")
    return 0.5


def score_category_relevance(
    product: Product,
    target_categories: Optional[list[str]] = None
) -> float:
    """
    Score how well product matches target categories.

    Args:
        product: Product to score
        target_categories: List of target category keywords

    Returns:
        Category relevance score between 0.0 and 1.0
    """
    if not target_categories or not product.categories:
        return 0.5  # Neutral if no categories to match

    product_categories_lower = [cat.lower() for cat in product.categories]
    target_categories_lower = [cat.lower() for cat in target_categories]

    # Count matches
    matches = sum(
        1 for target in target_categories_lower
        if any(target in prod_cat for prod_cat in product_categories_lower)
    )

    # Return normalized score
    return matches / len(target_categories) if target_categories else 0.5


def score_brand_reputation(
    product: Product,
    known_brands: Optional[Dict[str, float]] = None
) -> float:
    """
    Score product based on brand reputation.

    Args:
        product: Product to score
        known_brands: Dictionary mapping brand names to reputation scores (0-1)

    Returns:
        Brand reputation score between 0.0 and 1.0
    """
    if not product.brand:
        return 0.5  # Neutral if no brand

    if not known_brands:
        # No brand database, score based on brand presence
        return 0.7  # Having a brand is better than not having one

    brand_lower = product.brand.lower()

    # Check if brand is in known brands
    for known_brand, reputation_score in known_brands.items():
        if known_brand.lower() in brand_lower:
            return reputation_score

    # Brand not in database
    return 0.5


# ============================================================================
# ProductScorer Class
# ============================================================================

@dataclass
class ScoringConfig:
    """Configuration for product scoring."""
    rating_weight: float = 0.6
    reviews_weight: float = 0.4
    min_reviews_for_confidence: int = 20
    known_brands: Optional[Dict[str, float]] = None
    target_categories: Optional[list[str]] = None


class ProductScorer:
    """
    Flexible product scoring engine.

    Provides various scoring functions that can be composed
    to create custom scoring strategies.

    Example:
        >>> scorer = ProductScorer()
        >>> quality = scorer.score_quality(product)
        >>> availability = scorer.score_availability(product)
        >>> overall = (quality * 0.7) + (availability * 0.3)
    """

    def __init__(self, config: Optional[ScoringConfig] = None):
        """
        Initialize product scorer.

        Args:
            config: Scoring configuration
        """
        self.config = config or ScoringConfig()
        logger.info("ProductScorer initialized")

    def score_quality(self, product: Product) -> float:
        """Score product quality."""
        return score_quality(
            product,
            rating_weight=self.config.rating_weight,
            reviews_weight=self.config.reviews_weight,
            min_reviews_for_confidence=self.config.min_reviews_for_confidence
        )

    def score_availability(self, product: Product) -> float:
        """Score product availability."""
        return score_availability(product)

    def score_price_competitiveness(
        self,
        product: Product,
        market_average: Optional[float] = None,
        market_min: Optional[float] = None,
        market_max: Optional[float] = None
    ) -> float:
        """Score price competitiveness."""
        return score_price_competitiveness(
            product,
            market_average=market_average,
            market_min=market_min,
            market_max=market_max
        )

    def score_category_relevance(self, product: Product) -> float:
        """Score category relevance."""
        return score_category_relevance(
            product,
            target_categories=self.config.target_categories
        )

    def score_brand_reputation(self, product: Product) -> float:
        """Score brand reputation."""
        return score_brand_reputation(
            product,
            known_brands=self.config.known_brands
        )

    def score_all(self, product: Product, **kwargs) -> Dict[str, float]:
        """
        Compute all available scores for a product.

        Args:
            product: Product to score
            **kwargs: Additional arguments for specific scorers

        Returns:
            Dictionary of score names to values
        """
        scores = {
            'quality': self.score_quality(product),
            'availability': self.score_availability(product),
            'category_relevance': self.score_category_relevance(product),
            'brand_reputation': self.score_brand_reputation(product),
        }

        # Optional scores with kwargs
        if 'market_average' in kwargs or 'market_min' in kwargs or 'market_max' in kwargs:
            scores['price_competitiveness'] = self.score_price_competitiveness(
                product,
                market_average=kwargs.get('market_average'),
                market_min=kwargs.get('market_min'),
                market_max=kwargs.get('market_max')
            )

        return scores


__all__ = [
    "ScoringStrategy",
    "ScoringConfig",
    "ProductScorer",
    "normalize",
    "sigmoid",
    "score_quality",
    "score_availability",
    "score_price_competitiveness",
    "score_freshness",
    "score_category_relevance",
    "score_brand_reputation",
]
