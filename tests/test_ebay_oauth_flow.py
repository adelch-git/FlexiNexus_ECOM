#!/usr/bin/env python3
"""
eBay OAuth Flow - End-to-End Tests.

Tests the complete OAuth 2.0 flow for eBay authentication:
- Authorization URL generation
- Callback handling
- Token storage/retrieval
- Token refresh
- Logout
- Middleware token injection
"""

import pytest
import base64
import json
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime, timedelta

# Import components to test
from wrappers.ebay_inventory.auth import EbayOAuthClient, create_oauth_client
from wrappers.ebay_inventory.token_manager import InMemoryTokenManager
from wrappers.ebay_inventory.middleware import EbayTokenMiddleware


class TestEbayOAuthClient:
    """Test eBay OAuth client functionality."""

    def test_initialization(self):
        """Test OAuth client initialization."""
        client = create_oauth_client(
            app_id="test_app_id",
            cert_id="test_cert_id",
            dev_id="test_dev_id",
            redirect_uri="http://localhost:8000/callback",
            environment="production",
        )

        assert client.app_id == "test_app_id"
        assert client.cert_id == "test_cert_id"
        assert client.redirect_uri == "http://localhost:8000/callback"
        assert client.environment == "production"
        assert client.auth_url == EbayOAuthClient.PRODUCTION_AUTH_URL
        assert client.token_url == EbayOAuthClient.PRODUCTION_TOKEN_URL

    def test_authorization_url_generation(self):
        """Test authorization URL generation with state."""
        client = create_oauth_client(
            app_id="test_app_id",
            cert_id="test_cert_id",
            dev_id="test_dev_id",
            redirect_uri="http://localhost:8000/callback",
        )

        result = client.get_authorization_url(state="test_state_123")

        assert "authorization_url" in result
        assert "state" in result
        assert result["state"] == "test_state_123"
        assert client.app_id in result["authorization_url"]
        assert "response_type=code" in result["authorization_url"]
        assert "test_state_123" in result["authorization_url"]

    def test_authorization_url_auto_state(self):
        """Test authorization URL with auto-generated state."""
        client = create_oauth_client(
            app_id="test_app_id",
            cert_id="test_cert_id",
            dev_id="test_dev_id",
            redirect_uri="http://localhost:8000/callback",
        )

        result = client.get_authorization_url()

        assert "authorization_url" in result
        assert "state" in result
        assert len(result["state"]) > 20  # Should be random and long

    @pytest.mark.asyncio
    async def test_token_exchange_mock(self):
        """Test token exchange (mocked eBay API)."""
        client = create_oauth_client(
            app_id="test_app_id",
            cert_id="test_cert_id",
            dev_id="test_dev_id",
            redirect_uri="http://localhost:8000/callback",
        )

        # Mock httpx.AsyncClient
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "access_token": "test_access_token_123",
            "refresh_token": "test_refresh_token_456",
            "expires_in": 7200,
            "token_type": "Bearer",
        }
        mock_response.raise_for_status = Mock()

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = Mock()
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock()
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_client_class.return_value = mock_client

            token_data = await client.exchange_code_for_token("test_code_789")

            assert token_data["access_token"] == "test_access_token_123"
            assert token_data["refresh_token"] == "test_refresh_token_456"
            assert "obtained_at" in token_data
            assert "expires_at" in token_data

    def test_token_expiry_detection(self):
        """Test token expiry detection."""
        # Token that expires in 10 minutes (should not be considered expired with 5 min buffer)
        future_token = {
            "expires_at": (datetime.utcnow() + timedelta(minutes=10)).isoformat()
        }
        assert not EbayOAuthClient.is_token_expired(future_token)

        # Token that expires in 3 minutes (should be considered expired with 5 min buffer)
        soon_token = {
            "expires_at": (datetime.utcnow() + timedelta(minutes=3)).isoformat()
        }
        assert EbayOAuthClient.is_token_expired(soon_token)

        # Token that expired 10 minutes ago
        past_token = {
            "expires_at": (datetime.utcnow() - timedelta(minutes=10)).isoformat()
        }
        assert EbayOAuthClient.is_token_expired(past_token)


