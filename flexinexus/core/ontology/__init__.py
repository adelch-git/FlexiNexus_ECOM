"""
Hybrid Ontology Engine - Revolutionary triple-mode ontology system.

This module contains the hybrid ontology engine that supports:
- Static mode: Pre-generated batch ontology (high performance)
- Dynamic mode: On-the-fly generation (<200ms, high adaptability)
- Hybrid mode: Intelligent routing based on confidence (best of both)

NEW: Schema-to-Ontology Generator - The missing link!
- Automatically generates complete ontologies from API schemas
- Enables true zero-config API integration
"""

from .hybrid_engine import (
    HybridOntologyEngine,
    OntologyMode,
    OntologyResult,
)
from .static_generator import StaticOntologyGenerator
from .dynamic_generator import DynamicOntologyGenerator
from .confidence_router import ConfidenceRouter
from .schema_to_onto import (
    SchemaToOntologyGenerator,
    UniversalSchemaToOntologyGenerator,
    GeneratedOntology,
    ConceptDefinition,
    CategoryMapping,
    OntologyYAMLOutput,
    GenerationConfig as SchemaToOntoConfig,
    generate_ontology_from_schema,
)

# NOTE: DomainGuidedAnalyzer not imported here to avoid circular import
# Import directly from .domain_guided_analyzer when needed

__all__ = [
    # Hybrid ontology system
    "HybridOntologyEngine",
    "OntologyMode",
    "OntologyResult",
    "StaticOntologyGenerator",
    "DynamicOntologyGenerator",
    "ConfidenceRouter",
    # Schema-to-Ontology generation (UNIVERSAL - Core + Packs)
    "SchemaToOntologyGenerator",
    "UniversalSchemaToOntologyGenerator",
    "GeneratedOntology",
    "ConceptDefinition",
    "CategoryMapping",
    "OntologyYAMLOutput",
    "SchemaToOntoConfig",
    "generate_ontology_from_schema",
]

