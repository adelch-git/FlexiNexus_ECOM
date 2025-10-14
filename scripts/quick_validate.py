"""Quick validation - Tests basic imports only."""

import sys
from pathlib import Path

# Add project root
root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))

print("🔍 Quick Migration Validation\n")

# Test 1: Bridge Layer
try:
    from flexinexus.bridge import LegacyBridge, get_bridge
    print("✅ Bridge Layer: OK")
    bridge = get_bridge()
    progress = bridge.get_migration_progress()
    print(f"   Progress: {progress['progress_percentage']}%")
except Exception as e:
    print(f"❌ Bridge Layer: FAILED - {e}")
    sys.exit(1)

# Test 2: Core Components
try:
    from flexinexus.core import UniversalDecisionEngine
    from flexinexus.core.discovery import APIDiscoveryEngine
    from flexinexus.core.ontology import HybridOntologyEngine
    from flexinexus.core.consensus import HybridConsensusEngine
    from flexinexus.core.generation import AdapterGenerator
    print("✅ Core Components: OK")
except Exception as e:
    print(f"❌ Core Components: FAILED - {e}")
    sys.exit(1)

# Test 3: Routers
try:
    from flexinexus.routers.cognitive_mesh import router as cognitive_mesh_router
    print("✅ Cognitive Mesh Router: OK")
    routes = [r.path for r in cognitive_mesh_router.routes]
    print(f"   Endpoints: {len(routes)}")
except Exception as e:
    print(f"❌ Cognitive Mesh Router: FAILED - {e}")
    sys.exit(1)

# Test 4: Packs
try:
    from flexinexus.packs.ecommerce import ECOMMERCE_ONTOLOGY
    print("✅ E-commerce Pack: OK")
except Exception as e:
    print(f"⚠️ E-commerce Pack: {e}")

# Test 5: Metrics
try:
    from flexinexus.core.metrics.prometheus import get_metrics_registry
    registry = get_metrics_registry()
    print("✅ Metrics: OK")
except Exception as e:
    print(f"⚠️ Metrics: {e}")

print("\n✅ ALL CRITICAL TESTS PASSED!")
print("🚀 FlexiNexus migration is functional")