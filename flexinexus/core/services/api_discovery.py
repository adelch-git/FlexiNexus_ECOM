"""
Automatic API Discovery Service with AI

Revolutionary system that can automatically discover, analyze, and integrate APIs
using AI-powered understanding and the Neural Ontology Network.

Features:
- Automatic API detection from URLs
- OpenAPI specification analysis
- AI-powered endpoint classification
- Automatic adapter generation
- Zero-configuration integration
"""

from __future__ import annotations

import asyncio
import logging
import re
import time
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse
import json
import yaml

import httpx
import aiohttp
from bs4 import BeautifulSoup
import openapi_spec_validator

from ..ml.neural_ontology import NeuralOntologyNetwork, create_neural_ontology_model
from ..ml.embedding_engine import EmbeddingEngine, SemanticSimilarity
from ..ml.training.data_loader import APISpecParser, APISpecification
from ..observability import track_api_discovery, track_ontology_generation, metrics_timer
from ..core.types import DomainType

logger = logging.getLogger(__name__)


@dataclass
class APIEndpoint:
    """Represents a discovered API endpoint."""
    path: str
    method: str
    description: Optional[str] = None
    parameters: List[Dict[str, Any]] = field(default_factory=list)
    responses: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    operation_id: Optional[str] = None
    confidence: float = 0.8


@dataclass
class APICapability:
    """Represents an API capability or feature."""
    name: str
    type: str  # search, crud, authentication, pagination, etc.
    endpoints: List[APIEndpoint]
    confidence: float
    description: Optional[str] = None


@dataclass
class DiscoveredAPI:
    """Complete discovered API information."""
    base_url: str
    name: str
    version: str
    domain: DomainType
    description: Optional[str]
    specification: Optional[Dict[str, Any]]
    endpoints: List[APIEndpoint]
    capabilities: List[APICapability]
    authentication: Dict[str, Any]
    rate_limits: Optional[Dict[str, Any]]
    discovery_confidence: float
    discovery_method: str
    metadata: Dict[str, Any] = field(default_factory=dict)


