"""
REST Publisher for eBay Inventory Wrapper.

Publishes inventory items to eBay using Inventory API.
"""

import logging
from typing import Dict, Any, List, Optional
from decimal import Decimal
from datetime import datetime

import httpx
from pydantic import BaseModel, Field

from .oauth import OAuthClient

logger = logging.getLogger(__name__)


# ============================================================================
# PUBLISHER MODELS
# ============================================================================

class PublishRequest(BaseModel):
    """Request to publish inventory item."""
    sku: str
    title: str
    description: str
    price: Decimal
    currency: str = "USD"
    quantity: int
    condition: str = "NEW"
    category_id: str
    brand: Optional[str] = None
    mpn: Optional[str] = None
    upc: Optional[str] = None
    ean: Optional[str] = None
    isbn: Optional[str] = None
    images: List[str] = Field(default_factory=list)
    weight_kg: Optional[Decimal] = None
    dimensions_cm: Optional[Dict[str, Decimal]] = None
    shipping_cost: Optional[Decimal] = None
    handling_time_days: int = 3
    return_policy_days: int = 30


class PublishResult(BaseModel):
    """Result of publish operation."""
    success: bool
    sku: str
    listing_id: Optional[str] = None
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.now)


class BulkPublishResult(BaseModel):
    """Result of bulk publish operation."""
    total: int
    published: int
    failed: int
    results: List[PublishResult] = Field(default_factory=list)
    duration_ms: float
    timestamp: datetime = Field(default_factory=datetime.now)


# ============================================================================
# REST PUBLISHER
# ============================================================================

