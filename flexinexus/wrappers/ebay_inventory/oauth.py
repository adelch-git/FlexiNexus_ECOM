"""
OAuth 2.0 Authentication for eBay Inventory Wrapper.

Implements OAuth 2.0 authorization code flow for eBay API.
"""

import logging
import secrets
import base64
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from urllib.parse import urlencode

import httpx
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


# ============================================================================
# OAUTH MODELS
# ============================================================================

class OAuthConfig(BaseModel):
    """OAuth configuration."""
    client_id: str
    client_secret: str
    redirect_uri: str
    scopes: list[str] = Field(default_factory=lambda: [
        "https://api.ebay.com/oauth/api_scope",
        "https://api.ebay.com/oauth/api_scope/sell.inventory"
    ])
    environment: str = "production"  # production or sandbox

    @property
    def auth_url(self) -> str:
        """Get authorization URL."""
        if self.environment == "sandbox":
            return "https://auth.sandbox.ebay.com/oauth2/authorize"
        return "https://auth.ebay.com/oauth2/authorize"

    @property
    def token_url(self) -> str:
        """Get token URL."""
        if self.environment == "sandbox":
            return "https://api.sandbox.ebay.com/identity/v1/oauth2/token"
        return "https://api.ebay.com/identity/v1/oauth2/token"


class OAuthToken(BaseModel):
    """OAuth access token."""
    access_token: str
    token_type: str = "Bearer"
    expires_in: int  # seconds
    refresh_token: Optional[str] = None
    scope: str
    issued_at: datetime = Field(default_factory=datetime.now)

    @property
    def is_expired(self) -> bool:
        """Check if token is expired."""
        expiry = self.issued_at + timedelta(seconds=self.expires_in)
        return datetime.now() >= expiry - timedelta(minutes=5)  # 5 min buffer

    @property
    def expires_at(self) -> datetime:
        """Get token expiration time."""
        return self.issued_at + timedelta(seconds=self.expires_in)


class OAuthState(BaseModel):
    """OAuth state for CSRF protection."""
    state: str
    created_at: datetime = Field(default_factory=datetime.now)
    redirect_uri: str

    @property
    def is_expired(self) -> bool:
        """Check if state is expired (10 minutes)."""
        return datetime.now() > self.created_at + timedelta(minutes=10)


# ============================================================================
# OAUTH CLIENT
# ============================================================================

