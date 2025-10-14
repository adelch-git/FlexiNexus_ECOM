from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field

from .products import Product


class Recommendation(BaseModel):
    product: Product
    reason: str
    score: float = 0.0
    bullets: List[str] = Field(default_factory=list)
    badges: List[str] = Field(default_factory=list)


class SuggestionResponse(BaseModel):
    query: Optional[str] = None
    mode: Literal["personal", "gift"] = "personal"
    items: List[Recommendation] = Field(default_factory=list)
    gift_notes: Optional[str] = None
    note: Optional[str] = None
    clarification: Optional[Dict[str, Any]] = None
    timings_ms: Dict[str, float] = Field(default_factory=dict)
    debug: Optional[Dict[str, Any]] = None


__all__ = ["SuggestionResponse", "Recommendation"]
