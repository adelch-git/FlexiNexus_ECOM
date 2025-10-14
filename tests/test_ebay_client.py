import os
import pathlib
import sys

import pytest
from dotenv import load_dotenv

ROOT = pathlib.Path(__file__).resolve().parents[1]

# Load .env BEFORE credential check
load_dotenv(ROOT / ".env")

BACKEND_DIR = ROOT / "flexinexus"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from flexinexus.core.services.ebay_client import EbayClient


@pytest.mark.skipif(not os.getenv("EBAY_CLIENT_ID"), reason="No eBay creds")
def test_auth_and_search():
    client = EbayClient()
    items = client.search_items("fishing", limit=2)
    assert isinstance(items, list)
