"""
Unit tests for E-commerce Pack - Scoring Service.

Tests granular product attribute scoring functions.
"""

import pytest
import math
from typing import Dict

from flexinexus.core.models.products import Product
from flexinexus.packs.ecommerce.services.scoring_service import (
    ProductScorer,
    ScoringConfig,
    ScoringStrategy,
    normalize,
    sigmoid,
    score_quality,
    score_availability,
    score_price_competitiveness,
    score_freshness,
    score_category_relevance,
    score_brand_reputation,
)


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def high_quality_product():
    """High quality product with excellent ratings."""
    return Product(
        asin="hq1",
        title="Premium Laptop",
        price=1200.0,
        url="https://example.com/laptop",
        image="https://example.com/laptop.jpg",
        rating=4.8,
        reviews_count=500,
        features=["fast", "reliable", "professional"],
        categories=["Electronics", "Computers", "Laptops"],
        brand="Dell"
    )


@pytest.fixture
def low_quality_product():
    """Low quality product with poor ratings."""
    return Product(
        asin="lq1",
        title="Cheap Headphones",
        price=10.0,
        url="https://example.com/headphones",
        rating=2.0,
        reviews_count=5,
        features=["basic", "budget"],
        categories=["Electronics", "Audio"],
        brand="NoName"
    )


@pytest.fixture
def incomplete_product():
    """Product with missing information."""
    return Product(
        asin="inc1",
        title="Mystery Item",
        price=None,
        url=None,
        image=None,
        rating=None,
        reviews_count=None,
        features=[],
        categories=[],
        brand=None
    )


@pytest.fixture
def known_brands():
    """Known brands database."""
    return {
        "Apple": 0.95,
        "Samsung": 0.90,
        "Dell": 0.85,
        "Sony": 0.88,
        "Nike": 0.92,
        "Adidas": 0.90,
    }


# ============================================================================
# Test Utility Functions
# ============================================================================

class TestNormalize:
    """Test normalize utility function."""

    def test_normalize_mid_value(self):
        """Test normalizing value in middle of range."""
        result = normalize(50.0, 0.0, 100.0)
        assert result == 0.5

    def test_normalize_min_value(self):
        """Test normalizing minimum value."""
        result = normalize(0.0, 0.0, 100.0)
        assert result == 0.0

    def test_normalize_max_value(self):
        """Test normalizing maximum value."""
        result = normalize(100.0, 0.0, 100.0)
        assert result == 1.0

    def test_normalize_below_range(self):
        """Test normalizing value below range."""
        result = normalize(-10.0, 0.0, 100.0)
        assert result == 0.0

    def test_normalize_above_range(self):
        """Test normalizing value above range."""
        result = normalize(150.0, 0.0, 100.0)
        assert result == 1.0

    def test_normalize_equal_min_max(self):
        """Test normalizing when min equals max."""
        result = normalize(50.0, 50.0, 50.0)
        assert result == 0.5  # Neutral


class TestSigmoid:
    """Test sigmoid utility function."""

    def test_sigmoid_at_midpoint(self):
        """Test sigmoid at midpoint."""
        result = sigmoid(0.0, midpoint=0.0)
        assert abs(result - 0.5) < 0.01

    def test_sigmoid_below_midpoint(self):
        """Test sigmoid below midpoint."""
        result = sigmoid(-5.0, midpoint=0.0)
        assert result < 0.5

    def test_sigmoid_above_midpoint(self):
        """Test sigmoid above midpoint."""
        result = sigmoid(5.0, midpoint=0.0)
        assert result > 0.5

    def test_sigmoid_steepness(self):
        """Test sigmoid steepness parameter."""
        gentle = sigmoid(1.0, midpoint=0.0, steepness=0.5)
        steep = sigmoid(1.0, midpoint=0.0, steepness=2.0)
        # Steeper curve should be more extreme
        assert steep > gentle

    def test_sigmoid_overflow_protection(self):
        """Test sigmoid handles extreme values."""
        result_low = sigmoid(-1000.0, midpoint=0.0)
        result_high = sigmoid(1000.0, midpoint=0.0)
        assert result_low == 0.0
        assert result_high == 1.0


