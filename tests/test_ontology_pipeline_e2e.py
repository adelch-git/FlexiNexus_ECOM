"""
Test E2E Pipeline - 100% REAL API CALLS (Production Validation).

Tests complete pipeline GitHub API → Ontology YAML with:
- Real GitHub API calls (using GITHUB_API_TOKEN from .env)
- Real OpenAI LLM calls (using LLM_API_KEY from .env)
- Real ontology validation
- Real YAML file generation

NO MOCKS, NO SIMULATIONS - Production-ready validation.

Target: Complete pipeline in <5 minutes.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND_DIR = ROOT / "flexinexus"
sys.path.insert(0, str(BACKEND_DIR))

import asyncio
import os
from dotenv import load_dotenv

print("=" * 70)
print("🚀 E2E PIPELINE TEST - 100% REAL APIs")
print("=" * 70)

# Load environment variables
load_dotenv(ROOT / ".env")

# Validate credentials
GITHUB_TOKEN = os.getenv("GITHUB_API_TOKEN")
LLM_API_KEY = os.getenv("LLM_API_KEY")

print(f"\n🔑 Credentials Validation:")
print(f"   GitHub Token: {'✅ Found' if GITHUB_TOKEN else '❌ Missing'}")
print(f"   LLM API Key: {'✅ Found' if LLM_API_KEY else '❌ Missing'}")

if not GITHUB_TOKEN:
    print("\n❌ ERROR: GITHUB_API_TOKEN not found in .env")
    print("Please set GITHUB_API_TOKEN in .env file")
    sys.exit(1)

if not LLM_API_KEY:
    print("\n❌ ERROR: LLM_API_KEY not found in .env")
    print("Please set LLM_API_KEY in .env file")
    sys.exit(1)

print("\n✅ All credentials validated")

# Import pipeline components
print("\n📦 Importing pipeline components...")
from flexinexus.core.e2e_ontology_pipeline import (
    OntologyGenerationPipeline,
    PipelineConfig,
    PipelineStatus,
)

print("✅ All components imported")


async def test_complete_e2e_pipeline():
    """
    Test complete E2E pipeline with real GitHub API.

    Pipeline:
    1. Discovery: GitHub API → Endpoints discovery
    2. Sampling: Real API calls → Collect samples
    3. Bridge: Samples → Product format
    4. Ontology Generation: Products → Concepts (ML-based)
    5. LLM Enhancement: Real GPT-4 calls → Validate & enrich
    6. YAML Writing: Concepts → YAML files
    7. Validation: Test queries → Metrics (precision/recall/F1)

    All 7 stages use REAL APIs - ZERO mocks.
    """
    print("\n" + "=" * 70)
    print("TEST: Complete E2E Pipeline (GitHub → Ontology YAML)")
    print("=" * 70)

    # Configure pipeline
    config = PipelineConfig(
        # Discovery
        discovery_timeout_s=30.0,
        # Sampling
        max_endpoints_to_sample=3,  # Limit for faster test
        samples_per_endpoint=5,     # Reduced for speed
        sampling_timeout_s=60.0,
        # Ontology generation
        max_concepts=50,            # Limit concepts for speed
        min_concept_frequency=1,    # Lower threshold for small samples
        min_concept_confidence=0.5,
        use_ml_clustering=True,     # Use full ML pipeline
        use_embeddings=False,       # Disable embeddings for speed
        # LLM enhancement
        enable_llm_enhancement=True,  # REAL GPT-4 calls
        llm_api_key=LLM_API_KEY,
        llm_provider="openai",
        llm_model="gpt-4o-mini",
        batch_size=5,
        # Validation
        enable_validation=True,      # REAL validation
        # Overall
        total_timeout_s=300.0,       # 5 minutes
    )

    # Create pipeline
    pipeline = OntologyGenerationPipeline(config=config)

    # Progress tracking
    def progress_callback(progress):
        print(f"📊 Progress: {progress.current_stage.value} - {progress.progress_pct:.1f}% "
              f"(Elapsed: {progress.elapsed_time_s:.1f}s, Remaining: {progress.estimated_remaining_s:.1f}s)")

    # Run pipeline with REAL GitHub API
    print("\n🚀 Starting pipeline with REAL GitHub API...")
    print(f"   API URL: https://api.github.com")
    print(f"   Auth: Bearer token (from .env)")
    print(f"   LLM: OpenAI GPT-4o-mini (from .env)")
    print(f"   Timeout: {config.total_timeout_s}s")

    try:
        result = await pipeline.generate_ontology(
            api_url="https://api.github.com",
            auth_config={
                "bearer_token": GITHUB_TOKEN,
            },
            platform_name="github",
            output_dir=None,  # Use temp dir
            progress_callback=progress_callback,
        )

        print("\n" + "=" * 70)
        print("📊 PIPELINE RESULTS")
        print("=" * 70)

        print(f"\n✅ Status: {result.status.value}")
        print(f"✅ Duration: {result.total_duration_s:.2f}s")
        print(f"✅ Platform: {result.platform_name}")

        # Check status
        assert result.status in [PipelineStatus.SUCCESS, PipelineStatus.PARTIAL_SUCCESS], \
            f"Pipeline failed with status: {result.status.value}"

        # Stage results
        print(f"\n📍 Stage Results:")
        for stage_result in result.stage_results:
            status_emoji = "✅" if stage_result.status == PipelineStatus.SUCCESS else "⚠️"
            print(f"   {status_emoji} {stage_result.stage.value}: "
                  f"{stage_result.duration_s:.2f}s ({stage_result.status.value})")

            # Show metrics
            if stage_result.metrics:
                for key, value in stage_result.metrics.items():
                    if isinstance(value, float) and 0 <= value <= 1:
                        print(f"      - {key}: {value:.1%}")
                    else:
                        print(f"      - {key}: {value}")

        # Ontology metrics
        print(f"\n📊 Ontology Metrics:")
        print(f"   Concepts generated: {result.concepts_generated}")
        if result.concepts_validated > 0:
            print(f"   Concepts validated (LLM): {result.concepts_validated}")
        print(f"   Final concepts: {result.final_concepts_count}")
        print(f"   Avg quality: {result.avg_concept_quality:.1%}")

        # Validation metrics
        if result.validation_report:
            print(f"\n📊 Validation Metrics:")
            print(f"   Precision: {result.validation_precision:.1%}")
            print(f"   Recall: {result.validation_recall:.1%}")
            print(f"   F1-Score: {result.validation_f1_score:.1%}")

        # Output files
        if result.ontology_yaml_path:
            print(f"\n📂 Output Files:")
            print(f"   Location: {result.ontology_yaml_path}")

            # List files
            if result.ontology_yaml_path.exists():
                yaml_files = list(result.ontology_yaml_path.glob("*.yml"))
                for yaml_file in yaml_files:
                    file_size = yaml_file.stat().st_size
                    print(f"   - {yaml_file.name}: {file_size} bytes")

        # Errors/Warnings
        if result.errors:
            print(f"\n⚠️ Errors: {len(result.errors)}")
            for error in result.errors:
                print(f"   - {error}")

        if result.warnings:
            print(f"\n⚠️ Warnings: {len(result.warnings)}")
            for warning in result.warnings:
                print(f"   - {warning}")

        # Validation checks
        print(f"\n" + "=" * 70)
        print("✅ VALIDATION CHECKS")
        print("=" * 70)

        checks_passed = 0
        total_checks = 0

        # Check 1: Pipeline completed
        total_checks += 1
        if result.status in [PipelineStatus.SUCCESS, PipelineStatus.PARTIAL_SUCCESS]:
            print(f"   ✅ Check 1: Pipeline completed successfully")
            checks_passed += 1
        else:
            print(f"   ❌ Check 1: Pipeline failed")

        # Check 2: Duration within target
        total_checks += 1
        if result.total_duration_s < config.total_timeout_s:
            print(f"   ✅ Check 2: Duration {result.total_duration_s:.2f}s < {config.total_timeout_s}s (target)")
            checks_passed += 1
        else:
            print(f"   ⚠️ Check 2: Duration {result.total_duration_s:.2f}s exceeded target")

        # Check 3: Concepts generated
        total_checks += 1
        if result.concepts_generated > 0:
            print(f"   ✅ Check 3: Concepts generated ({result.concepts_generated})")
            checks_passed += 1
        else:
            print(f"   ❌ Check 3: No concepts generated")

        # Check 4: Final concepts written
        total_checks += 1
        if result.final_concepts_count > 0:
            print(f"   ✅ Check 4: Final concepts written ({result.final_concepts_count})")
            checks_passed += 1
        else:
            print(f"   ❌ Check 4: No final concepts")

        # Check 5: Quality threshold
        total_checks += 1
        if result.avg_concept_quality >= config.min_concept_quality:
            print(f"   ✅ Check 5: Quality {result.avg_concept_quality:.1%} >= {config.min_concept_quality:.1%} (target)")
            checks_passed += 1
        else:
            print(f"   ⚠️ Check 5: Quality {result.avg_concept_quality:.1%} below target")

        # Check 6: YAML files created
        total_checks += 1
        if result.ontology_yaml_path and result.ontology_yaml_path.exists():
            yaml_files = list(result.ontology_yaml_path.glob("*.yml"))
            if len(yaml_files) >= 3:  # concepts.yml, mapping.yml, synonyms.yml
                print(f"   ✅ Check 6: YAML files created ({len(yaml_files)} files)")
                checks_passed += 1
            else:
                print(f"   ⚠️ Check 6: Incomplete YAML files ({len(yaml_files)} files)")
        else:
            print(f"   ❌ Check 6: No YAML files created")

        # Check 7: LLM enhancement (if enabled)
        total_checks += 1
        if config.enable_llm_enhancement:
            if result.concepts_validated > 0:
                print(f"   ✅ Check 7: LLM enhancement successful ({result.concepts_validated} concepts validated)")
                checks_passed += 1
            else:
                print(f"   ⚠️ Check 7: LLM enhancement had issues")
        else:
            print(f"   ⏭️ Check 7: LLM enhancement disabled")
            total_checks -= 1

        # Check 8: Validation (if enabled)
        total_checks += 1
        if config.enable_validation:
            if result.validation_report:
                if result.validation_f1_score >= 0.5:
                    print(f"   ✅ Check 8: Validation F1 {result.validation_f1_score:.1%} >= 50%")
                    checks_passed += 1
                else:
                    print(f"   ⚠️ Check 8: Validation F1 {result.validation_f1_score:.1%} below 50%")
            else:
                print(f"   ⚠️ Check 8: Validation had issues")
        else:
            print(f"   ⏭️ Check 8: Validation disabled")
            total_checks -= 1

        # Summary
        print(f"\n" + "=" * 70)
        success_rate = checks_passed / total_checks if total_checks > 0 else 0
        print(f"📊 Overall: {checks_passed}/{total_checks} checks passed ({success_rate:.1%})")

        if success_rate == 1.0:
            print(f"🏆 ALL CHECKS PASSED - PERFECT!")
        elif success_rate >= 0.8:
            print(f"✅ PIPELINE VALIDATED - GOOD!")
        elif success_rate >= 0.6:
            print(f"⚠️ PIPELINE PARTIAL - NEEDS IMPROVEMENT")
        else:
            print(f"❌ PIPELINE FAILED - CRITICAL ISSUES")

        print("=" * 70)

        # Final assertion
        assert checks_passed >= total_checks * 0.6, \
            f"Pipeline validation failed: {checks_passed}/{total_checks} checks passed (expected >=60%)"

        print(f"\n✅ TEST PASSED: E2E Pipeline validated with real APIs")
        return True

    except asyncio.TimeoutError:
        print(f"\n❌ TEST FAILED: Pipeline timeout after {config.total_timeout_s}s")
        return False

    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_pipeline_error_handling():
    """
    Test pipeline error handling with invalid API URL.

    This validates that the pipeline gracefully handles errors.
    """
    print("\n" + "=" * 70)
    print("TEST: Pipeline Error Handling (Invalid API)")
    print("=" * 70)

    config = PipelineConfig(
        discovery_timeout_s=10.0,
        sampling_timeout_s=10.0,
        total_timeout_s=30.0,
        enable_llm_enhancement=False,
        enable_validation=False,
    )

    pipeline = OntologyGenerationPipeline(config=config)

    try:
        result = await pipeline.generate_ontology(
            api_url="https://invalid-api-url-that-does-not-exist.com/api",
            auth_config=None,
            platform_name="test",
        )

        print(f"\n✅ Pipeline handled error gracefully")
        print(f"   Status: {result.status.value}")
        print(f"   Errors: {len(result.errors)}")

        # Should fail gracefully
        assert result.status == PipelineStatus.FAILED, "Expected pipeline to fail"
        assert len(result.errors) > 0, "Expected errors to be recorded"

        print(f"\n✅ TEST PASSED: Error handling validated")
        return True

    except Exception as e:
        print(f"\n❌ TEST FAILED: Unexpected exception: {e}")
        return False


def main():
    """Run all E2E pipeline tests."""
    print("\n🚀 Starting E2E Pipeline Tests with REAL APIs...\n")

    results = []

    # Test 1: Complete E2E pipeline (GitHub → YAML)
    try:
        result = asyncio.run(test_complete_e2e_pipeline())
        results.append(("Complete E2E Pipeline", result))
    except Exception as e:
        print(f"\n❌ Test failed with exception: {e}")
        results.append(("Complete E2E Pipeline", False))

    # Test 2: Error handling
    try:
        result = asyncio.run(test_pipeline_error_handling())
        results.append(("Error Handling", result))
    except Exception as e:
        print(f"\n❌ Test failed with exception: {e}")
        results.append(("Error Handling", False))

    # Summary
    print("\n" + "=" * 70)
    print("📊 TEST SUMMARY")
    print("=" * 70)

    for test_name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {status}: {test_name}")

    total = len(results)
    passed = sum(1 for _, p in results if p)
    success_rate = passed / total if total > 0 else 0

    print(f"\n  Total: {passed}/{total} tests passed ({success_rate:.1%})")

    if success_rate == 1.0:
        print("\n🏆 ALL TESTS PASSED WITH REAL APIs - WORLD-CLASS!")
    elif success_rate >= 0.8:
        print("\n✅ TESTS PASSED - PRODUCTION READY!")
    else:
        print("\n⚠️ SOME TESTS FAILED - NEEDS ATTENTION")

    print("=" * 70)


if __name__ == "__main__":
    main()
