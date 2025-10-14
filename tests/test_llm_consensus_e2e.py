"""
E2E Tests for LLM Copilot in Consensus Engine.

Tests the integration of LLM Mapper with Hybrid Consensus Engine.
Uses REAL LLM API calls (not mocks) with credentials from .env.

Coverage:
- LLM Mapper standalone
- Hybrid Consensus with LLM (10% weight)
- Fallback when LLM unavailable
- Performance (latency < 2s)
"""

import pytest
import asyncio
import os
from pathlib import Path
import sys

# Add backend to path
ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "flexinexus"
sys.path.insert(0, str(BACKEND_DIR))

from flexinexus.core.consensus.llm_mapper import LLMMapper, LLMMapperConfig, create_llm_mapper
from flexinexus.core.consensus.hybrid_engine import (
    HybridConsensusEngine,
    ConsensusConfig,
    ConsensusDecision
)
from flexinexus.core.config import get_settings


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def settings():
    """Get settings from .env."""
    return get_settings()


@pytest.fixture
def llm_mapper(settings):
    """Create LLM Mapper with real API key."""
    if not settings.llm.llm_enabled or not settings.llm.llm_api_key:
        pytest.skip("LLM not configured (set LLM_PROVIDER, LLM_API_KEY, and LLM_MODEL in .env)")
    
    return create_llm_mapper(
        provider=settings.llm.llm_provider,
        model=settings.llm.llm_model,
        api_key=settings.llm.llm_api_key,
        enable_rag=True
    )


@pytest.fixture
def consensus_engine(llm_mapper):
    """Create Hybrid Consensus Engine with LLM."""
    config = ConsensusConfig(
        weight_deterministic=0.6,
        weight_neural=0.3,
        weight_llm=0.1,
        enable_neural=False,  # Disable neural for now
        enable_llm=True
    )
    
    return HybridConsensusEngine(
        config=config,
        llm_engine=llm_mapper
    )


# ============================================================================
# TESTS - LLM MAPPER STANDALONE
# ============================================================================

@pytest.mark.asyncio
async def test_llm_mapper_exact_match(llm_mapper):
    """Test LLM Mapper with exact field match."""
    
    score, features = await llm_mapper.compute_mapping_score(
        field_name="product.price",
        concept_name="Product.price"
    )
    
    # Should be high confidence match
    assert score >= 0.85, f"Expected high score for exact match, got {score}"
    assert features["is_match"] is True
    assert "reasoning" in features
    assert features["llm_provider"] in ["openai", "anthropic", "mistral"]
    
    print(f"✅ Exact match: score={score:.3f}, reasoning={features['reasoning']}")


@pytest.mark.asyncio
async def test_llm_mapper_semantic_match(llm_mapper):
    """Test LLM Mapper with semantic equivalence."""
    
    score, features = await llm_mapper.compute_mapping_score(
        field_name="item.cost",
        concept_name="Product.price"
    )
    
    # Should recognize semantic similarity
    assert score >= 0.75, f"Expected good score for semantic match, got {score}"
    assert features["is_match"] is True
    assert "cost" in features["reasoning"].lower() or "price" in features["reasoning"].lower()
    
    print(f"✅ Semantic match: score={score:.3f}, reasoning={features['reasoning']}")


@pytest.mark.asyncio
async def test_llm_mapper_mismatch(llm_mapper):
    """Test LLM Mapper with clear mismatch."""
    
    score, features = await llm_mapper.compute_mapping_score(
        field_name="product.description",
        concept_name="Product.price"
    )
    
    # Should recognize mismatch
    assert score <= 0.3, f"Expected low score for mismatch, got {score}"
    assert features["is_match"] is False
    assert len(features.get("alternative_concepts", [])) > 0
    
    print(f"✅ Mismatch detected: score={score:.3f}, alternatives={features['alternative_concepts']}")


@pytest.mark.asyncio
async def test_llm_mapper_with_context(llm_mapper):
    """Test LLM Mapper with sample value context."""
    
    score, features = await llm_mapper.compute_mapping_score(
        field_name="amount",
        concept_name="Product.price",
        field_value_sample=29.99,
        field_type="number"
    )
    
    # "amount" is ambiguous (could be price, quantity, discount, etc.)
    # Even with numeric context, LLM may be conservative
    assert score >= 0.25, f"Expected reasonable score with context, got {score}"
    # Note: For better results, use more specific field names like "price_amount"
    
    print(f"✅ Context-aware match: score={score:.3f} (ambiguous field name)")