# ============================================================================
# Test Score Quality
# ============================================================================

class TestScoreQuality:
    """Test quality scoring function."""

    def test_high_quality_high_reviews(self, high_quality_product):
        """Test scoring high quality product with many reviews."""
        score = score_quality(high_quality_product)
        # 4.8/5 * 0.6 (rating weight) + full confidence * 0.4 (reviews weight)
        # With 500 reviews, should have maximum confidence
        assert score > 0.8

    def test_low_quality_few_reviews(self, low_quality_product):
        """Test scoring low quality product with few reviews."""
        score = score_quality(low_quality_product)
        # 2.0/5 rating with only 5 reviews
        assert score < 0.3

    def test_no_rating_no_reviews(self, incomplete_product):
        """Test scoring product with no rating or reviews."""
        score = score_quality(incomplete_product)
        assert score == 0.0

    def test_high_rating_no_reviews(self):
        """Test high rating but no reviews (low confidence)."""
        product = Product(
            id="test",
            title="Test Product",
            rating=5.0,
            reviews_count=0
        )
        score = score_quality(product)
        # High rating but zero reviews = zero confidence
        assert score == 0.0

    def test_review_confidence_thresholds(self):
        """Test different review count confidence levels."""
        # Few reviews (< 20)
        product_few = Product(id="p1", title="P1", rating=4.0, reviews_count=10)
        score_few = score_quality(product_few)

        # Medium reviews (20-99)
        product_med = Product(id="p2", title="P2", rating=4.0, reviews_count=50)
        score_med = score_quality(product_med)

        # Many reviews (100+)
        product_many = Product(id="p3", title="P3", rating=4.0, reviews_count=200)
        score_many = score_quality(product_many)

        # More reviews should increase confidence
        assert score_few < score_med < score_many

    def test_custom_weights(self):
        """Test quality scoring with custom weights."""
        product = Product(id="test", title="Test", rating=4.0, reviews_count=100)

        # Favor rating over reviews
        score_rating = score_quality(product, rating_weight=0.9, reviews_weight=0.1)

        # Favor reviews over rating
        score_reviews = score_quality(product, rating_weight=0.1, reviews_weight=0.9)

        # Both should be positive but different
        assert score_rating != score_reviews
        assert 0 < score_rating < 1
        assert 0 < score_reviews < 1

    def test_min_reviews_for_confidence(self):
        """Test custom minimum reviews threshold."""
        product = Product(id="test", title="Test", rating=4.0, reviews_count=30)

        # Low threshold (30 should have full confidence)
        score_low_threshold = score_quality(product, min_reviews_for_confidence=30)

        # High threshold (30 should have partial confidence)
        score_high_threshold = score_quality(product, min_reviews_for_confidence=100)

        # Lower threshold should give higher confidence
        assert score_low_threshold >= score_high_threshold


# ============================================================================
# Test Score Availability
# ============================================================================

class TestScoreAvailability:
    """Test availability scoring function."""

    def test_fully_available(self, high_quality_product):
        """Test fully available product (URL, price, image)."""
        score = score_availability(high_quality_product)
        assert score == 1.0

    def test_no_availability_info(self, incomplete_product):
        """Test product with no availability info."""
        score = score_availability(incomplete_product)
        assert score < 0.5

    def test_url_only(self):
        """Test product with URL but no price or image."""
        product = Product(
            id="test",
            title="Test",
            url="https://example.com/product",
            price=None,
            image=None
        )
        score = score_availability(product, check_url=True, check_price=True, check_image=True)
        # 1 out of 3 checks pass
        assert abs(score - 0.333) < 0.01

    def test_custom_checks(self):
        """Test availability with custom checks."""
        product = Product(
            id="test",
            title="Test",
            url="https://example.com/product",
            price=50.0,
            image=None
        )

        # Only check URL and price
        score = score_availability(product, check_url=True, check_price=True, check_image=False)
        assert score == 1.0  # 2 out of 2 checks pass

    def test_zero_price(self):
        """Test that zero price is considered unavailable."""
        product = Product(
            id="test",
            title="Test",
            url="https://example.com/product",
            price=0.0,
            image="https://example.com/image.jpg"
        )
        score = score_availability(product)
        # URL and image yes, but price is 0 (considered missing)
        assert score < 1.0

    def test_no_checks_requested(self):
        """Test when no checks are requested."""
        product = Product(id="test", title="Test")
        score = score_availability(product, check_url=False, check_price=False, check_image=False)
        assert score == 1.0  # No checks = assume available


