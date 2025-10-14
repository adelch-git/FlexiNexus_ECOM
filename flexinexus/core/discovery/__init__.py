"""
API Discovery Package - Zero-Config API Integration.

This package provides automatic API discovery, schema extraction,
and metadata analysis for seamless integration of any REST/GraphQL API.

Production-ready components:
- APIDiscoveryEngine: Automatic API endpoint discovery
- EnhancedSchemaAnalyzer: Deep schema analysis and pattern detection
- No mocks, no simulations - pure production code
"""

from .api_discovery import APIDiscoveryEngine, DiscoveryResult
from .schema_analyzer import (
    EnhancedSchemaAnalyzer,
    EnhancedSchemaAnalysis,
    AuthPattern,
    PaginationPattern,
    get_schema_analyzer,
)

__all__ = [
    "APIDiscoveryEngine",
    "DiscoveryResult",
    "EnhancedSchemaAnalyzer",
    "EnhancedSchemaAnalysis",
    "AuthPattern",
    "PaginationPattern",
    "get_schema_analyzer",
]

