import os
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "curateur-cadeaux" / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.ebay_client import EbayClient


@pytest.mark.skipif(not os.getenv("EBAY_CLIENT_ID"), reason="No eBay creds")
def test_auth_and_search():
    client = EbayClient()
    items = client.search_items("fishing", limit=2)
    assert isinstance(items, list)
