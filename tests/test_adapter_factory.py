import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "flexinexus"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from flexinexus.packs.ecommerce.adapters import get_adapter
from flexinexus.packs.ecommerce.adapters.amazon import AmazonAdapter
from flexinexus.packs.ecommerce.adapters.ebay import EbayAdapter as ProdEbayAdapter
from flexinexus.packs.ecommerce.adapters.shopify import ShopifyAdapter


def test_adapter_factory_returns_ebay():
    adapter = get_adapter("ebay")
    assert adapter is not None
    # Support both legacy fallback (fetch_items) and production adapter (search_products)
    assert hasattr(adapter, "fetch_items") or hasattr(adapter, "search_products")


def test_platform_capabilities_smoke():
    # Instantiate adapters directly with dummy config to avoid network
    amazon = AmazonAdapter({
        "access_key": "AKIA...",
        "secret_key": "SECRET",
        "partner_tag": "tag-20",
        "host": "webservices.amazon.com",
        "region": "us-east-1",
    })
    ebay = ProdEbayAdapter({
        "client_id": "dummy",
        "client_secret": "dummy",
        "environment": "sandbox",
        "default_market": "US",
    })
    shopify = ShopifyAdapter({
        "shop_domain": "example",
        "access_token": "shpat_dummy",
        "api_version": "2024-10",
    })

    for adapter in (amazon, ebay, shopify):
        caps = adapter.get_capabilities()
        assert caps is not None
        assert isinstance(caps.supports_search, bool)
        assert isinstance(caps.supports_categories, bool)
        assert isinstance(caps.supports_details, bool)

