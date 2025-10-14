"""
Unit tests for E-commerce Pack - Ranking Service.

Tests composite scoring and product ranking functionality.
"""

import pytest
from dataclasses import dataclass
from typing import List

from flexinexus.core.models.response import Recommendation
from flexinexus.core.models.products import Product
from flexinexus.packs.ecommerce.services.ranking_service import (
    CompositeWeights,
    ProductRanker,
    apply_composite_scores,
    rank_products,
    score_quality,
    score_persona,
    score_budget,
    score_popularity,
    score_availability,
    clamp,
)


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def sample_product_high_quality():
    """High quality product with good ratings and many reviews."""
    return Product(
        asin="p1",
        title="Premium Ergonomic Office Chair",
        price=150.0,
        url="https://example.com/p1",
        image="https://example.com/p1.jpg",
        rating=4.8,
        reviews_count=250,
        features=["ergonomic", "comfortable", "professional", "office"],
        categories=["Office Furniture", "Chairs"],
        brand="ErgoMax"
    )


@pytest.fixture
def sample_product_low_quality():
    """Low quality product with poor ratings and few reviews."""
    return Product(
        asin="p2",
        title="Basic Gaming Mouse",
        price=15.0,
        url="https://example.com/p2",
        image="https://example.com/p2.jpg",
        rating=2.5,
        reviews_count=5,
        features=["gaming", "tech", "trendy"],
        categories=["Electronics", "Gaming"],
        brand="NoName"
    )


@pytest.fixture
def sample_product_mid_range():
    """Mid-range product with moderate ratings."""
    return Product(
        asin="p3",
        title="Lightweight Travel Backpack",
        price=45.0,
        url="https://example.com/p3",
        rating=4.2,
        reviews_count=80,
        features=["lightweight", "durable", "travel"],
        categories=["Bags", "Travel"],
        brand="TravelPro"
    )


@pytest.fixture
def sample_product_no_data():
    """Product with minimal data."""
    return Product(
        asin="p4",
        title="Mystery Product",
        price=None,
        url=None,
        rating=None,
        reviews_count=None,
        features=[],
        categories=[],
        brand=None
    )


@pytest.fixture
def sample_recommendations(
    sample_product_high_quality,
    sample_product_low_quality,
    sample_product_mid_range
):
    """List of sample recommendations with different scores."""
    return [
        Recommendation(product=sample_product_high_quality, score=0.9, explanation="High quality match"),
        Recommendation(product=sample_product_low_quality, score=0.6, explanation="Partial match"),
        Recommendation(product=sample_product_mid_range, score=0.8, explanation="Good match"),
    ]


# ============================================================================
# Test CompositeWeights
# ============================================================================

class TestCompositeWeights:
    """Test CompositeWeights configuration class."""

    def test_default_weights(self):
        """Test default weight values."""
        weights = CompositeWeights()
        assert weights.semantic == 0.5
        assert weights.quality == 0.2
        assert weights.persona == 0.1
        assert weights.budget == 0.1
        assert weights.popularity == 0.05
        assert weights.availability == 0.05

    def test_custom_weights(self):
        """Test custom weight values."""
        weights = CompositeWeights(
            semantic=0.6,
            quality=0.3,
            persona=0.0,
            budget=0.1,
            popularity=0.0,
            availability=0.0
        )
        assert weights.semantic == 0.6
        assert weights.quality == 0.3
        assert weights.persona == 0.0

    def test_total_weight(self):
        """Test total weight calculation."""
        weights = CompositeWeights(
            semantic=0.5,
            quality=0.3,
            persona=0.1,
            budget=0.1,
            popularity=0.0,
            availability=0.0
        )
        assert weights.total_weight == 1.0

    def test_normalize_weights(self):
        """Test weight normalization."""
        weights = CompositeWeights(
            semantic=2.0,
            quality=1.0,
            persona=0.5,
            budget=0.5,
            popularity=0.0,
            availability=0.0
        )
        normalized = weights.normalize()

        # Should sum to 1.0
        assert abs(normalized.total_weight - 1.0) < 0.001

        # Should maintain ratios
        assert normalized.semantic == 0.5  # 2.0 / 4.0
        assert normalized.quality == 0.25  # 1.0 / 4.0

    def test_negative_weight_validation(self):
        """Test that negative weights are rejected."""
        with pytest.raises(ValueError, match="must be non-negative"):
            CompositeWeights(semantic=-0.1)

    def test_normalize_zero_weights(self):
        """Test that normalizing zero weights raises error."""
        weights = CompositeWeights(
            semantic=0.0,
            quality=0.0,
            persona=0.0,
            budget=0.0,
            popularity=0.0,
            availability=0.0
        )
        with pytest.raises(ValueError, match="Cannot normalize zero weights"):
            weights.normalize()