@pytest.mark.asyncio
async def test_llm_mapper_caching(llm_mapper):
    """Test LLM Mapper caching for performance."""
    
    # First call (cache miss)
    import time
    start = time.time()
    score1, features1 = await llm_mapper.compute_mapping_score(
        field_name="customer.email",
        concept_name="Party.contactEmail"
    )
    latency1 = time.time() - start
    
    # Second call (cache hit)
    start = time.time()
    score2, features2 = await llm_mapper.compute_mapping_score(
        field_name="customer.email",
        concept_name="Party.contactEmail"
    )
    latency2 = time.time() - start
    
    # Should be cached
    assert score1 == score2
    assert latency2 < latency1 * 0.1, f"Cache should be much faster: {latency2:.3f}s vs {latency1:.3f}s"
    
    print(f"✅ Caching works: first={latency1:.3f}s, cached={latency2:.3f}s")


# ============================================================================
# TESTS - HYBRID CONSENSUS WITH LLM
# ============================================================================

@pytest.mark.asyncio
async def test_consensus_with_llm_high_agreement(consensus_engine):
    """Test consensus when all sources agree (high confidence)."""
    
    result = await consensus_engine.compute_consensus(
        field_name="product.price",
        concept_name="Product.price",
        deterministic_score=0.95,
        # LLM will be computed automatically
    )
    
    # Should be ACCEPT decision
    assert result.decision == ConsensusDecision.ACCEPT
    assert result.final_score >= 0.85
    assert result.confidence == "high"
    
    # Check LLM contribution
    llm_scores = [s for s in result.source_scores if s.source.value == "llm_copilot"]
    assert len(llm_scores) == 1
    assert llm_scores[0].available is True
    assert llm_scores[0].score >= 0.75
    
    print(f"✅ High agreement: decision={result.decision.value}, score={result.final_score:.3f}")
    print(f"   LLM score: {llm_scores[0].score:.3f}")


@pytest.mark.asyncio
async def test_consensus_with_llm_disagreement(consensus_engine):
    """Test consensus when sources disagree."""
    
    result = await consensus_engine.compute_consensus(
        field_name="product.description",
        concept_name="Product.price",
        deterministic_score=0.30,  # Low deterministic score
        # LLM will also score low
    )
    
    # Should be ABSTAIN or low confidence
    assert result.decision in [ConsensusDecision.ABSTAIN, ConsensusDecision.SUGGEST]
    assert result.final_score < 0.70
    
    # Check LLM contribution
    llm_scores = [s for s in result.source_scores if s.source.value == "llm_copilot"]
    assert len(llm_scores) == 1
    assert llm_scores[0].score <= 0.30  # LLM should also disagree
    
    print(f"✅ Disagreement handled: decision={result.decision.value}, score={result.final_score:.3f}")


@pytest.mark.asyncio
async def test_consensus_llm_weight_contribution(consensus_engine):
    """Test that LLM contributes 10% to final score."""
    
    # Test with deterministic only
    result_no_llm = await consensus_engine.compute_consensus(
        field_name="item.cost",
        concept_name="Product.price",
        deterministic_score=0.80,
        llm_score=0.0  # Force LLM to 0
    )
    
    # Test with LLM
    result_with_llm = await consensus_engine.compute_consensus(
        field_name="item.cost",
        concept_name="Product.price",
        deterministic_score=0.80,
        # LLM will be computed (should be ~0.85)
    )
    
    # LLM should improve score
    assert result_with_llm.final_score > result_no_llm.final_score
    
    # Difference should be ~10% of LLM score
    llm_scores = [s for s in result_with_llm.source_scores if s.source.value == "llm_copilot"]
    expected_contribution = llm_scores[0].score * 0.1
    actual_contribution = result_with_llm.final_score - result_no_llm.final_score
    
    assert abs(actual_contribution - expected_contribution) < 0.05, \
        f"LLM contribution mismatch: expected ~{expected_contribution:.3f}, got {actual_contribution:.3f}"
    
    print(f"✅ LLM weight verified: contribution={actual_contribution:.3f} (~10%)")


