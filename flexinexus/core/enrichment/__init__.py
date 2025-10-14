"""
Sample Data Enrichment - Professional-grade data sampling for ontology generation.

This module provides intelligent sample data fetching from discovered APIs
to enrich ontology generation with real-world data patterns.

Features:
- Intelligent endpoint selection
- Adaptive sampling strategies
- Data quality validation
- Error resilience
- Performance optimization

Production-ready implementation for PHASE 3.
"""

from .sample_data_fetcher import (
    SampleDataFetcher,
    SampleDataConfig,
    SampleDataResult,
    EndpointSampleData,
    get_sample_data_fetcher,
)

__all__ = [
    "SampleDataFetcher",
    "SampleDataConfig",
    "SampleDataResult",
    "EndpointSampleData",
    "get_sample_data_fetcher",
]

