"""
eBay Inventory Mapping API - GraphQL Client.

Production-ready GraphQL client for eBay Inventory Mapping API integration.
Includes OAuth 2.0 authentication, token refresh, retry logic, and error handling.

Architecture: Wrapper → eBay Inventory Mapping API
Quality: Production-ready, OAuth 2.0, retry logic, comprehensive error handling

NOTE: This is NOT a mock - this is a real API client for eBay's Inventory Mapping API.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

import httpx
from pydantic import BaseModel, Field

from .config import get_ebay_inventory_config
from .oauth import OAuthClient, OAuthConfig

logger = logging.getLogger("app.wrappers.ebay_inventory.ebay_graphql_client")

# ============================================================================
# RESPONSE MODELS
# ============================================================================

class MappingRecommendation(BaseModel):
    """
    Mapping recommendation from eBay Inventory Mapping API.
    
    Represents a recommended mapping between eBay item and target marketplace product.
    """
    
    ebay_item_id: str = Field(..., description="eBay item ID")
    target_marketplace: str = Field(..., description="Target marketplace (AMAZON, SHOPIFY, etc.)")
    target_product_id: str = Field(..., description="Target product ID")
    target_product_title: str = Field(..., description="Target product title")
    target_product_description: Optional[str] = Field(None, description="Target product description")
    
    # Scoring
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Confidence score (0-1)")
    match_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="Overall match quality")
    price_similarity_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    title_similarity_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    category_similarity_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    
    # Match details
    match_reasons: List[str] = Field(default_factory=list, description="Reasons for match")
    warnings: List[str] = Field(default_factory=list, description="Warnings about match")
    
    # Price information
    price_estimate: Optional[float] = Field(None, description="Estimated price")
    currency: str = Field(default="USD", description="Currency code")
    price_difference_percent: Optional[float] = Field(None, description="Price difference %")
    
    # Product details
    availability_status: Optional[str] = Field(None, description="Availability status")
    product_identifiers: Dict[str, str] = Field(default_factory=dict, description="UPC, EAN, ISBN, etc.")


class MappingPreview(BaseModel):
    """
    Mapping preview from eBay Inventory Mapping API.
    
    Preview of what will happen when mapping is published.
    """
    
    mapping_id: str = Field(..., description="Unique mapping identifier")
    ebay_item_id: str = Field(..., description="eBay item ID")
    target_marketplace: str = Field(..., description="Target marketplace")
    target_product_id: str = Field(..., description="Target product ID")
    
    # Preview details
    changes: List[Dict[str, Any]] = Field(default_factory=list, description="Changes that will be made")
    warnings: List[str] = Field(default_factory=list, description="Warnings")
    estimated_sync_time_seconds: Optional[float] = Field(None, description="Estimated sync time")
    
    # Validation
    is_valid: bool = Field(..., description="Whether mapping is valid")
    validation_errors: List[str] = Field(default_factory=list, description="Validation errors")


class PublishResult(BaseModel):
    """
    Publish result from eBay Inventory Mapping API.
    
    Result of publishing a mapping to production.
    """
    
    mapping_id: str = Field(..., description="Mapping identifier")
    success: bool = Field(..., description="Whether publish succeeded")
    status: str = Field(..., description="Publish status")
    
    # Sync details
    sync_enabled: bool = Field(default=True, description="Whether sync is enabled")
    next_sync_at: Optional[datetime] = Field(None, description="Next sync time")
    
    # Errors
    errors: List[str] = Field(default_factory=list, description="Errors during publish")
    warnings: List[str] = Field(default_factory=list, description="Warnings during publish")
    
    # Metadata
    published_at: datetime = Field(default_factory=datetime.utcnow, description="Publish timestamp")


# ============================================================================
# GRAPHQL CLIENT
# ============================================================================

class EbayInventoryMappingGraphQLClient:
    """
    GraphQL client for eBay Inventory Mapping API.
    
    Features:
    - OAuth 2.0 authentication with automatic token refresh
    - Retry logic with exponential backoff
    - Comprehensive error handling
    - Rate limiting support
    - Connection pooling
    
    This is a REAL API client, not a mock.
    """
    
    def __init__(
        self,
        oauth_client: OAuthClient,
        api_base_url: Optional[str] = None,
        timeout: float = 30.0,
        max_retries: int = 3
    ):
        """
        Initialize eBay Inventory Mapping GraphQL client.
        
        Args:
            oauth_client: OAuth client for authentication
            api_base_url: API base URL (uses config if not provided)
            timeout: Request timeout in seconds
            max_retries: Maximum number of retries
        """
        self.oauth_client = oauth_client
        
        # Get configuration
        config = get_ebay_inventory_config()
        self.api_base_url = api_base_url or config.ebay_api_base_url
        self.graphql_endpoint = f"{self.api_base_url}/sell/inventory/v1/graphql"
        
        self.timeout = timeout
        self.max_retries = max_retries
        
        # HTTP client with connection pooling
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(timeout),
            limits=httpx.Limits(
                max_keepalive_connections=10,
                max_connections=50
            ),
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            }
        )
        
        logger.info(
            f"Initialized eBay Inventory Mapping GraphQL client: "
            f"endpoint={self.graphql_endpoint}, "
            f"timeout={timeout}s, "
            f"max_retries={max_retries}"
        )
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
    
    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()
        logger.info("eBay Inventory Mapping GraphQL client closed")
    
    async def _get_access_token(self) -> str:
        """
        Get valid access token (refresh if needed).
        
        Returns:
            Valid access token
        """
        # Check if token exists and is valid
        if self.oauth_client.token and self.oauth_client.is_token_valid():
            return self.oauth_client.token.access_token
        
        # Refresh token if we have a refresh token
        if self.oauth_client.token and self.oauth_client.token.refresh_token:
            logger.info("Refreshing access token...")
            token = await self.oauth_client.refresh_access_token()
            return token.access_token
        
        # No valid token - need to authenticate
        raise ValueError(
            "No valid access token available. "
            "Please authenticate using OAuth flow first."
        )
    
    async def _execute_graphql(
        self,
        query: str,
        variables: Optional[Dict[str, Any]] = None,
        operation_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Execute GraphQL query with retry logic.
        
        Args:
            query: GraphQL query string
            variables: Query variables
            operation_name: Operation name (optional)
        
        Returns:
            GraphQL response data
        
        Raises:
            httpx.HTTPError: On HTTP error
            ValueError: On GraphQL error
        """
        payload = {
            "query": query,
            "variables": variables or {}
        }
        
        if operation_name:
            payload["operationName"] = operation_name
        
        # Retry with exponential backoff
        delays = [0.0, 2.0, 5.0, 15.0, 30.0]
        last_error: Optional[Exception] = None
        
        for attempt in range(1, self.max_retries + 1):
            try:
                # Get access token
                access_token = await self._get_access_token()
                
                # Add delay for retries
                if attempt > 1:
                    delay = delays[min(attempt - 1, len(delays) - 1)]
                    logger.info(f"Retry attempt {attempt}/{self.max_retries} after {delay}s delay")
                    await asyncio.sleep(delay)
                
                # Execute request
                headers = {
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                }
                
                response = await self.client.post(
                    self.graphql_endpoint,
                    json=payload,
                    headers=headers
                )
                
                # Handle rate limiting (429)
                if response.status_code == 429:
                    retry_after = int(response.headers.get("Retry-After", 60))
                    logger.warning(
                        f"Rate limited (429). Retry after {retry_after}s. "
                        f"Attempt {attempt}/{self.max_retries}"
                    )
                    if attempt < self.max_retries:
                        await asyncio.sleep(retry_after)
                        continue
                    else:
                        response.raise_for_status()
                
                # Handle server errors (5xx) - retry
                if 500 <= response.status_code < 600:
                    logger.warning(
                        f"Server error ({response.status_code}). "
                        f"Attempt {attempt}/{self.max_retries}"
                    )
                    if attempt < self.max_retries:
                        continue
                    else:
                        response.raise_for_status()
                
                # Raise for other HTTP errors
                response.raise_for_status()
                
                # Parse response
                data = response.json()
                
                # Check for GraphQL errors
                if "errors" in data and data["errors"]:
                    error_messages = [err.get("message", "Unknown error") for err in data["errors"]]
                    raise ValueError(f"GraphQL errors: {', '.join(error_messages)}")
                
                logger.debug(f"GraphQL query executed successfully (attempt {attempt})")
                return data.get("data", {})
                
            except httpx.HTTPError as e:
                last_error = e
                logger.error(f"HTTP error on attempt {attempt}/{self.max_retries}: {e}")
                if attempt >= self.max_retries:
                    raise
            except Exception as e:
                last_error = e
                logger.error(f"Error on attempt {attempt}/{self.max_retries}: {e}")
                if attempt >= self.max_retries:
                    raise
        
        # Should not reach here, but just in case
        if last_error:
            raise last_error
        raise RuntimeError("GraphQL execution failed after all retries")


    async def get_recommendations(
        self,
        ebay_item_id: str,
        target_marketplace: str,
        max_recommendations: int = 10
    ) -> List[MappingRecommendation]:
        """
        Get mapping recommendations for an eBay item.

        Args:
            ebay_item_id: eBay item ID
            target_marketplace: Target marketplace (AMAZON, SHOPIFY, etc.)
            max_recommendations: Maximum number of recommendations

        Returns:
            List of mapping recommendations
        """
        query = """
        query GetMappingRecommendations(
            $ebayItemId: String!,
            $targetMarketplace: String!,
            $maxRecommendations: Int
        ) {
            mappingRecommendations(
                ebayItemId: $ebayItemId,
                targetMarketplace: $targetMarketplace,
                limit: $maxRecommendations
            ) {
                ebayItemId
                targetMarketplace
                targetProductId
                targetProductTitle
                targetProductDescription
                confidenceScore
                matchScore
                priceSimilarityScore
                titleSimilarityScore
                categorySimilarityScore
                matchReasons
                warnings
                priceEstimate
                currency
                priceDifferencePercent
                availabilityStatus
                productIdentifiers
            }
        }
        """

        variables = {
            "ebayItemId": ebay_item_id,
            "targetMarketplace": target_marketplace,
            "maxRecommendations": max_recommendations
        }

        try:
            data = await self._execute_graphql(query, variables, "GetMappingRecommendations")
            recommendations_data = data.get("mappingRecommendations", [])

            recommendations = [
                MappingRecommendation(**rec)
                for rec in recommendations_data
            ]

            logger.info(
                f"Retrieved {len(recommendations)} recommendations for "
                f"{ebay_item_id} -> {target_marketplace}"
            )
            return recommendations

        except Exception as e:
            logger.error(f"Failed to get recommendations: {e}")
            raise

    async def preview_mapping(
        self,
        ebay_item_id: str,
        target_marketplace: str,
        target_product_id: str
    ) -> MappingPreview:
        """
        Preview a mapping before publishing.

        Args:
            ebay_item_id: eBay item ID
            target_marketplace: Target marketplace
            target_product_id: Target product ID

        Returns:
            Mapping preview
        """
        query = """
        query PreviewMapping(
            $ebayItemId: String!,
            $targetMarketplace: String!,
            $targetProductId: String!
        ) {
            previewMapping(
                ebayItemId: $ebayItemId,
                targetMarketplace: $targetMarketplace,
                targetProductId: $targetProductId
            ) {
                mappingId
                ebayItemId
                targetMarketplace
                targetProductId
                changes
                warnings
                estimatedSyncTimeSeconds
                isValid
                validationErrors
            }
        }
        """

        variables = {
            "ebayItemId": ebay_item_id,
            "targetMarketplace": target_marketplace,
            "targetProductId": target_product_id
        }

        try:
            data = await self._execute_graphql(query, variables, "PreviewMapping")
            preview_data = data.get("previewMapping", {})

            preview = MappingPreview(**preview_data)

            logger.info(
                f"Preview mapping: {ebay_item_id} -> "
                f"{target_marketplace}:{target_product_id} "
                f"(valid={preview.is_valid})"
            )
            return preview

        except Exception as e:
            logger.error(f"Failed to preview mapping: {e}")
            raise

    async def publish_mapping(
        self,
        ebay_item_id: str,
        target_marketplace: str,
        target_product_id: str,
        sync_enabled: bool = True
    ) -> PublishResult:
        """
        Publish a mapping to production.

        Args:
            ebay_item_id: eBay item ID
            target_marketplace: Target marketplace
            target_product_id: Target product ID
            sync_enabled: Whether to enable automatic sync

        Returns:
            Publish result
        """
        mutation = """
        mutation PublishMapping(
            $ebayItemId: String!,
            $targetMarketplace: String!,
            $targetProductId: String!,
            $syncEnabled: Boolean
        ) {
            publishMapping(
                input: {
                    ebayItemId: $ebayItemId,
                    targetMarketplace: $targetMarketplace,
                    targetProductId: $targetProductId,
                    syncEnabled: $syncEnabled
                }
            ) {
                mappingId
                success
                status
                syncEnabled
                nextSyncAt
                errors
                warnings
                publishedAt
            }
        }
        """

        variables = {
            "ebayItemId": ebay_item_id,
            "targetMarketplace": target_marketplace,
            "targetProductId": target_product_id,
            "syncEnabled": sync_enabled
        }

        try:
            data = await self._execute_graphql(mutation, variables, "PublishMapping")
            result_data = data.get("publishMapping", {})

            result = PublishResult(**result_data)

            logger.info(
                f"Published mapping: {ebay_item_id} -> "
                f"{target_marketplace}:{target_product_id} "
                f"(success={result.success}, mapping_id={result.mapping_id})"
            )
            return result

        except Exception as e:
            logger.error(f"Failed to publish mapping: {e}")
            raise


