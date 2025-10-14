"""
Models for suggestions V2 (Standalone).

All Pydantic models inline - zero dependencies on app.models.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# ============================================================================
# Request Models
# ============================================================================

class SuggestionRequest(BaseModel):
    """Request model for suggestions."""
    query: str
    mode: str = "gift"
    language: str = "fr"
    page_size: int = Field(default=10, ge=1, le=50)
    force_slots: Optional[Dict[str, Any]] = None


# ============================================================================
# Product Models
# ============================================================================

class Product(BaseModel):
    """Product model."""
    asin: str
    title: str
    url: Optional[str] = None
    price: Optional[float] = None
    compare_at_price: Optional[float] = None
    currency: Optional[str] = "EUR"
    image: Optional[str] = None
    rating: Optional[float] = None
    reviews_count: Optional[int] = None
    availability: Optional[str] = None
    categories: List[str] = Field(default_factory=list)
    features: List[str] = Field(default_factory=list)
    marketplace: str = "UNKNOWN"
    brand: Optional[str] = None
    is_prime: bool = False
    free_returns: bool = False


class Recommendation(BaseModel):
    """Recommendation model (product + metadata)."""
    product: Product
    score: float = 0.0
    reason: str = ""
    badges: List[str] = Field(default_factory=list)
    gift_notes: Optional[List[str]] = None


# ============================================================================
# Response Models
# ============================================================================

class SuggestionResponse(BaseModel):
    """Response model for suggestions."""
    query: str
    mode: str
    items: List[Recommendation] = Field(default_factory=list)
    total: int = 0
    note: Optional[str] = None
    trace: Optional[Dict[str, Any]] = None
    timings_ms: Dict[str, float] = Field(default_factory=dict)
    gift_notes: Optional[List[str]] = None


# ============================================================================
# Slot Models
# ============================================================================

class SlotResponse(BaseModel):
    """Slot extraction response."""
    relation: str = "autre"
    age: Optional[int] = None
    interests: List[str] = Field(default_factory=list)
    occasion: str = "none"
    budget_eur: Optional[float] = None
    mode: str = "gift"
    constraints: List[str] = Field(default_factory=list)


__all__ = [
    "SuggestionRequest",
    "Product",
    "Recommendation",
    "SuggestionResponse",
    "SlotResponse",
]
