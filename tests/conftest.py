import os
import sys
from pathlib import Path
import pytest

# Add backend and root to path for all tests
ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "flexinexus"

# Add ROOT for flexinexus imports
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Add BACKEND_DIR for legacy compatibility
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


def pytest_configure(config):
    config.addinivalue_line("markers", "network: marks tests that require real network/credentials")
    config.addinivalue_line("markers", "e2e: end-to-end tests (may hit network)")


def pytest_collection_modifyitems(config, items):
    allow_network = os.getenv("E2E_NETWORK", "0").lower() in {"1", "true", "yes"}
    skip_network = pytest.mark.skip(reason="network tests disabled; set E2E_NETWORK=1 to enable")

    for item in items:
        path = str(item.fspath).lower()
        # Heuristic: mark as network if filename suggests real/prod/e2e usage
        if any(token in path for token in ["production", "real", "e2e_"]):
            item.add_marker("network")

        if "network" in [mark.name for mark in item.iter_markers()] and not allow_network:
            item.add_marker(skip_network)

