"""
FastAPI Endpoints for eBay Inventory Wrapper.

Provides REST API for inventory management.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

from fastapi import APIRouter, HTTPException, Depends, Query, BackgroundTasks
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from .oauth import OAuthClient, OAuthConfig
from .publisher import EbayPublisher, PublishRequest
from .graphql_client import GraphQLClient, InventoryItem

logger = logging.getLogger(__name__)


# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

class AuthCallbackRequest(BaseModel):
    """OAuth callback request."""
    code: str
    state: str


class TokenResponse(BaseModel):
    """Token response."""
    access_token: str
    token_type: str
    expires_in: int
    expires_at: str


class InventoryItemRequest(BaseModel):
    """Request to create/update inventory item."""
    sku: str
    title: str
    description: str
    price: float
    currency: str = "USD"
    quantity: int
    condition: str = "NEW"
    category_id: str
    brand: Optional[str] = None
    images: List[str] = Field(default_factory=list)


class InventoryItemResponse(BaseModel):
    """Inventory item response."""
    id: str
    sku: str
    title: str
    price: float
    currency: str
    quantity: int
    status: str
    last_synced: Optional[str] = None


class SyncRequest(BaseModel):
    """Sync request."""
    item_ids: Optional[List[str]] = None


class SyncResponse(BaseModel):
    """Sync response."""
    success: bool
    items_synced: int
    items_failed: int
    errors: List[str] = Field(default_factory=list)
    duration_ms: float


# ============================================================================
# DEPENDENCIES
# ============================================================================

# Import configuration management
from .config import get_ebay_inventory_config

# Global instances (lazy-loaded from environment configuration)
_oauth_client: Optional[OAuthClient] = None
_publisher: Optional[EbayPublisher] = None
_graphql_client: Optional[GraphQLClient] = None

def get_oauth_client() -> OAuthClient:
    """Get OAuth client (lazy-loaded from configuration)."""
    global _oauth_client
    if _oauth_client is None:
        config = get_ebay_inventory_config()
        oauth_config = OAuthConfig(
            client_id=config.ebay_client_id,
            client_secret=config.ebay_client_secret,
            redirect_uri=config.ebay_redirect_uri,
            environment=config.ebay_environment
        )
        _oauth_client = OAuthClient(oauth_config)
    return _oauth_client

def get_publisher() -> EbayPublisher:
    """Get eBay publisher (lazy-loaded from configuration)."""
    global _publisher
    if _publisher is None:
        config = get_ebay_inventory_config()
        oauth_client = get_oauth_client()
        _publisher = EbayPublisher(oauth_client, environment=config.ebay_environment)
    return _publisher

def get_graphql_client() -> GraphQLClient:
    """Get GraphQL client (lazy-loaded)."""
    global _graphql_client
    if _graphql_client is None:
        _graphql_client = GraphQLClient()
    return _graphql_client


def get_oauth_client() -> OAuthClient:
    """Get OAuth client dependency."""
    return oauth_client


def get_publisher() -> EbayPublisher:
    """Get publisher dependency."""
    return publisher


def get_graphql_client() -> GraphQLClient:
    """Get GraphQL client dependency."""
    return graphql_client


# ============================================================================
# ROUTER
# ============================================================================

router = APIRouter(
    prefix="/api/ebay-inventory",
    tags=["eBay Inventory"]
)


# ============================================================================
# AUTH ENDPOINTS
# ============================================================================

@router.get("/auth/login")
async def login(oauth: OAuthClient = Depends(get_oauth_client)):
    """
    Initiate OAuth login flow.
    
    Returns redirect URL for user authorization.
    """
    try:
        result = oauth.get_authorization_url()
        return {
            "authorization_url": result["authorization_url"],
            "state": result["state"]
        }
    except Exception as e:
        logger.error(f"Login failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/auth/callback")
async def auth_callback(
    code: str = Query(...),
    state: str = Query(...),
    oauth: OAuthClient = Depends(get_oauth_client)
):
    """
    OAuth callback endpoint.
    
    Exchanges authorization code for access token.
    """
    try:
        token = await oauth.exchange_code_for_token(code, state)
        
        return TokenResponse(
            access_token=token.access_token,
            token_type=token.token_type,
            expires_in=token.expires_in,
            expires_at=token.expires_at.isoformat()
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Auth callback failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/auth/refresh")
async def refresh_token(oauth: OAuthClient = Depends(get_oauth_client)):
    """Refresh access token."""
    try:
        token = await oauth.refresh_access_token()
        
        return TokenResponse(
            access_token=token.access_token,
            token_type=token.token_type,
            expires_in=token.expires_in,
            expires_at=token.expires_at.isoformat()
        )
    except Exception as e:
        logger.error(f"Token refresh failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/auth/logout")
async def logout(oauth: OAuthClient = Depends(get_oauth_client)):
    """Logout and revoke token."""
    try:
        success = await oauth.revoke_token()
        return {"success": success}
    except Exception as e:
        logger.error(f"Logout failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# INVENTORY ENDPOINTS
# ============================================================================

@router.get("/inventory", response_model=List[InventoryItemResponse])
async def list_inventory(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    status: Optional[str] = Query(None),
    graphql: GraphQLClient = Depends(get_graphql_client)
):
    """List inventory items."""
    try:
        query = """
        query ListInventory($limit: Int, $offset: Int, $status: String) {
            inventoryItems(limit: $limit, offset: $offset, status: $status) {
                id
                sku
                title
                price
                currency
                quantity
                status
                lastSynced
            }
        }
        """
        
        variables = {
            "limit": limit,
            "offset": offset,
            "status": status
        }
        
        result = await graphql.execute_query(query, variables)
        
        if result.get("errors"):
            raise HTTPException(status_code=500, detail=result["errors"])
        
        items = result.get("data", {}).get("inventoryItems", [])
        
        return [
            InventoryItemResponse(
                id=item["id"],
                sku=item["sku"],
                title=item["title"],
                price=item["price"],
                currency=item["currency"],
                quantity=item["quantity"],
                status=item["status"],
                last_synced=item.get("lastSynced")
            )
            for item in items
        ]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"List inventory failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/inventory/{item_id}", response_model=InventoryItemResponse)
async def get_inventory_item(
    item_id: str,
    graphql: GraphQLClient = Depends(get_graphql_client)
):
    """Get single inventory item."""
    try:
        query = """
        query GetInventoryItem($id: ID!) {
            inventoryItem(id: $id) {
                id
                sku
                title
                price
                currency
                quantity
                status
                lastSynced
            }
        }
        """
        
        result = await graphql.execute_query(query, {"id": item_id})
        
        if result.get("errors"):
            raise HTTPException(status_code=500, detail=result["errors"])
        
        item = result.get("data", {}).get("inventoryItem")
        
        if not item:
            raise HTTPException(status_code=404, detail="Item not found")
        
        return InventoryItemResponse(
            id=item["id"],
            sku=item["sku"],
            title=item["title"],
            price=item["price"],
            currency=item["currency"],
            quantity=item["quantity"],
            status=item["status"],
            last_synced=item.get("lastSynced")
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get inventory item failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/inventory", response_model=InventoryItemResponse)
async def create_inventory_item(
    request: InventoryItemRequest,
    pub: EbayPublisher = Depends(get_publisher)
):
    """Create inventory item."""
    try:
        publish_request = PublishRequest(
            sku=request.sku,
            title=request.title,
            description=request.description,
            price=request.price,
            currency=request.currency,
            quantity=request.quantity,
            condition=request.condition,
            category_id=request.category_id,
            brand=request.brand,
            images=request.images
        )
        
        result = await pub.create_inventory_item(publish_request)
        
        if not result.success:
            raise HTTPException(status_code=400, detail=result.errors)
        
        return InventoryItemResponse(
            id=result.listing_id or request.sku,
            sku=request.sku,
            title=request.title,
            price=request.price,
            currency=request.currency,
            quantity=request.quantity,
            status="ACTIVE"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Create inventory item failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sync", response_model=SyncResponse)
async def sync_inventory(
    request: SyncRequest,
    background_tasks: BackgroundTasks,
    graphql: GraphQLClient = Depends(get_graphql_client)
):
    """Sync inventory from eBay."""
    try:
        start_time = datetime.now()
        
        query = """
        mutation SyncInventory($itemIds: [String!]) {
            syncInventory(itemIds: $itemIds) {
                success
                itemsSynced
                itemsFailed
                errors
                durationMs
            }
        }
        """
        
        result = await graphql.execute_query(query, {"itemIds": request.item_ids})
        
        if result.get("errors"):
            raise HTTPException(status_code=500, detail=result["errors"])
        
        sync_result = result.get("data", {}).get("syncInventory", {})
        
        duration = (datetime.now() - start_time).total_seconds() * 1000
        
        return SyncResponse(
            success=sync_result.get("success", False),
            items_synced=sync_result.get("itemsSynced", 0),
            items_failed=sync_result.get("itemsFailed", 0),
            errors=sync_result.get("errors", []),
            duration_ms=duration
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Sync inventory failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


__all__ = ["router"]

