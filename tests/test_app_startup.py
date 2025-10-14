#!/usr/bin/env python3
"""
Quick startup test for FlexiNexus with eBay Inventory Wrapper.

Tests that the app can start and the wrapper is integrated.
"""

import sys
import os

# Speed up testing
os.environ['SKIP_ONTOLOGY_WARMUP'] = '1'
os.environ['ENABLE_ADMIN'] = 'false'

print("Testing FlexiNexus app startup with eBay Inventory Wrapper...\n")

try:
    from fastapi.testclient import TestClient
    from flexinexus.main import create_app

    print("1. Creating app...")
    app = create_app()
    print("   ✅ App created\n")

    print("2. Creating test client...")
    client = TestClient(app)
    print("   ✅ Test client ready\n")

    # Test Core health
    print("3. Testing /healthz endpoint...")
    response = client.get("/healthz")
    if response.status_code == 200:
        data = response.json()
        wrappers = data.get("wrappers", {})
        ebay = wrappers.get("ebay_inventory", {})

        print(f"   ✅ Health check OK")
        print(f"   - eBay Inventory available: {ebay.get('available')}")
        print(f"   - Version: {ebay.get('version')}")
    else:
        print(f"   ❌ Health check failed: {response.status_code}")
        sys.exit(1)

    # Test wrapper health
    print("\n4. Testing /wrappers/ebay-inventory/health...")
    response = client.get("/wrappers/ebay-inventory/health")
    if response.status_code == 200:
        data = response.json()
        print(f"   ✅ Wrapper health OK")
        print(f"   - Status: {data.get('status')}")
        print(f"   - Wrapper: {data.get('wrapper')}")
    else:
        print(f"   ❌ Wrapper health failed: {response.status_code}")
        sys.exit(1)

    # Test demo endpoint
    print("\n5. Testing /wrappers/ebay-inventory/demo...")
    response = client.get("/wrappers/ebay-inventory/demo")
    if response.status_code == 200:
        data = response.json()
        print(f"   ✅ Demo endpoint OK")
        print(f"   - Demo: {data.get('demo')}")
    else:
        print(f"   ❌ Demo failed: {response.status_code}")
        sys.exit(1)

    print("\n" + "=" * 70)
    print("🎉 ALL TESTS PASSED!")
    print("=" * 70)
    print("\n✅ FlexiNexus Core + eBay Inventory Wrapper integration complete!")
    print("✅ Ready for OAuth implementation (Phase 1.2)")

    sys.exit(0)

except Exception as e:
    print(f"\n❌ TEST FAILED: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
