"""
E2E Tests for Suggestions V2 - Standalone Module

Tests the new standalone suggestions V2 router that has zero circular dependencies.

Phase: Day 1 - MVP Testing
Status: Tests architecture and API contracts (mock data)
Future: Day 3 will test full business logic with real data
"""

import asyncio
import pathlib
import sys

import httpx
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "flexinexus"
sys.path.insert(0, str(BACKEND_DIR))

from app.main import app

_transport = httpx.ASGITransport(app=app)


async def _request(method: str, url: str, **kwargs) -> httpx.Response:
    """Make async HTTP request to app."""
    async with httpx.AsyncClient(
        transport=_transport,
        base_url="http://testserver",
        follow_redirects=True,
    ) as client:
        return await client.request(method, url, **kwargs)


def request(method: str, url: str, **kwargs) -> httpx.Response:
    """Synchronous wrapper for async requests."""
    return asyncio.run(_request(method, url, **kwargs))


# ============================================================================
# Import Tests (Verify Zero Circular Dependencies)
# ============================================================================

def test_v2_router_imports_successfully():
    """
    Test that V2 router can be imported without circular dependency errors.

    This is the PRIMARY SUCCESS METRIC for Day 1:
    - V1 (refactored) has circular deps → import fails
    - V2 (standalone) has zero deps → import succeeds
    """
    try:
        from flexinexus.wrappers.gift_genie.routers_v2.suggestions import router
        assert router is not None
        assert hasattr(router, 'prefix')
        assert router.prefix == "/v2/suggestions"
    except ImportError as e:
        pytest.fail(f"V2 router import failed (circular deps not resolved): {e}")


def test_v2_router_has_expected_routes():
    """Test that V2 router has the expected endpoints."""
    from flexinexus.wrappers.gift_genie.routers_v2.suggestions import router

    # Get all route paths (paths include the prefix)
    routes = [route.path for route in router.routes]

    # Should have: POST /v2/suggestions/, GET /v2/suggestions/health
    assert any("/" == route.path or route.path.endswith("/") for route in router.routes), "POST / endpoint missing"
    assert any("health" in route.path for route in router.routes), "GET /health endpoint missing"
    assert len(routes) == 2, f"Expected 2 routes, got {len(routes)}: {routes}"


# ============================================================================
# Health Check Tests
# ============================================================================

def test_v2_health_endpoint_returns_ok():
    """Test /v2/suggestions/health returns correct status."""
    response = request("GET", "/v2/suggestions/health")

    assert response.status_code == 200
    data = response.json()

    # Verify health check structure
    assert data.get("status") == "ok"
    assert data.get("module") == "suggestions_v2"
    assert data.get("circular_deps") == "RESOLVED"
    assert data.get("importable") is True
    assert data.get("phase") == "Day 4+ - Complete (Cache + Metrics + LLM + Ontology)"


# ============================================================================
# POST /v2/suggestions/ Tests (MVP - Mock Data)
# ============================================================================

def test_v2_suggestions_basic_request_returns_200():
    """Test basic suggestion request returns successfully."""
    body = {
        "query": "cadeau pour amateur de vin",
        "mode": "gift",
        "language": "fr",
        "page_size": 10
    }

    response = request("POST", "/v2/suggestions/", json=body)

    assert response.status_code == 200
    data = response.json()

    # Verify response structure
    assert "query" in data
    assert "mode" in data
    assert "items" in data
    assert "total" in data
    assert "timings_ms" in data

    # Verify response values
    assert data["query"] == body["query"]
    assert data["mode"] == body["mode"]
    assert isinstance(data["items"], list)
    assert data["total"] == len(data["items"])
    note = data.get("note")
    if note is not None:
        assert isinstance(note, str)


def test_v2_suggestions_returns_items():
    """Test that V2 returns recommendations and valid metadata."""
    body = {
        "query": "test query",
        "mode": "gift",
    }

    response = request("POST", "/v2/suggestions/", json=body)

    assert response.status_code == 200
    data = response.json()

    items = data.get("items", [])
    assert isinstance(items, list)
    assert data["total"] == len(items)
    if items:
        first_item = items[0]
        assert "product" in first_item
        product = first_item["product"]
        assert product.get("title")
        assert "currency" in product
        assert "score" in first_item
        assert isinstance(first_item["score"], (int, float))
        assert 0.0 <= first_item["score"] <= 1.0
        assert isinstance(first_item.get("reason"), str)
        note = data.get("note") or ""
        assert isinstance(note, str)
    else:
        pytest.skip("Suggestion V2 returned no items; check upstream data sources")


def test_v2_suggestions_respects_page_size():
    """Test that page_size parameter is respected."""
    body = {
        "query": "test",
        "mode": "gift",
        "page_size": 1
    }

    response = request("POST", "/v2/suggestions/", json=body)

    assert response.status_code == 200
    data = response.json()

    items = data.get("items", [])
    assert len(items) == 1, f"page_size=1 but got {len(items)} items"


def test_v2_suggestions_platform_parameter():
    """Supported platforms should respond successfully."""
    body = {"query": "cadeau original", "mode": "gift"}

    for platform in ["ebay", "amazon", "shopify"]:
        response = request("POST", f"/v2/suggestions/?platform={platform}", json=body)
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == len(data.get("items", []))


