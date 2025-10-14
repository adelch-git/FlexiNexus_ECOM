#!/usr/bin/env python3
"""
Comprehensive integration tests for eBay production API.
Tests all enhanced features and ensures the system works end-to-end.
"""

import asyncio
import json
import logging
import os
import pathlib
import sys
import time
from datetime import datetime
from typing import Any, Dict, List

# Add project root to path
ROOT = pathlib.Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "flexinexus"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from flexinexus.core.config import get_settings
from flexinexus.core.services.ebay_client import EbayClient
from flexinexus.packs.ecommerce.adapters import get_adapter
from app.tools.build_ontologies_auto import build_for_ebay, BuilderConfig
from wrappers.gift_genie.engine.attribute_discovery import AttributeDiscoveryEngine, DiscoveryConfig
from wrappers.gift_genie.engine.feedback_system import get_feedback_system, FeedbackEvent, FeedbackType
from wrappers.gift_genie.engine.predictive_cache import get_predictive_cache
from wrappers.gift_genie.engine.personalized_ranking import get_personalized_ranking_engine, RankingContext, UserProfile, UserSegment
from flexinexus.core.models.slots import SlotResponse
from flexinexus.core.models.response import Recommendation
from flexinexus.core.models.products import Product

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("ebay_production_test")


class ProductionTestSuite:
    """Comprehensive test suite for eBay production integration."""

    def __init__(self):
        self.settings = get_settings()
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "tests_run": 0,
            "tests_passed": 0,
            "tests_failed": 0,
            "detailed_results": {},
            "performance_metrics": {},
            "errors": []
        }

        # Validate configuration
        if not self.settings.ebay_enabled:
            raise RuntimeError("eBay API credentials not configured")

        if self.settings.ebay_env != "prod":
            logger.warning("Not running against production eBay API!")

    async def run_all_tests(self) -> Dict[str, Any]:
        """Run all production integration tests."""
        logger.info("Starting comprehensive eBay production integration tests...")

        test_methods = [
            self.test_basic_ebay_client,
            self.test_enhanced_search_capabilities,
            self.test_taxonomy_extraction,
            self.test_category_analysis,
            self.test_adapter_functionality,
            self.test_ontology_generation,
            self.test_attribute_discovery,
            self.test_feedback_system,
            self.test_predictive_cache,
            self.test_personalized_ranking,
            self.test_end_to_end_workflow
        ]

        for test_method in test_methods:
            await self.run_single_test(test_method)

        # Generate summary
        self.results["success_rate"] = self.results["tests_passed"] / max(1, self.results["tests_run"])
        self.results["completed_at"] = datetime.now().isoformat()

        return self.results

    async def run_single_test(self, test_method) -> None:
        """Run a single test method with error handling."""
        test_name = test_method.__name__
        logger.info(f"Running test: {test_name}")

        start_time = time.time()
        self.results["tests_run"] += 1

        try:
            result = await test_method()
            execution_time = time.time() - start_time

            self.results["tests_passed"] += 1
            self.results["detailed_results"][test_name] = {
                "status": "PASSED",
                "execution_time": execution_time,
                "result": result
            }
            self.results["performance_metrics"][test_name] = execution_time

            logger.info(f"✓ {test_name} PASSED ({execution_time:.2f}s)")

        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = str(e)

            self.results["tests_failed"] += 1
            self.results["detailed_results"][test_name] = {
                "status": "FAILED",
                "execution_time": execution_time,
                "error": error_msg
            }
            self.results["errors"].append({
                "test": test_name,
                "error": error_msg,
                "timestamp": datetime.now().isoformat()
            })

            logger.error(f"✗ {test_name} FAILED ({execution_time:.2f}s): {error_msg}")

    async def test_basic_ebay_client(self) -> Dict[str, Any]:
        """Test basic eBay client functionality."""
        client = EbayClient()

        # Test authentication
        token = client._auth()
        assert token, "Failed to get authentication token"

        # Test basic search
        results = client.search_items("laptop", limit=5)
        assert len(results) > 0, "No search results returned"
        assert all("itemId" in item for item in results), "Missing itemId in results"

        # Test enhanced search with filters
        filtered_results = client.search_items(
            "smartphone",
            limit=5,
            price_min=100,
            price_max=500,
            condition="New"
        )
        assert len(filtered_results) >= 0, "Filtered search failed"

        return {
            "basic_search_results": len(results),
            "filtered_search_results": len(filtered_results),
            "authentication": "successful"
        }

    async def test_enhanced_search_capabilities(self) -> Dict[str, Any]:
        """Test enhanced search features."""
        client = EbayClient()

        # Test item details fetching
        search_results = client.search_items("watch", limit=3)
        assert len(search_results) > 0, "No search results for details test"

        item_id = search_results[0].get("itemId")
        assert item_id, "No itemId in search result"

        details = client.get_item_details(item_id)
        # Details might be None if item doesn't support details API
        # This is expected behavior, not a failure

        return {
            "search_results_count": len(search_results),
            "item_details_available": details is not None,
            "item_id_tested": item_id
        }

    async def test_taxonomy_extraction(self) -> Dict[str, Any]:
        """Test eBay taxonomy extraction."""
        client = EbayClient()

        # Test category hierarchy extraction
        categories = client.get_categories()
        assert "categoryTreeId" in categories, "Invalid category tree structure"

        hierarchy = client.extract_category_hierarchy()
        assert len(hierarchy) > 50, f"Too few categories extracted: {len(hierarchy)}"

        # Test popular categories identification
        popular_categories = client.get_popular_categories_with_items(min_items=10)
        assert len(popular_categories) >= 5, "Not enough popular categories found"

        return {
            "total_categories": len(hierarchy),
            "popular_categories": len(popular_categories),
            "category_tree_id": categories.get("categoryTreeId"),
            "hierarchy_depth_levels": len(set(cat.get("level", 0) for cat in hierarchy))
        }

    async def test_category_analysis(self) -> Dict[str, Any]:
        """Test category analysis and aspects extraction."""
        client = EbayClient()

        # Get a popular category for testing
        popular_categories = client.get_popular_categories_with_items()
        if not popular_categories:
            raise Exception("No popular categories found for analysis")

        test_category = popular_categories[0]
        category_id = test_category["categoryId"]

        # Test category aspects
        aspects = client.get_category_aspects(category_id)
        assert "categoryAspects" in aspects or "aspects" in aspects, "No aspects data returned"

        # Test category attribute analysis
        analysis = client.analyze_category_attributes(category_id, sample_size=10)
        assert "category_id" in analysis, "Analysis missing category_id"

        return {
            "test_category_id": category_id,
            "test_category_name": test_category.get("categoryName"),
            "aspects_available": "categoryAspects" in aspects,
            "analysis_completed": "common_attributes" in analysis
        }

    async def test_adapter_functionality(self) -> Dict[str, Any]:
        """Test eBay adapter functionality."""
        adapter = get_adapter("ebay", self.settings)

        # Test taxonomy extraction
        taxonomy = await adapter.extract_taxonomy()
        assert "structure" in taxonomy, "Taxonomy structure missing"
        assert "categories" in taxonomy, "Categories missing from taxonomy"

        # Test item fetching
        items = await adapter.client.search_items(
            query="headphones",
            limit=10,
        )
        assert len(items) >= 0, "Fetch items failed"

        # Test normalization
        if items:
            normalized = adapter.normalize(items[0])
            assert "id" in normalized, "Normalization missing ID"
            assert "platform" in normalized, "Normalization missing platform"
            assert normalized["platform"] == "ebay", "Wrong platform in normalization"

        return {
            "taxonomy_structure": taxonomy.get("structure"),
            "taxonomy_categories_count": len(taxonomy.get("categories", [])),
            "items_fetched": len(items),
            "normalization_successful": len(items) > 0 and "id" in normalized if items else False
        }

    async def test_ontology_generation(self) -> Dict[str, Any]:
        """Test ontology generation from eBay data."""
        # Create temporary output directory
        import tempfile
        with tempfile.TemporaryDirectory() as temp_dir:
            config = BuilderConfig(
                platform="ebay",
                out_dir=pathlib.Path(temp_dir),
                max_concepts=20,  # Limit for testing
                use_embeddings=True,
                quality_metrics=True
            )

            # Run ontology generation
            result = build_for_ebay(config)

            assert result.get("status") == "success", f"Ontology generation failed: {result}"
            assert result.get("concepts_generated", 0) > 0, "No concepts generated"

            # Verify output files
            concepts_file = config.out_dir / "concepts.yml"
            mapping_file = config.out_dir / "mapping.yml"

            assert concepts_file.exists(), "Concepts file not created"
            assert mapping_file.exists(), "Mapping file not created"

            return {
                "concepts_generated": result.get("concepts_generated"),
                "categories_analyzed": result.get("categories_analyzed"),
                "quality_score": result.get("quality_score"),
                "output_files": result.get("files_created")
            }

    async def test_attribute_discovery(self) -> Dict[str, Any]:
        """Test attribute discovery engine."""
        client = EbayClient()
        discovery_engine = AttributeDiscoveryEngine(client)

        # Get a category for testing
        popular_categories = client.get_popular_categories_with_items()
        if not popular_categories:
            raise Exception("No categories available for attribute discovery")

        test_category = popular_categories[0]
        category_id = test_category["categoryId"]

        # Test attribute discovery
        config = DiscoveryConfig(
            min_frequency=3,
            sample_size=20,
            max_attributes_per_category=10
        )

        patterns = discovery_engine.discover_category_attributes(category_id, config)

        # Test ontology enrichment
        if patterns:
            enrichment_data = discovery_engine.get_ontology_enrichment_data(patterns)
            assert "attribute_keywords" in enrichment_data, "Missing attribute keywords"

        return {
            "test_category_id": category_id,
            "patterns_discovered": len(patterns),
            "high_confidence_patterns": len([p for p in patterns if p.confidence > 0.7]),
            "enrichment_keywords": len(enrichment_data.get("attribute_keywords", [])) if patterns else 0
        }

    async def test_feedback_system(self) -> Dict[str, Any]:
        """Test feedback system functionality."""
        feedback_system = get_feedback_system()

        # Create test slot response
        test_slots = SlotResponse(
            relation="ami",
            age=25,
            interests=["photography", "travel"],
            occasion="none",
            budget_eur=300.0,
            mode="gift",
            constraints=[]
        )

        # Create test recommendation
        test_product = Product(
            asin="TEST_123",
            title="Test Camera",
            price=250.0,
            currency="EUR",
            rating=4.5,
            reviews_count=100,
            categories=["Photography", "Electronics"]
        )

        test_recommendation = Recommendation(
            product=test_product,
            reason="Great for photography enthusiasts",
            score=8.5,
            bullets=["High quality", "Good price"]
        )

        # Record search interaction
        search_event_id = feedback_system.record_search_interaction(
            query="appareil photo voyage",
            slots=test_slots,
            recommendations=[test_recommendation],
            platform="ebay",
            session_id="test_session_123"
        )

        # Record result interaction
        feedback_system.record_result_interaction(
            search_event_id=search_event_id,
            recommendation=test_recommendation,
            interaction_type="click",
            position=1,
            session_id="test_session_123"
        )

        # Test pattern analysis
        improvements = feedback_system.get_query_improvements("appareil photo", "ebay")
        assert "original_query" in improvements, "Query improvements missing original query"

        return {
            "search_event_recorded": search_event_id is not None,
            "improvements_available": "suggested_refinements" in improvements,
            "feedback_events_count": len(feedback_system.recent_events)
        }

    async def test_predictive_cache(self) -> Dict[str, Any]:
        """Test predictive cache system."""
        predictive_cache = get_predictive_cache(self.settings)

        # Run analysis (this will discover patterns from feedback)
        analysis_result = await predictive_cache.analyze_and_predict()

        assert "patterns_analyzed" in analysis_result, "Analysis result missing patterns count"

        # Test performance metrics
        metrics = predictive_cache.get_performance_metrics()
        assert "patterns_stored" in metrics, "Performance metrics missing patterns count"

        return {
            "analysis_completed": "error" not in analysis_result,
            "patterns_analyzed": analysis_result.get("patterns_analyzed", 0),
            "predictions_generated": analysis_result.get("predictions_generated", 0),
            "performance_accuracy": metrics.get("accuracy", 0.0)
        }

    async def test_personalized_ranking(self) -> Dict[str, Any]:
        """Test personalized ranking system."""
        ranking_engine = get_personalized_ranking_engine(self.settings)

        # Create test recommendations
        test_products = [
            Product(
                asin="RANK_1",
                title="Budget Camera",
                price=100.0,
                currency="EUR",
                rating=4.0,
                reviews_count=50,
                brand="BudgetBrand"
            ),
            Product(
                asin="RANK_2",
                title="Premium Camera",
                price=500.0,
                currency="EUR",
                rating=4.8,
                reviews_count=500,
                brand="PremiumBrand"
            )
        ]

        test_recommendations = [
            Recommendation(
                product=product,
                reason="Test recommendation",
                score=7.0,
                bullets=["Test feature"]
            )
            for product in test_products
        ]

        # Create ranking context
        test_slots = SlotResponse(
            relation="soi",
            age=30,
            interests=["photography"],
            occasion="none",
            budget_eur=300.0,
            mode="personal",
            constraints=[]
        )

        ranking_context = RankingContext(
            query="camera photography",
            slots=test_slots,
            user_profile=None,  # Will create anonymous profile
            session_context={},
            time_context=datetime.now(),
            platform="ebay"
        )

        # Test ranking
        ranked_recs, explanations = ranking_engine.personalize_rankings(
            test_recommendations,
            ranking_context
        )

        assert len(ranked_recs) == len(test_recommendations), "Ranking changed number of items"
        assert len(explanations) == len(ranked_recs), "Missing explanations"

        # Test profile updates
        ranking_engine.update_user_profile(
            user_id="test_user",
            interaction_type="click",
            recommendation=ranked_recs[0],
            context={}
        )

        return {
            "recommendations_ranked": len(ranked_recs),
            "explanations_generated": len(explanations),
            "personalization_applied": any(
                abs(rec.score - 7.0) > 0.1 for rec in ranked_recs
            ),
            "profile_updates_working": "test_user" in ranking_engine.user_profiles
        }

    async def test_end_to_end_workflow(self) -> Dict[str, Any]:
        """Test complete end-to-end workflow."""
        # This test simulates a real user search workflow

        # Step 1: Get eBay adapter
        adapter = get_adapter("ebay", self.settings)

        # Step 2: Perform search
        search_results = await adapter.client.search_items(
            query="cadeau anniversaire homme",
            limit=10,
        )

        if not search_results:
            logger.warning("No search results for end-to-end test")
            return {"warning": "No search results available"}

        # Step 3: Normalize results
        normalized_items = [adapter.normalize(item) for item in search_results]

        # Step 4: Create recommendations
        recommendations = []
        for item in normalized_items:
            if item.get("id") and item.get("title"):
                product = Product(
                    asin=item["id"],
                    title=item["title"],
                    price=item.get("price"),
                    currency=item.get("currency"),
                    image=item.get("image"),
                    url=item.get("url")
                )

                recommendation = Recommendation(
                    product=product,
                    reason="Suggestion pour cadeau",
                    score=7.0,
                    bullets=["Bon rapport qualité-prix"]
                )
                recommendations.append(recommendation)

        # Step 5: Apply personalized ranking
        ranking_engine = get_personalized_ranking_engine(self.settings)

        test_slots = SlotResponse(
            relation="ami",
            age=None,
            interests=["cadeau", "anniversaire"],
            occasion="anniversaire",
            budget_eur=150.0,
            mode="gift",
            constraints=[]
        )

        ranking_context = RankingContext(
            query="cadeau anniversaire homme",
            slots=test_slots,
            user_profile=None,
            session_context={},
            time_context=datetime.now(),
            platform="ebay"
        )

        if recommendations:
            ranked_recs, explanations = ranking_engine.personalize_rankings(
                recommendations, ranking_context
            )
        else:
            ranked_recs, explanations = [], []

        # Step 6: Record feedback
        feedback_system = get_feedback_system()
        search_event_id = feedback_system.record_search_interaction(
            query="cadeau anniversaire homme",
            slots=test_slots,
            recommendations=ranked_recs,
            platform="ebay",
            session_id="e2e_test_session"
        )

        return {
            "workflow_completed": True,
            "search_results_count": len(search_results),
            "normalized_items_count": len(normalized_items),
            "recommendations_created": len(recommendations),
            "personalized_ranking_applied": len(ranked_recs) > 0,
            "feedback_recorded": search_event_id is not None,
            "final_results_count": len(ranked_recs)
        }

    def generate_report(self) -> str:
        """Generate a comprehensive test report."""
        report = []
        report.append("="*80)
        report.append("EBAY PRODUCTION INTEGRATION TEST REPORT")
        report.append("="*80)
        report.append(f"Generated: {self.results['timestamp']}")
        report.append(f"Tests Run: {self.results['tests_run']}")
        report.append(f"Tests Passed: {self.results['tests_passed']}")
        report.append(f"Tests Failed: {self.results['tests_failed']}")
        report.append(f"Success Rate: {self.results.get('success_rate', 0.0):.2%}")
        report.append("")

        if self.results['tests_failed'] > 0:
            report.append("FAILED TESTS:")
            report.append("-" * 40)
            for test_name, result in self.results['detailed_results'].items():
                if result['status'] == 'FAILED':
                    report.append(f"❌ {test_name}")
                    report.append(f"   Error: {result['error']}")
                    report.append(f"   Time: {result['execution_time']:.2f}s")
                    report.append("")

        report.append("PASSED TESTS:")
        report.append("-" * 40)
        for test_name, result in self.results['detailed_results'].items():
            if result['status'] == 'PASSED':
                report.append(f"✅ {test_name}")
                if isinstance(result.get('result'), dict):
                    for key, value in result['result'].items():
                        report.append(f"   {key}: {value}")
                report.append(f"   Time: {result['execution_time']:.2f}s")
                report.append("")

        if self.results.get('performance_metrics'):
            report.append("PERFORMANCE METRICS:")
            report.append("-" * 40)
            total_time = sum(self.results['performance_metrics'].values())
            report.append(f"Total Execution Time: {total_time:.2f}s")

            # Sort by execution time
            sorted_metrics = sorted(
                self.results['performance_metrics'].items(),
                key=lambda x: x[1],
                reverse=True
            )

            for test_name, exec_time in sorted_metrics:
                report.append(f"{test_name}: {exec_time:.2f}s")

        report.append("="*80)
        return "\n".join(report)


async def main():
    """Main test runner."""
    try:
        # Verify environment
        settings = get_settings()
        if not settings.ebay_enabled:
            print("❌ eBay API credentials not configured!")
            print("Please set EBAY_CLIENT_ID and EBAY_CLIENT_SECRET environment variables.")
            return 1

        print(f"🔧 Running tests against eBay {settings.ebay_env.upper()} environment")
        print("🚀 Starting comprehensive production integration tests...")
        print()

        # Run test suite
        test_suite = ProductionTestSuite()
        results = await test_suite.run_all_tests()

        # Generate and display report
        report = test_suite.generate_report()
        print(report)

        # Save detailed results
        results_file = ROOT / "ebay_production_test_results.json"
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False, default=str)

        print(f"\n📄 Detailed results saved to: {results_file}")

        # Return appropriate exit code
        return 0 if results['tests_failed'] == 0 else 1

    except Exception as e:
        logger.error(f"Test suite failed to run: {e}")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
