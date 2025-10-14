from __future__ import annotations

from typing import List, Optional, Dict, Literal
from pydantic import BaseModel, Field, field_validator


Platform = Literal["ebay", "shopify", "amazon"]


class FacetAliases(BaseModel):
    include: List[str] = Field(default_factory=list)
    exclude: List[str] = Field(default_factory=list)


class Intention(BaseModel):
    label: str
    description: str
    personas: List[str] = Field(default_factory=list)
    context: List[str] = Field(default_factory=list)
    constraints: Dict[str, object] = Field(default_factory=dict)


class CatalogHooks(BaseModel):
    categories: List[str | int] = Field(default_factory=list)
    facets: FacetAliases = Field(default_factory=FacetAliases)


class QualityGates(BaseModel):
    min_rating: float = 0.0
    min_reviews: int = 0
    brand_whitelist: List[str] = Field(default_factory=list)


class Prototypes(BaseModel):
    positive_item_ids: List[str] = Field(default_factory=list)
    negative_item_ids: List[str] = Field(default_factory=list)


class Skeleton(BaseModel):
    version: str
    platform: Platform
    skeleton_id: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    intention: Intention
    catalog_hooks: CatalogHooks
    quality_gates: QualityGates
    prototypes: Prototypes
    signals: Dict[str, object] = Field(default_factory=dict)


class ConceptEntry(BaseModel):
    id: str
    label: str
    status: Literal["active", "inactive", "candidate"] = "active"
    tags: List[str] = Field(default_factory=list)


class ConceptsYAML(BaseModel):
    version: str
    concepts: List[ConceptEntry] = Field(default_factory=list)

    @field_validator("concepts")
    @classmethod
    def _unique_ids(cls, value: List[ConceptEntry]) -> List[ConceptEntry]:
        ids = set()
        for c in value:
            if c.id in ids:
                raise ValueError(f"Duplicate concept id: {c.id}")
            ids.add(c.id)
        return value


class MappingsYAML(BaseModel):
    canonical: Dict[str, Dict[str, List[str]]] = Field(default_factory=dict)


class SynonymsConcepts(BaseModel):
    include: List[str] = Field(default_factory=list)
    exclude: List[str] = Field(default_factory=list)


class SynonymsYAML(BaseModel):
    concepts: Dict[str, SynonymsConcepts] = Field(default_factory=dict)
    facets: Dict[str, SynonymsConcepts] = Field(default_factory=dict)


__all__ = [
    "Platform",
    "Skeleton",
    "ConceptsYAML",
    "MappingsYAML",
    "SynonymsYAML",
]