# ============================================================================
# Test Score Price Competitiveness
# ============================================================================

class TestScorePriceCompetitiveness:
    """Test price competitiveness scoring function."""

    def test_no_price(self, incomplete_product):
        """Test scoring product with no price."""
        score = score_price_competitiveness(incomplete_product)
        assert score == 0.3  # Neutral

    def test_no_market_data(self, high_quality_product):
        """Test scoring with no market data."""
        score = score_price_competitiveness(high_quality_product)
        assert score == 0.5  # Neutral

    def test_below_market_average(self):
        """Test product priced below market average."""
        product = Product(id="test", title="Test", price=40.0)
        score = score_price_competitiveness(product, market_average=50.0)
        # Below average should score high (0.7-1.0 range)
        assert score > 0.7

    def test_at_market_average(self):
        """Test product priced at market average."""
        product = Product(id="test", title="Test", price=50.0)
        score = score_price_competitiveness(product, market_average=50.0)
        # At average should score high
        assert score > 0.7

    def test_slightly_above_average(self):
        """Test product priced slightly above average."""
        product = Product(id="test", title="Test", price=55.0)
        score = score_price_competitiveness(product, market_average=50.0)
        # Within 20% of average should score 0.7
        assert score == 0.7

    def test_moderately_above_average(self):
        """Test product priced moderately above average."""
        product = Product(id="test", title="Test", price=70.0)
        score = score_price_competitiveness(product, market_average=50.0)
        # 20-50% above average should score 0.4
        assert score == 0.4

    def test_far_above_average(self):
        """Test product priced far above average."""
        product = Product(id="test", title="Test", price=100.0)
        score = score_price_competitiveness(product, market_average=50.0)
        # More than 50% above average should score 0.2
        assert score == 0.2

    def test_within_market_range(self):
        """Test product priced within market range."""
        product = Product(id="test", title="Test", price=50.0)
        score = score_price_competitiveness(
            product,
            market_min=30.0,
            market_max=100.0
        )
        # Within range, lower prices score better
        assert 0.6 <= score <= 1.0

    def test_below_market_min_but_reasonable(self):
        """Test product priced below minimum but not suspicious."""
        product = Product(id="test", title="Test", price=25.0)
        score = score_price_competitiveness(
            product,
            market_min=30.0,
            market_max=100.0
        )
        # Below min but above 50% of min = good deal
        assert score == 0.8

    def test_suspiciously_cheap(self):
        """Test suspiciously cheap product."""
        product = Product(id="test", title="Test", price=10.0)
        score = score_price_competitiveness(
            product,
            market_min=30.0,
            market_max=100.0
        )
        # Less than 50% of minimum = suspicious
        assert score == 0.3

    def test_above_market_max(self):
        """Test product priced above maximum."""
        product = Product(id="test", title="Test", price=150.0)
        score = score_price_competitiveness(
            product,
            market_min=30.0,
            market_max=100.0
        )
        # More than 20% above max = too expensive
        assert score == 0.2

    def test_slightly_above_max(self):
        """Test product slightly above maximum."""
        product = Product(id="test", title="Test", price=110.0)
        score = score_price_competitiveness(
            product,
            market_min=30.0,
            market_max=100.0
        )
        # Within 20% above max = acceptable
        assert score == 0.5


# ============================================================================
# Test Score Category Relevance
# ============================================================================

