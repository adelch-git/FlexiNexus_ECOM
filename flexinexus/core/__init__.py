"""
FlexiNexus Core - Universal components for all domains.

Core provides domain-agnostic functionality:
- Universal Decision Engine (works with ANY domain)
- API Discovery (REST, GraphQL, DB, CSV)
- Schema Analysis & Inference
- Ontology Management (static + dynamic + neural)
- Adapter Generation & Registry
- Consensus Engine (deterministic + NON + LLM)
- Validation Framework
- Transform System
- Security & Rate Limiting
- Observability (OpenTelemetry, Prometheus)

The core is designed to be extended by domain-specific packs.
"""

# Import types first (no dependencies)
from .types import (
    UniversalQuery,
    UniversalResponse,
    DomainType,
    DomainContext,
    ConfidenceLevel,
    DataSourceAdapter,
    RankedResult,
    ExplanationNode,
)

# Import engine with lazy loading to avoid circular dependencies
def get_universal_engine():
    """Lazy load UniversalDecisionEngine to avoid circular imports."""
    from .universal_engine import UniversalDecisionEngine
    return UniversalDecisionEngine

__all__ = [
    "get_universal_engine",
    "UniversalQuery",
    "UniversalResponse",
    "DomainType",
    "DomainContext",
    "ConfidenceLevel",
    "DataSourceAdapter",
    "RankedResult",
    "ExplanationNode",
]
