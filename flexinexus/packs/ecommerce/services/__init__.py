"""
E-commerce Pack - Services Layer

Shared business logic services for e-commerce vertical.

Services available:
- ranking_service: Product ranking and scoring
- scoring_service: Product quality and relevance scoring
- personalized_ranking_service: User-personalized ranking (coming soon)

Architecture:
    Core (Universal APIs)
      ↓
    Pack E-commerce (E-commerce services)
      ↓
    Wrappers (Gift Genie, eBay Inventory, etc.)
"""

from .ranking_service import (
    CompositeWeights,
    ProductRanker,
    apply_composite_scores,
    rank_products,
)

from .scoring_service import (
    ProductScorer,
    ScoringStrategy,
    score_quality,
    score_availability,
    score_price_competitiveness,
)

__all__ = [
    # Ranking
    "CompositeWeights",
    "ProductRanker",
    "apply_composite_scores",
    "rank_products",
    # Scoring
    "ProductScorer",
    "ScoringStrategy",
    "score_quality",
    "score_availability",
    "score_price_competitiveness",
]