# ============================================================================
# Test Utility Functions
# ============================================================================

class TestUtilityFunctions:
    """Test utility functions."""

    def test_clamp_within_range(self):
        """Test clamping value within range."""
        assert clamp(0.5, 0.0, 1.0) == 0.5

    def test_clamp_below_min(self):
        """Test clamping value below minimum."""
        assert clamp(-0.5, 0.0, 1.0) == 0.0

    def test_clamp_above_max(self):
        """Test clamping value above maximum."""
        assert clamp(1.5, 0.0, 1.0) == 1.0

    def test_clamp_custom_range(self):
        """Test clamping with custom range."""
        assert clamp(50, 0, 100) == 50
        assert clamp(-10, 0, 100) == 0
        assert clamp(150, 0, 100) == 100


# ============================================================================
# Test Scoring Functions
# ============================================================================

class TestScoreQuality:
    """Test quality scoring function."""

    def test_high_quality_product(self, sample_product_high_quality):
        """Test scoring high quality product."""
        rec = Recommendation(product=sample_product_high_quality, score=0.5)
        quality_score = score_quality(rec)

        # 4.8/5 = 0.96, with 250 reviews (100+ = full confidence 1.0)
        # 0.96 * 1.0 = 0.96
        assert quality_score > 0.9
        assert quality_score <= 1.0

    def test_low_quality_product(self, sample_product_low_quality):
        """Test scoring low quality product."""
        rec = Recommendation(product=sample_product_low_quality, score=0.5)
        quality_score = score_quality(rec)

        # 2.5/5 = 0.5, with 5 reviews (<20 = low confidence 0.4)
        # 0.5 * 0.4 = 0.2
        assert quality_score < 0.3

    def test_product_no_rating(self, sample_product_no_data):
        """Test scoring product with no rating."""
        rec = Recommendation(product=sample_product_no_data, score=0.5)
        quality_score = score_quality(rec)

        # No rating or reviews = 0.0
        assert quality_score == 0.0

    def test_medium_reviews_confidence(self):
        """Test medium reviews confidence (20-99 reviews)."""
        product = Product(
            asin="test",
            title="Test Product",
            rating=4.0,
            reviews_count=50  # Medium confidence
        )
        rec = Recommendation(product=product, score=0.5)
        quality_score = score_quality(rec)

        # 4.0/5 = 0.8, with 50 reviews (20-99 = 0.7 confidence)
        # 0.8 * 0.7 = 0.56
        assert 0.5 <= quality_score <= 0.6


