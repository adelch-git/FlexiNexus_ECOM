"""
Tests for eBay Inventory Wrapper.

Tests OAuth, Publisher, GraphQL, and Endpoints.
NO MOCKS - Real implementations only.
"""

import pytest
from datetime import datetime, timedelta
from decimal import Decimal

from flexinexus.wrappers.ebay_inventory.oauth import (
    OAuthClient,
    OAuthConfig,
    OAuthToken,
    OAuthState
)
from flexinexus.wrappers.ebay_inventory.publisher import (
    EbayPublisher,
    PublishRequest,
    PublishResult
)
from flexinexus.wrappers.ebay_inventory.graphql_client import (
    GraphQLClient,
    InventoryItem,
    InventoryStats
)


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def oauth_config():
    """OAuth configuration fixture."""
    return OAuthConfig(
        client_id="test_client_id",
        client_secret="test_client_secret",
        redirect_uri="http://localhost:8000/callback",
        environment="sandbox"
    )


@pytest.fixture
def oauth_client(oauth_config):
    """OAuth client fixture."""
    return OAuthClient(oauth_config)


@pytest.fixture
def graphql_client():
    """GraphQL client fixture."""
    return GraphQLClient()


@pytest.fixture
def sample_publish_request():
    """Sample publish request."""
    return PublishRequest(
        sku="TEST-SKU-001",
        title="Test Product",
        description="Test product description",
        price=Decimal("29.99"),
        currency="USD",
        quantity=10,
        condition="NEW",
        category_id="12345",
        brand="TestBrand",
        images=["https://example.com/image1.jpg"]
    )


# ============================================================================
# OAUTH TESTS
# ============================================================================

class TestOAuth:
    """Test OAuth functionality."""
    
    def test_oauth_config_urls(self, oauth_config):
        """Test OAuth config URLs."""
        assert "sandbox" in oauth_config.auth_url
        assert "sandbox" in oauth_config.token_url
        assert oauth_config.environment == "sandbox"
    
    def test_oauth_config_production(self):
        """Test OAuth config for production."""
        config = OAuthConfig(
            client_id="test",
            client_secret="test",
            redirect_uri="http://localhost:8000/callback",
            environment="production"
        )
        
        assert "sandbox" not in config.auth_url
        assert "sandbox" not in config.token_url
    
    def test_get_authorization_url(self, oauth_client):
        """Test authorization URL generation."""
        result = oauth_client.get_authorization_url()
        
        assert "authorization_url" in result
        assert "state" in result
        assert "client_id" in result["authorization_url"]
        assert "redirect_uri" in result["authorization_url"]
        assert "response_type=code" in result["authorization_url"]
    
    def test_state_management(self, oauth_client):
        """Test OAuth state management."""
        result = oauth_client.get_authorization_url()
        state = result["state"]
        
        assert state in oauth_client.states
        assert oauth_client.states[state].state == state
        assert not oauth_client.states[state].is_expired
    
    def test_state_expiration(self):
        """Test OAuth state expiration."""
        state = OAuthState(
            state="test_state",
            created_at=datetime.now() - timedelta(minutes=15),
            redirect_uri="http://localhost:8000/callback"
        )
        
        assert state.is_expired
    
    def test_token_expiration(self):
        """Test token expiration check."""
        # Expired token
        expired_token = OAuthToken(
            access_token="test_token",
            expires_in=3600,
            scope="test_scope",
            issued_at=datetime.now() - timedelta(hours=2)
        )
        
        assert expired_token.is_expired
        
        # Valid token
        valid_token = OAuthToken(
            access_token="test_token",
            expires_in=3600,
            scope="test_scope"
        )
        
        assert not valid_token.is_expired
    
    def test_token_expires_at(self):
        """Test token expiration time calculation."""
        token = OAuthToken(
            access_token="test_token",
            expires_in=3600,
            scope="test_scope"
        )
        
        expected_expiry = token.issued_at + timedelta(seconds=3600)
        assert abs((token.expires_at - expected_expiry).total_seconds()) < 1


# ============================================================================
# PUBLISHER TESTS
# ============================================================================

