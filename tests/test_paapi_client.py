import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "flexinexus"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import importlib

from flexinexus.core.config import Settings
from flexinexus.core.services.paapi_client import AmazonPAAPIClient


def test_paapi_get_items_returns_fixture_and_uses_cache():
    settings = Settings()
    client = AmazonPAAPIClient(settings)

    asins = ["B00FISH001", "B00GARDEN01", "B00FISH001"]
    result = client.get_items(asins, marketplace="FR")

    assert set(result.keys()) == {"B00FISH001", "B00GARDEN01"}
    fish = result["B00FISH001"]
    assert fish.price == 89.99
    assert client._price_cache.get("price:FR:B00FISH001") is not None

    module = importlib.import_module("app.services.paapi_client")
    original_rows = module._FIXTURE_ROWS
    try:
        module._FIXTURE_ROWS = []
        second = client.get_items(["B00FISH001"], marketplace="FR")
        assert "B00FISH001" in second
        assert second["B00FISH001"].price == fish.price
    finally:
        module._FIXTURE_ROWS = original_rows


def test_paapi_get_items_force_refresh_reads_fixture():
    settings = Settings()
    client = AmazonPAAPIClient(settings)
    module = importlib.import_module("app.services.paapi_client")
    module._FIXTURE_ROWS = None  # ensure reload

    result = client.get_items(["B00GARDEN01"], marketplace="FR", force_refresh=True)
    assert result["B00GARDEN01"].title.lower().startswith("kit")
