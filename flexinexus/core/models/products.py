from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class Product(BaseModel):
    asin: str
    title: str
    url: Optional[str] = None
    price: Optional[float] = None
    compare_at_price: Optional[float] = None
    currency: Optional[str] = None
    image: Optional[str] = None
    rating: Optional[float] = None
    reviews_count: Optional[int] = None
    availability: Optional[str] = None
    is_prime: Optional[bool] = None
    free_returns: Optional[bool] = None
    weight_kg: Optional[float] = None
    categories: List[str] = Field(default_factory=list)
    browse_node_ids: List[int] = Field(default_factory=list)
    features: List[str] = Field(default_factory=list)
    marketplace: Optional[str] = None
    brand: Optional[str] = None


__all__ = ["Product"]
