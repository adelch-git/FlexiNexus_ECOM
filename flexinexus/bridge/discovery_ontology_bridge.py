"""
Discovery-to-Ontology Bridge - Zero-Config Integration.

Converts API Discovery results + Sample Data → Universal Ontology Generator input.

Production-ready bridge that:
- Transforms discovered endpoints → "product catalog" format
- Extracts semantic information from API schemas
- Prepares samples for ML-based concept extraction
- Maps API patterns to ontology concepts

No mocks or simulations - production-grade integration.
"""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set

logger = logging.getLogger(__name__)


@dataclass
class DiscoveryContext:
    """Context from API discovery for ontology generation."""
    api_name: Optional[str] = None
    api_version: Optional[str] = None
    api_type: str = "rest"
    base_url: str = ""

    # Discovery results
    endpoints_discovered: int = 0
    auth_pattern: Optional[str] = None
    pagination_pattern: Optional[str] = None

    # Samples
    total_samples: int = 0
    resources_sampled: int = 0


@dataclass
class ProductFormatSample:
    """
    Product-like format for Universal Ontology Generator.

    Maps API concepts to e-commerce "product" structure:
    - title: Resource name or field name
    - description: Endpoint description or field type
    - categories: Resource hierarchy
    - brand: API name
    - attributes: Field properties
    """
    title: str
    description: str = ""
    categories: List[str] = field(default_factory=list)
    brand: str = ""
    vendor: str = ""
    attributes: Dict[str, Any] = field(default_factory=dict)
    # Additional metadata
    url: str = ""
    resource_type: str = ""


@dataclass
class BridgeResult:
    """Result of discovery-to-ontology bridge conversion."""
    products: List[Dict[str, Any]]  # Product-format samples
    context: DiscoveryContext
    taxonomy: Dict[str, Any]  # Extracted taxonomy from discovery

    # Metrics
    conversion_success_rate: float = 0.0
    samples_converted: int = 0
    resources_mapped: int = 0


