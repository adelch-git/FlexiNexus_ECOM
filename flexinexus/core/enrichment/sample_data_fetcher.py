"""
Sample Data Fetcher - Intelligent API data sampling.

Professional-grade implementation that:
1. Selects best endpoints for sampling
2. Fetches representative data samples
3. Validates data quality
4. Extracts field patterns
5. Provides structured results for ontology generation

Production-ready with comprehensive error handling.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urljoin, urlparse

import httpx
from pydantic import BaseModel, Field

from ..discovery.api_discovery import DiscoveryResult, DiscoveredEndpoint
from ..schema_inference import InferredSchema

logger = logging.getLogger(__name__)


# ============================================================================
# MODELS
# ============================================================================

class EndpointSampleData(BaseModel):
    """Sample data from a single endpoint."""
    
    endpoint_path: str
    method: str
    samples: List[Dict[str, Any]] = Field(default_factory=list)
    sample_count: int = 0
    
    # Field analysis
    detected_fields: Set[str] = Field(default_factory=set)
    field_types: Dict[str, str] = Field(default_factory=dict)
    
    # Quality metrics
    response_time_ms: float = 0.0
    success: bool = False
    error: Optional[str] = None
    
    class Config:
        # Pydantic v2 compatibility
        arbitrary_types_allowed = True


class SampleDataResult(BaseModel):
    """Complete sample data fetching result."""
    
    api_url: str
    total_endpoints_attempted: int = 0
    successful_endpoints: int = 0
    
    endpoint_samples: List[EndpointSampleData] = Field(default_factory=list)
    
    # Aggregated statistics
    total_samples_fetched: int = 0
    unique_fields_discovered: Set[str] = Field(default_factory=set)
    
    # Timing
    total_duration_ms: float = 0.0
    
    # Quality
    overall_quality: float = 0.0
    
    class Config:
        arbitrary_types_allowed = True


@dataclass
class SampleDataConfig:
    """Configuration for sample data fetching."""
    
    # Sampling strategy
    max_endpoints_to_sample: int = 5
    samples_per_endpoint: int = 3
    timeout_per_request_s: float = 10.0
    max_concurrent_requests: int = 3
    
    # Endpoint selection
    prefer_list_endpoints: bool = True
    prefer_search_endpoints: bool = True
    skip_mutation_endpoints: bool = True
    
    # Data quality
    min_response_size_bytes: int = 100
    max_response_size_bytes: int = 10 * 1024 * 1024  # 10MB
    
    # Error handling
    max_retries_per_endpoint: int = 2
    continue_on_error: bool = True


# ============================================================================
# SAMPLE DATA FETCHER (Production-Grade)
# ============================================================================

class SampleDataFetcher:
    """
    Professional-grade sample data fetcher.
    
    Intelligently samples API endpoints to gather real-world data
    for enriching ontology generation with field patterns and value examples.
    
    Features:
    - Smart endpoint selection (prioritizes GET list/search endpoints)
    - Concurrent fetching with rate limiting
    - Comprehensive error handling
    - Data quality validation
    - Field pattern extraction
    
    Production-ready with extensive logging and metrics.
    """
    
    def __init__(self, config: Optional[SampleDataConfig] = None, auth_headers: Optional[Dict[str, str]] = None):
        """
        Initialize sample data fetcher.
        
        Args:
            config: Sample data configuration
            auth_headers: Optional authentication headers (FlexiNexus Enterprise)
        """
        self.config = config or SampleDataConfig()
        self.auth_headers = auth_headers or {}
        
        # HTTP client
        self._client: Optional[httpx.AsyncClient] = None
        
        # Statistics
        self._total_fetches = 0
        self._successful_fetches = 0
        
        if auth_headers:
            logger.info(f"🔐 SampleDataFetcher initialized with authentication ({len(auth_headers)} headers)")
        else:
            logger.info("SampleDataFetcher initialized")
    
    async def __aenter__(self):
        """Async context manager entry."""
        # 🌍 UNIVERSAL: Merge auth headers with default headers
        headers = {
            "User-Agent": "GiftGenie-SampleDataFetcher/1.0",
            **self.auth_headers  # FlexiNexus Enterprise: Auth support!
        }
        
        self._client = httpx.AsyncClient(
            timeout=self.config.timeout_per_request_s,
            follow_redirects=True,
            headers=headers
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self._client:
            await self._client.aclose()
    
    async def fetch_sample_data(
        self,
        api_url: str,
        discovery_result: Optional[DiscoveryResult] = None,
        inferred_schema: Optional[InferredSchema] = None
    ) -> SampleDataResult:
        """
        Fetch sample data from API endpoints.
        
        Args:
            api_url: Base API URL
            discovery_result: Discovery result with endpoints
            inferred_schema: Inferred schema for guidance
        
        Returns:
            SampleDataResult with fetched samples
        """
        import time
        start_time = time.perf_counter()
        
        logger.info(f"🔍 Starting sample data fetching for: {api_url}")
        
        result = SampleDataResult(api_url=api_url)
        
        # Select endpoints to sample
        endpoints_to_sample = self._select_endpoints(
            discovery_result,
            inferred_schema
        )
        
        result.total_endpoints_attempted = len(endpoints_to_sample)
        
        if not endpoints_to_sample:
            logger.warning("No suitable endpoints found for sampling")
            return result
        
        logger.info(f"Selected {len(endpoints_to_sample)} endpoints for sampling")
        
        # Fetch samples concurrently
        async with self:
            tasks = [
                self._fetch_endpoint_samples(api_url, endpoint)
                for endpoint in endpoints_to_sample[:self.config.max_endpoints_to_sample]
            ]
            
            # Use semaphore for rate limiting
            semaphore = asyncio.Semaphore(self.config.max_concurrent_requests)
            
            async def bounded_task(task):
                async with semaphore:
                    return await task
            
            endpoint_results = await asyncio.gather(
                *[bounded_task(task) for task in tasks],
                return_exceptions=True
            )
        
        # Process results
        for endpoint_result in endpoint_results:
            if isinstance(endpoint_result, Exception):
                logger.warning(f"Endpoint sampling failed: {endpoint_result}")
                continue
            
            if endpoint_result.success:
                result.successful_endpoints += 1
                result.total_samples_fetched += endpoint_result.sample_count
                result.unique_fields_discovered.update(endpoint_result.detected_fields)
            
            result.endpoint_samples.append(endpoint_result)
        
        # Calculate metrics
        result.total_duration_ms = (time.perf_counter() - start_time) * 1000
        result.overall_quality = self._calculate_quality(result)
        
        logger.info(
            f"✅ Sample data fetching complete: "
            f"{result.successful_endpoints}/{result.total_endpoints_attempted} endpoints, "
            f"{result.total_samples_fetched} samples, "
            f"{len(result.unique_fields_discovered)} unique fields, "
            f"{result.total_duration_ms:.0f}ms"
        )
        
        return result
    
    def _select_endpoints(
        self,
        discovery_result: Optional[DiscoveryResult],
        inferred_schema: Optional[InferredSchema]
    ) -> List[DiscoveredEndpoint]:
        """
        Select best endpoints for sampling.
        
        Prioritizes:
        1. GET endpoints (read-only)
        2. List/search endpoints
        3. Endpoints with query parameters
        4. Endpoints returning collections
        """
        if not discovery_result:
            logger.warning("No discovery result provided")
            return []
        
        endpoints = []
        
        for endpoint_data in discovery_result.endpoints:
            # Convert dict to DiscoveredEndpoint if needed
            if isinstance(endpoint_data, dict):
                endpoint = DiscoveredEndpoint(
                    url=endpoint_data.get("url", endpoint_data.get("path", "")),
                    method=endpoint_data.get("method", "GET"),
                    parameters=endpoint_data.get("parameters", [])
                )
            else:
                endpoint = endpoint_data
            
            # Skip non-GET if configured
            if self.config.skip_mutation_endpoints and endpoint.method != "GET":
                continue
            
            # Calculate endpoint score
            score = 0
            path_lower = endpoint.url.lower()
            
            # Prefer GET
            if endpoint.method == "GET":
                score += 10
            
            # Prefer list/search/collection endpoints
            if any(keyword in path_lower for keyword in ["list", "search", "all", "collection"]):
                score += 5
            
            # Prefer endpoints with parameters (more flexible)
            if hasattr(endpoint, 'parameters') and endpoint.parameters:
                score += 3
            
            # Avoid detail/single item endpoints (usually need IDs)
            if any(keyword in path_lower for keyword in ["{id}", "detail", "/id/"]):
                score -= 5
            
            endpoints.append((score, endpoint))
        
        # Sort by score (descending)
        endpoints.sort(key=lambda x: x[0], reverse=True)
        
        selected = [endpoint for score, endpoint in endpoints if score > 0]
        
        logger.debug(f"Selected {len(selected)} endpoints (from {len(endpoints)} total)")
        
        return selected
    
    async def _fetch_endpoint_samples(
        self,
        api_url: str,
        endpoint: DiscoveredEndpoint
    ) -> EndpointSampleData:
        """
        Fetch sample data from a single endpoint.
        
        Args:
            api_url: Base API URL
            endpoint: Endpoint to sample
        
        Returns:
            EndpointSampleData with samples
        """
        import time
        start_time = time.perf_counter()
        
        result = EndpointSampleData(
            endpoint_path=endpoint.url,
            method=endpoint.method
        )
        
        # Construct full URL
        full_url = urljoin(api_url, endpoint.url.lstrip('/'))
        
        logger.debug(f"Fetching samples from: {endpoint.method} {full_url}")
        
        try:
            # Attempt to fetch samples
            for attempt in range(self.config.samples_per_endpoint):
                try:
                    response = await self._client.request(
                        method=endpoint.method,
                        url=full_url,
                        params=self._build_sample_params(endpoint, attempt)
                    )
                    
                    if response.status_code == 200:
                        # Parse response
                        data = response.json()
                        
                        # Extract samples
                        samples = self._extract_samples(data)
                        result.samples.extend(samples[:5])  # Max 5 per attempt
                        
                        # Analyze fields
                        for sample in samples:
                            if isinstance(sample, dict):
                                result.detected_fields.update(sample.keys())
                                
                                # Detect field types
                                for key, value in sample.items():
                                    if key not in result.field_types:
                                        result.field_types[key] = type(value).__name__
                        
                        if len(result.samples) >= 3:
                            break  # Got enough samples
                    
                    else:
                        logger.debug(f"Non-200 response: {response.status_code}")
                
                except httpx.HTTPStatusError as e:
                    logger.debug(f"HTTP error on attempt {attempt + 1}: {e}")
                    if attempt >= self.config.max_retries_per_endpoint:
                        raise
                
                except Exception as e:
                    logger.debug(f"Error on attempt {attempt + 1}: {e}")
                    if attempt >= self.config.max_retries_per_endpoint:
                        raise
            
            # Mark success if we got any samples
            if result.samples:
                result.success = True
                result.sample_count = len(result.samples)
            
        except Exception as e:
            result.error = str(e)
            logger.debug(f"Failed to fetch samples from {full_url}: {e}")
        
        finally:
            result.response_time_ms = (time.perf_counter() - start_time) * 1000
        
        return result
    
    def _build_sample_params(
        self,
        endpoint: DiscoveredEndpoint,
        attempt: int
    ) -> Dict[str, Any]:
        """Build query parameters for sampling."""
        params = {}
        
        # Add common pagination params
        if attempt == 0:
            # First attempt: default
            params = {"limit": 10, "offset": 0}
        elif attempt == 1:
            # Second attempt: different offset
            params = {"limit": 10, "offset": 10}
        else:
            # Third attempt: page-based
            params = {"page": 1, "per_page": 10}
        
        return params
    
    def _extract_samples(self, data: Any) -> List[Dict[str, Any]]:
        """Extract sample dictionaries from API response."""
        samples = []
        
        if isinstance(data, dict):
            # Check for common collection keys
            for key in ["items", "data", "results", "products", "records"]:
                if key in data and isinstance(data[key], list):
                    samples.extend([item for item in data[key] if isinstance(item, dict)])
                    break
            
            # If no collection found, treat the dict itself as a sample
            if not samples and data:
                samples.append(data)
        
        elif isinstance(data, list):
            # Direct list of items
            samples.extend([item for item in data if isinstance(item, dict)])
        
        return samples
    
    def _calculate_quality(self, result: SampleDataResult) -> float:
        """Calculate overall sample data quality score (0-1)."""
        if result.total_endpoints_attempted == 0:
            return 0.0
        
        # Factor 1: Endpoint success rate (40%)
        success_rate = result.successful_endpoints / result.total_endpoints_attempted
        
        # Factor 2: Sample count (30%)
        sample_score = min(result.total_samples_fetched / 20.0, 1.0)  # Target: 20+ samples
        
        # Factor 3: Field coverage (30%)
        field_score = min(len(result.unique_fields_discovered) / 20.0, 1.0)  # Target: 20+ fields
        
        quality = (
            success_rate * 0.4 +
            sample_score * 0.3 +
            field_score * 0.3
        )
        
        return min(quality, 1.0)


# ============================================================================
# SINGLETON & CONVENIENCE
# ============================================================================

_fetcher_instance: Optional[SampleDataFetcher] = None


def get_sample_data_fetcher(
    config: Optional[SampleDataConfig] = None
) -> SampleDataFetcher:
    """Get or create singleton fetcher instance."""
    global _fetcher_instance
    
    if _fetcher_instance is None:
        _fetcher_instance = SampleDataFetcher(config)
    
    return _fetcher_instance


__all__ = [
    "SampleDataFetcher",
    "SampleDataConfig",
    "SampleDataResult",
    "EndpointSampleData",
    "get_sample_data_fetcher",
]