def test_v2_suggestions_amazon_fallback():
    """Amazon platform should provide recommendations, even without credentials."""
    body = {"query": "cadeau high tech", "mode": "gift"}
    response = request("POST", "/v2/suggestions/?platform=amazon", json=body)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == len(data.get("items", []))
    if data["items"]:
        note = data.get("note") or ""
        assert "fixtures" in note.lower()


# ============================================================================
# Validation Tests
# ============================================================================

def test_v2_suggestions_empty_query_returns_400():
    """Test that empty query is rejected."""
    body = {
        "query": "",  # Empty query
        "mode": "gift"
    }

    response = request("POST", "/v2/suggestions/", json=body)

    assert response.status_code == 400
    data = response.json()
    assert "detail" in data
    assert "empty" in data["detail"].lower()


def test_v2_suggestions_invalid_platform_returns_note():
    """Invalid platform should return explanatory note."""
    body = {"query": "test", "mode": "gift"}

    response = request("POST", "/v2/suggestions/?platform=invalid_platform", json=body)

    assert response.status_code == 200
    data = response.json()
    assert data.get("note")
    assert "not supported" in data["note"].lower()


def test_v2_suggestions_missing_query_field_returns_422():
    """Test that missing query field returns validation error."""
    body = {
        "mode": "gift",
        # Missing "query" field
    }

    response = request("POST", "/v2/suggestions/", json=body)

    # FastAPI/Pydantic validation error
    assert response.status_code == 422


# ============================================================================
# Response Schema Tests
# ============================================================================

def test_v2_suggestions_response_has_timings():
    """Test that response includes timing information."""
    body = {"query": "test", "mode": "gift"}

    response = request("POST", "/v2/suggestions/", json=body)

    assert response.status_code == 200
    data = response.json()

    assert "timings_ms" in data
    timings = data["timings_ms"]
    assert isinstance(timings, dict)
    assert "total_ms" in timings
    assert isinstance(timings["total_ms"], (int, float))


def test_v2_suggestions_item_schema():
    """Test that item schema matches expected structure."""
    body = {"query": "test", "mode": "gift"}

    response = request("POST", "/v2/suggestions/", json=body)

    assert response.status_code == 200
    data = response.json()

    items = data.get("items", [])
    assert len(items) > 0

    item = items[0]

    # Required fields (nested product)
    assert isinstance(item.get("score"), (int, float))
    assert isinstance(item.get("reason"), str)
    assert "product" in item
    prod = item["product"]
    assert isinstance(prod.get("title"), str)
    assert isinstance(prod.get("currency"), str) or prod.get("currency") is None
    # Optional fields (may be None)
    for k in ("price", "url", "image"):
        assert k in prod


# ============================================================================
# Integration Tests
# ============================================================================

def test_main_app_includes_v2_router():
    """Test that main app successfully includes V2 router."""
    # This test verifies the integration in main.py works
    response = request("GET", "/v2/suggestions/health")

    # If V2 router is not included, this would return 404
    assert response.status_code == 200


def test_v2_coexists_with_v1():
    """
    Test that V2 and V1 can coexist (if V1 imports are resolved).

    Note: This test may fail if V1 has circular deps or runtime errors, which is expected.
    """
    # Try V2 (should always work)
    v2_response = request("GET", "/v2/suggestions/health")
    assert v2_response.status_code == 200, "V2 should always be available"

    # Try V1 (may fail if circular deps or runtime errors exist)
    v1_response = request("POST", "/api/v1/suggestions", json={"query": "test", "mode": "gift"})

    # V1 may return 404 (not loaded), 500 (runtime error), or work (200/400/422)
    # All cases are OK for Day 1 - we're testing V2 works independently
    if v1_response.status_code == 404:
        # V1 not available (circular deps at import) - V2 works standalone ✅
        pass
    elif v1_response.status_code == 500:
        # V1 has runtime errors (e.g., missing config) - V2 works standalone ✅
        pass
    else:
        # Both work - excellent! ✅
        assert v1_response.status_code in {200, 400, 422}


# ============================================================================
# Debug Mode Tests
# ============================================================================

def test_v2_suggestions_debug_parameter():
    """Test that debug parameter is accepted."""
    body = {"query": "test", "mode": "gift"}

    # Debug mode should not break the request
    response = request("POST", "/v2/suggestions/?debug=true", json=body)
    assert response.status_code == 200


# ============================================================================
# Performance Tests (Basic)
# ============================================================================

def test_v2_suggestions_response_time():
    """
    Test that V2 responds quickly (MVP has no heavy logic).

    Note: This is a basic test. Full performance benchmarks in Day 3.
    """
    body = {"query": "test", "mode": "gift"}

    import time
    start = time.time()
    response = request("POST", "/v2/suggestions/", json=body)
    elapsed = time.time() - start

    assert response.status_code == 200
    # MVP should respond in < 1 second (no heavy logic, mock data)
    assert elapsed < 1.0, f"Response took {elapsed:.2f}s (expected < 1s)"


# ============================================================================
# Regression Tests
# ============================================================================

def test_v2_does_not_break_main_app_health():
    """Test that adding V2 router doesn't break main app health check."""
    response = request("GET", "/healthz")

    assert response.status_code == 200
    data = response.json()
    assert data.get("status") in {"ok", "degraded"}


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v", "--tb=short"])
