#!/usr/bin/env python3
"""
🔥 PRODUCTION VALIDATION SCRIPT - STANDALONE 🔥

Validates Gift Genie works with REAL credentials:
- eBay Browse API (production)
- OpenAI GPT (LLM slot extraction  
- Complete end-to-end workflow

Run: python validate_production_credentials.py

This script uses asyncio directly (no pytest) to avoid event loop issues.
"""

import asyncio
import json
import logging
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

# Add backend to path
BACKEND_DIR = Path(__file__).parent / "curateur-cadeaux" / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from flexinexus.core.config import get_settings
from flexinexus.packs.ecommerce.adapters import get_adapter
from flexinexus.core.services.llm_client import LLMClient
from flexinexus.core.ontology import map_slots_to_queries
from flexinexus.packs.ecommerce.adapters.ebay.adapter import EbaySearchFilters

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("validation")

# Results storage
results = {
    "timestamp": datetime.now().isoformat(),
    "tests": {},
    "summary": {}
}


def test_header(test_name: str):
    """Print test header"""
    print("\n" + "=" * 80)
    print(f"🧪 {test_name}")
    print("=" * 80)


def test_success(test_name: str, data: Dict[str, Any]):
    """Record test success"""
    print(f"✅ {test_name} PASSED")
    results["tests"][test_name] = {"status": "passed", "data": data}


def test_failure(test_name: str, error: Exception):
    """Record test failure"""
    print(f"❌ {test_name} FAILED: {error}")
    results["tests"][test_name] = {"status": "failed", "error": str(error)}


async def test_01_credentials():
    """Test 1: Verify credentials are configured"""
    test_header("TEST 1: Credentials Verification")
    
    try:
        settings = get_settings()
        
        # Check eBay
        if not settings.ebay_client_id or not settings.ebay_client_secret:
            raise ValueError("eBay credentials not configured in .env")
        print(f"✅ eBay Credentials: CONFIGURED (env={settings.ebay_env})")
        
        # Check OpenAI
        if not settings.llm_api_key:
            raise ValueError("OpenAI API key not configured in .env")
        print(f"✅ OpenAI Credentials: CONFIGURED (provider={settings.llm_provider})")
        
        # Check Redis (optional)
        if settings.redis_enabled:
            print(f"✅ Redis: CONFIGURED ({settings.redis_url})")
        else:
            print("⚠️  Redis: NOT CONFIGURED (using in-memory cache)")
        
        test_success("credentials", {
            "ebay_env": settings.ebay_env,
            "llm_provider": settings.llm_provider,
            "redis_enabled": settings.redis_enabled
        })
        
        return settings
        
    except Exception as e:
        test_failure("credentials", e)
        raise


async def test_02_ebay_authentication(settings):
    """Test 2: eBay OAuth2 authentication"""
    test_header("TEST 2: eBay Authentication")
    
    try:
        adapter = get_adapter("ebay", settings)
        
        print("🔐 Authenticating with eBay API...")
        start_time = time.time()
        
        auth_result = await adapter.authenticate()
        elapsed = time.time() - start_time
        
        if not auth_result:
            raise ValueError("Authentication returned False")
        
        print(f"✅ Authentication successful in {elapsed:.2f}s")
        print(f"   Platform: {adapter.platform_name}")
        print(f"   Authenticated: {adapter._authenticated}")
        
        # Test connection
        print("🔌 Testing API connection...")
        connection_ok = await adapter.test_connection()
        
        if not connection_ok:
            raise ValueError("Connection test failed")
        
        print("✅ Connection test passed")
        
        test_success("ebay_authentication", {
            "auth_time_seconds": elapsed,
            "platform": adapter.platform_name,
            "connection_ok": connection_ok
        })
        
        return adapter
        
    except Exception as e:
        test_failure("ebay_authentication", e)
        raise


