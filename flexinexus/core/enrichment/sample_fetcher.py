"""
Sample Data Fetcher - Production-ready sample collection.

Collects 10-50 samples per resource from real APIs for:
- Empirical type validation
- Value-based inference
- Statistical analysis
- Schema validation

Features:
- Rate limit awareness
- Pagination support
- Error resilience
- Statistical validation
- Progress tracking

Target: 10-50 samples per resource in <10s with >90% success rate.
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Callable
from enum import Enum

import httpx
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class SampleQuality(str, Enum):
    """Quality level of collected samples."""
    EXCELLENT = "excellent"  # 40+ samples, diverse
    GOOD = "good"  # 20-39 samples, some diversity
    FAIR = "fair"  # 10-19 samples, limited diversity
    POOR = "poor"  # <10 samples or low diversity
    FAILED = "failed"  # Collection failed


@dataclass
class SampleStats:
    """Statistical information about collected samples."""
    total_samples: int = 0
    unique_values: Dict[str, int] = field(default_factory=dict)  # field -> unique count
    null_counts: Dict[str, int] = field(default_factory=dict)  # field -> null count
    type_consistency: Dict[str, float] = field(default_factory=dict)  # field -> consistency score
    value_ranges: Dict[str, Dict[str, Any]] = field(default_factory=dict)  # field -> {min, max}
    common_patterns: Dict[str, List[str]] = field(default_factory=dict)  # field -> pattern list

    def calculate_diversity_score(self) -> float:
        """Calculate overall diversity score (0-1)."""
        if self.total_samples == 0:
            return 0.0

        # Average uniqueness ratio across fields
        if not self.unique_values:
            return 0.0

        uniqueness_scores = []
        for field, unique_count in self.unique_values.items():
            if field in self.null_counts:
                non_null = self.total_samples - self.null_counts[field]
                if non_null > 0:
                    uniqueness = unique_count / non_null
                    uniqueness_scores.append(min(uniqueness, 1.0))

        if not uniqueness_scores:
            return 0.0

        return sum(uniqueness_scores) / len(uniqueness_scores)


class SampleCollectionResult(BaseModel):
    """Result of sample data collection."""
    resource_name: str
    endpoint_url: str
    samples: List[Dict[str, Any]] = Field(default_factory=list)
    sample_count: int = 0
    collection_time_ms: float = 0.0
    quality: SampleQuality = SampleQuality.FAILED
    diversity_score: float = 0.0
    stats: Optional[Dict[str, Any]] = None
    errors: List[str] = Field(default_factory=list)
    pagination_used: bool = False
    rate_limited: bool = False
    collected_at: datetime = Field(default_factory=datetime.utcnow)


@dataclass
class SampleDataFetcher:
    """
    Production-ready sample data fetcher.

    Collects representative samples from API endpoints with:
    - Smart pagination
    - Rate limit awareness
    - Statistical validation
    - Error resilience
    """

    target_samples: int = 30  # Target number of samples
    max_samples: int = 50  # Maximum to collect
    min_samples: int = 10  # Minimum for valid collection
    timeout: float = 10.0  # Request timeout
    max_retries: int = 2  # Retry attempts
    rate_limit_delay: float = 0.5  # Delay between requests
    enable_pagination: bool = True  # Use pagination if available
    max_pages: int = 5  # Maximum pages to fetch

    # Statistics
    _total_collections: int = 0
    _successful_collections: int = 0
    _total_samples_collected: int = 0

    async def fetch_samples(
        self,
        endpoint_url: str,
        resource_name: str,
        auth_headers: Optional[Dict[str, str]] = None,
        pagination_param: Optional[str] = "page",  # page, offset, cursor
        limit_param: Optional[str] = "limit",  # limit, per_page, page_size
        response_extractor: Optional[Callable] = None  # Custom extractor for nested data
    ) -> SampleCollectionResult:
        """
        Fetch sample data from an API endpoint.

        Args:
            endpoint_url: Full URL of the endpoint
            resource_name: Name of the resource (e.g., "products", "users")
            auth_headers: Optional authentication headers
            pagination_param: Name of pagination parameter
            limit_param: Name of limit parameter
            response_extractor: Function to extract items from response

        Returns:
            SampleCollectionResult with collected samples and statistics
        """
        start_time = time.perf_counter()

        logger.info(f"🔍 Fetching samples from {resource_name} at {endpoint_url}")

        result = SampleCollectionResult(
            resource_name=resource_name,
            endpoint_url=endpoint_url
        )

        # Build headers
        headers = {"User-Agent": "FlexiNexus/2.0-Fetcher"}
        if auth_headers:
            headers.update(auth_headers)

        samples_collected = []
        page = 1
        consecutive_errors = 0

        async with httpx.AsyncClient(
            timeout=self.timeout,
            headers=headers,
            follow_redirects=True
        ) as client:

            while len(samples_collected) < self.max_samples and page <= self.max_pages:
                try:
                    # Build URL with pagination
                    params = {}
                    if self.enable_pagination and page > 1:
                        params[pagination_param] = page
                        result.pagination_used = True

                    # Add limit parameter
                    params[limit_param] = min(
                        self.target_samples,
                        self.max_samples - len(samples_collected)
                    )

                    # Make request
                    logger.debug(f"Fetching {resource_name} page {page}...")
                    response = await client.get(
                        endpoint_url,
                        params=params
                    )

                    # Check rate limiting
                    if response.status_code == 429:
                        result.rate_limited = True
                        logger.warning(f"Rate limited on {resource_name}, waiting...")
                        await asyncio.sleep(self.rate_limit_delay * 5)  # Longer wait
                        consecutive_errors += 1
                        if consecutive_errors >= self.max_retries:
                            break
                        continue

                    # Check success
                    if response.status_code != 200:
                        error_msg = f"HTTP {response.status_code}"
                        result.errors.append(error_msg)
                        consecutive_errors += 1
                        if consecutive_errors >= self.max_retries:
                            break
                        continue

                    # Parse response
                    data = response.json()

                    # Extract items (with custom extractor if provided)
                    items = []
                    if response_extractor:
                        items = response_extractor(data)
                    else:
                        # Try common patterns
                        items = self._extract_items_from_response(data, resource_name)

                    if not items:
                        logger.warning(f"No items extracted from {resource_name} page {page}")
                        break  # No more data

                    # Add to samples
                    samples_collected.extend(items)
                    consecutive_errors = 0  # Reset error counter

                    logger.debug(f"Collected {len(items)} samples from page {page}")

                    # Check if we have enough
                    if len(samples_collected) >= self.target_samples:
                        break

                    # Rate limit delay
                    await asyncio.sleep(self.rate_limit_delay)
                    page += 1

                except httpx.HTTPError as e:
                    error_msg = f"HTTP error: {e}"
                    result.errors.append(error_msg)
                    logger.error(f"Error fetching {resource_name}: {e}")
                    consecutive_errors += 1
                    if consecutive_errors >= self.max_retries:
                        break

                except Exception as e:
                    error_msg = f"Unexpected error: {e}"
                    result.errors.append(error_msg)
                    logger.error(f"Unexpected error fetching {resource_name}: {e}")
                    consecutive_errors += 1
                    if consecutive_errors >= self.max_retries:
                        break

        # Limit to max_samples
        samples_collected = samples_collected[:self.max_samples]

        # Calculate statistics
        result.samples = samples_collected
        result.sample_count = len(samples_collected)

        if samples_collected:
            stats = self._calculate_statistics(samples_collected)
            result.stats = {
                "total_samples": stats.total_samples,
                "diversity_score": stats.calculate_diversity_score(),
                "unique_values": dict(stats.unique_values),
                "null_counts": dict(stats.null_counts),
            }
            result.diversity_score = stats.calculate_diversity_score()

        # Determine quality
        result.quality = self._determine_quality(result)

        # Calculate time
        end_time = time.perf_counter()
        result.collection_time_ms = (end_time - start_time) * 1000

        # Update stats
        self._total_collections += 1
        if result.quality != SampleQuality.FAILED:
            self._successful_collections += 1
            self._total_samples_collected += result.sample_count

        logger.info(
            f"✅ Collected {result.sample_count} samples from {resource_name} "
            f"(quality: {result.quality}, {result.collection_time_ms:.0f}ms)"
        )

        return result

    def _extract_items_from_response(
        self,
        data: Any,
        resource_name: str
    ) -> List[Dict[str, Any]]:
        """
        Extract items from response using common patterns.

        Tries various patterns:
        - Direct array: [item1, item2, ...]
        - Wrapped: {items: [...]}
        - Named: {resource_name: [...]}
        - Nested: {data: {items: [...]}}
        """
        # Pattern 1: Direct array
        if isinstance(data, list):
            return [item for item in data if isinstance(item, dict)]

        # Pattern 2: Dictionary
        if isinstance(data, dict):
            # Try common keys
            for key in [
                resource_name,  # Exact resource name
                f"{resource_name}s",  # Plural
                "items",
                "data",
                "results",
                "records",
                "list",
                "entries"
            ]:
                if key in data:
                    value = data[key]
                    if isinstance(value, list):
                        return [item for item in value if isinstance(item, dict)]
                    elif isinstance(value, dict):
                        # Nested structure
                        return self._extract_items_from_response(value, resource_name)

            # Try first list value
            for value in data.values():
                if isinstance(value, list) and value:
                    if isinstance(value[0], dict):
                        return value

        return []

    def _calculate_statistics(self, samples: List[Dict[str, Any]]) -> SampleStats:
        """Calculate statistical information about samples."""
        stats = SampleStats(total_samples=len(samples))

        if not samples:
            return stats

        # Analyze each field
        all_fields: Set[str] = set()
        for sample in samples:
            if isinstance(sample, dict):
                all_fields.update(sample.keys())

        for field in all_fields:
            # Count unique values
            unique_values = set()
            null_count = 0
            types_seen = {}

            for sample in samples:
                if isinstance(sample, dict):
                    value = sample.get(field)

                    if value is None:
                        null_count += 1
                    else:
                        unique_values.add(str(value))  # Convert to string for hashing

                        # Track types
                        value_type = type(value).__name__
                        types_seen[value_type] = types_seen.get(value_type, 0) + 1

            stats.unique_values[field] = len(unique_values)
            stats.null_counts[field] = null_count

            # Calculate type consistency
            if types_seen:
                most_common_count = max(types_seen.values())
                total_non_null = len(samples) - null_count
                if total_non_null > 0:
                    stats.type_consistency[field] = most_common_count / total_non_null

        return stats

    def _determine_quality(self, result: SampleCollectionResult) -> SampleQuality:
        """Determine quality level of collected samples."""
        if result.sample_count == 0:
            return SampleQuality.FAILED

        if result.sample_count < self.min_samples:
            return SampleQuality.POOR

        # Check diversity
        diversity = result.diversity_score

        if result.sample_count >= 40 and diversity > 0.5:
            return SampleQuality.EXCELLENT
        elif result.sample_count >= 20 and diversity > 0.3:
            return SampleQuality.GOOD
        elif result.sample_count >= self.min_samples:
            return SampleQuality.FAIR
        else:
            return SampleQuality.POOR

    async def fetch_multiple_resources(
        self,
        endpoints: List[Dict[str, Any]],
        auth_headers: Optional[Dict[str, str]] = None
    ) -> List[SampleCollectionResult]:
        """
        Fetch samples from multiple resources in parallel.

        Args:
            endpoints: List of endpoint configs with 'url', 'resource_name'
            auth_headers: Optional auth headers

        Returns:
            List of SampleCollectionResult
        """
        logger.info(f"🔍 Fetching samples from {len(endpoints)} resources in parallel...")

        tasks = []
        for endpoint in endpoints:
            task = self.fetch_samples(
                endpoint_url=endpoint["url"],
                resource_name=endpoint.get("resource_name", "items"),
                auth_headers=auth_headers,
                pagination_param=endpoint.get("pagination_param", "page"),
                limit_param=endpoint.get("limit_param", "limit")
            )
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Filter out exceptions
        valid_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Failed to fetch {endpoints[i].get('resource_name', 'unknown')}: {result}")
                # Create failed result
                failed = SampleCollectionResult(
                    resource_name=endpoints[i].get("resource_name", "unknown"),
                    endpoint_url=endpoints[i]["url"],
                    quality=SampleQuality.FAILED,
                    errors=[str(result)]
                )
                valid_results.append(failed)
            else:
                valid_results.append(result)

        return valid_results

    def get_statistics(self) -> Dict[str, Any]:
        """Get fetcher statistics."""
        success_rate = (
            self._successful_collections / self._total_collections
            if self._total_collections > 0
            else 0.0
        )

        avg_samples = (
            self._total_samples_collected / self._successful_collections
            if self._successful_collections > 0
            else 0
        )

        return {
            "total_collections": self._total_collections,
            "successful_collections": self._successful_collections,
            "success_rate": success_rate,
            "total_samples_collected": self._total_samples_collected,
            "avg_samples_per_resource": avg_samples,
        }
