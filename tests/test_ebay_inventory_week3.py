"""
Tests for eBay Inventory Mapping Wrapper - Week 3 Implementation.

Tests recommendation engine and recommendation service.
"""

import pytest
from decimal import Decimal


# ============================================================================
# TEST: RECOMMENDATION ENGINE IMPORTS
# ============================================================================

def test_recommendation_engine_imports():
    """Test that recommendation engine components can be imported."""
    from flexinexus.wrappers.ebay_inventory.recommendation_engine import (
        EbayMappingRecommendationEngine,
        ProductMatch,
        MappingRecommendationResult,
        get_ebay_recommendation_engine,
    )
    
    assert EbayMappingRecommendationEngine is not None
    assert ProductMatch is not None
    assert MappingRecommendationResult is not None
    assert get_ebay_recommendation_engine is not None


def test_recommendation_service_imports():
    """Test that recommendation service components can be imported."""
    from flexinexus.wrappers.ebay_inventory.recommendation_service import (
        RecommendationService,
        get_recommendation_service,
    )
    
    assert RecommendationService is not None
    assert get_recommendation_service is not None


# ============================================================================
# TEST: PRODUCT MATCH MODEL
# ============================================================================

def test_product_match_model():
    """Test ProductMatch model creation and validation."""
    from flexinexus.wrappers.ebay_inventory.recommendation_engine import ProductMatch
    
    product = ProductMatch(
        product_id="B0CHX1W1XY",
        product_title="Apple iPhone 15 Pro Max 256GB",
        product_description="Latest iPhone",
        price=1199.99,
        currency="USD",
        category="Cell Phones",
        brand="Apple",
        upc="195949038864",
        availability_status="IN_STOCK"
    )
    
    assert product.product_id == "B0CHX1W1XY"
    assert product.product_title == "Apple iPhone 15 Pro Max 256GB"
    assert product.price == 1199.99
    assert product.currency == "USD"
    assert product.brand == "Apple"


# ============================================================================
# TEST: RECOMMENDATION ENGINE
# ============================================================================

@pytest.mark.asyncio
async def test_recommendation_engine_initialization():
    """Test recommendation engine initialization."""
    from flexinexus.wrappers.ebay_inventory.recommendation_engine import (
        EbayMappingRecommendationEngine
    )
    from flexinexus.core.consensus.hybrid_engine import ConsensusConfig
    
    # Create engine with custom config
    config = ConsensusConfig(
        weight_deterministic=0.6,
        weight_llm=0.4,
        weight_neural=0.0
    )
    
    engine = EbayMappingRecommendationEngine(consensus_config=config)
    
    assert engine is not None
    assert engine.consensus_engine is not None
    assert engine.product_ranker is not None


@pytest.mark.asyncio
async def test_recommendation_engine_get_recommendations():
    """Test recommendation engine get_recommendations method."""
    from flexinexus.wrappers.ebay_inventory.recommendation_engine import (
        EbayMappingRecommendationEngine,
        ProductMatch,
    )
    
    engine = EbayMappingRecommendationEngine()
    
    # Create test candidates
    candidates = [
        ProductMatch(
            product_id="B0CHX1W1XY",
            product_title="Apple iPhone 15 Pro Max 256GB Natural Titanium",
            price=1199.99,
            currency="USD",
            category="Cell Phones",
            brand="Apple",
            upc="195949038864",
            mpn="MU773LL/A",
            availability_status="IN_STOCK"
        ),
        ProductMatch(
            product_id="B0CHX2W2YZ",
            product_title="Apple iPhone 15 Pro Max 512GB",
            price=1399.99,
            currency="USD",
            category="Cell Phones",
            brand="Apple",
            availability_status="IN_STOCK"
        ),
    ]
    
    # Get recommendations
    recommendations = await engine.get_recommendations(
        ebay_item_id="123456789",
        ebay_item_title="Apple iPhone 15 Pro Max 256GB Natural Titanium",
        ebay_item_price=1199.99,
        target_marketplace="AMAZON",
        candidate_products=candidates,
        ebay_item_category="Cell Phones",
        ebay_item_brand="Apple",
        ebay_item_identifiers={"upc": "195949038864", "mpn": "MU773LL/A"},
        max_recommendations=10
    )
    
    assert len(recommendations) > 0
    assert recommendations[0].ebay_item_id == "123456789"
    assert recommendations[0].target_marketplace == "AMAZON"
    assert recommendations[0].confidence_score >= 0.0
    assert recommendations[0].confidence_score <= 1.0
    
    # First recommendation should have highest confidence
    assert recommendations[0].confidence_score >= recommendations[-1].confidence_score


# ============================================================================
# TEST: RECOMMENDATION SERVICE
# ============================================================================

@pytest.mark.asyncio
async def test_recommendation_service_initialization():
    """Test recommendation service initialization."""
    from flexinexus.wrappers.ebay_inventory.recommendation_service import (
        RecommendationService
    )
    from flexinexus.wrappers.ebay_inventory.recommendation_engine import (
        EbayMappingRecommendationEngine
    )
    
    engine = EbayMappingRecommendationEngine()
    service = RecommendationService(recommendation_engine=engine)
    
    assert service is not None
    assert service.recommendation_engine is not None