class TestScorePersona:
    """Test persona scoring function."""

    def test_senior_persona_match(self, sample_product_high_quality):
        """Test scoring product that matches senior persona."""
        rec = Recommendation(product=sample_product_high_quality, score=0.5)
        # Product has "ergonomic", "comfortable" which match senior hints
        persona_score = score_persona(rec, persona="senior")

        # Should score high due to matching keywords
        assert persona_score > 0.5

    def test_teenager_persona_match(self, sample_product_low_quality):
        """Test scoring product that matches teenager persona."""
        rec = Recommendation(product=sample_product_low_quality, score=0.5)
        # Product has "gaming", "tech", "trendy" which match teenager hints
        persona_score = score_persona(rec, persona="teenager")

        # Should score high due to matching keywords
        assert persona_score > 0.5

    def test_no_persona_specified(self, sample_product_high_quality):
        """Test scoring with no persona specified."""
        rec = Recommendation(product=sample_product_high_quality, score=0.5)
        persona_score = score_persona(rec, persona=None)

        # Should return neutral score
        assert persona_score == 0.5

    def test_unknown_persona(self, sample_product_high_quality):
        """Test scoring with unknown persona."""
        rec = Recommendation(product=sample_product_high_quality, score=0.5)
        persona_score = score_persona(rec, persona="unknown_persona")

        # Should return neutral score for unknown persona
        assert persona_score == 0.5

    def test_custom_persona_hints(self, sample_product_mid_range):
        """Test scoring with custom persona hints."""
        rec = Recommendation(product=sample_product_mid_range, score=0.5)
        custom_hints = {
            "traveler": ["lightweight", "travel", "portable", "durable"]
        }
        persona_score = score_persona(rec, persona="traveler", persona_hints=custom_hints)

        # Product has "lightweight", "travel", "durable"
        assert persona_score > 0.5


class TestScoreBudget:
    """Test budget scoring function."""

    def test_within_budget(self, sample_product_high_quality):
        """Test scoring product within budget."""
        rec = Recommendation(product=sample_product_high_quality, score=0.5)
        # Product price = 150.0
        budget_score = score_budget(rec, budget_min=100.0, budget_max=200.0)

        # Within budget should score 1.0
        assert budget_score == 1.0

    def test_below_minimum_budget(self, sample_product_low_quality):
        """Test scoring product below minimum budget."""
        rec = Recommendation(product=sample_product_low_quality, score=0.5)
        # Product price = 15.0
        budget_score = score_budget(rec, budget_min=50.0, budget_max=100.0)

        # Below minimum should score 0.5 (suspiciously cheap)
        assert budget_score == 0.5

    def test_above_maximum_budget(self, sample_product_high_quality):
        """Test scoring product above maximum budget."""
        rec = Recommendation(product=sample_product_high_quality, score=0.5)
        # Product price = 150.0
        budget_score = score_budget(rec, budget_min=20.0, budget_max=100.0)

        # Above maximum should score lower
        # 150 is 50% over 100, so should be around 0.2-0.4
        assert budget_score < 0.5

    def test_slightly_over_budget(self, sample_product_mid_range):
        """Test scoring product slightly over budget."""
        rec = Recommendation(product=sample_product_mid_range, score=0.5)
        # Product price = 45.0
        budget_score = score_budget(rec, budget_min=20.0, budget_max=44.0)

        # Within 10% over budget should score ~0.7
        assert budget_score >= 0.6

    def test_no_price(self, sample_product_no_data):
        """Test scoring product with no price."""
        rec = Recommendation(product=sample_product_no_data, score=0.5)
        budget_score = score_budget(rec, budget_min=20.0, budget_max=100.0)

        # No price should return neutral 0.3
        assert budget_score == 0.3

    def test_no_budget_constraints(self, sample_product_high_quality):
        """Test scoring with no budget constraints."""
        rec = Recommendation(product=sample_product_high_quality, score=0.5)
        budget_score = score_budget(rec, budget_min=None, budget_max=None)

        # No constraints should score 1.0
        assert budget_score == 1.0


class TestScorePopularity:
    """Test popularity scoring function."""

    def test_no_reviews(self):
        """Test scoring product with no reviews."""
        product = Product(asin="test", title="Test", reviews_count=0)
        rec = Recommendation(product=product, score=0.5)
        popularity_score = score_popularity(rec)

        assert popularity_score == 0.0

    def test_few_reviews(self):
        """Test scoring product with few reviews."""
        product = Product(asin="test", title="Test", reviews_count=10)
        rec = Recommendation(product=product, score=0.5)
        popularity_score = score_popularity(rec)

        # 10 reviews should score around 0.33 (log10(10)/3)
        assert 0.3 <= popularity_score <= 0.4

    def test_many_reviews(self):
        """Test scoring product with many reviews."""
        product = Product(asin="test", title="Test", reviews_count=100)
        rec = Recommendation(product=product, score=0.5)
        popularity_score = score_popularity(rec)

        # 100 reviews should score around 0.67 (log10(100)/3)
        assert 0.6 <= popularity_score <= 0.7

    def test_very_popular(self):
        """Test scoring very popular product."""
        product = Product(asin="test", title="Test", reviews_count=1000)
        rec = Recommendation(product=product, score=0.5)
        popularity_score = score_popularity(rec)

        # 1000+ reviews should score 1.0
        assert popularity_score == 1.0


