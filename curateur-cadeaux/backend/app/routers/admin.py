from __future__ import annotations

from typing import Dict, List, Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from ..admin.preheat import preheat_ebay
from ..config import Settings, get_settings
from ..models.slots import SlotResponse
from ..services.ontology import load_concepts, map_slots_to_queries
from ..services.preheat import preheat_many

router = APIRouter(prefix="/admin", tags=["admin"])


class PreheatBody(BaseModel):
    concepts: Optional[List[str]] = None
    platform: Optional[str] = None
    top_n: Optional[int] = Field(default=None, alias="limit", ge=1)
    dry_run: bool = False

    model_config = ConfigDict(populate_by_name=True)

    @staticmethod
    def _normalize(items: Optional[List[str]]) -> Optional[List[str]]:
        if not items:
            return None
        normalized: List[str] = []
        for item in items:
            slug = item.strip()
            if not slug:
                continue
            if slug not in normalized:
                normalized.append(slug)
        return normalized or None

    def normalized_concepts(self) -> Optional[List[str]]:
        return self._normalize(self.concepts)


@router.post("/preheat")
def preheat_endpoint(
    *,
    platform: Optional[str] = Query(default=None),
    concepts: Optional[List[str]] = Query(default=None),
    top_n: Optional[int] = Query(default=None, ge=1),
    body: Optional[PreheatBody] = Body(default=None),
    settings: Settings = Depends(get_settings),
) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin disabled")

    requested_platform = (platform or (body.platform if body and body.platform else settings.default_platform)).lower()
    query_concepts = PreheatBody._normalize(concepts) if concepts else None
    incoming_concepts = query_concepts or (body.normalized_concepts() if body else None) or settings.preheat_concepts
    if not incoming_concepts:
        raise HTTPException(status_code=400, detail="No concepts provided")

    limit = top_n or (body.top_n if body and body.top_n else settings.preheat_top_n)
    if limit <= 0:
        raise HTTPException(status_code=400, detail="top_n must be positive")
    dry_run = bool(body.dry_run) if body else False

    if requested_platform == "ebay":
        loaded: Dict[str, int] = {}
        concepts_data = load_concepts("ebay")
        concept_cfgs = concepts_data.get("concepts", {}) if isinstance(concepts_data, dict) else {}
        for concept in incoming_concepts:
            slot = SlotResponse(relation="autre", interests=[concept], occasion="none", mode="gift")
            mapped = map_slots_to_queries(slot, "ebay")
            keywords = mapped.get("keywords_inc") or list((concept_cfgs.get(concept, {}) or {}).get("include_keywords", []) or [])
            if not keywords:
                keywords = [concept]
            category_ids = mapped.get("category_ids") or []
            try:
                count = preheat_ebay(concept, keywords, category_ids, limit, dry_run=dry_run)
            except RuntimeError as exc:
                raise HTTPException(status_code=503, detail=str(exc)) from exc
            loaded[concept] = count
        return {
            "platform": "ebay",
            "concepts": incoming_concepts,
            "limit": limit,
            "dry_run": dry_run,
            "loaded": loaded,
        }

    if requested_platform == "amazon":
        results = preheat_many(
            settings,
            incoming_concepts,
            platform=requested_platform,
            limit=limit,
            dry_run=dry_run,
        )
        summary = {
            "requested": len(incoming_concepts),
            "fetched": sum(result.get("fetched", 0) for result in results),
            "stored": sum(result.get("stored", 0) for result in results),
        }
        return {
            "platform": requested_platform,
            "concepts": incoming_concepts,
            "limit": limit,
            "dry_run": dry_run,
            "summary": summary,
            "results": results,
        }

    raise HTTPException(status_code=400, detail=f"Platform not supported for preheat: {requested_platform}")


__all__ = ["router"]