class TestScoreCategoryRelevance:
    """Test category relevance scoring function."""

    def test_perfect_match(self, high_quality_product):
        """Test product with perfect category match."""
        # Product categories: ["Electronics", "Computers", "Laptops"]
        score = score_category_relevance(
            high_quality_product,
            target_categories=["Electronics", "Computers"]
        )
        # Both target categories match
        assert score == 1.0

    def test_partial_match(self, high_quality_product):
        """Test product with partial category match."""
        score = score_category_relevance(
            high_quality_product,
            target_categories=["Electronics", "Gaming", "Accessories"]
        )
        # Only 1 out of 3 matches
        assert abs(score - 0.333) < 0.01

    def test_no_match(self, high_quality_product):
        """Test product with no category match."""
        score = score_category_relevance(
            high_quality_product,
            target_categories=["Clothing", "Shoes"]
        )
        assert score == 0.0

    def test_no_target_categories(self, high_quality_product):
        """Test with no target categories."""
        score = score_category_relevance(high_quality_product, target_categories=None)
        assert score == 0.5  # Neutral

    def test_no_product_categories(self):
        """Test product with no categories."""
        product = Product(id="test", title="Test", categories=[])
        score = score_category_relevance(
            product,
            target_categories=["Electronics"]
        )
        assert score == 0.5  # Neutral

    def test_case_insensitive_matching(self):
        """Test case-insensitive category matching."""
        product = Product(
            id="test",
            title="Test",
            categories=["electronics", "COMPUTERS"]
        )
        score = score_category_relevance(
            product,
            target_categories=["Electronics", "computers"]
        )
        # Should match despite case differences
        assert score == 1.0

    def test_substring_matching(self):
        """Test substring matching in categories."""
        product = Product(
            id="test",
            title="Test",
            categories=["Men's Clothing", "Athletic Shoes"]
        )
        score = score_category_relevance(
            product,
            target_categories=["Clothing", "Shoes"]
        )
        # Both should match as substrings
        assert score == 1.0


# ============================================================================
# Test Score Brand Reputation
# ============================================================================

class TestScoreBrandReputation:
    """Test brand reputation scoring function."""

    def test_no_brand(self, incomplete_product):
        """Test product with no brand."""
        score = score_brand_reputation(incomplete_product)
        assert score == 0.5  # Neutral

    def test_brand_with_no_database(self, high_quality_product):
        """Test product with brand but no brand database."""
        score = score_brand_reputation(high_quality_product, known_brands=None)
        # Having a brand is better than not having one
        assert score == 0.7

    def test_known_brand_high_reputation(self, high_quality_product, known_brands):
        """Test known brand with high reputation."""
        # Product brand is "Dell" (0.85 in known_brands)
        score = score_brand_reputation(high_quality_product, known_brands=known_brands)
        assert score == 0.85

    def test_unknown_brand_with_database(self, known_brands):
        """Test unknown brand when database is provided."""
        product = Product(id="test", title="Test", brand="UnknownBrand")
        score = score_brand_reputation(product, known_brands=known_brands)
        # Brand not in database
        assert score == 0.5

    def test_case_insensitive_brand_matching(self, known_brands):
        """Test case-insensitive brand matching."""
        product = Product(id="test", title="Test", brand="dell")  # lowercase
        score = score_brand_reputation(product, known_brands=known_brands)
        # Should match "Dell" despite case difference
        assert score == 0.85

    def test_brand_substring_matching(self, known_brands):
        """Test brand substring matching."""
        product = Product(id="test", title="Test", brand="Dell Computers Inc.")
        score = score_brand_reputation(product, known_brands=known_brands)
        # Should match "Dell" as substring
        assert score == 0.85


# ============================================================================
# Test Score Freshness
# ============================================================================

class TestScoreFreshness:
    """Test freshness scoring function."""

    def test_freshness_not_implemented(self, high_quality_product):
        """Test that freshness scoring returns neutral score (not yet implemented)."""
        score = score_freshness(high_quality_product)
        # Not implemented yet, should return neutral
        assert score == 0.5


# ============================================================================
# Test ScoringConfig
# ============================================================================

class TestScoringConfig:
    """Test ScoringConfig dataclass."""

    def test_default_config(self):
        """Test default configuration values."""
        config = ScoringConfig()
        assert config.rating_weight == 0.6
        assert config.reviews_weight == 0.4
        assert config.min_reviews_for_confidence == 20
        assert config.known_brands is None
        assert config.target_categories is None

    def test_custom_config(self):
        """Test custom configuration values."""
        config = ScoringConfig(
            rating_weight=0.7,
            reviews_weight=0.3,
            min_reviews_for_confidence=50,
            known_brands={"Apple": 0.95},
            target_categories=["Electronics"]
        )
        assert config.rating_weight == 0.7
        assert config.reviews_weight == 0.3
        assert config.min_reviews_for_confidence == 50
        assert config.known_brands == {"Apple": 0.95}
        assert config.target_categories == ["Electronics"]