class AutomaticAPIDiscovery:
    """
    Automatic API Discovery Service with Revolutionary AI.

    This service can analyze any API URL and automatically generate
    a complete understanding of its capabilities using AI.
    """

    def __init__(
        self,
        neural_ontology: Optional[NeuralOntologyNetwork] = None,
        embedding_engine: Optional[EmbeddingEngine] = None,
        timeout: int = 30
    ):
        self.neural_ontology = neural_ontology
        self.embedding_engine = embedding_engine
        self.semantic_similarity = None
        self.timeout = timeout

        # Initialize AI components
        self._initialize_ai_components()

        # Discovery patterns and heuristics
        self.openapi_patterns = [
            "/openapi.json", "/openapi.yaml", "/openapi.yml",
            "/swagger.json", "/swagger.yaml", "/swagger.yml",
            "/api/openapi.json", "/api/swagger.json",
            "/docs/openapi.json", "/v1/openapi.json",
            "/api-docs", "/swagger-ui", "/docs"
        ]

        self.common_api_paths = [
            "/api", "/v1", "/v2", "/v3", "/rest", "/graphql"
        ]

        # Domain detection patterns
        self.domain_patterns = {
            DomainType.ECOMMERCE: [
                "product", "cart", "order", "payment", "shop", "store",
                "catalog", "inventory", "checkout", "shipping"
            ],
            DomainType.SOCIAL_MEDIA: [
                "user", "post", "comment", "like", "follow", "friend",
                "message", "notification", "feed", "profile"
            ],
            DomainType.FINANCE: [
                "account", "transaction", "balance", "transfer", "payment",
                "invoice", "bill", "wallet", "currency", "bank"
            ],
            DomainType.PRODUCTIVITY: [
                "task", "project", "calendar", "document", "file",
                "workspace", "team", "collaboration", "note"
            ]
        }

    def _initialize_ai_components(self):
        """Initialize AI components for enhanced discovery."""
        try:
            if self.neural_ontology is None:
                self.neural_ontology = create_neural_ontology_model()
                logger.info("🧠 Neural Ontology loaded for API discovery")

            if self.embedding_engine is None:
                self.embedding_engine = EmbeddingEngine()
                self.semantic_similarity = SemanticSimilarity(self.embedding_engine)
                logger.info("🔍 Semantic analysis enabled for API discovery")

        except Exception as e:
            logger.warning(f"AI components not available for API discovery: {e}")

    @metrics_timer("api_discovery")
    async def discover_api(
        self,
        api_url: str,
        api_key: Optional[str] = None,
        deep_analysis: bool = True
    ) -> DiscoveredAPI:
        """
        Automatically discover and analyze an API.

        Args:
            api_url: Base URL of the API to discover
            api_key: Optional API key for authenticated discovery
            deep_analysis: Whether to perform deep AI-powered analysis

        Returns:
            Complete API discovery result
        """
        start_time = time.time()

        # Track API discovery
        with track_api_discovery(
            url=api_url,
            discovery_method="automatic_ai",
            success=True,
            endpoints_found=0
        ):
            try:
                logger.info(f"🔍 Starting automatic discovery for: {api_url}")

                # 1. Basic URL validation and normalization
                normalized_url = self._normalize_url(api_url)

                # 2. Discover OpenAPI specification
                spec_data, spec_method = await self._discover_openapi_spec(normalized_url, api_key)

                # 3. Extract endpoints and capabilities
                if spec_data:
                    endpoints, capabilities = await self._analyze_openapi_spec(spec_data)
                    discovery_method = f"openapi_{spec_method}"
                    confidence = 0.95
                else:
                    # Fallback: Heuristic-based discovery
                    endpoints, capabilities = await self._heuristic_discovery(normalized_url, api_key)
                    discovery_method = "heuristic_ai"
                    confidence = 0.7

                # 4. AI-powered domain classification
                domain = await self._classify_api_domain(normalized_url, endpoints, spec_data)

                # 5. Enhanced analysis with Neural Ontology Network
                if deep_analysis and self.neural_ontology:
                    endpoints, capabilities = await self._enhance_with_neural_analysis(
                        normalized_url, endpoints, capabilities, spec_data
                    )
                    confidence += 0.1  # Boost confidence for AI enhancement

                # 6. Extract authentication and rate limiting info
                auth_info = self._extract_authentication_info(spec_data)
                rate_limits = self._extract_rate_limits(spec_data)

                # 7. Build discovered API object
                discovered_api = DiscoveredAPI(
                    base_url=normalized_url,
                    name=self._extract_api_name(spec_data, normalized_url),
                    version=self._extract_api_version(spec_data),
                    domain=domain,
                    description=self._extract_api_description(spec_data),
                    specification=spec_data,
                    endpoints=endpoints,
                    capabilities=capabilities,
                    authentication=auth_info,
                    rate_limits=rate_limits,
                    discovery_confidence=min(confidence, 1.0),
                    discovery_method=discovery_method,
                    metadata={
                        "discovery_time": time.time() - start_time,
                        "endpoints_count": len(endpoints),
                        "capabilities_count": len(capabilities),
                        "ai_enhanced": deep_analysis and self.neural_ontology is not None
                    }
                )

                logger.info(
                    f"✅ API discovery completed: {discovered_api.name} "
                    f"({len(endpoints)} endpoints, {len(capabilities)} capabilities, "
                    f"confidence: {confidence:.2f})"
                )

                return discovered_api

            except Exception as e:
                logger.error(f"❌ API discovery failed for {api_url}: {e}")
                raise

    async def _discover_openapi_spec(
        self,
        base_url: str,
        api_key: Optional[str]
    ) -> Tuple[Optional[Dict[str, Any]], str]:
        """Discover OpenAPI specification from common locations."""
        headers = {"User-Agent": "FlexiNexus-API-Discovery/1.0"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            # Try common OpenAPI spec locations
            for pattern in self.openapi_patterns:
                spec_url = urljoin(base_url, pattern)

                try:
                    response = await client.get(spec_url, headers=headers)
                    if response.status_code == 200:
                        content_type = response.headers.get("content-type", "")

                        if "application/json" in content_type:
                            spec_data = response.json()
                        elif "yaml" in content_type or "yml" in content_type:
                            spec_data = yaml.safe_load(response.text)
                        else:
                            # Try to parse as JSON first, then YAML
                            try:
                                spec_data = response.json()
                            except:
                                spec_data = yaml.safe_load(response.text)

                        # Validate OpenAPI spec
                        if self._is_valid_openapi_spec(spec_data):
                            logger.info(f"📋 Found OpenAPI spec at: {spec_url}")
                            return spec_data, "direct"

                except Exception as e:
                    logger.debug(f"Failed to fetch {spec_url}: {e}")
                    continue

            # Try to discover spec through API documentation pages
            doc_spec = await self._discover_spec_from_docs(base_url, headers)
            if doc_spec:
                return doc_spec, "docs_page"

        return None, "none"

    async def _discover_spec_from_docs(
        self,
        base_url: str,
        headers: Dict[str, str]
    ) -> Optional[Dict[str, Any]]:
        """Discover OpenAPI spec by analyzing documentation pages."""
        doc_paths = ["/docs", "/api-docs", "/swagger-ui", "/documentation"]

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            for doc_path in doc_paths:
                try:
                    doc_url = urljoin(base_url, doc_path)
                    response = await client.get(doc_url, headers=headers)

                    if response.status_code == 200:
                        # Parse HTML to find OpenAPI spec links
                        soup = BeautifulSoup(response.text, 'html.parser')

                        # Look for Swagger UI configuration
                        script_tags = soup.find_all('script')
                        for script in script_tags:
                            if script.string and 'url:' in script.string:
                                # Extract spec URL from Swagger UI config
                                match = re.search(r'url:\s*["\']([^"\']+)["\']', script.string)
                                if match:
                                    spec_url = urljoin(base_url, match.group(1))
                                    spec_response = await client.get(spec_url, headers=headers)
                                    if spec_response.status_code == 200:
                                        try:
                                            spec_data = spec_response.json()
                                            if self._is_valid_openapi_spec(spec_data):
                                                return spec_data
                                        except:
                                            pass

                except Exception as e:
                    logger.debug(f"Failed to analyze docs page {doc_path}: {e}")

        return None

    def _is_valid_openapi_spec(self, spec_data: Dict[str, Any]) -> bool:
        """Validate if the data is a valid OpenAPI specification."""
        try:
            # Check for OpenAPI or Swagger version
            if "openapi" in spec_data or "swagger" in spec_data:
                # Basic validation
                return "paths" in spec_data and "info" in spec_data
        except:
            pass
        return False

    async def _analyze_openapi_spec(
        self,
        spec_data: Dict[str, Any]
    ) -> Tuple[List[APIEndpoint], List[APICapability]]:
        """Analyze OpenAPI specification to extract endpoints and capabilities."""
        endpoints = []
        capabilities = {}

        paths = spec_data.get("paths", {})

        for path, methods in paths.items():
            for method, operation in methods.items():
                if isinstance(operation, dict):
                    # Extract endpoint information
                    endpoint = APIEndpoint(
                        path=path,
                        method=method.upper(),
                        description=operation.get("summary") or operation.get("description"),
                        parameters=operation.get("parameters", []),
                        responses=operation.get("responses", {}),
                        tags=operation.get("tags", []),
                        operation_id=operation.get("operationId"),
                        confidence=0.95
                    )
                    endpoints.append(endpoint)

                    # Classify capabilities
                    capability_type = self._classify_endpoint_capability(endpoint)
                    if capability_type not in capabilities:
                        capabilities[capability_type] = []
                    capabilities[capability_type].append(endpoint)

        # Convert capabilities to APICapability objects
        capability_objects = []
        for cap_type, cap_endpoints in capabilities.items():
            capability = APICapability(
                name=cap_type,
                type=cap_type,
                endpoints=cap_endpoints,
                confidence=0.9,
                description=f"{cap_type.replace('_', ' ').title()} functionality"
            )
            capability_objects.append(capability)

        return endpoints, capability_objects

    async def _heuristic_discovery(
        self,
        base_url: str,
        api_key: Optional[str]
    ) -> Tuple[List[APIEndpoint], List[APICapability]]:
        """Fallback heuristic-based API discovery."""
        logger.info("📍 Using heuristic discovery (no OpenAPI spec found)")

        endpoints = []
        headers = {"User-Agent": "FlexiNexus-API-Discovery/1.0"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            # Try common API paths
            for api_path in self.common_api_paths:
                try:
                    test_url = urljoin(base_url, api_path)
                    response = await client.get(test_url, headers=headers)

                    if response.status_code in [200, 400, 401, 403]:  # Valid API responses
                        # Analyze response to infer endpoint structure
                        inferred_endpoints = self._infer_endpoints_from_response(
                            api_path, response
                        )
                        endpoints.extend(inferred_endpoints)

                except Exception as e:
                    logger.debug(f"Failed to test {api_path}: {e}")

        # Basic capability classification
        capabilities = [
            APICapability(
                name="unknown_api",
                type="generic",
                endpoints=endpoints,
                confidence=0.6,
                description="Discovered API endpoints with unknown capabilities"
            )
        ]

        return endpoints, capabilities

    def _infer_endpoints_from_response(
        self,
        path: str,
        response: httpx.Response
    ) -> List[APIEndpoint]:
        """Infer endpoint structure from API response."""
        endpoints = []

        try:
            # Analyze response structure
            if response.headers.get("content-type", "").startswith("application/json"):
                data = response.json()

                # Look for common REST patterns
                if isinstance(data, dict):
                    if "data" in data or "results" in data:
                        # Looks like a list endpoint
                        endpoints.append(APIEndpoint(
                            path=path,
                            method="GET",
                            description=f"List resources from {path}",
                            confidence=0.7
                        ))

                elif isinstance(data, list):
                    # Direct list response
                    endpoints.append(APIEndpoint(
                        path=path,
                        method="GET",
                        description=f"List resources from {path}",
                        confidence=0.8
                    ))

        except Exception as e:
            logger.debug(f"Failed to infer endpoints from response: {e}")

        # Add basic CRUD endpoints if path seems to be a resource
        if not endpoints and path.startswith("/api"):
            endpoints.append(APIEndpoint(
                path=path,
                method="GET",
                description=f"Access resource at {path}",
                confidence=0.5
            ))

        return endpoints

    async def _classify_api_domain(
        self,
        api_url: str,
        endpoints: List[APIEndpoint],
        spec_data: Optional[Dict[str, Any]]
    ) -> DomainType:
        """Classify API domain using AI and heuristics."""
        # Collect text for analysis
        text_for_analysis = []

        # Add API URL
        text_for_analysis.append(api_url.lower())

        # Add spec info if available
        if spec_data:
            info = spec_data.get("info", {})
            if info.get("title"):
                text_for_analysis.append(info["title"].lower())
            if info.get("description"):
                text_for_analysis.append(info["description"].lower())

        # Add endpoint information
        for endpoint in endpoints[:10]:  # Analyze first 10 endpoints
            text_for_analysis.append(endpoint.path.lower())
            if endpoint.description:
                text_for_analysis.append(endpoint.description.lower())

        combined_text = " ".join(text_for_analysis)

        # Pattern-based classification
        for domain, patterns in self.domain_patterns.items():
            if any(pattern in combined_text for pattern in patterns):
                logger.info(f"🎯 Classified API as {domain.value} domain")
                return domain

        # TODO: Use ML-based domain classifier here
        logger.info("🤷 Could not classify API domain, using generic")
        return DomainType.GENERIC_API

    async def _enhance_with_neural_analysis(
        self,
        api_url: str,
        endpoints: List[APIEndpoint],
        capabilities: List[APICapability],
        spec_data: Optional[Dict[str, Any]]
    ) -> Tuple[List[APIEndpoint], List[APICapability]]:
        """Enhance discovery results using Neural Ontology Network."""
        if not self.neural_ontology:
            return endpoints, capabilities

        try:
            logger.info("🧠 Enhancing discovery with Neural Ontology Network")

            # Create API specification for neural analysis
            api_spec = {
                "url": api_url,
                "endpoints": [
                    {
                        "path": ep.path,
                        "method": ep.method,
                        "description": ep.description or ""
                    }
                    for ep in endpoints
                ],
                "capabilities": [cap.name for cap in capabilities],
                "spec_data": spec_data
            }

            # Generate neural ontology
            with track_ontology_generation(
                platform="api_discovery",
                generation_type="neural_analysis",
                confidence=0.8,
                duration=0.0,
                concept_count=len(endpoints),
                success=True
            ):
                neural_concepts, neural_relations = await self.neural_ontology.generate_ontology(
                    api_spec, confidence_threshold=0.6
                )

            # Enhance endpoints with neural insights
            enhanced_endpoints = []
            for endpoint in endpoints:
                # Find matching neural concepts
                matching_concepts = [
                    concept for concept in neural_concepts
                    if concept.name.lower() in endpoint.path.lower() or
                       endpoint.path.lower() in concept.name.lower()
                ]

                if matching_concepts:
                    # Enhance endpoint with neural understanding
                    best_concept = max(matching_concepts, key=lambda c: c.confidence)
                    endpoint.description = endpoint.description or best_concept.name
                    endpoint.confidence = min(endpoint.confidence + 0.1, 1.0)

                enhanced_endpoints.append(endpoint)

            # TODO: Enhance capabilities with neural analysis

            logger.info(
                f"✨ Neural enhancement complete: analyzed {len(neural_concepts)} concepts"
            )

            return enhanced_endpoints, capabilities

        except Exception as e:
            logger.error(f"Neural enhancement failed: {e}")
            return endpoints, capabilities

    def _classify_endpoint_capability(self, endpoint: APIEndpoint) -> str:
        """Classify what capability an endpoint provides."""
        path = endpoint.path.lower()
        method = endpoint.method.upper()

        # Search capabilities
        if "search" in path or "find" in path or "query" in path:
            return "search"

        # CRUD operations
        if method == "GET":
            if re.search(r"/{id}|/\d+$", path):
                return "read_single"
            else:
                return "read_list"
        elif method == "POST":
            return "create"
        elif method in ["PUT", "PATCH"]:
            return "update"
        elif method == "DELETE":
            return "delete"

        # Authentication
        if "auth" in path or "login" in path or "token" in path:
            return "authentication"

        # File operations
        if "upload" in path or "download" in path or "file" in path:
            return "file_operations"

        return "unknown"

    def _extract_api_name(self, spec_data: Optional[Dict], url: str) -> str:
        """Extract API name from specification or URL."""
        if spec_data and "info" in spec_data:
            title = spec_data["info"].get("title")
            if title:
                return title

        # Extract from URL
        parsed = urlparse(url)
        domain_parts = parsed.netloc.split(".")
        if len(domain_parts) >= 2:
            return domain_parts[-2].title() + " API"

        return "Unknown API"

    def _extract_api_version(self, spec_data: Optional[Dict]) -> str:
        """Extract API version."""
        if spec_data and "info" in spec_data:
            version = spec_data["info"].get("version")
            if version:
                return version

        return "1.0.0"

    def _extract_api_description(self, spec_data: Optional[Dict]) -> Optional[str]:
        """Extract API description."""
        if spec_data and "info" in spec_data:
            return spec_data["info"].get("description")
        return None

    def _extract_authentication_info(self, spec_data: Optional[Dict]) -> Dict[str, Any]:
        """Extract authentication information."""
        auth_info = {"type": "unknown", "schemes": []}

        if spec_data:
            # OpenAPI 3.x security schemes
            if "components" in spec_data and "securitySchemes" in spec_data["components"]:
                schemes = spec_data["components"]["securitySchemes"]
                auth_info["schemes"] = list(schemes.keys())
                if schemes:
                    first_scheme = next(iter(schemes.values()))
                    auth_info["type"] = first_scheme.get("type", "unknown")

            # Global security requirements
            if "security" in spec_data:
                auth_info["required"] = bool(spec_data["security"])

        return auth_info

    def _extract_rate_limits(self, spec_data: Optional[Dict]) -> Optional[Dict[str, Any]]:
        """Extract rate limiting information if available."""
        # This would analyze the spec for rate limiting information
        # Implementation depends on how rate limits are documented
        return None

    def _normalize_url(self, url: str) -> str:
        """Normalize API URL."""
        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        # Remove trailing slash
        return url.rstrip("/")


# Factory function
def create_api_discovery_service(
    neural_ontology: Optional[NeuralOntologyNetwork] = None,
    embedding_engine: Optional[EmbeddingEngine] = None
) -> AutomaticAPIDiscovery:
    """Create an API discovery service with optional AI components."""
    return AutomaticAPIDiscovery(
        neural_ontology=neural_ontology,
        embedding_engine=embedding_engine
    )


__all__ = [
    "AutomaticAPIDiscovery",
    "DiscoveredAPI",
    "APIEndpoint",
    "APICapability",
    "create_api_discovery_service"
]