class TestScoreAvailability:
    """Test availability scoring function."""

    def test_fully_available(self, sample_product_high_quality):
        """Test scoring fully available product."""
        rec = Recommendation(product=sample_product_high_quality, score=0.5)
        availability_score = score_availability(rec)

        # Has URL and price, should score 1.0
        assert availability_score == 1.0

    def test_url_only(self):
        """Test scoring product with URL but no price."""
        product = Product(asin="test", title="Test", url="https://example.com", price=None)
        rec = Recommendation(product=product, score=0.5)
        availability_score = score_availability(rec)

        # Has URL but no price, should score 0.7
        assert availability_score == 0.7

    def test_no_availability_data(self, sample_product_no_data):
        """Test scoring product with no availability data."""
        rec = Recommendation(product=sample_product_no_data, score=0.5)
        availability_score = score_availability(rec)

        # No URL or price, should score 0.3
        assert availability_score == 0.3


# ============================================================================
# Test ProductRanker
# ============================================================================

class TestProductRanker:
    """Test ProductRanker class."""

    def test_ranker_initialization(self):
        """Test ranker initialization with default weights."""
        ranker = ProductRanker()
        assert ranker.weights.semantic == 0.5
        assert ranker.weights.quality == 0.2

    def test_ranker_custom_weights(self):
        """Test ranker initialization with custom weights."""
        custom_weights = CompositeWeights(
            semantic=0.6,
            quality=0.3,
            persona=0.0,
            budget=0.1,
            popularity=0.0,
            availability=0.0
        )
        ranker = ProductRanker(weights=custom_weights)
        assert ranker.weights.semantic == 0.6
        assert ranker.weights.quality == 0.3

    def test_ranker_normalize_weights(self):
        """Test ranker normalizes weights by default."""
        custom_weights = CompositeWeights(
            semantic=2.0,
            quality=1.0,
            persona=0.0,
            budget=0.0,
            popularity=0.0,
            availability=0.0
        )
        ranker = ProductRanker(weights=custom_weights, normalize_weights=True)

        # Weights should be normalized
        assert abs(ranker.weights.total_weight - 1.0) < 0.001

    def test_rank_basic(self, sample_recommendations):
        """Test basic ranking functionality."""
        ranker = ProductRanker()
        ranked = ranker.rank(sample_recommendations)

        # Should return same number of items
        assert len(ranked) == len(sample_recommendations)

        # Should be sorted by score (descending)
        for i in range(len(ranked) - 1):
            assert ranked[i].score >= ranked[i+1].score

    def test_rank_with_persona(self, sample_recommendations):
        """Test ranking with persona context."""
        ranker = ProductRanker()
        context = {'persona': 'professional'}
        ranked = ranker.rank(sample_recommendations, context)

        # Office chair should rank high for professional persona
        office_chair = next(r for r in ranked if "Office Chair" in r.product.title)
        assert office_chair.score > 0.7

    def test_rank_with_budget(self, sample_recommendations):
        """Test ranking with budget constraints."""
        ranker = ProductRanker()
        context = {'budget_min': 40.0, 'budget_max': 100.0}
        ranked = ranker.rank(sample_recommendations, context)

        # Products within budget should score higher
        backpack = next(r for r in ranked if "Backpack" in r.product.title)
        # Backpack ($45) is within budget
        assert backpack.score > 0.5

    def test_rank_empty_list(self):
        """Test ranking empty list."""
        ranker = ProductRanker()
        ranked = ranker.rank([])

        assert len(ranked) == 0


# ============================================================================
# Test Convenience Functions
# ============================================================================