# ============================================================================
# Test ProductScorer Class
# ============================================================================

class TestProductScorer:
    """Test ProductScorer class."""

    def test_scorer_initialization(self):
        """Test scorer initialization with default config."""
        scorer = ProductScorer()
        assert scorer.config.rating_weight == 0.6
        assert scorer.config.reviews_weight == 0.4

    def test_scorer_custom_config(self):
        """Test scorer initialization with custom config."""
        config = ScoringConfig(
            rating_weight=0.8,
            reviews_weight=0.2
        )
        scorer = ProductScorer(config=config)
        assert scorer.config.rating_weight == 0.8

    def test_score_quality_method(self, high_quality_product):
        """Test ProductScorer quality scoring method."""
        scorer = ProductScorer()
        score = scorer.score_quality(high_quality_product)
        assert 0.0 <= score <= 1.0
        assert score > 0.7  # High quality should score well

    def test_score_availability_method(self, high_quality_product):
        """Test ProductScorer availability scoring method."""
        scorer = ProductScorer()
        score = scorer.score_availability(high_quality_product)
        assert score == 1.0  # Fully available

    def test_score_price_competitiveness_method(self):
        """Test ProductScorer price competitiveness method."""
        scorer = ProductScorer()
        product = Product(id="test", title="Test", price=50.0)
        score = scorer.score_price_competitiveness(
            product,
            market_average=60.0
        )
        assert score > 0.7  # Below average should score well

    def test_score_category_relevance_method(self, high_quality_product):
        """Test ProductScorer category relevance method."""
        config = ScoringConfig(target_categories=["Electronics", "Computers"])
        scorer = ProductScorer(config=config)
        score = scorer.score_category_relevance(high_quality_product)
        assert score == 1.0  # Perfect match

    def test_score_brand_reputation_method(self, high_quality_product, known_brands):
        """Test ProductScorer brand reputation method."""
        config = ScoringConfig(known_brands=known_brands)
        scorer = ProductScorer(config=config)
        score = scorer.score_brand_reputation(high_quality_product)
        assert score == 0.85  # Dell's reputation

    def test_score_all_basic(self, high_quality_product):
        """Test scoring all attributes at once."""
        scorer = ProductScorer()
        scores = scorer.score_all(high_quality_product)

        # Should return dict with all basic scores
        assert 'quality' in scores
        assert 'availability' in scores
        assert 'category_relevance' in scores
        assert 'brand_reputation' in scores

        # All scores should be in valid range
        for score_name, score_value in scores.items():
            assert 0.0 <= score_value <= 1.0

    def test_score_all_with_market_data(self, high_quality_product):
        """Test scoring all attributes with market data."""
        scorer = ProductScorer()
        scores = scorer.score_all(
            high_quality_product,
            market_average=1000.0,
            market_min=800.0,
            market_max=1500.0
        )

        # Should include price competitiveness
        assert 'price_competitiveness' in scores
        assert 0.0 <= scores['price_competitiveness'] <= 1.0

    def test_score_all_with_config(self, high_quality_product, known_brands):
        """Test scoring all with configured settings."""
        config = ScoringConfig(
            known_brands=known_brands,
            target_categories=["Electronics", "Computers"]
        )
        scorer = ProductScorer(config=config)
        scores = scorer.score_all(high_quality_product)

        # Category and brand scores should use config
        assert scores['category_relevance'] == 1.0
        assert scores['brand_reputation'] == 0.85


# ============================================================================
# Integration Tests
# ============================================================================

