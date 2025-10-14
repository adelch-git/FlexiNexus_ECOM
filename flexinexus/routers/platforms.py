from __future__ import annotations

from fastapi import APIRouter

from ..adapters import list_available_platforms


router = APIRouter(prefix="/v1", tags=["platforms"])


@router.get("/platforms")
def platforms():
    return list_available_platforms()


__all__ = ["router"]