class TestApplyCompositeScores:
    """Test apply_composite_scores convenience function."""

    def test_apply_basic(self, sample_recommendations):
        """Test applying composite scores."""
        original_scores = [r.score for r in sample_recommendations]

        result = apply_composite_scores(sample_recommendations)

        # Should return same list
        assert result == sample_recommendations

        # Scores should be updated
        new_scores = [r.score for r in sample_recommendations]
        # At least one score should have changed
        assert new_scores != original_scores

    def test_apply_with_persona(self, sample_recommendations):
        """Test applying scores with persona."""
        result = apply_composite_scores(
            sample_recommendations,
            persona="senior"
        )

        # Office chair with ergonomic features should score well
        office_chair = next(r for r in result if "Office Chair" in r.product.title)
        assert office_chair.score > 0.7

    def test_apply_with_budget(self, sample_recommendations):
        """Test applying scores with budget constraints."""
        result = apply_composite_scores(
            sample_recommendations,
            budget_min=40.0,
            budget_max=100.0
        )

        # Expensive chair ($150) should score lower due to budget
        office_chair = next(r for r in result if "Office Chair" in r.product.title)
        # Should still have decent score due to quality, but budget reduces it
        assert office_chair.score < 1.0


class TestRankProducts:
    """Test rank_products convenience function."""

    def test_rank_basic(self, sample_recommendations):
        """Test basic product ranking."""
        ranked = rank_products(sample_recommendations)

        # Should return sorted list
        assert len(ranked) == len(sample_recommendations)
        for i in range(len(ranked) - 1):
            assert ranked[i].score >= ranked[i+1].score

    def test_rank_with_all_context(self, sample_recommendations):
        """Test ranking with all context parameters."""
        ranked = rank_products(
            sample_recommendations,
            weights=CompositeWeights(semantic=0.4, quality=0.4, budget=0.2),
            persona="professional",
            budget_min=50.0,
            budget_max=200.0
        )

        # Office chair should rank first (professional, high quality, within budget)
        assert "Office Chair" in ranked[0].product.title

    def test_rank_preserves_original_list(self, sample_recommendations):
        """Test that ranking doesn't modify original list order."""
        original_order = [r.product.asin for r in sample_recommendations]

        ranked = rank_products(sample_recommendations)

        # Original list order should be unchanged
        current_order = [r.product.asin for r in sample_recommendations]
        assert current_order == original_order


# ============================================================================
# Integration Tests
# ============================================================================

class TestRankingIntegration:
    """Integration tests for complete ranking workflow."""

    def test_complete_ranking_workflow(self):
        """Test complete ranking workflow from products to ranked results."""
        # Create diverse product set
        products = [
            Product(
                asin="cheap_low_quality",
                title="Cheap Mouse",
                price=5.0,
                url="https://example.com/cheap",
                rating=2.0,
                reviews_count=3,
                features=["basic"],
                categories=["Electronics"]
            ),
            Product(
                asin="mid_range",
                title="Professional Keyboard",
                price=75.0,
                url="https://example.com/mid",
                rating=4.5,
                reviews_count=120,
                features=["professional", "office", "business"],
                categories=["Electronics", "Office"]
            ),
            Product(
                asin="expensive_premium",
                title="Premium Ergonomic Desk",
                price=500.0,
                url="https://example.com/premium",
                rating=4.9,
                reviews_count=500,
                features=["ergonomic", "professional", "premium"],
                categories=["Furniture", "Office"]
            ),
        ]

        recommendations = [
            Recommendation(product=p, score=0.8, explanation="Match")
            for p in products
        ]

        # Rank for professional with moderate budget
        ranked = rank_products(
            recommendations,
            weights=CompositeWeights(
                semantic=0.3,
                quality=0.3,
                persona=0.2,
                budget=0.2
            ),
            persona="professional",
            budget_min=50.0,
            budget_max=150.0
        )

        # Mid-range professional keyboard should rank first
        # - Within budget ✓
        # - Good quality ✓
        # - Professional persona match ✓
        assert ranked[0].product.asin == "mid_range"

        # Expensive desk should be penalized by budget
        # Cheap mouse should be penalized by quality
        assert ranked[0].score > ranked[1].score > ranked[2].score
