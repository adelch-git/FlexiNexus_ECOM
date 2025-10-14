#!/usr/bin/env python3
"""
Health check tests for eBay Inventory Wrapper.

Tests wrapper endpoints without requiring authentication.
"""

import sys
import httpx
import asyncio
from typing import Dict, Any


BASE_URL = "http://localhost:8000"


async def test_core_health():
    """Test Core health endpoint includes wrapper info."""
    print("1. Testing Core /healthz endpoint...")

    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{BASE_URL}/healthz", timeout=10.0)

            if response.status_code != 200:
                print(f"   ❌ Status: {response.status_code}")
                return False

            data = response.json()

            # Check wrappers section
            if "wrappers" not in data:
                print(f"   ❌ No 'wrappers' key in response")
                return False

            if "ebay_inventory" not in data["wrappers"]:
                print(f"   ❌ No 'ebay_inventory' in wrappers")
                return False

            wrapper_info = data["wrappers"]["ebay_inventory"]

            print(f"   ✅ Core health OK")
            print(f"   - eBay Inventory available: {wrapper_info.get('available')}")
            print(f"   - Version: {wrapper_info.get('version')}")
            print(f"   - Endpoint: {wrapper_info.get('endpoint')}")

            return wrapper_info.get("available", False)

        except Exception as e:
            print(f"   ❌ Request failed: {e}")
            return False


async def test_wrapper_health():
    """Test wrapper /health endpoint."""
    print("\n2. Testing /wrappers/ebay-inventory/health...")

    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                f"{BASE_URL}/wrappers/ebay-inventory/health",
                timeout=5.0
            )

            if response.status_code != 200:
                print(f"   ❌ Status: {response.status_code}")
                return False

            data = response.json()

            # Check response structure
            required_keys = ["status", "wrapper", "version", "capabilities"]
            missing = [k for k in required_keys if k not in data]

            if missing:
                print(f"   ❌ Missing keys: {missing}")
                return False

            print(f"   ✅ Wrapper health OK")
            print(f"   - Status: {data.get('status')}")
            print(f"   - Wrapper: {data.get('wrapper')}")
            print(f"   - Version: {data.get('version')}")

            capabilities = data.get("capabilities", {})
            print(f"   - Multi-marketplace: {capabilities.get('multi_marketplace')}")
            print(f"   - Supported: {capabilities.get('supported_marketplaces')}")

            return data.get("status") == "healthy"

        except Exception as e:
            print(f"   ❌ Request failed: {e}")
            return False


async def test_wrapper_demo():
    """Test wrapper /demo endpoint (no auth required)."""
    print("\n3. Testing /wrappers/ebay-inventory/demo...")

    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                f"{BASE_URL}/wrappers/ebay-inventory/demo",
                timeout=5.0
            )

            if response.status_code != 200:
                print(f"   ❌ Status: {response.status_code}")
                return False

            data = response.json()

            # Check response structure
            if "demo" not in data or "comparison" not in data:
                print(f"   ❌ Invalid demo structure")
                return False

            print(f"   ✅ Demo endpoint OK")
            print(f"   - Demo: {data.get('demo')}")

            comparison = data.get("comparison", {})
            if "ebay_api" in comparison and "flexinexus" in comparison:
                ebay_markets = comparison["ebay_api"].get("supported_marketplaces", [])
                flex_markets = comparison["flexinexus"].get("supported_marketplaces", [])
                print(f"   - eBay API markets: {len(ebay_markets)}")
                print(f"   - FlexiNexus markets: {len(flex_markets)}")

            return True

        except Exception as e:
            print(f"   ❌ Request failed: {e}")
            return False


async def test_openapi_docs():
    """Test that OpenAPI docs include wrapper."""
    print("\n4. Testing OpenAPI documentation...")

    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{BASE_URL}/openapi.json", timeout=5.0)

            if response.status_code != 200:
                print(f"   ❌ Status: {response.status_code}")
                return False

            openapi = response.json()
            paths = openapi.get("paths", {})

            # Check for wrapper endpoints
            wrapper_paths = [p for p in paths if "/wrappers/ebay-inventory" in p]

            print(f"   ✅ OpenAPI docs OK")
            print(f"   - Total paths: {len(paths)}")
            print(f"   - eBay Inventory paths: {len(wrapper_paths)}")

            if wrapper_paths:
                print(f"   - Sample paths:")
                for path in wrapper_paths[:3]:
                    print(f"     • {path}")

            return len(wrapper_paths) > 0

        except Exception as e:
            print(f"   ❌ Request failed: {e}")
            return False


async def main():
    """Run all health check tests."""
    print("=" * 70)
    print("eBay Inventory Wrapper - Health Check Tests")
    print("=" * 70)
    print(f"\nBase URL: {BASE_URL}")
    print("\nNOTE: FlexiNexus must be running at {BASE_URL}")
    print("      Start with: uvicorn flexinexus.main:app --reload\n")

    # Check if server is running
    print("0. Checking if server is running...")
    async with httpx.AsyncClient() as client:
        try:
            await client.get(BASE_URL, timeout=2.0)
            print("   ✅ Server is running\n")
        except Exception as e:
            print(f"   ❌ Server not reachable: {e}")
            print("\n   Please start FlexiNexus server first:")
            print("   uvicorn flexinexus.main:app --reload")
            return 1

    # Run tests
    tests = [
        test_core_health,
        test_wrapper_health,
        test_wrapper_demo,
        test_openapi_docs,
    ]

    results = []
    for test_func in tests:
        try:
            result = await test_func()
            results.append(result)
        except Exception as e:
            print(f"   ❌ Test error: {e}")
            results.append(False)

    # Summary
    print("\n" + "=" * 70)
    print(f"Results: {sum(results)}/{len(results)} tests passed")
    print("=" * 70)

    if all(results):
        print("\n🎉 ALL HEALTH CHECKS PASSED!")
        print("   eBay Inventory Wrapper is fully integrated and operational.")
        return 0
    else:
        print("\n⚠️  SOME HEALTH CHECKS FAILED")
        print("   Review errors above. Server may need to be started.")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
