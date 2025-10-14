#!/usr/bin/env python3
"""
Tests fonctionnels core du système FlexiNexus.
Tests optimisés pour éviter les timeouts et import issues.
"""

import os
import sys
import json
from pathlib import Path
import pytest

# Setup environment
def setup_environment():
    """Setup environment and load .env."""
    # Load .env file
    env_file = Path(__file__).parent / ".env"
    if env_file.exists():
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key] = value

    # Add backend to path
    backend_path = Path(__file__).parent / "flexinexus"
    if str(backend_path) not in sys.path:
        sys.path.insert(0, str(backend_path))

# Setup once at module level
setup_environment()


class TestSystemConfiguration:
    """Test system configuration and environment."""

    def test_env_variables_loaded(self):
        """Test that environment variables are loaded."""
        required_vars = [
            "EBAY_CLIENT_ID",
            "EBAY_CLIENT_SECRET",
            "LLM_API_KEY",
            "STRIPE_API_KEY"
        ]

        for var in required_vars:
            assert os.getenv(var), f"{var} not set in environment"

        print(f"✅ All required environment variables loaded")

    def test_credentials_format(self):
        """Test that credentials have correct format."""
        ebay_id = os.getenv("EBAY_CLIENT_ID")
        llm_key = os.getenv("LLM_API_KEY")
        stripe_key = os.getenv("STRIPE_API_KEY")

        # Basic format validation
        assert ebay_id.startswith("AdelChet"), "eBay client ID format invalid"
        assert llm_key.startswith("sk-"), "LLM API key format invalid"
        assert stripe_key.startswith("sk_test_"), "Stripe key format invalid"

        print(f"✅ Credentials format validation passed")


class TestBasicImports:
    """Test basic imports without triggering heavy initialization."""

    def test_app_import(self):
        """Test that flexinexus module can be imported."""
        try:
            import flexinexus
            assert hasattr(flexinexus, '__name__')
            # Test core import
            from flexinexus.core import UniversalQuery
            assert UniversalQuery is not None
            print("✅ FlexiNexus module imported successfully")
        except Exception as e:
            pytest.fail(f"Failed to import flexinexus: {e}")

    def test_config_import(self):
        """Test config import and basic functionality."""
        try:
            from flexinexus.core.config import Settings

            # Test that Settings class exists
            assert Settings is not None
            print("✅ Config module imported successfully")
        except Exception as e:
            pytest.fail(f"Failed to import config: {e}")

    def test_models_import(self):
        """Test models import."""
        try:
            from flexinexus.core.models import products, response, slots

            assert products is not None
            assert response is not None
            assert slots is not None
            print("✅ Models imported successfully")
        except Exception as e:
            pytest.fail(f"Failed to import models: {e}")


class TestDataStructures:
    """Test data structures and basic functionality."""

    def test_slot_response_structure(self):
        """Test SlotResponse data structure."""
        from flexinexus.core.models.slots import SlotResponse

        # Create test slot response
        slot_response = SlotResponse(
            relation="pere",
            age=50,
            interests=["pêche", "sport"],
            occasion="anniversaire",
            budget_eur=100,
            mode="gift"
        )

        assert slot_response.relation == "pere"
        assert slot_response.age == 50
        assert "pêche" in slot_response.interests
        assert slot_response.budget_eur == 100

        print("✅ SlotResponse structure test passed")

    def test_product_structure(self):
        """Test Product data structure."""
        from flexinexus.core.models.products import Product

        # Create test product
        product = Product(
            asin="test123",
            title="Test Product",
            price=29.99,
            currency="EUR",
            url="https://example.com/product"
        )

        assert product.asin == "test123"
        assert product.price == 29.99
        assert product.currency == "EUR"

        print("✅ Product structure test passed")


class TestUtilities:
    """Test utility functions."""

    def test_normalizer_utils(self):
        """Test text normalization utilities."""
        from flexinexus.core.utils.normalizer import normalize_text, strip_accents

        test_text = "Cadeau pour Papa 50 ans pêche!"
        normalized = normalize_text(test_text)
        stripped = strip_accents(test_text)

        assert isinstance(normalized, str)
        assert isinstance(stripped, str)
        assert len(normalized) > 0
        assert len(stripped) > 0
        assert "peche" in normalized  # Accents removed

        print("✅ Normalizer utilities test passed")

    def test_cache_utils(self):
        """Test cache utilities."""
        from flexinexus.core.utils.cache import TTLCache

        # Test TTLCache functionality
        cache = TTLCache(default_ttl=60.0)  # 60 seconds TTL

        cache.set("test_key", "test_value")
        value = cache.get("test_key")

        assert value == "test_value"

        print("✅ Cache utilities test passed")


class TestKeywordMapping:
    """Test keyword mapping functionality."""

    def test_keyword_service(self):
        """Test keyword service basic functionality."""
        from flexinexus.core.services.keywords import build_search_keywords

        test_query = "cadeau anniversaire papa pêche"
        test_interests = ["pêche", "sport"]
        keywords = build_search_keywords(test_query, include=test_interests)

        assert isinstance(keywords, list)
        assert len(keywords) > 0
        assert any("pêche" in kw or "peche" in kw for kw in keywords)

        print(f"✅ Keyword service: {keywords[:3]}...")

    def test_ontology_mapping(self):
        """Test ontology mapping functionality."""
        from flexinexus.services.ontology import load_concepts, detect_interests

        # Test concept loading
        concepts = load_concepts("ebay")
        assert isinstance(concepts, dict)

        # Test interest detection
        detected = detect_interests("cadeau pêche sport")

        assert isinstance(detected, list)

        print(f"✅ Ontology mapping: concepts loaded, interests detected")


class TestQualityControl:
    """Test quality control and validation."""

    def test_quality_metrics(self):
        """Test quality metrics calculation."""
        from flexinexus.core.utils.quality import filter_low_quality, deduplicate_by_asin
        from flexinexus.core.models.products import Product
        from flexinexus.core.models.response import Recommendation

        # Test recommendation filtering
        recommendations = [
            Recommendation(
                product=Product(asin="test1", title="High quality product", price=50.0, rating=4.5, reviews_count=100),
                reason="High quality",
                score=4.5
            ),
            Recommendation(
                product=Product(asin="test2", title="Low quality", price=5.0, rating=1.0, reviews_count=5),
                reason="Low quality",
                score=1.0
            ),
            Recommendation(
                product=Product(asin="test1", title="Duplicate ASIN", price=55.0, rating=4.6, reviews_count=120),
                reason="Duplicate",
                score=4.6
            )
        ]

        # Test filtering
        filtered = filter_low_quality(recommendations, min_score=2.0, min_rating=2.0, min_reviews=10)
        assert isinstance(filtered, list)
        assert len(filtered) <= len(recommendations)

        # Test deduplication
        deduplicated = deduplicate_by_asin(recommendations)
        assert isinstance(deduplicated, list)
        assert len(deduplicated) == 2  # Should remove duplicate

        print(f"✅ Quality control: filtered={len(filtered)}, deduplicated={len(deduplicated)}")


if __name__ == "__main__":
    """Run tests directly."""
    print("🚀 Running Core Functionality Tests...")
    pytest.main([__file__, "-v", "-s"])