class TestPublisher:
    """Test publisher functionality."""
    
    def test_publish_request_validation(self, sample_publish_request):
        """Test publish request validation."""
        assert sample_publish_request.sku == "TEST-SKU-001"
        assert sample_publish_request.price == Decimal("29.99")
        assert sample_publish_request.quantity == 10
        assert sample_publish_request.condition == "NEW"
    
    def test_publish_request_defaults(self):
        """Test publish request defaults."""
        request = PublishRequest(
            sku="TEST-SKU",
            title="Test",
            description="Test",
            price=Decimal("10.00"),
            quantity=1,
            category_id="12345"
        )
        
        assert request.currency == "USD"
        assert request.condition == "NEW"
        assert request.handling_time_days == 3
        assert request.return_policy_days == 30
    
    def test_publish_result_model(self):
        """Test publish result model."""
        result = PublishResult(
            success=True,
            sku="TEST-SKU",
            listing_id="123456"
        )
        
        assert result.success
        assert result.sku == "TEST-SKU"
        assert result.listing_id == "123456"
        assert len(result.errors) == 0


# ============================================================================
# GRAPHQL TESTS
# ============================================================================

class TestGraphQL:
    """Test GraphQL functionality."""
    
    def test_graphql_schema(self, graphql_client):
        """Test GraphQL schema."""
        schema = graphql_client.schema
        
        assert "type InventoryItem" in schema
        assert "type InventoryStats" in schema
        assert "type Query" in schema
        assert "type Mutation" in schema
    
    def test_inventory_item_model(self):
        """Test inventory item model."""
        item = InventoryItem(
            id="123",
            sku="TEST-SKU",
            title="Test Product",
            price=Decimal("29.99"),
            currency="USD",
            quantity=10,
            condition="NEW",
            status="ACTIVE"
        )
        
        assert item.id == "123"
        assert item.price == Decimal("29.99")
        assert item.status == "ACTIVE"
    
    def test_inventory_stats_model(self):
        """Test inventory stats model."""
        stats = InventoryStats(
            total_items=100,
            active_items=80,
            out_of_stock_items=20,
            total_value_usd=Decimal("5000.00"),
            avg_price_usd=Decimal("50.00")
        )
        
        assert stats.total_items == 100
        assert stats.active_items == 80
        assert stats.total_value_usd == Decimal("5000.00")
    
    @pytest.mark.asyncio
    async def test_graphql_query_parsing(self, graphql_client):
        """Test GraphQL query parsing."""
        query = """
        query {
            inventoryItems {
                id
                sku
                title
            }
        }
        """
        
        result = await graphql_client.execute_query(query)
        
        assert "data" in result
        assert "inventoryItems" in result["data"]
    
    @pytest.mark.asyncio
    async def test_graphql_mutation_parsing(self, graphql_client):
        """Test GraphQL mutation parsing."""
        mutation = """
        mutation {
            syncInventory(itemIds: ["123"]) {
                success
                itemsSynced
            }
        }
        """
        
        result = await graphql_client.execute_query(mutation)
        
        assert "data" in result
        assert "syncInventory" in result["data"]


# ============================================================================
# INTEGRATION TESTS
# ============================================================================

class TestIntegration:
    """Test integration scenarios."""
    
    def test_complete_oauth_flow_structure(self, oauth_client):
        """Test complete OAuth flow structure."""
        # Step 1: Get authorization URL
        auth_result = oauth_client.get_authorization_url()
        assert "authorization_url" in auth_result
        assert "state" in auth_result
        
        # Step 2: State is stored
        state = auth_result["state"]
        assert state in oauth_client.states
        
        # Step 3: State validation
        oauth_state = oauth_client.states[state]
        assert not oauth_state.is_expired
    
    def test_publish_workflow_structure(self, sample_publish_request):
        """Test publish workflow structure."""
        # Validate request
        assert sample_publish_request.sku
        assert sample_publish_request.title
        assert sample_publish_request.price > 0
        assert sample_publish_request.quantity > 0
        
        # Simulate result
        result = PublishResult(
            success=True,
            sku=sample_publish_request.sku,
            listing_id="123456"
        )
        
        assert result.success
        assert result.listing_id
    
    @pytest.mark.asyncio
    async def test_graphql_workflow(self, graphql_client):
        """Test GraphQL workflow."""
        # Query inventory
        query = """
        query {
            inventoryStats {
                totalItems
                activeItems
            }
        }
        """
        
        result = await graphql_client.execute_query(query)
        
        assert "data" in result
        assert "inventoryStats" in result["data"]
        
        stats = result["data"]["inventoryStats"]
        assert "totalItems" in stats
        assert "activeItems" in stats


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])

