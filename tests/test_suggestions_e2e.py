import asyncio
import json
import pathlib
import sys

import httpx

ROOT = pathlib.Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "curateur-cadeaux" / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.main import app

_transport = httpx.ASGITransport(app=app)


async def _request(method: str, url: str, **kwargs) -> httpx.Response:
    async with httpx.AsyncClient(
        transport=_transport,
        base_url="http://testserver",
        follow_redirects=True,
    ) as client:
        return await client.request(method, url, **kwargs)


def request(method: str, url: str, **kwargs) -> httpx.Response:
    return asyncio.run(_request(method, url, **kwargs))


def test_health_ok():
    response = request("GET", "/healthz")
    assert response.status_code == 200
    status = response.json().get("status")
    assert status in {"ok", "degraded"}


def test_suggestions_basic_flow_returns_items():
    body = {
        "query": "Cadeau pour mon pere qui aime la peche, budget 200",
        "mode": "gift",
        "page_size": 3,
    }
    response = request("POST", "/api/v1/suggestions", json=body)
    assert response.status_code == 200
    data = response.json()
    items = data.get("items", [])
    if items:
        assert len(items) == 3
        assert data.get("note") is None
        assert any("Sous budget" in rec.get("badges", []) for rec in items)
    else:
        assert data.get("note")


def test_personal_mode_no_gift_notes():
    body = {"query": "Kit jardinage 30", "mode": "personal"}
    response = request("POST", "/api/v1/suggestions", json=body)
    assert response.status_code == 200
    assert response.json().get("gift_notes") is None


def test_fixture_present_and_well_formed():
    path = ROOT / "fixtures" / "products_sample.json"
    assert path.exists(), f"Fixture not found: {path}"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(data, list) and data, "Fixture must be a non-empty list"
    assert all("asin" in p and "title" in p for p in data)
