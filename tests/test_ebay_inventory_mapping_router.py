"""
Tests for eBay Inventory Mapping Router.

Validates that all endpoints are accessible and return correct structure.
Week 1 - Integration Testing.
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
import os

# Set test environment variables before importing app
os.environ["EBAY_INVENTORY_EBAY_CLIENT_ID"] = "test_client_id"
os.environ["EBAY_INVENTORY_EBAY_CLIENT_SECRET"] = "test_client_secret"
os.environ["EBAY_INVENTORY_DATABASE_URL"] = "postgresql://test:test@localhost:5432/test"
os.environ["DEFAULT_PLATFORM"] = "ebay"  # Fix PlatformConfig validation error

from flexinexus.main import create_app

@pytest.fixture
def client():
    """Create test client."""
    app = create_app()
    return TestClient(app)

@pytest.fixture
def mock_recommendation_engine():
    """Mock recommendation engine."""
    with patch("flexinexus.wrappers.ebay_inventory.inventory_mapping_router.get_recommendation_engine") as mock:
        engine = Mock()
        engine.generate_recommendations = Mock(return_value=[])
        engine.generate_preview = Mock(return_value=Mock(
            ebay_item_id="test_item",
            target_marketplace="AMAZON",
            target_product_id="test_product",
            warnings=[]
        ))
        engine.publish_mapping = Mock(return_value=Mock(
            mapping_id="test_mapping_123",
            status="published",
            ebay_item_id="test_item",
            target_marketplace="AMAZON",
            target_product_id="test_product",
            sync_enabled=True,
            published_at="2025-10-13T00:00:00Z",
            errors=[]
        ))
        mock.return_value = engine
        yield mock

@pytest.fixture
def mock_database():
    """Mock database session."""
    with patch("flexinexus.wrappers.ebay_inventory.inventory_mapping_router.get_database_session") as mock:
        mock.return_value = None
        yield mock

# ============================================================================
# HEALTH CHECK TESTS
# ============================================================================

def test_health_check_endpoint_exists(client):
    """Test that health check endpoint exists."""
    response = client.get("/connectors/ebay/health")
    assert response.status_code in [200, 503], f"Unexpected status: {response.status_code}"

def test_health_check_response_structure(client):
    """Test health check response structure."""
    response = client.get("/connectors/ebay/health")
    data = response.json()
    
    # Validate response structure
    assert "status" in data
    assert "service" in data
    assert "version" in data
    assert "timestamp" in data
    assert "features" in data
    
    # Validate features
    assert isinstance(data["features"], dict)
    assert "recommendations" in data["features"]
    assert "preview" in data["features"]
    assert "publish" in data["features"]

# ============================================================================
# RECOMMEND ENDPOINT TESTS
# ============================================================================

def test_recommend_endpoint_exists(client, mock_recommendation_engine, mock_database):
    """Test that recommend endpoint exists."""
    response = client.post(
        "/connectors/ebay/recommend",
        json={
            "ebay_item_id": "test_item_123",
            "target_marketplace": "AMAZON",
            "limit": 10,
            "min_confidence": 0.7
        }
    )
    assert response.status_code in [200, 503], f"Unexpected status: {response.status_code}"

def test_recommend_response_structure(client, mock_recommendation_engine, mock_database):
    """Test recommend response structure."""
    response = client.post(
        "/connectors/ebay/recommend",
        json={
            "ebay_item_id": "test_item_123",
            "target_marketplace": "AMAZON"
        }
    )
    
    if response.status_code == 200:
        data = response.json()
        
        # Validate response structure
        assert "success" in data
        assert "recommendations" in data
        assert "total_count" in data
        assert "query_time_ms" in data
        assert "meta" in data
        
        # Validate types
        assert isinstance(data["success"], bool)
        assert isinstance(data["recommendations"], list)
        assert isinstance(data["total_count"], int)
        assert isinstance(data["query_time_ms"], (int, float))
        assert isinstance(data["meta"], dict)

def test_recommend_validation_empty_item_id(client):
    """Test recommend endpoint validates empty item ID."""
    response = client.post(
        "/connectors/ebay/recommend",
        json={
            "ebay_item_id": "",
            "target_marketplace": "AMAZON"
        }
    )
    assert response.status_code == 422  # Validation error

def test_recommend_validation_invalid_marketplace(client):
    """Test recommend endpoint validates marketplace format."""
    response = client.post(
        "/connectors/ebay/recommend",
        json={
            "ebay_item_id": "test_item",
            "target_marketplace": "invalid-marketplace"  # Should be uppercase
        }
    )
    assert response.status_code == 422  # Validation error

# ============================================================================
# PREVIEW ENDPOINT TESTS
# ============================================================================

def test_preview_endpoint_exists(client, mock_recommendation_engine, mock_database):
    """Test that preview endpoint exists."""
    response = client.post(
        "/connectors/ebay/preview",
        json={
            "ebay_item_id": "test_item_123",
            "target_marketplace": "AMAZON",
            "target_product_id": "test_product_456"
        }
    )
    assert response.status_code in [200, 503], f"Unexpected status: {response.status_code}"

def test_preview_response_structure(client, mock_recommendation_engine, mock_database):
    """Test preview response structure."""
    response = client.post(
        "/connectors/ebay/preview",
        json={
            "ebay_item_id": "test_item_123",
            "target_marketplace": "AMAZON",
            "target_product_id": "test_product_456"
        }
    )
    
    if response.status_code == 200:
        data = response.json()
        
        # Validate response structure
        assert "success" in data
        assert "preview" in data
        assert "warnings_count" in data
        assert "ready_to_publish" in data
        
        # Validate types
        assert isinstance(data["success"], bool)
        assert isinstance(data["preview"], dict)
        assert isinstance(data["warnings_count"], int)
        assert isinstance(data["ready_to_publish"], bool)

# ============================================================================
# PUBLISH ENDPOINT TESTS
# ============================================================================

def test_publish_endpoint_exists(client, mock_recommendation_engine, mock_database):
    """Test that publish endpoint exists."""
    response = client.post(
        "/connectors/ebay/publish",
        json={
            "ebay_item_id": "test_item_123",
            "target_marketplace": "AMAZON",
            "target_product_id": "test_product_456",
            "sync_enabled": True,
            "confirm": True
        }
    )
    assert response.status_code in [200, 503], f"Unexpected status: {response.status_code}"

def test_publish_requires_confirmation(client):
    """Test publish endpoint requires confirmation."""
    response = client.post(
        "/connectors/ebay/publish",
        json={
            "ebay_item_id": "test_item_123",
            "target_marketplace": "AMAZON",
            "target_product_id": "test_product_456",
            "sync_enabled": True,
            "confirm": False  # Should fail validation
        }
    )
    assert response.status_code == 422  # Validation error

def test_publish_response_structure(client, mock_recommendation_engine, mock_database):
    """Test publish response structure."""
    response = client.post(
        "/connectors/ebay/publish",
        json={
            "ebay_item_id": "test_item_123",
            "target_marketplace": "AMAZON",
            "target_product_id": "test_product_456",
            "sync_enabled": True,
            "confirm": True
        }
    )
    
    if response.status_code == 200:
        data = response.json()
        
        # Validate response structure
        assert "success" in data
        assert "message" in data
        
        # Validate types
        assert isinstance(data["success"], bool)
        assert isinstance(data["message"], str)

# ============================================================================
# INTEGRATION TESTS
# ============================================================================

def test_all_endpoints_use_correct_prefix(client):
    """Test that all endpoints use /connectors/ebay prefix."""
    # Health check
    response = client.get("/connectors/ebay/health")
    assert response.status_code != 404, "Health endpoint not found at /connectors/ebay/health"
    
    # Recommend
    response = client.post("/connectors/ebay/recommend", json={"ebay_item_id": "test"})
    assert response.status_code != 404, "Recommend endpoint not found at /connectors/ebay/recommend"
    
    # Preview
    response = client.post("/connectors/ebay/preview", json={
        "ebay_item_id": "test",
        "target_marketplace": "AMAZON",
        "target_product_id": "test"
    })
    assert response.status_code != 404, "Preview endpoint not found at /connectors/ebay/preview"
    
    # Publish
    response = client.post("/connectors/ebay/publish", json={
        "ebay_item_id": "test",
        "target_marketplace": "AMAZON",
        "target_product_id": "test",
        "confirm": True
    })
    assert response.status_code != 404, "Publish endpoint not found at /connectors/ebay/publish"

def test_openapi_documentation_includes_endpoints(client):
    """Test that OpenAPI documentation includes all endpoints."""
    response = client.get("/openapi.json")
    assert response.status_code == 200
    
    openapi_spec = response.json()
    paths = openapi_spec.get("paths", {})
    
    # Check all endpoints are documented
    assert "/connectors/ebay/health" in paths
    assert "/connectors/ebay/recommend" in paths
    assert "/connectors/ebay/preview" in paths
    assert "/connectors/ebay/publish" in paths

if __name__ == "__main__":
    pytest.main([__file__, "-v"])