class EbayPublisher:
    """
    REST publisher for eBay Inventory API.
    
    Publishes inventory items to eBay marketplace.
    """
    
    def __init__(self, oauth_client: OAuthClient, environment: str = "production"):
        """
        Initialize publisher.
        
        Args:
            oauth_client: OAuth client for authentication
            environment: Environment (production or sandbox)
        """
        self.oauth_client = oauth_client
        self.environment = environment
        
        if environment == "sandbox":
            self.base_url = "https://api.sandbox.ebay.com/sell/inventory/v1"
        else:
            self.base_url = "https://api.ebay.com/sell/inventory/v1"
    
    async def create_inventory_item(self, request: PublishRequest) -> PublishResult:
        """
        Create inventory item on eBay.
        
        Args:
            request: Publish request
        
        Returns:
            Publish result
        """
        try:
            start_time = datetime.now()
            
            # Get valid token
            token = await self.oauth_client.get_valid_token()
            
            # Prepare inventory item
            inventory_item = {
                "availability": {
                    "shipToLocationAvailability": {
                        "quantity": request.quantity
                    }
                },
                "condition": request.condition,
                "product": {
                    "title": request.title,
                    "description": request.description,
                    "aspects": {},
                    "brand": request.brand,
                    "mpn": request.mpn,
                    "imageUrls": request.images[:12]  # Max 12 images
                }
            }
            
            # Add identifiers
            if request.upc:
                inventory_item["product"]["upc"] = [request.upc]
            if request.ean:
                inventory_item["product"]["ean"] = [request.ean]
            if request.isbn:
                inventory_item["product"]["isbn"] = [request.isbn]
            
            # Add weight and dimensions
            if request.weight_kg:
                inventory_item["product"]["weight"] = {
                    "value": float(request.weight_kg),
                    "unit": "KILOGRAM"
                }
            
            if request.dimensions_cm:
                inventory_item["product"]["packageWeightAndSize"] = {
                    "dimensions": {
                        "length": float(request.dimensions_cm.get("length", 0)),
                        "width": float(request.dimensions_cm.get("width", 0)),
                        "height": float(request.dimensions_cm.get("height", 0)),
                        "unit": "CENTIMETER"
                    }
                }
            
            # Create inventory item
            headers = {
                "Authorization": f"Bearer {token.access_token}",
                "Content-Type": "application/json"
            }
            
            url = f"{self.base_url}/inventory_item/{request.sku}"
            
            async with httpx.AsyncClient() as client:
                response = await client.put(
                    url,
                    headers=headers,
                    json=inventory_item,
                    timeout=30.0
                )
                response.raise_for_status()
            
            # Create offer
            offer_result = await self._create_offer(request, token.access_token)
            
            duration = (datetime.now() - start_time).total_seconds() * 1000
            
            logger.info(f"Successfully published item: {request.sku}")
            
            return PublishResult(
                success=True,
                sku=request.sku,
                listing_id=offer_result.get("offerId")
            )
        
        except Exception as e:
            logger.error(f"Failed to publish item {request.sku}: {e}")
            return PublishResult(
                success=False,
                sku=request.sku,
                errors=[str(e)]
            )
    
    async def _create_offer(self, request: PublishRequest, access_token: str) -> Dict[str, Any]:
        """Create offer for inventory item."""
        offer = {
            "sku": request.sku,
            "marketplaceId": "EBAY_US",
            "format": "FIXED_PRICE",
            "availableQuantity": request.quantity,
            "categoryId": request.category_id,
            "listingDescription": request.description,
            "listingPolicies": {
                "fulfillmentPolicyId": "default",
                "paymentPolicyId": "default",
                "returnPolicyId": "default"
            },
            "pricingSummary": {
                "price": {
                    "value": str(request.price),
                    "currency": request.currency
                }
            }
        }
        
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        
        url = f"{self.base_url}/offer"
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                headers=headers,
                json=offer,
                timeout=30.0
            )
            response.raise_for_status()
            return response.json()
    
    async def update_inventory_item(self, request: PublishRequest) -> PublishResult:
        """
        Update existing inventory item.
        
        Args:
            request: Publish request
        
        Returns:
            Publish result
        """
        try:
            # Get valid token
            token = await self.oauth_client.get_valid_token()
            
            # Update inventory item (same as create)
            return await self.create_inventory_item(request)
        
        except Exception as e:
            logger.error(f"Failed to update item {request.sku}: {e}")
            return PublishResult(
                success=False,
                sku=request.sku,
                errors=[str(e)]
            )
    
    async def delete_inventory_item(self, sku: str) -> bool:
        """
        Delete inventory item.
        
        Args:
            sku: Item SKU
        
        Returns:
            True if deleted successfully
        """
        try:
            # Get valid token
            token = await self.oauth_client.get_valid_token()
            
            headers = {
                "Authorization": f"Bearer {token.access_token}"
            }
            
            url = f"{self.base_url}/inventory_item/{sku}"
            
            async with httpx.AsyncClient() as client:
                response = await client.delete(
                    url,
                    headers=headers,
                    timeout=30.0
                )
                response.raise_for_status()
            
            logger.info(f"Successfully deleted item: {sku}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to delete item {sku}: {e}")
            return False
    
    async def bulk_publish(self, requests: List[PublishRequest]) -> BulkPublishResult:
        """
        Publish multiple items in bulk.
        
        Args:
            requests: List of publish requests
        
        Returns:
            Bulk publish result
        """
        start_time = datetime.now()
        results = []
        
        for request in requests:
            result = await self.create_inventory_item(request)
            results.append(result)
        
        duration = (datetime.now() - start_time).total_seconds() * 1000
        
        published = sum(1 for r in results if r.success)
        failed = len(results) - published
        
        logger.info(f"Bulk publish completed: {published}/{len(requests)} published")
        
        return BulkPublishResult(
            total=len(requests),
            published=published,
            failed=failed,
            results=results,
            duration_ms=duration
        )
    
    async def update_quantity(self, sku: str, quantity: int) -> bool:
        """
        Update item quantity.
        
        Args:
            sku: Item SKU
            quantity: New quantity
        
        Returns:
            True if updated successfully
        """
        try:
            # Get valid token
            token = await self.oauth_client.get_valid_token()
            
            headers = {
                "Authorization": f"Bearer {token.access_token}",
                "Content-Type": "application/json"
            }
            
            url = f"{self.base_url}/inventory_item/{sku}"
            
            data = {
                "availability": {
                    "shipToLocationAvailability": {
                        "quantity": quantity
                    }
                }
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.put(
                    url,
                    headers=headers,
                    json=data,
                    timeout=30.0
                )
                response.raise_for_status()
            
            logger.info(f"Successfully updated quantity for {sku}: {quantity}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to update quantity for {sku}: {e}")
            return False


__all__ = ["EbayPublisher", "PublishRequest", "PublishResult", "BulkPublishResult"]

