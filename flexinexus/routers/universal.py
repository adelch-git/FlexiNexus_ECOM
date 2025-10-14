"""
Universal Discovery API - Revolutionary universal search endpoint.

This router exposes the UniversalDecisionEngine through a clean REST API.
Works with ANY domain and ANY data source.

Production-ready features:
- Async processing
- Comprehensive error handling
- Request validation
- Performance monitoring
- OpenAPI documentation
"""

from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, Depends, status
from pydantic import BaseModel, Field

from ..core.config import Settings, get_settings
from ..core.universal_engine import UniversalDecisionEngine
from ..core.types import UniversalQuery, UniversalResponse, DomainType
from ..core.domain_detector import DomainDetector
from ..core.schema_inference import SchemaInferenceEngine
from ..core.ontology import (
    HybridOntologyEngine,
    StaticOntologyGenerator,
    DynamicOntologyGenerator,
    ConfidenceRouter,
)
from ..core.adapter_bridge import create_universal_adapter
from ..adapters.factory import get_adapter
from ..services.llm_enhanced import get_enhanced_llm_service

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v2/universal",
    tags=["Universal Discovery (v2)"],
)


# Global engine instance (lazy-loaded)
_universal_engine: Optional[UniversalDecisionEngine] = None


def get_universal_engine(settings: Settings = Depends(get_settings)) -> UniversalDecisionEngine:
    """
    Get or create Universal Decision Engine instance.
    
    Lazy-loads the engine with all components.
    """
    global _universal_engine
    
    if _universal_engine is None:
        logger.info("Initializing Universal Decision Engine...")
        
        # Create components
        domain_detector = DomainDetector(
            use_ml=True,  # ✅ ML domain classifier integrated (Phase 2)
            confidence_threshold=0.7
        )
        
        schema_inferer = SchemaInferenceEngine(
            max_exploration_depth=3,
            max_samples_per_endpoint=10,
            timeout_seconds=30.0
        )
        
        # Ontology engine with enhanced LLM service
        enhanced_llm = get_enhanced_llm_service()  # Phase 2 integration
        
        static_gen = StaticOntologyGenerator(
            ontology_base_dir=str(settings.ontology_dir),
            use_semantic_matching=True  # Phase 2: Semantic matching enabled
        )
        
        dynamic_gen = DynamicOntologyGenerator(
            llm_service=enhanced_llm,  # ✅ Enhanced LLM integrated (Phase 2)
            max_generation_time_ms=200.0
        )
        
        confidence_router = ConfidenceRouter(
            static_confidence_threshold=0.8,
            dynamic_fallback_threshold=0.5
        )
        
        ontology_engine = HybridOntologyEngine(
            static_generator=static_gen,
            dynamic_generator=dynamic_gen,
            confidence_router=confidence_router
        )
        
        # Create Universal Engine
        _universal_engine = UniversalDecisionEngine(
            domain_detector=domain_detector,
            schema_inferer=schema_inferer,
            ontology_engine=ontology_engine,
        )
        
        logger.info("Universal Decision Engine initialized successfully")
    
    return _universal_engine


# Request/Response Models

class UniversalDiscoveryRequest(BaseModel):
    """Universal discovery request."""
    
    query: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="Natural language query",
        examples=["Find a tech gift under 100 euros"]
    )
    
    platform: str = Field(
        ...,
        description="Platform/data source to search",
        examples=["amazon", "ebay", "shopify"]
    )
    
    domain_hint: Optional[str] = Field(
        None,
        description="Optional domain hint (ecommerce, public_procurement, etc.)",
        examples=["ecommerce"]
    )
    
    max_results: int = Field(
        10,
        ge=1,
        le=100,
        description="Maximum number of results"
    )
    
    include_explanations: bool = Field(
        True,
        description="Include explanation for results"
    )
    
    locale: str = Field(
        "fr-FR",
        description="User locale",
        examples=["fr-FR", "en-US", "de-DE"]
    )
    
    filters: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional structured filters"
    )


class UniversalDiscoveryResponse(BaseModel):
    """Universal discovery response."""
    
    # Mirrors UniversalResponse but with Pydantic validation
    query_id: str
    query_text: str
    domain: Dict[str, Any]
    results: List[Dict[str, Any]]
    total_candidates: int
    latency_ms: float
    latency_breakdown: Dict[str, float]
    overall_confidence: float
    global_explanation: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any]


# Endpoints