class TestScoringIntegration:
    """Integration tests for complete scoring workflows."""

    def test_complete_product_evaluation(self):
        """Test complete product evaluation workflow."""
        # Create product
        product = Product(
            id="test_product",
            title="Apple MacBook Pro",
            price=2000.0,
            url="https://example.com/macbook",
            image="https://example.com/macbook.jpg",
            rating=4.7,
            reviews_count=1500,
            features=["professional", "powerful", "reliable"],
            categories=["Electronics", "Computers", "Laptops"],
            brand="Apple"
        )

        # Create scorer with config
        known_brands = {"Apple": 0.95, "Dell": 0.85}
        target_categories = ["Electronics", "Computers"]

        config = ScoringConfig(
            known_brands=known_brands,
            target_categories=target_categories
        )
        scorer = ProductScorer(config=config)

        # Get all scores
        scores = scorer.score_all(
            product,
            market_average=1800.0,
            market_min=1500.0,
            market_max=2500.0
        )

        # Verify all scores are present and reasonable
        assert scores['quality'] > 0.8  # High rating, many reviews
        assert scores['availability'] == 1.0  # Has URL, price, image
        assert scores['category_relevance'] == 1.0  # Perfect category match
        assert scores['brand_reputation'] == 0.95  # Apple brand
        assert scores['price_competitiveness'] > 0.7  # Slightly above average but in range

        # Calculate composite score
        composite = (
            scores['quality'] * 0.3 +
            scores['availability'] * 0.1 +
            scores['category_relevance'] * 0.2 +
            scores['brand_reputation'] * 0.2 +
            scores['price_competitiveness'] * 0.2
        )

        # Should be high quality overall
        assert composite > 0.85

    def test_comparing_multiple_products(self, known_brands):
        """Test comparing multiple products with scoring."""
        products = [
            Product(
                id="premium",
                title="Premium Brand Laptop",
                price=2000.0,
                url="https://example.com/premium",
                rating=4.8,
                reviews_count=500,
                categories=["Electronics", "Computers"],
                brand="Apple"
            ),
            Product(
                id="midrange",
                title="Mid-Range Laptop",
                price=1000.0,
                url="https://example.com/midrange",
                rating=4.2,
                reviews_count=150,
                categories=["Electronics", "Computers"],
                brand="Dell"
            ),
            Product(
                id="budget",
                title="Budget Laptop",
                price=500.0,
                url="https://example.com/budget",
                rating=3.5,
                reviews_count=50,
                categories=["Electronics", "Computers"],
                brand="NoName"
            ),
        ]

        config = ScoringConfig(
            known_brands=known_brands,
            target_categories=["Electronics", "Computers"]
        )
        scorer = ProductScorer(config=config)

        # Score all products
        product_scores = []
        for product in products:
            scores = scorer.score_all(
                product,
                market_average=1200.0,
                market_min=500.0,
                market_max=2500.0
            )

            # Calculate weighted composite
            composite = (
                scores['quality'] * 0.4 +
                scores['brand_reputation'] * 0.3 +
                scores['price_competitiveness'] * 0.3
            )

            product_scores.append((product.id, composite))

        # Sort by composite score
        product_scores.sort(key=lambda x: x[1], reverse=True)

        # Premium should rank first (highest quality and brand)
        # Even though it's most expensive, quality and brand compensate
        assert product_scores[0][0] == "premium"

        # All scores should be in valid range
        for product_id, score in product_scores:
            assert 0.0 <= score <= 1.0


# ============================================================================
# Test ScoringStrategy Enum
# ============================================================================

class TestScoringStrategy:
    """Test ScoringStrategy enum."""

    def test_strategy_values(self):
        """Test strategy enum values."""
        assert ScoringStrategy.LINEAR.value == "linear"
        assert ScoringStrategy.LOGARITHMIC.value == "logarithmic"
        assert ScoringStrategy.SIGMOID.value == "sigmoid"
        assert ScoringStrategy.THRESHOLD.value == "threshold"

    def test_strategy_members(self):
        """Test all strategy members are present."""
        strategies = list(ScoringStrategy)
        assert len(strategies) == 4
        assert ScoringStrategy.LINEAR in strategies
        assert ScoringStrategy.LOGARITHMIC in strategies
        assert ScoringStrategy.SIGMOID in strategies
        assert ScoringStrategy.THRESHOLD in strategies