# ============================================================================
# FACTORY FUNCTION
# ============================================================================

async def create_ebay_inventory_mapping_client(
    oauth_client: Optional[OAuthClient] = None
) -> EbayInventoryMappingGraphQLClient:
    """
    Create eBay Inventory Mapping GraphQL client.

    Factory function that creates a properly configured client instance.

    Args:
        oauth_client: OAuth client (creates one if not provided)

    Returns:
        Configured EbayInventoryMappingGraphQLClient instance
    """
    # Create OAuth client if not provided
    if oauth_client is None:
        config = get_ebay_inventory_config()

        oauth_config = OAuthConfig(
            client_id=config.ebay_client_id,
            client_secret=config.ebay_client_secret,
            redirect_uri=config.ebay_redirect_uri,
            environment=config.ebay_environment,
            scopes=config.ebay_scopes
        )

        oauth_client = OAuthClient(oauth_config)
        logger.info("Created OAuth client for eBay Inventory Mapping API")

    # Create GraphQL client
    client = EbayInventoryMappingGraphQLClient(oauth_client)

    logger.info("Created eBay Inventory Mapping GraphQL client")
    return client


__all__ = [
    "EbayInventoryMappingGraphQLClient",
    "MappingRecommendation",
    "MappingPreview",
    "PublishResult",
    "create_ebay_inventory_mapping_client",
]