@router.post(
    "/discover",
    response_model=UniversalDiscoveryResponse,
    status_code=status.HTTP_200_OK,
    summary="Universal discovery endpoint",
    description="""
    Revolutionary universal search that works with ANY domain and ANY platform.
    
    Features:
    - Automatic domain detection
    - Hybrid ontology (static + dynamic)
    - Multi-platform support
    - Explainable results
    - High performance (<100ms typical)
    
    Supported platforms:
    - E-commerce: amazon, ebay, shopify
    - Future: public_procurement (BOAMP, TED), lead_generation, etc.
    """,
    responses={
        200: {"description": "Successful discovery"},
        400: {"description": "Invalid request"},
        404: {"description": "Platform not found"},
        500: {"description": "Internal server error"},
    }
)
async def universal_discover(
    request: UniversalDiscoveryRequest,
    engine: UniversalDecisionEngine = Depends(get_universal_engine),
    settings: Settings = Depends(get_settings),
) -> UniversalDiscoveryResponse:
    """
    Universal discovery endpoint - works with any domain and platform.
    
    This is the revolutionary endpoint that replaces platform-specific search.
    """
    start_time = time.perf_counter()
    
    try:
        # Get platform adapter
        try:
            base_adapter = get_adapter(request.platform, settings)
        except Exception as e:
            logger.error(f"Failed to get adapter for {request.platform}: {e}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Platform '{request.platform}' not supported or not configured"
            )
        
        # Create universal bridge
        universal_adapter = create_universal_adapter(base_adapter)
        
        # Parse domain hint
        domain_hint = None
        if request.domain_hint:
            from ..core.types import DomainType
            try:
                domain_hint = DomainType(request.domain_hint.lower())
            except ValueError:
                logger.warning(f"Invalid domain hint: {request.domain_hint}")
        
        # Build query
        query = UniversalQuery(
            text=request.query,
            domain_hint=domain_hint,
            max_results=request.max_results,
            include_explanations=request.include_explanations,
            locale=request.locale,
            filters=request.filters,
        )
        
        # Execute discovery
        response = await engine.discover(query, universal_adapter)
        
        # Convert to API response format
        api_response = UniversalDiscoveryResponse(
            query_id=response.query_id,
            query_text=response.query_text,
            domain=response.domain.model_dump(),
            results=[r.model_dump() for r in response.results],
            total_candidates=response.total_candidates,
            latency_ms=response.latency_ms,
            latency_breakdown=response.latency_breakdown,
            overall_confidence=response.overall_confidence,
            global_explanation=(
                response.global_explanation.model_dump()
                if response.global_explanation
                else None
            ),
            metadata=response.metadata,
        )
        
        total_latency = (time.perf_counter() - start_time) * 1000
        
        logger.info(
            f"Universal discovery completed: "
            f"query={request.query[:50]}..., "
            f"platform={request.platform}, "
            f"results={len(api_response.results)}, "
            f"latency={total_latency:.2f}ms"
        )
        
        return api_response
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    
    except Exception as e:
        logger.error(
            f"Universal discovery failed: {e}",
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Discovery failed: {str(e)}"
        )


@router.get(
    "/health",
    summary="Health check for Universal Engine",
    description="Check if Universal Engine is operational",
    response_model=Dict[str, Any],
)
async def health_check(
    engine: UniversalDecisionEngine = Depends(get_universal_engine),
) -> Dict[str, Any]:
    """Health check endpoint."""
    metrics = engine.get_metrics()
    
    return {
        "status": "healthy",
        "engine": "UniversalDecisionEngine",
        "version": "2.0.0",
        "metrics": metrics,
    }


@router.get(
    "/platforms",
    summary="List supported platforms",
    description="Get list of available platforms/data sources",
    response_model=Dict[str, Any],
)
async def list_platforms(
    settings: Settings = Depends(get_settings),
) -> Dict[str, Any]:
    """List available platforms."""
    from ..adapters.factory import list_available_platforms

    platforms = list_available_platforms(settings)
    
    return {
        "platforms": platforms,
        "count": len(platforms),
    }


@router.get(
    "/domains",
    summary="List supported domains",
    description="Get list of supported domain types",
    response_model=Dict[str, Any],
)
async def list_domains() -> Dict[str, Any]:
    """List supported domain types."""
    from ..core.types import DomainType
    
    domains = [
        {
            "name": domain.value,
            "description": _get_domain_description(domain)
        }
        for domain in DomainType
    ]
    
    return {
        "domains": domains,
        "count": len(domains),
    }


def _get_domain_description(domain: Any) -> str:
    """Get human-readable description for domain."""
    descriptions = {
        "ecommerce": "E-commerce product search (Amazon, eBay, Shopify, etc.)",
        "public_procurement": "Public procurement contracts (BOAMP, TED)",
        "lead_generation": "B2B lead generation and prospecting",
        "real_estate": "Real estate property search",
        "job_market": "Job and candidate search",
        "generic_api": "Generic API data source",
        "unknown": "Unknown or unclassified domain",
    }
    
    return descriptions.get(domain.value, "No description available")


__all__ = ["router", "get_universal_engine"]

