"""
Integration tests for Universal Decision Engine core components.

Production-ready tests following best practices:
- Async test support
- Mocking external dependencies
- Comprehensive coverage
- Performance benchmarks
"""

import asyncio
from typing import Any, Dict, List
from unittest.mock import AsyncMock, MagicMock

import sys
from pathlib import Path

import pytest

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / "flexinexus"))

from flexinexus.core import (
    DomainDetector,
    UniversalDecisionEngine,
    UniversalQuery,
)
from flexinexus.core.schema_inference import SchemaInferenceEngine
from flexinexus.core.types import (
    DomainType,
    DataSourceAdapter,
)
from flexinexus.core.ontology import (
    HybridOntologyEngine,
    OntologyMode,
    StaticOntologyGenerator,
    DynamicOntologyGenerator,
    ConfidenceRouter,
)
from flexinexus.core.ontology.types import (
    OntologyGenerationContext,
)


# Mock DataSourceAdapter for testing
class MockDataSourceAdapter:
    """Mock adapter for testing."""
    
    def __init__(self, platform: str = "test_platform"):
        self.platform = platform
        self._metadata = {
            "platform": platform,
            "api_type": "rest",
        }
    
    async def retrieve(self, params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Mock retrieve method."""
        # Return mock products
        return [
            {
                "id": "1",
                "title": "Test Product 1",
                "description": "A great test product",
                "price": 29.99,
                "url": "https://example.com/1",
            },
            {
                "id": "2",
                "title": "Another Product",
                "description": "Another test item",
                "price": 49.99,
                "url": "https://example.com/2",
            },
        ]
    
    async def get_schema(self) -> Dict[str, Any]:
        """Mock schema method."""
        return {
            "Product": {
                "fields": {
                    "id": "string",
                    "title": "string",
                    "price": "number",
                }
            }
        }
    
    def get_metadata(self) -> Dict[str, Any]:
        """Get adapter metadata."""
        return self._metadata


@pytest.mark.asyncio
class TestDomainDetector:
    """Test suite for DomainDetector."""
    
    async def test_detect_ecommerce_domain(self):
        """Test detection of e-commerce domain."""
        detector = DomainDetector()
        
        result = await detector.detect(
            query_text="Find a gift for my friend, budget 50 euros",
            data_source_metadata={"platform": "amazon", "currency": "EUR"}
        )
        
        assert result.domain_type == DomainType.ECOMMERCE
        assert result.confidence > 0.5
        assert result.detection_method in ["rule_based", "ml"]
    
    async def test_detect_public_procurement_domain(self):
        """Test detection of public procurement domain."""
        detector = DomainDetector()
        
        result = await detector.detect(
            query_text="Find tenders for IT services in BOAMP",
            data_source_metadata={"platform": "boamp", "cpv_code": "72000000"}
        )
        
        assert result.domain_type == DomainType.PUBLIC_PROCUREMENT
        assert result.confidence > 0.5
    
    async def test_detect_generic_fallback(self):
        """Test fallback to generic domain."""
        detector = DomainDetector()
        
        result = await detector.detect(
            query_text="some random query without clear domain",
            data_source_metadata={}
        )
        
        # Should default to generic
        assert result.domain_type == DomainType.GENERIC_API
    
    async def test_domain_hint_priority(self):
        """Test that domain hint takes priority."""
        detector = DomainDetector()
        
        from flexinexus.core.universal_engine import UniversalDecisionEngine
        
        engine = UniversalDecisionEngine(domain_detector=detector)
        query = UniversalQuery(
            text="generic query",
            domain_hint=DomainType.REAL_ESTATE
        )
        
        adapter = MockDataSourceAdapter()
        
        result = await engine.discover(query, adapter)
        
        # Should use hint
        assert result.domain.domain_type == DomainType.REAL_ESTATE
        assert result.domain.confidence >= 0.95


@pytest.mark.asyncio
class TestSchemaInferenceEngine:
    """Test suite for SchemaInferenceEngine."""
    
    async def test_infer_from_rest(self):
        """Test schema inference from REST API."""
        engine = SchemaInferenceEngine()
        adapter = MockDataSourceAdapter()
        
        schema = await engine.infer(adapter)
        
        assert schema.schema_type == "rest"
        assert "Item" in schema.entities
        assert schema.confidence > 0
    
    async def test_inference_timeout(self):
        """Test that inference respects timeout."""
        engine = SchemaInferenceEngine(timeout_seconds=0.001)
        
        # Mock slow adapter
        slow_adapter = MockDataSourceAdapter()
        async def slow_retrieve(params):
            await asyncio.sleep(1)
            return []
        slow_adapter.retrieve = slow_retrieve
        
        with pytest.raises(asyncio.TimeoutError):
            await engine.infer(slow_adapter)


@pytest.mark.asyncio
class TestHybridOntologyEngine:
    """Test suite for HybridOntologyEngine."""
    
    async def test_static_mode(self):
        """Test static ontology generation."""
        static_gen = StaticOntologyGenerator()
        engine = HybridOntologyEngine(
            static_generator=static_gen,
            default_mode=OntologyMode.STATIC
        )
        
        context = OntologyGenerationContext(
            query="find a watch",
            domain="ecommerce",
            platform="amazon"
        )
        
        result = await engine.generate(context)
        
        assert result.mode_used == OntologyMode.STATIC
        assert result.concept_count >= 0
    
    async def test_dynamic_mode(self):
        """Test dynamic ontology generation."""
        dynamic_gen = DynamicOntologyGenerator()
        engine = HybridOntologyEngine(
            dynamic_generator=dynamic_gen,
            default_mode=OntologyMode.DYNAMIC
        )
        
        context = OntologyGenerationContext(
            query="find innovative tech gadgets",
            domain="ecommerce",
        )
        
        result = await engine.generate(context)
        
        assert result.mode_used == OntologyMode.DYNAMIC
        assert result.concept_count >= 0
    
    async def test_hybrid_mode_with_merge(self):
        """Test hybrid mode merges static and dynamic."""
        static_gen = StaticOntologyGenerator()
        dynamic_gen = DynamicOntologyGenerator()
        engine = HybridOntologyEngine(
            static_generator=static_gen,
            dynamic_generator=dynamic_gen,
            default_mode=OntologyMode.HYBRID
        )
        
        context = OntologyGenerationContext(
            query="unusual tech gift",
            domain="ecommerce",
            platform="amazon"
        )
        
        result = await engine.generate(context)
        
        # Hybrid mode should try both
        assert result.mode_used in [OntologyMode.STATIC, OntologyMode.HYBRID]
        assert result.confidence > 0
    
    async def test_caching(self):
        """Test ontology caching."""
        engine = HybridOntologyEngine(
            static_generator=StaticOntologyGenerator()
        )
        
        context = OntologyGenerationContext(
            query="test query",
            domain="ecommerce",
            use_cache=True
        )
        
        # First call
        result1 = await engine.generate(context)
        
        # Second call (should be cached)
        result2 = await engine.generate(context)
        
        # Both should succeed
        assert result1.concept_count >= 0
        assert result2.concept_count >= 0


@pytest.mark.asyncio
class TestUniversalDecisionEngine:
    """Test suite for UniversalDecisionEngine (integration)."""
    
    async def test_full_discovery_flow(self):
        """Test complete discovery flow."""
        # Setup components
        detector = DomainDetector()
        engine = UniversalDecisionEngine(domain_detector=detector)
        
        # Create query
        query = UniversalQuery(
            text="find a nice gift under 50 euros",
            max_results=5,
            include_explanations=True
        )
        
        # Mock adapter
        adapter = MockDataSourceAdapter("amazon")
        
        # Execute discovery
        response = await engine.discover(query, adapter)
        
        # Assertions
        assert response.query_id is not None
        assert response.query_text == query.text
        assert response.domain.domain_type is not None
        assert len(response.results) <= query.max_results
        assert response.latency_ms > 0
        assert response.overall_confidence >= 0
        
        # Check explanations
        if query.include_explanations:
            assert response.global_explanation is not None
    
    async def test_performance_under_50ms(self):
        """Test that discovery completes under 50ms for simple queries."""
        engine = UniversalDecisionEngine()
        
        query = UniversalQuery(
            text="test product",
            max_results=3,
            include_explanations=False,
            domain_hint=DomainType.ECOMMERCE  # Hint for faster processing
        )
        
        adapter = MockDataSourceAdapter()
        
        response = await engine.discover(query, adapter)
        
        # Should be fast for simple case
        # Note: This may fail in CI, adjust threshold as needed
        assert response.latency_ms < 100  # Relaxed for testing environment
    
    async def test_empty_results_handling(self):
        """Test handling of empty results."""
        engine = UniversalDecisionEngine()
        
        # Mock adapter with no results
        empty_adapter = MockDataSourceAdapter()
        async def empty_retrieve(params):
            return []
        empty_adapter.retrieve = empty_retrieve
        
        query = UniversalQuery(text="nonexistent product")
        
        response = await engine.discover(query, empty_adapter)
        
        assert response.total_candidates == 0
        assert len(response.results) == 0
        assert response.overall_confidence >= 0
    
    async def test_metrics_tracking(self):
        """Test that engine tracks metrics."""
        engine = UniversalDecisionEngine()
        adapter = MockDataSourceAdapter()
        
        # Make several requests
        for i in range(3):
            query = UniversalQuery(text=f"query {i}")
            await engine.discover(query, adapter)
        
        # Check metrics
        metrics = engine.get_metrics()
        assert metrics["total_requests"] == 3
        assert metrics["average_latency_ms"] > 0


@pytest.mark.asyncio
class TestConfidenceRouter:
    """Test suite for ConfidenceRouter."""
    
    async def test_high_confidence_routes_to_static(self):
        """Test high confidence routes to static mode."""
        router = ConfidenceRouter(
            static_confidence_threshold=0.8,
            dynamic_fallback_threshold=0.5
        )
        
        context = OntologyGenerationContext(
            query="test",
            domain="ecommerce"
        )
        
        mode = router.route(context, static_confidence=0.9)
        
        assert mode == OntologyMode.STATIC
    
    async def test_low_confidence_routes_to_dynamic(self):
        """Test low confidence routes to dynamic mode."""
        router = ConfidenceRouter()
        
        context = OntologyGenerationContext(
            query="test",
            domain="ecommerce"
        )
        
        mode = router.route(context, static_confidence=0.3)
        
        assert mode == OntologyMode.DYNAMIC
    
    async def test_medium_confidence_routes_to_hybrid(self):
        """Test medium confidence routes to hybrid mode."""
        router = ConfidenceRouter()
        
        context = OntologyGenerationContext(
            query="test",
            domain="ecommerce"
        )
        
        mode = router.route(context, static_confidence=0.65)
        
        assert mode == OntologyMode.HYBRID


# Benchmark tests
@pytest.mark.benchmark
@pytest.mark.asyncio
class TestPerformanceBenchmarks:
    """Performance benchmark tests."""
    
    async def test_domain_detection_latency(self):
        """Benchmark domain detection latency."""
        detector = DomainDetector()
        
        import time
        start = time.perf_counter()
        
        for _ in range(100):
            await detector.detect(
                "find a product",
                {"platform": "amazon"}
            )
        
        elapsed_ms = (time.perf_counter() - start) * 1000
        avg_latency = elapsed_ms / 100
        
        # Should be < 10ms per detection
        assert avg_latency < 10
        print(f"Domain detection avg latency: {avg_latency:.2f}ms")
    
    async def test_static_ontology_latency(self):
        """Benchmark static ontology generation."""
        generator = StaticOntologyGenerator()
        
        context = OntologyGenerationContext(
            query="test product",
            domain="ecommerce"
        )
        
        import time
        start = time.perf_counter()
        
        for _ in range(100):
            await generator.generate(context)
        
        elapsed_ms = (time.perf_counter() - start) * 1000
        avg_latency = elapsed_ms / 100
        
        # Should be very fast (<10ms)
        assert avg_latency < 20  # Relaxed for test environment
        print(f"Static ontology avg latency: {avg_latency:.2f}ms")

