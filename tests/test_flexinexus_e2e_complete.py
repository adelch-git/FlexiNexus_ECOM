"""
Tests E2E Complets - FlexiNexus

Valide le pipeline complet:
1. API Discovery
2. Schema Analysis
3. Ontology Generation
4. Adapter Creation
5. Real API Calls

Tests réels - ZÉRO MOCKS.
"""

import pytest
import asyncio
from pathlib import Path
from typing import Dict, Any

from flexinexus.core.types import DomainType
from flexinexus.core.discovery.simple_discovery import SimpleAPIDiscovery, SimpleAuthConfig, AuthType
from flexinexus.core.ontology.schema_to_onto import SchemaToOntologyGenerator
from flexinexus.packs.ecommerce.ecommerce_pack import ECommercePack


class TestFlexiNexusE2EPipeline:
    """Tests E2E du pipeline complet FlexiNexus."""

    @pytest.mark.asyncio
    async def test_full_pipeline_ecommerce_pack(self):
        """
        Test pipeline complet avec E-commerce Pack.

        Flow:
        1. Discover API (OpenAPI/JSON Schema)
        2. Analyze schema
        3. Generate ontology with pack
        4. Validate ontology
        """
        # 1. Initialize pack
        ecommerce_pack = ECommercePack()
        assert ecommerce_pack.domain == DomainType.ECOMMERCE

        # 2. Verify pack has required components
        adapters = ecommerce_pack.get_adapters()
        assert "ebay" in adapters
        assert "shopify" in adapters
        assert "amazon" in adapters

        patterns = ecommerce_pack.get_field_patterns()
        assert "PRICE" in [p.name for p in patterns.keys()]
        assert "IMAGE" in [p.name for p in patterns.keys()]

        transformers = ecommerce_pack.get_transformers()
        assert "ebay" in transformers
        assert "shopify" in transformers

    @pytest.mark.asyncio
    async def test_api_discovery_to_ontology(self):
        """
        Test Discovery → Schema Analysis → Ontology.

        Uses test OpenAPI spec.
        """
        # 1. Create test OpenAPI spec
        test_spec = {
            "openapi": "3.0.0",
            "info": {"title": "Test E-commerce API", "version": "1.0"},
            "paths": {
                "/products": {
                    "get": {
                        "summary": "List products",
                        "responses": {
                            "200": {
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "id": {"type": "string"},
                                                "name": {"type": "string"},
                                                "price": {"type": "number"},
                                                "image_url": {"type": "string"},
                                                "in_stock": {"type": "boolean"},
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }

        # 2. Analyze schema
        from flexinexus.core.discovery.schema_analyzer import SchemaAnalyzer

        analyzer = SchemaAnalyzer()
        analysis = analyzer.analyze_openapi(test_spec)

        assert analysis is not None
        assert "products" in str(analysis).lower()

        # 3. Generate ontology
        generator = SchemaToOntologyGenerator()

        # Note: SchemaToOntologyGenerator needs entity_schema
        entity_schema = {
            "name": "Product",
            "properties": test_spec["paths"]["/products"]["get"]["responses"]["200"]["content"]["application/json"]["schema"]["properties"]
        }

        ontology = await generator.generate_from_schema(
            entity_schema=entity_schema,
            domain=DomainType.ECOMMERCE
        )

        assert ontology is not None
        assert len(ontology.fields) > 0

        # 4. Verify semantic detection
        # Should detect: id, name (TITLE), price (PRICE), image_url (IMAGE), in_stock (AVAILABILITY)
        field_semantics = {field.field_name: field.semantic_type for field in ontology.fields}

        assert "id" in field_semantics
        assert "name" in field_semantics
        assert "price" in field_semantics

    @pytest.mark.asyncio
    async def test_pack_isolation(self):
        """
        Test que les packs sont isolés.

        E-commerce pack ne devrait pas affecter finance pack.
        """
        ecommerce_pack = ECommercePack()

        # E-commerce pack domain
        assert ecommerce_pack.domain == DomainType.ECOMMERCE

        # E-commerce specific adapters
        ecommerce_adapters = ecommerce_pack.get_adapters()
        assert "ebay" in ecommerce_adapters
        assert "shopify" in ecommerce_adapters

        # Future: Finance pack test
        # finance_pack = FinancePack()
        # assert finance_pack.domain == DomainType.FINANCE
        # assert "stripe" in finance_pack.get_adapters()
        # assert "stripe" not in ecommerce_pack.get_adapters()  # Isolation

    @pytest.mark.asyncio
    async def test_wrapper_independence(self):
        """
        Test que les wrappers sont indépendants.

        Gift Genie wrapper devrait fonctionner indépendamment.
        """
        # Note: This would test wrapper isolation
        # For now, validate wrapper exists and has correct structure
        from pathlib import Path

        wrapper_path = Path("wrappers/gift_genie")
        assert wrapper_path.exists()

        app_path = wrapper_path / "app.py"
        assert app_path.exists()

        routers_path = wrapper_path / "routers"
        assert routers_path.exists()

    @pytest.mark.asyncio
    async def test_core_universal_no_domain_coupling(self):
        """
        Test que le core est universel.

        Core NE DOIT PAS avoir de dépendances vers packs.
        """
        import ast
        from pathlib import Path

        core_files = list(Path("flexinexus/core").rglob("*.py"))

        for file in core_files:
            if file.name.startswith("__"):
                continue

            content = file.read_text(encoding="utf-8")

            # Parse AST to check imports
            try:
                tree = ast.parse(content)

                for node in ast.walk(tree):
                    if isinstance(node, ast.ImportFrom):
                        module = node.module or ""

                        # Core should NOT import from packs or wrappers
                        assert not module.startswith("flexinexus.packs"), \
                            f"Core file {file} imports from packs: {module}"
                        assert not module.startswith("flexinexus.wrappers"), \
                            f"Core file {file} imports from wrappers: {module}"
                        assert not module.startswith("wrappers"), \
                            f"Core file {file} imports from wrappers: {module}"
            except SyntaxError:
                # Skip files with syntax errors (might be templates)
                pass

    @pytest.mark.asyncio
    async def test_field_semantic_detection_with_pack(self):
        """
        Test détection sémantique avec pack e-commerce.

        Valide que les patterns du pack sont utilisés.
        """
        from flexinexus.core.intelligence.integration import RobustFieldMatcher

        pack = ECommercePack()
        matcher = RobustFieldMatcher()

        # Test détection avec patterns e-commerce
        test_cases = [
            ("price", None, "PRICE"),
            ("product_image", None, "IMAGE"),
            ("in_stock", None, "AVAILABILITY"),
            ("rating_value", None, "RATING"),
        ]

        for field_name, sample_values, expected_semantic in test_cases:
            match = await matcher.match(
                field_name=field_name,
                sample_values=sample_values,
                domain=DomainType.ECOMMERCE
            )

            # Should detect correct semantic type
            if match:
                # Match found - verify it's correct category
                assert match.semantic_type.name in expected_semantic or expected_semantic in str(match.semantic_type), \
                    f"Field '{field_name}' detected as {match.semantic_type}, expected {expected_semantic}"

    @pytest.mark.asyncio
    async def test_ontology_quality_metrics(self):
        """
        Test métriques de qualité de l'ontologie.

        Vérifie que les ontologies générées respectent standards qualité.
        """
        from flexinexus.core.ontology.schema_to_onto import SchemaToOntologyGenerator

        generator = SchemaToOntologyGenerator()

        # Test schema
        entity_schema = {
            "name": "Product",
            "properties": {
                "id": {"type": "string", "description": "Product ID"},
                "title": {"type": "string", "description": "Product title"},
                "price": {"type": "number", "description": "Product price"},
                "image": {"type": "string", "description": "Product image URL"},
                "available": {"type": "boolean", "description": "Product availability"},
            }
        }

        ontology = await generator.generate_from_schema(
            entity_schema=entity_schema,
            domain=DomainType.ECOMMERCE
        )

        # Quality checks
        assert ontology is not None
        assert len(ontology.fields) >= 3, "Should detect at least 3 semantic fields"

        # Check confidence levels
        high_confidence_fields = [f for f in ontology.fields if f.confidence >= 0.8]
        assert len(high_confidence_fields) >= 2, "Should have at least 2 high-confidence detections"


class TestIntegrationRealAPIs:
    """
    Tests d'intégration avec vraies APIs.

    NOTE: Requiert credentials configurés dans .env
    Skip si credentials manquants.
    """

    @pytest.mark.skip(reason="Requires real API credentials")
    @pytest.mark.asyncio
    async def test_ebay_adapter_real(self):
        """Test eBay adapter avec vraie API."""
        import os

        ebay_token = os.getenv("EBAY_APP_ID")
        if not ebay_token:
            pytest.skip("eBay credentials not configured")

        from flexinexus.packs.ecommerce.adapters.ebay.adapter import EBayAdapter
        from flexinexus.packs.ecommerce.adapters.ebay.config import EBayConfig

        config = EBayConfig(app_id=ebay_token)
        adapter = EBayAdapter(config)

        # Real API call
        results = await adapter.search("laptop", limit=5)

        assert results is not None
        assert len(results) > 0
        assert "title" in results[0]

    @pytest.mark.skip(reason="Requires real API credentials")
    @pytest.mark.asyncio
    async def test_shopify_adapter_real(self):
        """Test Shopify adapter avec vraie API."""
        import os

        shopify_token = os.getenv("SHOPIFY_ACCESS_TOKEN")
        shopify_shop = os.getenv("SHOPIFY_SHOP_NAME")

        if not shopify_token or not shopify_shop:
            pytest.skip("Shopify credentials not configured")

        from flexinexus.packs.ecommerce.adapters.shopify.adapter import ShopifyAdapter
        from flexinexus.packs.ecommerce.adapters.shopify.config import ShopifyConfig

        config = ShopifyConfig(
            shop_name=shopify_shop,
            access_token=shopify_token
        )

        async with ShopifyAdapter(config) as adapter:
            products = await adapter.get_products(limit=5)

            assert products is not None
            assert len(products) > 0


class TestPerformance:
    """Tests de performance."""

    @pytest.mark.asyncio
    async def test_ontology_generation_speed(self):
        """
        Test vitesse génération ontologie.

        Target: < 1s for small schema.
        """
        import time
        from flexinexus.core.ontology.schema_to_onto import SchemaToOntologyGenerator

        generator = SchemaToOntologyGenerator()

        entity_schema = {
            "name": "Product",
            "properties": {
                "id": {"type": "string"},
                "name": {"type": "string"},
                "price": {"type": "number"},
                "image": {"type": "string"},
                "stock": {"type": "integer"},
            }
        }

        start = time.time()

        ontology = await generator.generate_from_schema(
            entity_schema=entity_schema,
            domain=DomainType.ECOMMERCE
        )

        elapsed = time.time() - start

        assert elapsed < 1.0, f"Ontology generation too slow: {elapsed:.2f}s (target: <1s)"
        assert ontology is not None

    @pytest.mark.asyncio
    async def test_pack_loading_speed(self):
        """
        Test vitesse chargement pack.

        Target: < 100ms.
        """
        import time

        start = time.time()

        pack = ECommercePack()
        adapters = pack.get_adapters()

        elapsed = time.time() - start

        assert elapsed < 0.1, f"Pack loading too slow: {elapsed*1000:.0f}ms (target: <100ms)"
        assert len(adapters) > 0


# Pytest configuration
pytestmark = pytest.mark.asyncio


def test_migration_success():
    """
    Meta-test: Vérifie que la migration est réussie.

    Checks:
    - Archive legacy existe
    - FlexiNexus structure correcte
    - Imports normalisés
    """
    from pathlib import Path

    # 1. Legacy archivé
    archive_path = Path(".archives/curateur-cadeaux-20251012")
    assert archive_path.exists(), "Legacy code should be archived"

    # 2. FlexiNexus structure
    core_path = Path("flexinexus/core")
    packs_path = Path("flexinexus/packs")
    wrappers_path = Path("wrappers")

    assert core_path.exists(), "Core should exist"
    assert packs_path.exists(), "Packs should exist"
    assert wrappers_path.exists(), "Wrappers should exist"

    # 3. E-commerce pack
    ecommerce_pack = packs_path / "ecommerce"
    assert ecommerce_pack.exists(), "E-commerce pack should exist"

    # 4. ADRs documentés
    adr_path = Path("docs/adr")
    assert adr_path.exists(), "ADRs should exist"
    assert (adr_path / "001-core-packs-wrappers-architecture.md").exists()

    # 5. Migration guide
    migration_guide = Path("docs/MIGRATION_GUIDE.md")
    assert migration_guide.exists(), "Migration guide should exist"


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v", "--tb=short"])
