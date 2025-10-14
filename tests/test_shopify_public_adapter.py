import asyncio
import sys
import pathlib

import httpx

ROOT = pathlib.Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "flexinexus"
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


def test_shopify_public_suggestions_smoke():
    body = {"query": "cadeau gourmet", "mode": "gift", "page_size": 3}
    res = request("POST", "/api/v1/suggestions?platform=shopify", json=body)
    assert res.status_code == 200
    data = res.json()
    assert "items" in data
    assert isinstance(data["timings_ms"], dict)