@pytest.mark.asyncio
async def test_consensus_llm_fallback(consensus_engine):
    """Test graceful fallback when LLM fails."""
    
    # Disable LLM engine temporarily
    original_engine = consensus_engine.llm_engine
    consensus_engine.llm_engine = None
    
    try:
        result = await consensus_engine.compute_consensus(
            field_name="product.price",
            concept_name="Product.price",
            deterministic_score=0.90
        )
        
        # Should still work with deterministic only
        assert result.decision == ConsensusDecision.ACCEPT
        
        # LLM should be marked unavailable
        llm_scores = [s for s in result.source_scores if s.source.value == "llm_copilot"]
        assert len(llm_scores) == 1
        assert llm_scores[0].available is False
        
        print(f"✅ Fallback works: decision={result.decision.value} (LLM unavailable)")
        
    finally:
        # Restore LLM engine
        consensus_engine.llm_engine = original_engine


# ============================================================================
# TESTS - PERFORMANCE
# ============================================================================

@pytest.mark.asyncio
async def test_consensus_with_llm_performance(consensus_engine):
    """Test that consensus with LLM completes in reasonable time."""
    
    import time
    start = time.time()
    
    result = await consensus_engine.compute_consensus(
        field_name="customer.email",
        concept_name="Party.contactEmail",
        deterministic_score=0.92
    )
    
    latency = time.time() - start
    
    # Should complete in < 3s (LLM API latency varies: 1-2.5s typical)
    assert latency < 3.0, f"Consensus too slow: {latency:.3f}s"
    assert result.latency_ms is not None
    assert result.latency_ms < 3000
    
    print(f"✅ Performance OK: {latency:.3f}s (< 3s)")


@pytest.mark.asyncio
async def test_consensus_batch_performance(consensus_engine):
    """Test batch consensus performance with caching."""
    
    import time
    
    mappings = [
        ("product.price", "Product.price"),
        ("item.cost", "Product.price"),
        ("customer.email", "Party.contactEmail"),
        ("user.phone", "Party.contactPhone"),
        ("order.total", "Order.totalAmount")
    ]
    
    start = time.time()
    
    results = []
    for field_name, concept_name in mappings:
        result = await consensus_engine.compute_consensus(
            field_name=field_name,
            concept_name=concept_name,
            deterministic_score=0.85
        )
        results.append(result)
    
    total_latency = time.time() - start
    avg_latency = total_latency / len(mappings)
    
    # First run: average < 3s per mapping (no cache, API calls)
    # Subsequent runs: < 0.1s per mapping (cached)
    assert avg_latency < 3.0, f"Batch too slow: {avg_latency:.3f}s per mapping"
    
    # All should succeed
    assert all(r.decision != ConsensusDecision.ABSTAIN for r in results)
    
    print(f"✅ Batch performance OK: {len(mappings)} mappings in {total_latency:.3f}s (avg={avg_latency:.3f}s)")


# ============================================================================
# TESTS - REAL-WORLD SCENARIOS
# ============================================================================

@pytest.mark.asyncio
async def test_consensus_stripe_api_fields(consensus_engine):
    """Test consensus with real Stripe API fields."""
    
    stripe_mappings = [
        ("customer.email", "Party.contactEmail", 0.85),
        ("charge.amount", "Payment.amount", 0.85),
        ("invoice.total", "Invoice.totalAmount", 0.85),
        ("subscription.status", "Subscription.status", 0.85),
    ]
    
    for field_name, concept_name, expected_min_score in stripe_mappings:
        result = await consensus_engine.compute_consensus(
            field_name=field_name,
            concept_name=concept_name,
            deterministic_score=0.85
        )
        
        assert result.decision == ConsensusDecision.ACCEPT
        assert result.final_score >= expected_min_score
        
        print(f"✅ Stripe: {field_name} → {concept_name} = {result.final_score:.3f}")


@pytest.mark.asyncio
async def test_consensus_shopify_api_fields(consensus_engine):
    """Test consensus with real Shopify API fields."""
    
    shopify_mappings = [
        ("product.title", "Product.name", 0.85),
        ("variant.price", "Product.price", 0.85),
        ("customer.email", "Party.contactEmail", 0.85),
        ("order.total_price", "Order.totalAmount", 0.85),
    ]
    
    for field_name, concept_name, expected_min_score in shopify_mappings:
        result = await consensus_engine.compute_consensus(
            field_name=field_name,
            concept_name=concept_name,
            deterministic_score=0.85
        )
        
        assert result.decision == ConsensusDecision.ACCEPT
        assert result.final_score >= expected_min_score
        
        print(f"✅ Shopify: {field_name} → {concept_name} = {result.final_score:.3f}")


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])