from typing import Dict, List
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "curateur-cadeaux" / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.admin.preheat import preheat_ebay
from app.services.ebay_client import EbayClient


@pytest.fixture
def fake_items() -> List[Dict[str, object]]:
    return [
        {"itemId": "item-1", "title": "Set canne", "price": {"value": "10", "currency": "EUR"}},
        {"itemId": "item-2", "title": "Epuisette", "price": {"value": "20", "currency": "EUR"}},
        {"itemId": "item-3", "title": "Boite de leurres", "price": {"value": "30", "currency": "EUR"}},
    ]


def test_preheat_ebay_populates_cache(monkeypatch, fake_items):
    calls: Dict[str, Dict[str, object]] = {"set": {}, "sets": {}}

    def fake_search(self, q: str, category_id: str | None = None, limit: int = 50, offset: int = 0):
        return fake_items if offset == 0 else []

    monkeypatch.setattr(EbayClient, "search_items", fake_search, raising=False)

    def fake_cache_set(key: str, data: Dict[str, object], ttl: int):
        calls["set"][key] = data

    def fake_cache_sadd(key: str, *members: str):
        calls["sets"].setdefault(key, set()).update(members)

    monkeypatch.setattr("app.admin.preheat.cache_set", fake_cache_set)
    monkeypatch.setattr("app.admin.preheat.cache_sadd", fake_cache_sadd)

    count = preheat_ebay("peche", ["fishing", "rod"], ["111"], top_n=3)

    assert count == 3
    assert {"prod:ebay:item-1", "prod:ebay:item-2", "prod:ebay:item-3"}.issubset(calls["set"].keys())
    assert "cat:ebay:peche" in calls["sets"]
    assert calls["sets"]["cat:ebay:peche"] == {"item-1", "item-2", "item-3"}