async def test_03_ebay_search(adapter):
    """Test 3: Search real products on eBay"""
    test_header("TEST 3: eBay Product Search")
    
    try:
        query = "fishing rod gift"
        print(f"🔍 Searching for: '{query}'")
        
        start_time = time.time()
        
        filters = EbaySearchFilters(
            query=query,
            limit=5,
            price_min=None,
            price_max=None,
            offset=0
        )
        
        products = await adapter.search_products(filters)
        elapsed = time.time() - start_time
        
        print(f"⏱️  Search completed in {elapsed:.2f}s")
        print(f"📦 Found {len(products)} products")
        
        if not products:
            raise ValueError("No products found")
        
        # Show sample
        sample = products[0]
        print(f"\n📋 Sample Product:")
        print(f"   - ID: {sample.get('id', 'N/A')[:30]}...")
        print(f"   - Title: {sample.get('title', 'N/A')[:60]}...")
        print(f"   - Price: {sample.get('price')} {sample.get('currency')}")
        
        test_success("ebay_search", {
            "query": query,
            "products_found": len(products),
            "search_time_seconds": elapsed,
            "sample_product": {
                "id": sample.get('id', 'N/A')[:30],
                "title": sample.get('title', 'N/A')[:60],
                "price": sample.get('price'),
                "currency": sample.get('currency')
            }
        })
        
        return products
        
    except Exception as e:
        test_failure("ebay_search", e)
        raise


async def test_04_llm_extraction(settings):
    """Test 4: OpenAI LLM slot extraction"""
    test_header("TEST 4: OpenAI LLM Slot Extraction")
    
    try:
        llm_client = LLMClient(settings)
        
        query = "cadeau anniversaire papa 55 ans qui aime la pêche"
        print(f"🔍 Query: '{query}'")
        
        start_time = time.time()
        
        # Extract slots (NOT async)
        slots = llm_client.extract_slots(query, language="fr")
        elapsed = time.time() - start_time
        
        print(f"⏱️  Extraction completed in {elapsed:.2f}s")
        print(f"📋 Extracted Slots:")
        print(f"   - Relation: {slots.relation}")
        print(f"   - Age: {slots.age}")
        print(f"   - Interests: {slots.interests}")
        print(f"   - Occasion: {slots.occasion}")
        print(f"   - Budget: {slots.budget_eur} EUR")
        print(f"   - Mode: {slots.mode}")
        print(f"   - Source: {llm_client.last_source}")
        
        # Validate
        if not slots.relation:
            print("⚠️  Warning: No relation extracted")
        
        if not slots.interests and llm_client.last_source == "llm":
            print("⚠️  Warning: No interests extracted (LLM may have timed out)")
        
        test_success("llm_extraction", {
            "query": query,
            "extraction_time_seconds": elapsed,
            "source": llm_client.last_source,
            "relation": slots.relation,
            "age": slots.age,
            "interests": slots.interests,
            "occasion": slots.occasion,
            "budget_eur": slots.budget_eur,
            "mode": slots.mode
        })
        
        return slots
        
    except Exception as e:
        test_failure("llm_extraction", e)
        raise


