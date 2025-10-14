from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


Relation = Literal["pere", "mere", "ami", "soi", "autre"]
Occasion = Literal["noel", "anniversaire", "fetes", "none"]
SuggestionMode = Literal["gift", "personal"]


class SlotResponse(BaseModel):
    relation: Optional[Relation] = "autre"  # Optionnel avec défaut "autre"
    age: Optional[int] = Field(default=None, ge=0, le=120)
    interests: List[str] = Field(default_factory=list)
    occasion: Occasion = "none"
    budget_eur: Optional[float] = Field(default=None, ge=0)
    mode: SuggestionMode = "gift"
    constraints: List[str] = Field(default_factory=list)

    @field_validator("interests", mode="before")
    @classmethod
    def _norm_interests(cls, value: List[str] | None) -> List[str]:
        if not value:
            return []
        return [str(v).strip() for v in value if str(v).strip()]


class SuggestionRequest(BaseModel):
    query: str = Field(..., description="Plain language user request")
    language: str = Field(default="fr", description="Target language (fr or en)")
    mode: SuggestionMode = Field(default="gift")
    page_size: int = Field(default=3, ge=1, le=10)
    force_slots: Optional[SlotResponse] = Field(
        default=None,
        description="Optional pre-computed slots to bypass extraction",
    )


__all__ = ["SlotResponse", "SuggestionRequest", "SuggestionMode"]
