"""
Types for Hybrid Ontology Engine.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, ConfigDict


class OntologyMode(str, Enum):
    """Ontology generation mode."""
    
    STATIC = "static"  # Pre-generated, high performance
    DYNAMIC = "dynamic"  # On-the-fly, high adaptability
    HYBRID = "hybrid"  # Intelligent routing


class ConceptSource(str, Enum):
    """Source of concept generation."""
    
    STATIC_FILE = "static_file"
    DYNAMIC_LLM = "dynamic_llm"
    DYNAMIC_ML = "dynamic_ml"
    CACHED = "cached"
    PROMOTED = "promoted"  # From feedback loop


@dataclass
class Concept:
    """
    Ontology concept.
    
    Represents a semantic concept in the domain with associated
    keywords, filters, and confidence.
    """
    
    name: str
    keywords: List[str]
    confidence: float  # 0.0-1.0
    
    # Optional metadata
    synonyms: List[str] = field(default_factory=list)
    exclusions: List[str] = field(default_factory=list)
    category_mappings: Dict[str, List[str]] = field(default_factory=dict)  # platform -> [category_ids]
    
    # Source tracking
    source: ConceptSource = ConceptSource.STATIC_FILE
    generation_timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Quality metrics
    usage_count: int = 0
    success_rate: float = 0.0
    
    # Relationships
    related_concepts: List[str] = field(default_factory=list)
    parent_concepts: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "keywords": self.keywords,
            "confidence": self.confidence,
            "synonyms": self.synonyms,
            "exclusions": self.exclusions,
            "category_mappings": self.category_mappings,
            "source": self.source.value,
            "generation_timestamp": self.generation_timestamp.isoformat(),
            "usage_count": self.usage_count,
            "success_rate": self.success_rate,
            "related_concepts": self.related_concepts,
            "parent_concepts": self.parent_concepts,
        }


class OntologyResult(BaseModel):
    """Result of ontology generation/retrieval."""
    
    model_config = ConfigDict(frozen=False)
    
    # Concepts
    concepts: List[Dict[str, Any]] = Field(..., description="Generated concepts")
    
    # Metadata
    mode_used: OntologyMode = Field(..., description="Mode used for generation")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Overall confidence")
    generation_time_ms: float = Field(..., ge=0, description="Generation time")
    
    # Source tracking
    source: str = Field(..., description="Source of ontology")
    cached: bool = Field(False, description="Whether result was cached")
    
    # Context
    domain: str = Field(..., description="Domain for this ontology")
    query_context: Optional[str] = Field(None, description="Query that triggered generation")
    
    # Quality
    concept_count: int = Field(..., ge=0, description="Number of concepts")
    avg_concept_confidence: float = Field(..., ge=0.0, le=1.0, description="Average concept confidence")
    
    # Timestamp
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class OntologyGenerationContext:
    """Context for ontology generation."""
    
    query: str
    domain: str
    platform: Optional[str] = None
    user_context: Optional[Dict[str, Any]] = None
    
    # Constraints
    max_concepts: int = 10
    min_confidence: float = 0.6
    
    # Preferences
    prefer_static: bool = False
    force_dynamic: bool = False
    
    # Cache control
    use_cache: bool = True
    cache_ttl_seconds: int = 3600


__all__ = [
    "OntologyMode",
    "ConceptSource",
    "Concept",
    "OntologyResult",
    "OntologyGenerationContext",
]

