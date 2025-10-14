"""
Suggestions Router V2 - Standalone, Zero Dependencies.

Day 3: Full eBay integration with real API calls.
"""

from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from ...config import get_settings
from .models import SuggestionRequest, SuggestionResponse
from .service import SuggestionServiceV2

logger = logging.getLogger("app.routers_v2.suggestions")


# ============================================================================
# Service Instance (Lazy Creation)
# ============================================================================

_service_instance: Optional[SuggestionServiceV2] = None
_service_signature: Optional[tuple] = None


def _build_service_signature(settings) -> tuple:
    return (
        settings.ebay_client_id,
        settings.ebay_client_secret,
        settings.ebay_env,
        settings.cache.redis_url,
        settings.cache.redis_ssl,
        settings.cache.redis_enabled,
        settings.llm_enabled,
        settings.llm_provider,
        settings.llm_api_key,
    )


def _create_service(settings) -> SuggestionServiceV2:
    service = SuggestionServiceV2(settings=settings)

    logger.info(
        "SuggestionServiceV2 initialized: ebay_env=%s cache=%s llm=%s",
        settings.ebay_env,
        "enabled" if settings.cache.redis_enabled else "disabled",
        settings.llm_provider if settings.llm_enabled else "disabled",
    )

    return service


def get_service() -> SuggestionServiceV2:
    """
    Get or create service instance (singleton pattern).

    Reads configuration from the global settings object.
    """
    global _service_instance, _service_signature

    settings = get_settings()
    signature = _build_service_signature(settings)

    if _service_instance is None or signature != _service_signature:
        _service_instance = _create_service(settings)
        _service_signature = signature

    return _service_instance


# ============================================================================
# Router
# ============================================================================

router = APIRouter(prefix="/v2/suggestions", tags=["suggestions-v2"])


@router.post("/", response_model=SuggestionResponse)
async def suggest_v2(
    payload: SuggestionRequest,
    platform: Optional[str] = Query(default="ebay"),
    debug: bool = Query(default=False),
) -> SuggestionResponse:
    """
    Generate gift suggestions (V2 - Full eBay Integration).

    Day 3 Implementation:
    - Real eBay API calls ✅
    - Product conversion ✅
    - Basic scoring ✅
    - Zero circular dependencies ✅

    Args:
        payload: Request with query and parameters
        platform: Platform to search (only 'ebay' supported in MVP)
        debug: Enable debug mode (returns trace information)

    Returns:
        SuggestionResponse with real eBay products

    Raises:
        HTTPException: 400 if query is empty or platform unsupported
    """
    # Validate query
    if not payload.query or not payload.query.strip():
        raise HTTPException(
            status_code=400,
            detail="Query cannot be empty"
        )

    # Validate platform (MVP: eBay only)
    if platform and platform.lower() != "ebay":
        raise HTTPException(
            status_code=400,
            detail=f"Platform '{platform}' not supported in MVP (only 'ebay' available)"
        )

    # Get service instance
    service = get_service()

    # Generate suggestions
    try:
        response = await service.generate_suggestions(
            payload=payload,
            platform=platform or "ebay",
            debug=debug,
        )
        return response

    except Exception as exc:
        logger.error(f"Suggestion generation failed: {exc}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(exc)}"
        )


@router.get("/health")
async def health_v2() -> dict:
    """
    Health check for suggestions V2.

    Returns:
        Status dict with module information
    """
    return {
        "status": "ok",
        "module": "suggestions_v2",
        "version": "2.0.0-complete",
        "circular_deps": "RESOLVED",
        "importable": True,
        "phase": "Day 4+ - Complete (Cache + Metrics + LLM + Ontology)",
        "features": ["cache", "metrics", "llm", "ontology", "ebay_api"],
    }


__all__ = ["router"]