async def test_05_end_to_end(settings, adapter):
    """Test 5: Complete end-to-end pipeline"""
    test_header("TEST 5: End-to-End Suggestions Pipeline")
    
    try:
        llm_client = LLMClient(settings)
        
        query = "cadeau noël papa 60 ans bricolage"
        print(f"🔍 User Query: '{query}'")
        
        # Step 1: Extract slots
        print("\n📍 Step 1/3: Extracting slots with OpenAI...")
        start_llm = time.time()
        
        slots = llm_client.extract_slots(query, language="fr")
        llm_time = time.time() - start_llm
        
        print(f"   ✅ Slots extracted in {llm_time:.2f}s")
        print(f"      - Relation: {slots.relation}")
        print(f"      - Interests: {slots.interests}")
        
        # Step 2: Map to ontology
        print("\n📍 Step 2/3: Mapping to ontology...")
        start_onto = time.time()
        
        mapped = map_slots_to_queries(slots, "ebay", query)
        onto_time = time.time() - start_onto
        
        print(f"   ✅ Mapping completed in {onto_time:.2f}s")
        print(f"      - Concepts: {mapped.get('concepts', [])}")
        print(f"      - Keywords: {mapped.get('keywords_inc', [])[:5]}")
        
        # Step 3: Search products
        print("\n📍 Step 3/3: Searching products on eBay...")
        start_search = time.time()
        
        keywords = " ".join(mapped.get('keywords_inc', [])[:3]) or "gift"
        filters = EbaySearchFilters(
            query=keywords,
            limit=5,
            price_min=None,
            price_max=None,
            offset=0
        )
        
        products = await adapter.search_products(filters)
        search_time = time.time() - start_search
        
        print(f"   ✅ Search completed in {search_time:.2f}s")
        print(f"      - Products found: {len(products)}")
        
        # Total time
        total_time = llm_time + onto_time + search_time
        print(f"\n⏱️  Total Pipeline Time: {total_time:.2f}s")
        print(f"   - LLM: {llm_time:.2f}s ({llm_time/total_time*100:.1f}%)")
        print(f"   - Ontology: {onto_time:.2f}s ({onto_time/total_time*100:.1f}%)")
        print(f"   - Search: {search_time:.2f}s ({search_time/total_time*100:.1f}%)")
        
        # Show recommendations
        if products:
            print(f"\n📋 Sample Recommendations:")
            for i, product in enumerate(products[:3], 1):
                print(f"   {i}. {product.get('title', 'N/A')[:60]}...")
                print(f"      Price: {product.get('price')} {product.get('currency')}")
        
        # Validate
        if not products:
            raise ValueError("No products found in pipeline")
        
        if total_time > 20.0:
            print(f"⚠️  Warning: Pipeline slow ({total_time:.2f}s > 20s)")
        
        test_success("end_to_end", {
            "query": query,
            "total_time_seconds": total_time,
            "llm_time_seconds": llm_time,
            "ontology_time_seconds": onto_time,
            "search_time_seconds": search_time,
            "products_found": len(products),
            "llm_source": llm_client.last_source,
            "within_sla": total_time < 20.0
        })
        
    except Exception as e:
        test_failure("end_to_end", e)
        raise


async def main():
    """Run all validation tests"""
    print("=" * 80)
    print("🔥 PRODUCTION CREDENTIALS VALIDATION - STANDALONE")
    print("=" * 80)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    try:
        # Test 1: Credentials
        settings = await test_01_credentials()
        
        # Test 2: eBay Authentication
        adapter = await test_02_ebay_authentication(settings)
        
        # Test 3: eBay Search
        await test_03_ebay_search(adapter)
        
        # Test 4: LLM Extraction
        await test_04_llm_extraction(settings)
        
        # Test 5: End-to-End
        await test_05_end_to_end(settings, adapter)
        
        # Summary
        print("\n" + "=" * 80)
        print("📊 VALIDATION SUMMARY")
        print("=" * 80)
        
        passed = sum(1 for t in results["tests"].values() if t["status"] == "passed")
        total = len(results["tests"])
        
        print(f"Tests Passed: {passed}/{total}")
        print(f"Success Rate: {passed/total*100:.1f}%")
        
        results["summary"] = {
            "passed": passed,
            "total": total,
            "success_rate": passed/total,
            "all_passed": passed == total
        }
        
        # Save results
        results_file = Path("validation_results.json")
        with open(results_file, "w") as f:
            json.dump(results, f, indent=2, default=str)
        
        print(f"\n💾 Results saved to: {results_file}")
        
        if passed == total:
            print("\n🎉 ALL TESTS PASSED! System is Production-Ready!")
            return 0
        else:
            print(f"\n⚠️  {total - passed} test(s) failed. Check logs above.")
            return 1
            
    except Exception as e:
        print(f"\n❌ CRITICAL ERROR: {e}")
        results["summary"] = {"critical_error": str(e)}
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)