@pytest.mark.asyncio
async def test_recommendation_service_generate_recommendations():
    """Test recommendation service generate_recommendations method."""
    from flexinexus.wrappers.ebay_inventory.recommendation_service import (
        get_recommendation_service
    )
    
    service = await get_recommendation_service()
    
    # Generate recommendations (uses mock data)
    recommendations = await service.generate_recommendations(
        ebay_item_id="123456789",
        target_marketplace="AMAZON",
        limit=10,
        min_confidence=0.5
    )
    
    assert isinstance(recommendations, list)
    assert len(recommendations) > 0
    
    # Check recommendation structure
    rec = recommendations[0]
    assert rec.ebay_item_id == "123456789"
    assert rec.target_marketplace == "AMAZON"
    assert rec.confidence_score >= 0.5
    assert rec.target_product_id is not None
    assert rec.target_product_title is not None


# ============================================================================
# TEST: PACKAGE EXPORTS
# ============================================================================

def test_package_exports_week3():
    """Test that Week 3 components are exported from package."""
    from flexinexus.wrappers.ebay_inventory import (
        EbayMappingRecommendationEngine,
        ProductMatch,
        MappingRecommendationResult,
        get_ebay_recommendation_engine,
        RecommendationService,
        get_recommendation_service,
    )
    
    assert EbayMappingRecommendationEngine is not None
    assert ProductMatch is not None
    assert MappingRecommendationResult is not None
    assert get_ebay_recommendation_engine is not None
    assert RecommendationService is not None
    assert get_recommendation_service is not None


# ============================================================================
# TEST: SCORING FUNCTIONS
# ============================================================================

def test_title_similarity_scoring():
    """Test title similarity scoring."""
    from flexinexus.wrappers.ebay_inventory.recommendation_engine import (
        EbayMappingRecommendationEngine
    )
    
    engine = EbayMappingRecommendationEngine()
    
    # Exact match
    score1 = engine._compute_title_similarity(
        "Apple iPhone 15 Pro Max",
        "Apple iPhone 15 Pro Max"
    )
    assert score1 == 1.0
    
    # Partial match
    score2 = engine._compute_title_similarity(
        "Apple iPhone 15 Pro Max 256GB",
        "Apple iPhone 15 Pro Max"
    )
    assert score2 > 0.5
    assert score2 < 1.0
    
    # No match
    score3 = engine._compute_title_similarity(
        "Apple iPhone",
        "Samsung Galaxy"
    )
    assert score3 < 0.5


def test_price_similarity_scoring():
    """Test price similarity scoring."""
    from flexinexus.wrappers.ebay_inventory.recommendation_engine import (
        EbayMappingRecommendationEngine
    )
    
    engine = EbayMappingRecommendationEngine()
    
    # Exact match
    score1 = engine._compute_price_similarity(1199.99, 1199.99)
    assert score1 == 1.0
    
    # Within 5%
    score2 = engine._compute_price_similarity(1199.99, 1220.00)
    assert score2 >= 0.9
    
    # Within 10%
    score3 = engine._compute_price_similarity(1199.99, 1300.00)
    assert score3 >= 0.7
    
    # Large difference
    score4 = engine._compute_price_similarity(1199.99, 2000.00)
    assert score4 <= 0.5


def test_identifier_match_scoring():
    """Test identifier match scoring."""
    from flexinexus.wrappers.ebay_inventory.recommendation_engine import (
        EbayMappingRecommendationEngine
    )
    
    engine = EbayMappingRecommendationEngine()
    
    # UPC match
    score1 = engine._compute_identifier_match(
        {"upc": "195949038864"},
        {"upc": "195949038864"}
    )
    assert score1 == 1.0
    
    # No match
    score2 = engine._compute_identifier_match(
        {"upc": "123456789"},
        {"upc": "987654321"}
    )
    assert score2 == 0.0
    
    # Empty identifiers
    score3 = engine._compute_identifier_match({}, {})
    assert score3 == 0.0


# ============================================================================
# RUN TESTS
# ============================================================================

if __name__ == "__main__":
    print("=" * 80)
    print("WEEK 3 IMPLEMENTATION TESTS - eBay Inventory Mapping Wrapper")
    print("=" * 80)
    
    # Run synchronous tests
    print("\n✓ Testing recommendation engine imports...")
    test_recommendation_engine_imports()
    
    print("✓ Testing recommendation service imports...")
    test_recommendation_service_imports()
    
    print("✓ Testing ProductMatch model...")
    test_product_match_model()
    
    print("✓ Testing package exports...")
    test_package_exports_week3()
    
    print("✓ Testing title similarity scoring...")
    test_title_similarity_scoring()
    
    print("✓ Testing price similarity scoring...")
    test_price_similarity_scoring()
    
    print("✓ Testing identifier match scoring...")
    test_identifier_match_scoring()
    
    # Run async tests
    import asyncio
    
    print("\n✓ Testing recommendation engine initialization...")
    asyncio.run(test_recommendation_engine_initialization())
    
    print("✓ Testing recommendation engine get_recommendations...")
    asyncio.run(test_recommendation_engine_get_recommendations())
    
    print("✓ Testing recommendation service initialization...")
    asyncio.run(test_recommendation_service_initialization())
    
    print("✓ Testing recommendation service generate_recommendations...")
    asyncio.run(test_recommendation_service_generate_recommendations())
    
    print("\n" + "=" * 80)
    print("✅ ALL WEEK 3 TESTS PASSED!")
    print("=" * 80)

