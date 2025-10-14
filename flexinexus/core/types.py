"""
Core types for Universal Decision Engine.

Production-ready type definitions following state-of-the-art practices.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Protocol
from pydantic import BaseModel, Field, ConfigDict


class DomainType(str, Enum):
    """Supported domain types."""
    
    ECOMMERCE = "ecommerce"
    PUBLIC_PROCUREMENT = "public_procurement"
    LEAD_GENERATION = "lead_generation"
    REAL_ESTATE = "real_estate"
    JOB_MARKET = "job_market"
    GENERIC_API = "generic_api"
    UNKNOWN = "unknown"


class ModalityType(str, Enum):
    """Input modality types."""
    
    TEXT = "text"
    IMAGE = "image"
    AUDIO = "audio"
    STRUCTURED = "structured"
    MULTIMODAL = "multimodal"


class ConfidenceLevel(str, Enum):
    """Confidence levels for decisions."""
    
    VERY_HIGH = "very_high"  # >0.9
    HIGH = "high"  # 0.75-0.9
    MEDIUM = "medium"  # 0.5-0.75
    LOW = "low"  # <0.5


# Pydantic Models (for API serialization)

class UniversalQuery(BaseModel):
    """Universal query that works across all domains."""
    
    model_config = ConfigDict(frozen=False, arbitrary_types_allowed=True)
    
    # Core query
    text: str = Field(..., min_length=1, max_length=5000, description="Natural language query")
    
    # Optional multi-modal inputs
    image_url: Optional[str] = Field(None, description="Image URL for visual search")
    audio_url: Optional[str] = Field(None, description="Audio URL for voice search")
    
    # Structured filters (domain-agnostic)
    filters: Dict[str, Any] = Field(default_factory=dict, description="Structured filters")
    
    # Context
    user_id: Optional[str] = Field(None, description="User identifier for personalization")
    session_id: Optional[str] = Field(None, description="Session identifier")
    locale: str = Field("fr-FR", description="User locale")
    
    # Metadata
    domain_hint: Optional[DomainType] = Field(None, description="Domain hint (optional)")
    max_results: int = Field(10, ge=1, le=100, description="Maximum results")
    include_explanations: bool = Field(True, description="Include explanations")
    
    # Timestamps
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class DomainContext(BaseModel):
    """Context about the detected domain."""
    
    model_config = ConfigDict(frozen=True)
    
    domain_type: DomainType = Field(..., description="Detected domain type")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Detection confidence")
    confidence_level: ConfidenceLevel = Field(..., description="Confidence level category")
    
    # Domain-specific metadata
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Domain metadata")
    
    # Detection details
    detection_method: str = Field(..., description="Method used for detection")
    alternative_domains: List[tuple[DomainType, float]] = Field(
        default_factory=list,
        description="Alternative domain candidates with confidence"
    )


class ExplanationNode(BaseModel):
    """Hierarchical explanation node."""
    
    model_config = ConfigDict(frozen=True)
    
    component: str = Field(..., description="Component that generated this explanation")
    reason: str = Field(..., description="Human-readable explanation")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in this explanation")
    evidence: Dict[str, Any] = Field(default_factory=dict, description="Supporting evidence")
    children: List[ExplanationNode] = Field(default_factory=list, description="Sub-explanations")


class RankedResult(BaseModel):
    """Single ranked result with metadata."""
    
    model_config = ConfigDict(frozen=False)
    
    id: str = Field(..., description="Unique result identifier")
    score: float = Field(..., ge=0.0, le=1.0, description="Relevance score")
    rank: int = Field(..., ge=1, description="Rank position (1-based)")
    
    # Content
    title: str = Field(..., description="Result title")
    description: Optional[str] = Field(None, description="Result description")
    url: Optional[str] = Field(None, description="Result URL")
    image_url: Optional[str] = Field(None, description="Image URL")
    
    # Metadata
    domain_specific_data: Dict[str, Any] = Field(
        default_factory=dict,
        description="Domain-specific fields"
    )
    
    # Explanation
    explanation: Optional[ExplanationNode] = Field(None, description="Ranking explanation")
    
    # Features (for learning)
    features: Dict[str, float] = Field(default_factory=dict, description="Feature vector")


class UniversalResponse(BaseModel):
    """Universal response format."""
    
    model_config = ConfigDict(frozen=False)
    
    # Query reference
    query_id: str = Field(..., description="Unique query identifier")
    query_text: str = Field(..., description="Original query text")
    
    # Domain context
    domain: DomainContext = Field(..., description="Detected domain context")
    
    # Results
    results: List[RankedResult] = Field(..., description="Ranked results")
    total_candidates: int = Field(..., ge=0, description="Total candidates found")
    
    # Performance metrics
    latency_ms: float = Field(..., ge=0, description="Total latency in milliseconds")
    latency_breakdown: Dict[str, float] = Field(
        default_factory=dict,
        description="Latency breakdown by component"
    )
    
    # Confidence
    overall_confidence: float = Field(..., ge=0.0, le=1.0, description="Overall confidence")
    
    # Explanations
    global_explanation: Optional[ExplanationNode] = Field(
        None,
        description="Global explanation"
    )
    
    # Metadata
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata"
    )
    
    # Timestamp
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# Protocols (for dependency injection)

class DataSourceAdapter(Protocol):
    """Protocol for data source adapters."""
    
    async def retrieve(self, params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Retrieve candidates from data source."""
        ...
    
    async def get_schema(self) -> Dict[str, Any]:
        """Get data source schema."""
        ...
    
    def get_metadata(self) -> Dict[str, Any]:
        """Get adapter metadata."""
        ...


@dataclass
class InferredSchema:
    """Inferred schema from API exploration."""
    
    schema_type: str  # "openapi", "graphql", "rest", "custom"
    endpoints: List[Dict[str, Any]]
    entities: Dict[str, Dict[str, Any]]  # entity_name -> schema
    relationships: List[tuple[str, str, str]]  # (from, to, rel_type)
    
    # Metadata
    confidence: float
    inference_method: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class DetectedDomain:
    """Result of domain detection."""
    
    domain_type: DomainType
    confidence: float
    confidence_level: ConfidenceLevel
    
    # Detection details
    signals: Dict[str, float]  # signal_name -> weight
    method: str
    
    # Alternatives
    alternatives: List[tuple[DomainType, float]] = field(default_factory=list)
    
    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)


__all__ = [
    "DomainType",
    "ModalityType",
    "ConfidenceLevel",
    "UniversalQuery",
    "DomainContext",
    "ExplanationNode",
    "RankedResult",
    "UniversalResponse",
    "DataSourceAdapter",
    "InferredSchema",
    "DetectedDomain",
]

