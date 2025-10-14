"""
Production Shopify GraphQL client with advanced features.
Supports bulk operations, pagination, and complex queries.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Dict, List, Optional, AsyncGenerator
import httpx
from dataclasses import dataclass
from flexinexus.packs.ecommerce.metrics.prometheus import update_graphql_cost, inc_adapter_backoff
from flexinexus.packs.ecommerce.observability.tracing import create_span

logger = logging.getLogger("app.adapters.shopify.graphql")


@dataclass
class GraphQLQuery:
    """GraphQL query configuration."""
    name: str
    query: str
    variables: Dict[str, Any]
    operation_type: str = "query"  # query, mutation, subscription


@dataclass
class PaginationInfo:
    """GraphQL pagination information."""
    has_next_page: bool
    has_previous_page: bool
    start_cursor: Optional[str] = None
    end_cursor: Optional[str] = None


@dataclass
class GraphQLResponse:
    """GraphQL response wrapper."""
    data: Optional[Dict[str, Any]]
    errors: Optional[List[Dict[str, Any]]]
    extensions: Optional[Dict[str, Any]]
    pagination_info: Optional[PaginationInfo] = None


class ShopifyGraphQLClient:
    """
    Production Shopify GraphQL client.

    Features:
    - Automatic pagination handling
    - Query cost management
    - Bulk operations support
    - Real-time subscriptions (webhooks)
    - Error handling and retries
    """

    def __init__(
        self,
        shop_domain: str,
        access_token: str,
        api_version: str = "2024-01",
        max_query_cost: int = 1000,
        timeout: float = 30.0
    ):
        self.shop_domain = shop_domain
        self.access_token = access_token
        self.api_version = api_version
        self.max_query_cost = max_query_cost

        self.base_url = f"https://{shop_domain}.myshopify.com/admin/api/{api_version}"
        self.graphql_url = f"{self.base_url}/graphql.json"

        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(timeout),
            limits=httpx.Limits(max_keepalive_connections=10, max_connections=50)
        )

        # Query cost tracking
        self.current_cost = 0
        self.cost_reset_time = time.time() + 60  # Reset every minute

        # Built-in queries
        self.queries = self._load_builtin_queries()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()

    def _load_builtin_queries(self) -> Dict[str, str]:
        """Load built-in GraphQL queries."""
        return {
            "products_search": """
                query($first: Int!, $query: String!, $after: String) {
                    products(first: $first, query: $query, after: $after) {
                        edges {
                            node {
                                id
                                title
                                handle
                                productType
                                vendor
                                tags
                                createdAt
                                updatedAt
                                status
                                variants(first: 10) {
                                    edges {
                                        node {
                                            id
                                            title
                                            price
                                            compareAtPrice
                                            availableForSale
                                            inventoryQuantity
                                            image {
                                                url
                                                altText
                                            }
                                        }
                                    }
                                }
                                images(first: 5) {
                                    edges {
                                        node {
                                            url
                                            altText
                                        }
                                    }
                                }
                                metafields(first: 20) {
                                    edges {
                                        node {
                                            namespace
                                            key
                                            value
                                            type
                                        }
                                    }
                                }
                            }
                            cursor
                        }
                        pageInfo {
                            hasNextPage
                            hasPreviousPage
                            startCursor
                            endCursor
                        }
                    }
                }
            """,

            "collections_with_products": """
                query($first: Int!, $after: String) {
                    collections(first: $first, after: $after) {
                        edges {
                            node {
                                id
                                title
                                handle
                                description
                                productsCount
                                sortOrder
                                products(first: 20) {
                                    edges {
                                        node {
                                            id
                                            title
                                            productType
                                            vendor
                                        }
                                    }
                                }
                            }
                            cursor
                        }
                        pageInfo {
                            hasNextPage
                            hasPreviousPage
                            startCursor
                            endCursor
                        }
                    }
                }
            """,

            "product_details": """
                query($id: ID!) {
                    product(id: $id) {
                        id
                        title
                        description
                        descriptionHtml
                        handle
                        productType
                        vendor
                        tags
                        createdAt
                        updatedAt
                        status
                        totalInventory
                        variants(first: 100) {
                            edges {
                                node {
                                    id
                                    title
                                    price
                                    compareAtPrice
                                    availableForSale
                                    inventoryQuantity
                                    weight
                                    weightUnit
                                    requiresShipping
                                    selectedOptions {
                                        name
                                        value
                                    }
                                    image {
                                        url
                                        altText
                                    }
                                }
                            }
                        }
                        images(first: 20) {
                            edges {
                                node {
                                    url
                                    altText
                                    width
                                    height
                                }
                            }
                        }
                        metafields(first: 50) {
                            edges {
                                node {
                                    namespace
                                    key
                                    value
                                    type
                                    description
                                }
                            }
                        }
                        seo {
                            title
                            description
                        }
                        options {
                            name
                            values
                        }
                    }
                }
            """,

            "bulk_products": """
                mutation bulkOperationRunQuery($query: String!) {
                    bulkOperationRunQuery(query: $query) {
                        bulkOperation {
                            id
                            status
                        }
                        userErrors {
                            field
                            message
                        }
                    }
                }
            """,

            "bulk_operation_status": """
                query {
                    currentBulkOperation {
                        id
                        status
                        errorCode
                        createdAt
                        completedAt
                        objectCount
                        fileSize
                        url
                        partialDataUrl
                    }
                }
            """
        }

    async def execute_query(
        self,
        query: str,
        variables: Optional[Dict[str, Any]] = None,
        operation_name: Optional[str] = None
    ) -> GraphQLResponse:
        """Execute a GraphQL query with lightweight retry/backoff on 429/5xx."""
        if variables is None:
            variables = {}

        # Check query cost limits
        await self._check_query_cost()

        payload = {
            "query": query,
            "variables": variables
        }

        if operation_name:
            payload["operationName"] = operation_name

        headers = {
            "X-Shopify-Access-Token": self.access_token,
            "Content-Type": "application/json"
        }

        # Simple staged backoff: 2s, 5s, 15s, 30s
        delays = [0.0, 2.0, 5.0, 15.0, 30.0]
        last_error: Optional[str] = None
        for attempt in range(1, len(delays) + 1):
            if attempt > 1:
                await asyncio.sleep(delays[attempt - 1])
            try:
                with create_span("adapter.shopify.graphql", {"operation": query.name, "op_type": query.operation_type}) as span:
                    response = await self.client.post(
                        self.graphql_url,
                        json=payload,
                        headers=headers
                    )
                    try:
                        span.set_attribute("http.status_code", int(response.status_code))
                        rl = response.headers.get("X-Shopify-Shop-Api-Call-Limit")
                        if rl:
                            span.set_attribute("http.header.x-shopify-shop-api-call-limit", rl)
                    except Exception:
                        pass
                # Rate limit / server busy handling
                if response.status_code in (429, 502, 503):
                    try:
                        inc_adapter_backoff("shopify")
                    except Exception:
                        pass
                    last_error = f"HTTP {response.status_code}"
                    continue

                response.raise_for_status()
                response_data = response.json()

                # Track query cost if provided
                extensions = response_data.get("extensions", {})
                query_cost = extensions.get("cost", {})
                if query_cost:
                    self.current_cost += query_cost.get("actualQueryCost", 0)
                    try:
                        percent = (self.current_cost / max(1, self.max_query_cost)) * 100.0
                        update_graphql_cost("shopify", percent)
                    except Exception:
                        pass

                # Extract pagination info if available
                pagination_info = self._extract_pagination_info(response_data.get("data", {}))

                # GraphQL errors increment failure counter (even with HTTP 200)
                try:
                    if response_data.get("errors"):
                        from ...metrics.prometheus import inc_adapter_failure
                        inc_adapter_failure("shopify", "graphql_error", "graphql")
                except Exception:
                    pass

                return GraphQLResponse(
                    data=response_data.get("data"),
                    errors=response_data.get("errors"),
                    extensions=extensions,
                    pagination_info=pagination_info
                )
            except httpx.HTTPError as e:
                last_error = str(e)
                logger.error(f"Shopify GraphQL request failed (attempt {attempt}): {e}")
                # Try again if attempts left
                continue

        # All attempts failed
        try:
            from ...metrics.prometheus import inc_adapter_failure
            code = "httpx"
            inc_adapter_failure("shopify", code, "graphql")
        except Exception:
            pass
        return GraphQLResponse(
            data=None,
            errors=[{"message": last_error or "GraphQL request failed"}],
            extensions=None
        )

    async def search_products(
        self,
        query: str,
        limit: int = 50,
        cursor: Optional[str] = None
    ) -> GraphQLResponse:
        """Search products using GraphQL."""
        variables = {
            "first": min(limit, 250),  # Shopify max
            "query": query
        }

        if cursor:
            variables["after"] = cursor

        return await self.execute_query(
            self.queries["products_search"],
            variables
        )

    async def get_collections(
        self,
        limit: int = 50,
        cursor: Optional[str] = None
    ) -> GraphQLResponse:
        """Get collections with products."""
        variables = {
            "first": min(limit, 250)
        }

        if cursor:
            variables["after"] = cursor

        return await self.execute_query(
            self.queries["collections_with_products"],
            variables
        )

    async def get_product_details(self, product_id: str) -> GraphQLResponse:
        """Get detailed product information."""
        # Convert to GraphQL ID format if needed
        if not product_id.startswith("gid://"):
            product_id = f"gid://shopify/Product/{product_id}"

        variables = {"id": product_id}

        return await self.execute_query(
            self.queries["product_details"],
            variables
        )

    async def paginate_all(
        self,
        query_name: str,
        variables: Dict[str, Any],
        limit_per_page: int = 100,
        max_pages: Optional[int] = None
    ) -> AsyncGenerator[GraphQLResponse, None]:
        """Paginate through all results for a query."""
        page_count = 0
        cursor = None

        while True:
            if max_pages and page_count >= max_pages:
                break

            # Update variables with pagination
            page_variables = variables.copy()
            page_variables["first"] = min(limit_per_page, 250)
            if cursor:
                page_variables["after"] = cursor

            response = await self.execute_query(
                self.queries[query_name],
                page_variables
            )

            yield response

            # Check for errors
            if response.errors:
                logger.error(f"GraphQL errors: {response.errors}")
                break

            # Check for next page
            if (not response.pagination_info or
                not response.pagination_info.has_next_page):
                break

            cursor = response.pagination_info.end_cursor
            page_count += 1

            # Rate limiting between pages
            await asyncio.sleep(0.1)

    async def bulk_operation(
        self,
        bulk_query: str,
        poll_interval: float = 5.0,
        max_wait_time: float = 600.0
    ) -> Optional[str]:
        """
        Execute a bulk operation and return the download URL.

        Args:
            bulk_query: The GraphQL query for bulk operation
            poll_interval: How often to check status (seconds)
            max_wait_time: Maximum time to wait for completion (seconds)

        Returns:
            URL to download results or None if failed
        """
        # Start bulk operation
        variables = {"query": bulk_query}
        response = await self.execute_query(
            self.queries["bulk_products"],
            variables
        )

        if response.errors:
            logger.error(f"Failed to start bulk operation: {response.errors}")
            return None

        bulk_op_data = response.data.get("bulkOperationRunQuery", {})
        bulk_operation = bulk_op_data.get("bulkOperation", {})

        if not bulk_operation:
            logger.error("No bulk operation created")
            return None

        operation_id = bulk_operation.get("id")
        logger.info(f"Started bulk operation: {operation_id}")

        # Poll for completion
        start_time = time.time()
        while time.time() - start_time < max_wait_time:
            status_response = await self.execute_query(
                self.queries["bulk_operation_status"]
            )

            if status_response.errors:
                logger.error(f"Failed to check bulk operation status: {status_response.errors}")
                return None

            current_op = status_response.data.get("currentBulkOperation", {})
            status = current_op.get("status")

            logger.info(f"Bulk operation status: {status}")

            if status == "COMPLETED":
                return current_op.get("url")
            elif status == "FAILED":
                error_code = current_op.get("errorCode")
                logger.error(f"Bulk operation failed with error: {error_code}")
                return None
            elif status == "CANCELED":
                logger.warning("Bulk operation was canceled")
                return None

            await asyncio.sleep(poll_interval)

        logger.error("Bulk operation timed out")
        return None

    async def _check_query_cost(self) -> None:
        """Check and manage GraphQL query cost limits."""
        current_time = time.time()

        # Reset cost if minute has passed
        if current_time > self.cost_reset_time:
            self.current_cost = 0
            self.cost_reset_time = current_time + 60

        # Wait if approaching limit
        if self.current_cost > self.max_query_cost * 0.8:
            wait_time = self.cost_reset_time - current_time
            if wait_time > 0:
                logger.warning(
                    f"Approaching query cost limit ({self.current_cost}/{self.max_query_cost}), "
                    f"waiting {wait_time:.1f}s"
                )
                await asyncio.sleep(wait_time)
                self.current_cost = 0
                self.cost_reset_time = time.time() + 60

    def _extract_pagination_info(self, data: Dict[str, Any]) -> Optional[PaginationInfo]:
        """Extract pagination info from GraphQL response."""
        # Look for pagination info in common locations
        for key in data:
            if isinstance(data[key], dict):
                page_info = data[key].get("pageInfo")
                if page_info:
                    return PaginationInfo(
                        has_next_page=page_info.get("hasNextPage", False),
                        has_previous_page=page_info.get("hasPreviousPage", False),
                        start_cursor=page_info.get("startCursor"),
                        end_cursor=page_info.get("endCursor")
                    )

        return None

    def get_cost_status(self) -> Dict[str, Any]:
        """Get current query cost status."""
        return {
            "current_cost": self.current_cost,
            "max_cost": self.max_query_cost,
            "cost_percentage": (self.current_cost / self.max_query_cost) * 100,
            "reset_in_seconds": max(0, self.cost_reset_time - time.time())
        }


__all__ = [
    "ShopifyGraphQLClient",
    "GraphQLQuery",
    "GraphQLResponse",
    "PaginationInfo"
]