class TestTokenManager:
    """Test token manager functionality."""

    def test_in_memory_token_manager_init(self):
        """Test in-memory token manager initialization."""
        oauth_client = create_oauth_client(
            app_id="test_app",
            cert_id="test_cert",
            dev_id="test_dev",
            redirect_uri="http://localhost:8000/callback",
        )

        manager = InMemoryTokenManager(oauth_client)
        assert manager.oauth_client == oauth_client
        assert len(manager.tokens) == 0

    @pytest.mark.asyncio
    async def test_store_and_retrieve_token(self):
        """Test storing and retrieving tokens."""
        oauth_client = create_oauth_client(
            app_id="test_app",
            cert_id="test_cert",
            dev_id="test_dev",
            redirect_uri="http://localhost:8000/callback",
        )

        manager = InMemoryTokenManager(oauth_client)

        # Store token
        token_data = {
            "access_token": "test_token_123",
            "refresh_token": "test_refresh_456",
            "expires_in": 7200,
            "expires_at": (datetime.utcnow() + timedelta(hours=2)).isoformat(),
        }

        stored = await manager.store_token("user123", token_data)
        assert stored is True

        # Retrieve token
        retrieved = await manager.get_token("user123", auto_refresh=False)
        assert retrieved is not None
        assert retrieved["access_token"] == "test_token_123"
        assert retrieved["user_id"] == "user123"

    @pytest.mark.asyncio
    async def test_get_access_token(self):
        """Test getting just the access token."""
        oauth_client = create_oauth_client(
            app_id="test_app",
            cert_id="test_cert",
            dev_id="test_dev",
            redirect_uri="http://localhost:8000/callback",
        )

        manager = InMemoryTokenManager(oauth_client)

        # Store token
        token_data = {
            "access_token": "test_access_123",
            "refresh_token": "test_refresh_456",
            "expires_in": 7200,
            "expires_at": (datetime.utcnow() + timedelta(hours=2)).isoformat(),
        }

        await manager.store_token("user456", token_data)

        # Get access token
        access_token = await manager.get_access_token("user456", auto_refresh=False)
        assert access_token == "test_access_123"

    @pytest.mark.asyncio
    async def test_delete_token(self):
        """Test deleting tokens (logout)."""
        oauth_client = create_oauth_client(
            app_id="test_app",
            cert_id="test_cert",
            dev_id="test_dev",
            redirect_uri="http://localhost:8000/callback",
        )

        manager = InMemoryTokenManager(oauth_client)

        # Store token
        token_data = {
            "access_token": "test_token_789",
            "expires_at": (datetime.utcnow() + timedelta(hours=2)).isoformat(),
        }

        await manager.store_token("user789", token_data)
        assert await manager.is_user_authenticated("user789")

        # Delete token
        deleted = await manager.delete_token("user789")
        assert deleted is True
        assert not await manager.is_user_authenticated("user789")

    def test_generate_user_id(self):
        """Test user ID generation from identifier."""
        oauth_client = create_oauth_client(
            app_id="test_app",
            cert_id="test_cert",
            dev_id="test_dev",
            redirect_uri="http://localhost:8000/callback",
        )

        manager = InMemoryTokenManager(oauth_client)

        # Same email should generate same user_id
        user_id_1 = manager.generate_user_id("test@example.com")
        user_id_2 = manager.generate_user_id("test@example.com")
        assert user_id_1 == user_id_2

        # Different emails should generate different user_ids
        user_id_3 = manager.generate_user_id("other@example.com")
        assert user_id_3 != user_id_1


class TestMiddleware:
    """Test eBay token injection middleware."""

    def test_middleware_initialization(self):
        """Test middleware initialization."""
        app = Mock()
        middleware = EbayTokenMiddleware(app)

        assert middleware.cookie_name == "ebay_user_id"
        assert middleware.header_name == "X-eBay-User-ID"

    def test_is_ebay_inventory_endpoint(self):
        """Test endpoint detection."""
        app = Mock()
        middleware = EbayTokenMiddleware(app)

        # Should match
        assert middleware._is_ebay_inventory_endpoint("/wrappers/ebay-inventory/recommendations")
        assert middleware._is_ebay_inventory_endpoint("/wrappers/ebay-inventory/compare")

        # Should not match (public endpoints)
        assert not middleware._is_ebay_inventory_endpoint("/wrappers/ebay-inventory/health")
        assert not middleware._is_ebay_inventory_endpoint("/wrappers/ebay-inventory/demo")

        # Should not match (other endpoints)
        assert not middleware._is_ebay_inventory_endpoint("/healthz")
        assert not middleware._is_ebay_inventory_endpoint("/api/suggestions")

    def test_get_user_id_from_query(self):
        """Test extracting user_id from query parameters."""
        app = Mock()
        middleware = EbayTokenMiddleware(app)

        # Mock request with query parameter
        request = Mock()
        request.query_params = {"user_id": "user_from_query"}
        request.headers = {}
        request.cookies = {}

        user_id = middleware._get_user_id(request)
        assert user_id == "user_from_query"

    def test_get_user_id_from_header(self):
        """Test extracting user_id from header."""
        app = Mock()
        middleware = EbayTokenMiddleware(app)

        # Mock request with header
        request = Mock()
        request.query_params = {}
        request.headers = {"X-eBay-User-ID": "user_from_header"}
        request.cookies = {}

        user_id = middleware._get_user_id(request)
        assert user_id == "user_from_header"

    def test_get_user_id_from_cookie(self):
        """Test extracting user_id from cookie."""
        app = Mock()
        middleware = EbayTokenMiddleware(app)

        # Mock request with cookie
        request = Mock()
        request.query_params = {}
        request.headers = {}
        request.cookies = {"ebay_user_id": "user_from_cookie"}

        user_id = middleware._get_user_id(request)
        assert user_id == "user_from_cookie"

    def test_get_user_id_priority(self):
        """Test user_id extraction priority (query > header > cookie)."""
        app = Mock()
        middleware = EbayTokenMiddleware(app)

        # All three present
        request = Mock()
        request.query_params = {"user_id": "query_user"}
        request.headers = {"X-eBay-User-ID": "header_user"}
        request.cookies = {"ebay_user_id": "cookie_user"}

        # Query should win
        user_id = middleware._get_user_id(request)
        assert user_id == "query_user"


# ============================================================================
# INTEGRATION TESTS (require running app)
# ============================================================================

@pytest.mark.integration
@pytest.mark.asyncio
async def test_full_oauth_flow_integration():
    """
    Test complete OAuth flow (requires running app).

    This test is marked as 'integration' and can be skipped for unit tests:
    pytest tests/test_ebay_oauth_flow.py -v -m "not integration"
    """
    # This would test the full flow with a test server
    # Skip for now
    pytest.skip("Integration test - requires running app and eBay credentials")


# ============================================================================
# RUN TESTS
# ============================================================================

if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v", "-s"])