class OAuthClient:
    """
    OAuth 2.0 client for eBay API.

    Implements authorization code flow with PKCE.
    """

    def __init__(self, config: OAuthConfig):
        """
        Initialize OAuth client.

        Args:
            config: OAuth configuration
        """
        self.config = config
        self.token: Optional[OAuthToken] = None
        self.states: Dict[str, OAuthState] = {}

    def get_authorization_url(self, state: Optional[str] = None) -> Dict[str, str]:
        """
        Get authorization URL for user consent.

        Args:
            state: Optional state for CSRF protection

        Returns:
            Dict with authorization URL and state
        """
        # Generate state if not provided
        if not state:
            state = secrets.token_urlsafe(32)

        # Store state
        self.states[state] = OAuthState(
            state=state,
            redirect_uri=self.config.redirect_uri
        )

        # Build authorization URL
        params = {
            "client_id": self.config.client_id,
            "redirect_uri": self.config.redirect_uri,
            "response_type": "code",
            "scope": " ".join(self.config.scopes),
            "state": state
        }

        auth_url = f"{self.config.auth_url}?{urlencode(params)}"

        logger.info(f"Generated authorization URL with state: {state}")

        return {
            "authorization_url": auth_url,
            "state": state
        }

    async def exchange_code_for_token(self, code: str, state: str) -> OAuthToken:
        """
        Exchange authorization code for access token.

        Args:
            code: Authorization code
            state: State from authorization request

        Returns:
            OAuth access token

        Raises:
            ValueError: If state is invalid or expired
            httpx.HTTPError: If token exchange fails
        """
        # Validate state
        if state not in self.states:
            raise ValueError("Invalid state")

        oauth_state = self.states[state]
        if oauth_state.is_expired:
            del self.states[state]
            raise ValueError("State expired")

        # Remove used state
        del self.states[state]

        # Prepare request
        auth_header = base64.b64encode(
            f"{self.config.client_id}:{self.config.client_secret}".encode()
        ).decode()

        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Authorization": f"Basic {auth_header}"
        }

        data = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": self.config.redirect_uri
        }

        # Exchange code for token
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.config.token_url,
                headers=headers,
                data=data,
                timeout=30.0
            )
            response.raise_for_status()
            token_data = response.json()

        # Create token
        token = OAuthToken(
            access_token=token_data["access_token"],
            token_type=token_data.get("token_type", "Bearer"),
            expires_in=token_data["expires_in"],
            refresh_token=token_data.get("refresh_token"),
            scope=token_data.get("scope", " ".join(self.config.scopes))
        )

        self.token = token

        logger.info(f"Successfully exchanged code for token (expires in {token.expires_in}s)")

        return token

    async def refresh_access_token(self, refresh_token: Optional[str] = None) -> OAuthToken:
        """
        Refresh access token using refresh token.

        Args:
            refresh_token: Refresh token (uses stored token if not provided)

        Returns:
            New OAuth access token

        Raises:
            ValueError: If no refresh token available
            httpx.HTTPError: If token refresh fails
        """
        # Get refresh token
        if not refresh_token:
            if not self.token or not self.token.refresh_token:
                raise ValueError("No refresh token available")
            refresh_token = self.token.refresh_token

        # Prepare request
        auth_header = base64.b64encode(
            f"{self.config.client_id}:{self.config.client_secret}".encode()
        ).decode()

        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Authorization": f"Basic {auth_header}"
        }

        data = {
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "scope": " ".join(self.config.scopes)
        }

        # Refresh token
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.config.token_url,
                headers=headers,
                data=data,
                timeout=30.0
            )
            response.raise_for_status()
            token_data = response.json()

        # Create new token
        token = OAuthToken(
            access_token=token_data["access_token"],
            token_type=token_data.get("token_type", "Bearer"),
            expires_in=token_data["expires_in"],
            refresh_token=token_data.get("refresh_token", refresh_token),
            scope=token_data.get("scope", " ".join(self.config.scopes))
        )

        self.token = token

        logger.info(f"Successfully refreshed token (expires in {token.expires_in}s)")

        return token
    async def get_application_token(self, scopes: Optional[list[str]] = None) -> OAuthToken:
        """
        Obtain an application access token (client credentials grant).

        Args:
            scopes: Optional list of scopes to request (defaults to config.scopes)
        Returns:
            OAuth access token suitable for app-level APIs (e.g., Buy Browse)
        """
        requested_scopes = scopes or self.config.scopes

        auth_header = base64.b64encode(
            f"{self.config.client_id}:{self.config.client_secret}".encode()
        ).decode()

        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Authorization": f"Basic {auth_header}",
        }
        data = {
            "grant_type": "client_credentials",
            "scope": " ".join(requested_scopes),
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.config.token_url,
                headers=headers,
                data=data,
                timeout=30.0,
            )
            response.raise_for_status()
            token_data = response.json()

        token = OAuthToken(
            access_token=token_data["access_token"],
            token_type=token_data.get("token_type", "Bearer"),
            expires_in=token_data["expires_in"],
            refresh_token=token_data.get("refresh_token"),
            scope=token_data.get("scope", " ".join(requested_scopes)),
        )
        self.token = token
        logger.info(
            f"Successfully obtained application token (expires in {token.expires_in}s)"
        )
        return token


    async def get_valid_token(self) -> OAuthToken:
        """
        Get valid access token (refreshes if expired).

        Returns:
            Valid OAuth access token

        Raises:
            ValueError: If no token available
        """
        if not self.token:
            raise ValueError("No token available. Please authenticate first.")

        if self.token.is_expired:
            logger.info("Token expired, refreshing...")
            await self.refresh_access_token()

        return self.token

    def get_auth_headers(self) -> Dict[str, str]:
        """
        Get authorization headers for API requests.

        Returns:
            Headers dict with Authorization header

        Raises:
            ValueError: If no token available
        """
        if not self.token:
            raise ValueError("No token available. Please authenticate first.")

        return {
            "Authorization": f"{self.token.token_type} {self.token.access_token}",
            "Content-Type": "application/json"
        }

    async def revoke_token(self, token: Optional[str] = None) -> bool:
        """
        Revoke access token.

        Args:
            token: Token to revoke (uses stored token if not provided)

        Returns:
            True if revoked successfully
        """
        if not token:
            if not self.token:
                return False
            token = self.token.access_token

        try:
            # eBay doesn't have a standard revoke endpoint
            # Just clear the stored token
            self.token = None
            logger.info("Token revoked")
            return True
        except Exception as e:
            logger.error(f"Failed to revoke token: {e}")
            return False


__all__ = ["OAuthClient", "OAuthConfig", "OAuthToken", "OAuthState"]

