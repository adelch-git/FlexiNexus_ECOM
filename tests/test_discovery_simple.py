"""
Simple test to validate Discovery Engine imports and basic instantiation.
"""

import sys
from pathlib import Path

# Setup Python path
ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "flexinexus"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import pytest


def test_discovery_engine_imports():
    """Test that Discovery Engine can be imported."""
    from flexinexus.core.discovery import APIDiscoveryEngine, AuthConfig, AuthType, APIType

    assert APIDiscoveryEngine is not None
    assert AuthConfig is not None
    assert AuthType is not None
    assert APIType is not None

    print("✅ All imports successful")


def test_discovery_engine_instantiation():
    """Test that Discovery Engine can be instantiated."""
    from flexinexus.core.discovery import APIDiscoveryEngine

    engine = APIDiscoveryEngine(
        max_crawl_depth=2,
        max_urls_per_domain=50,
        request_timeout=10.0,
    )

    assert engine is not None
    assert engine.max_crawl_depth == 2
    assert engine.max_urls_per_domain == 50
    assert engine.request_timeout == 10.0

    print("✅ Engine instantiation successful")


def test_auth_config():
    """Test AuthConfig creation and header building."""
    from flexinexus.core.discovery import AuthConfig, AuthType

    # Test API Key auth
    auth = AuthConfig(
        auth_type=AuthType.API_KEY,
        api_key="test_key_123",
        api_key_header="X-API-Key"
    )

    headers = auth.build_headers()
    assert "X-API-Key" in headers
    assert headers["X-API-Key"] == "test_key_123"

    # Test Bearer token
    auth2 = AuthConfig(
        auth_type=AuthType.BEARER,
        bearer_token="bearer_token_456"
    )

    headers2 = auth2.build_headers()
    assert "Authorization" in headers2
    assert headers2["Authorization"] == "Bearer bearer_token_456"

    print("✅ AuthConfig works correctly")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
