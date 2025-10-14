"""
Ontology Management - Production-grade ontology lifecycle management.

This module provides version control, hot-reload, and quality tracking for ontologies.
"""

from .manager import (
    OntologyManager,
    OntologyVersion,
    QualityMetrics,
    GenerationMethod,
    PromotionStrategy,
    get_ontology_manager,
    reset_ontology_manager,
)

__all__ = [
    "OntologyManager",
    "OntologyVersion",
    "QualityMetrics",
    "GenerationMethod",
    "PromotionStrategy",
    "get_ontology_manager",
    "reset_ontology_manager",
]