class DiscoveryOntologyBridge:
    """
    Bridge between API Discovery (Sprint 1) and Ontology Generation (Sprint 2).

    Converts discovery results + samples into format suitable for
    UniversalOntologyGenerator, which expects "product catalog" structure.

    Key transformations:
    - API endpoints → Categories
    - Field names → Product titles
    - Sample data → Product attributes
    - Schemas → Product descriptions
    """

    def __init__(
        self,
        include_field_samples: bool = True,
        max_samples_per_resource: int = 50,
        extract_nested_objects: bool = True,
    ):
        """
        Initialize bridge with configuration.

        Args:
            include_field_samples: Include individual fields as "products"
            max_samples_per_resource: Max samples to convert per resource
            extract_nested_objects: Extract nested objects as separate concepts
        """
        self.include_field_samples = include_field_samples
        self.max_samples_per_resource = max_samples_per_resource
        self.extract_nested_objects = extract_nested_objects

        # Statistics
        self._total_conversions = 0
        self._successful_conversions = 0

    async def convert_discovery_to_products(
        self,
        discovery_result: Dict[str, Any],
        sample_results: Dict[str, List[Dict[str, Any]]],
        api_context: Optional[Dict[str, str]] = None,
    ) -> BridgeResult:
        """
        Convert discovery results + samples to product format.

        Args:
            discovery_result: Output from SimpleAPIDiscovery
                {
                    "api_name": "GitHub",
                    "api_type": "rest",
                    "endpoints": [{"url": ..., "resource_name": ...}]
                }
            sample_results: Output from SampleDataFetcher
                {
                    "repositories": [{"id": 1, "name": "repo1", ...}],
                    "users": [{"id": 1, "login": "user1", ...}]
                }
            api_context: Optional additional context (base_url, etc.)

        Returns:
            BridgeResult with product-format samples ready for ontology generation
        """
        logger.info("🌉 Starting Discovery → Ontology bridge conversion...")

        # Extract context
        context = self._extract_context(discovery_result, sample_results, api_context)

        # Build taxonomy from endpoints
        taxonomy = self._build_taxonomy_from_endpoints(
            discovery_result.get("endpoints", [])
        )

        # Convert samples to product format
        products = []
        resources_mapped = 0
        samples_converted = 0

        for resource_name, samples in sample_results.items():
            logger.info(f"Converting {len(samples)} samples for resource '{resource_name}'")

            # Limit samples per resource
            samples_to_convert = samples[:self.max_samples_per_resource]

            # Convert each sample
            resource_products = await self._convert_resource_samples(
                resource_name=resource_name,
                samples=samples_to_convert,
                api_name=context.api_name or "API",
                taxonomy=taxonomy,
            )

            products.extend(resource_products)
            resources_mapped += 1
            samples_converted += len(resource_products)

        # Calculate success rate
        total_samples = sum(len(samples) for samples in sample_results.values())
        conversion_success_rate = (
            samples_converted / total_samples if total_samples > 0 else 0.0
        )

        logger.info(
            f"✅ Bridge conversion complete: {samples_converted} products from "
            f"{resources_mapped} resources (success rate: {conversion_success_rate:.1%})"
        )

        # Update statistics
        self._total_conversions += 1
        if conversion_success_rate >= 0.8:
            self._successful_conversions += 1

        return BridgeResult(
            products=[p.__dict__ if hasattr(p, '__dict__') else p for p in products],
            context=context,
            taxonomy=taxonomy,
            conversion_success_rate=conversion_success_rate,
            samples_converted=samples_converted,
            resources_mapped=resources_mapped,
        )

    def _extract_context(
        self,
        discovery_result: Dict[str, Any],
        sample_results: Dict[str, List[Dict[str, Any]]],
        api_context: Optional[Dict[str, str]],
    ) -> DiscoveryContext:
        """Extract discovery context for ontology generation."""
        context = DiscoveryContext()

        # From discovery result
        context.api_name = discovery_result.get("api_name", "Unknown API")
        context.api_version = discovery_result.get("api_version")
        context.api_type = discovery_result.get("api_type", "rest")
        context.endpoints_discovered = len(discovery_result.get("endpoints", []))

        # From API context
        if api_context:
            context.base_url = api_context.get("base_url", "")
            context.auth_pattern = api_context.get("auth_pattern")
            context.pagination_pattern = api_context.get("pagination_pattern")

        # From samples
        context.total_samples = sum(len(samples) for samples in sample_results.values())
        context.resources_sampled = len(sample_results)

        return context

    def _build_taxonomy_from_endpoints(
        self,
        endpoints: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Build taxonomy structure from discovered endpoints.

        Endpoints are treated as "categories" in the product catalog.
        """
        categories = []

        for idx, endpoint in enumerate(endpoints):
            resource_name = endpoint.get("resource_name", f"resource_{idx}")
            url = endpoint.get("url", "")
            method = endpoint.get("method", "GET")

            # Extract category hierarchy from URL path
            # e.g., /api/v1/repos/issues → ["api", "repos", "issues"]
            path_parts = [
                part for part in url.split("/")
                if part and not part.startswith("{") and not part.startswith(":")
            ]

            # Clean up common API path patterns
            path_parts = [
                part for part in path_parts
                if part not in ["api", "v1", "v2", "v3", "rest", "graphql"]
            ]

            category = {
                "categoryId": str(idx),
                "categoryName": resource_name,
                "title": resource_name.replace("_", " ").title(),
                "name": resource_name,
                "path": path_parts,
                "url": url,
                "method": method,
            }

            categories.append(category)

        return {
            "categories": categories,
            "total_categories": len(categories),
        }

    async def _convert_resource_samples(
        self,
        resource_name: str,
        samples: List[Dict[str, Any]],
        api_name: str,
        taxonomy: Dict[str, Any],
    ) -> List[ProductFormatSample]:
        """
        Convert samples from a single resource to product format.

        Each sample can generate multiple "products":
        1. Resource-level product (represents the resource itself)
        2. Field-level products (if include_field_samples=True)
        3. Nested object products (if extract_nested_objects=True)
        """
        products = []

        if not samples:
            return products

        # Get field names from first sample
        first_sample = samples[0]
        all_fields = set()
        for sample in samples:
            if isinstance(sample, dict):
                all_fields.update(sample.keys())

        # 1. Create resource-level product
        resource_product = self._create_resource_product(
            resource_name=resource_name,
            samples=samples,
            api_name=api_name,
            all_fields=list(all_fields),
        )
        products.append(resource_product)

        # 2. Create field-level products (optional)
        if self.include_field_samples:
            field_products = self._create_field_products(
                resource_name=resource_name,
                samples=samples,
                api_name=api_name,
                all_fields=list(all_fields),
            )
            products.extend(field_products)

        # 3. Extract nested objects (optional)
        if self.extract_nested_objects:
            nested_products = await self._extract_nested_products(
                resource_name=resource_name,
                samples=samples,
                api_name=api_name,
            )
            products.extend(nested_products)

        return products

    def _create_resource_product(
        self,
        resource_name: str,
        samples: List[Dict[str, Any]],
        api_name: str,
        all_fields: List[str],
    ) -> ProductFormatSample:
        """Create a product representing the entire resource."""

        # Generate title from resource name
        title = resource_name.replace("_", " ").replace("-", " ").title()

        # Generate description from field analysis
        field_types = self._analyze_field_types(samples, all_fields)
        description = f"{api_name} {resource_name}: {len(all_fields)} fields"

        # Categories: resource type hierarchy
        categories = [
            api_name.lower(),
            resource_name.lower(),
        ]

        # Attributes: field metadata
        attributes = {
            "field_count": len(all_fields),
            "field_names": all_fields[:10],  # Top 10 fields
            "field_types": field_types,
            "sample_count": len(samples),
        }

        return ProductFormatSample(
            title=title,
            description=description,
            categories=categories,
            brand=api_name,
            vendor=api_name,
            attributes=attributes,
            resource_type="resource",
        )

    def _create_field_products(
        self,
        resource_name: str,
        samples: List[Dict[str, Any]],
        api_name: str,
        all_fields: List[str],
    ) -> List[ProductFormatSample]:
        """Create products for individual fields (for fine-grained concepts)."""
        products = []

        for field_name in all_fields:
            # Extract values for this field across samples
            field_values = []
            for sample in samples:
                if isinstance(sample, dict) and field_name in sample:
                    value = sample[field_name]
                    if value is not None:
                        field_values.append(value)

            if not field_values:
                continue

            # Analyze field
            field_type = self._infer_field_type(field_values)
            unique_values = len(set(str(v) for v in field_values[:50]))

            # Generate product
            title = f"{resource_name} {field_name}".replace("_", " ").title()
            description = (
                f"Field '{field_name}' in {resource_name}: "
                f"type={field_type}, {unique_values} unique values"
            )

            categories = [
                api_name.lower(),
                resource_name.lower(),
                "field",
            ]

            attributes = {
                "field_name": field_name,
                "field_type": field_type,
                "unique_values_count": unique_values,
                "sample_values": [str(v) for v in field_values[:5]],
            }

            product = ProductFormatSample(
                title=title,
                description=description,
                categories=categories,
                brand=api_name,
                vendor=api_name,
                attributes=attributes,
                resource_type="field",
            )

            products.append(product)

        return products

    async def _extract_nested_products(
        self,
        resource_name: str,
        samples: List[Dict[str, Any]],
        api_name: str,
    ) -> List[ProductFormatSample]:
        """Extract nested objects as separate products."""
        products = []

        for sample in samples[:10]:  # Analyze first 10 samples for nested objects
            if not isinstance(sample, dict):
                continue

            for key, value in sample.items():
                # Check if value is a nested object or array
                if isinstance(value, dict) and len(value) > 0:
                    # Nested object
                    nested_product = self._create_nested_object_product(
                        parent_resource=resource_name,
                        field_name=key,
                        nested_obj=value,
                        api_name=api_name,
                    )
                    products.append(nested_product)

                elif isinstance(value, list) and len(value) > 0:
                    # Array - check if contains objects
                    if isinstance(value[0], dict):
                        nested_product = self._create_nested_array_product(
                            parent_resource=resource_name,
                            field_name=key,
                            nested_array=value,
                            api_name=api_name,
                        )
                        products.append(nested_product)

        # Remove duplicates
        unique_products = []
        seen_titles = set()
        for product in products:
            if product.title not in seen_titles:
                unique_products.append(product)
                seen_titles.add(product.title)

        return unique_products

    def _create_nested_object_product(
        self,
        parent_resource: str,
        field_name: str,
        nested_obj: Dict[str, Any],
        api_name: str,
    ) -> ProductFormatSample:
        """Create product for a nested object."""
        title = f"{parent_resource} {field_name}".replace("_", " ").title()
        nested_fields = list(nested_obj.keys())

        description = (
            f"Nested object '{field_name}' in {parent_resource}: "
            f"{len(nested_fields)} fields"
        )

        categories = [
            api_name.lower(),
            parent_resource.lower(),
            "nested_object",
        ]

        attributes = {
            "parent_resource": parent_resource,
            "field_name": field_name,
            "nested_fields": nested_fields,
        }

        return ProductFormatSample(
            title=title,
            description=description,
            categories=categories,
            brand=api_name,
            vendor=api_name,
            attributes=attributes,
            resource_type="nested_object",
        )

    def _create_nested_array_product(
        self,
        parent_resource: str,
        field_name: str,
        nested_array: List[Dict[str, Any]],
        api_name: str,
    ) -> ProductFormatSample:
        """Create product for a nested array of objects."""
        title = f"{parent_resource} {field_name} Items".replace("_", " ").title()

        # Analyze array items
        all_fields = set()
        for item in nested_array[:5]:
            if isinstance(item, dict):
                all_fields.update(item.keys())

        description = (
            f"Array '{field_name}' in {parent_resource}: "
            f"{len(nested_array)} items, {len(all_fields)} fields per item"
        )

        categories = [
            api_name.lower(),
            parent_resource.lower(),
            "nested_array",
        ]

        attributes = {
            "parent_resource": parent_resource,
            "field_name": field_name,
            "array_length": len(nested_array),
            "item_fields": list(all_fields),
        }

        return ProductFormatSample(
            title=title,
            description=description,
            categories=categories,
            brand=api_name,
            vendor=api_name,
            attributes=attributes,
            resource_type="nested_array",
        )

    def _analyze_field_types(
        self,
        samples: List[Dict[str, Any]],
        fields: List[str],
    ) -> Dict[str, str]:
        """Analyze types of fields across samples."""
        field_types = {}

        for field_name in fields:
            # Collect types
            types_seen = set()
            for sample in samples[:20]:  # Analyze first 20 samples
                if isinstance(sample, dict) and field_name in sample:
                    value = sample[field_name]
                    if value is not None:
                        types_seen.add(type(value).__name__)

            # Determine primary type
            if types_seen:
                if len(types_seen) == 1:
                    field_types[field_name] = list(types_seen)[0]
                else:
                    field_types[field_name] = "mixed"
            else:
                field_types[field_name] = "unknown"

        return field_types

    def _infer_field_type(self, values: List[Any]) -> str:
        """Infer type of a field from its values."""
        if not values:
            return "unknown"

        # Get types
        types_seen = {type(v).__name__ for v in values if v is not None}

        if not types_seen:
            return "null"

        if len(types_seen) == 1:
            return list(types_seen)[0]

        # Multiple types
        if "str" in types_seen and "int" in types_seen:
            return "str"  # Probably strings

        return "mixed"

    def get_stats(self) -> Dict[str, Any]:
        """Get bridge conversion statistics."""
        return {
            "total_conversions": self._total_conversions,
            "successful_conversions": self._successful_conversions,
            "success_rate": (
                self._successful_conversions / self._total_conversions
                if self._total_conversions > 0
                else 0.0
            ),
        }


__all__ = [
    "DiscoveryOntologyBridge",
    "DiscoveryContext",
    "ProductFormatSample",
    "BridgeResult",
]
