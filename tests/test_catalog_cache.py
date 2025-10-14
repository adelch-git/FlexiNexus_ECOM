import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "flexinexus"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from flexinexus.core.config import Settings
from flexinexus.core.models.products import Product
from flexinexus.core.services.catalog_cache import CatalogCache


def _make_product(asin: str, title: str) -> Product:
    return Product(asin=asin, title=title)


def test_catalog_cache_store_and_get_returns_unique_products():
    settings = Settings()
    cache = CatalogCache(settings)
    products = [
        _make_product("A1", "First"),
        _make_product("A2", "Second"),
        _make_product("A1", "Duplicate"),
    ]

    stored = cache.store_products("amazon", "concept_peche", products)

    assert stored == len(products)

    fetched = cache.get_products("amazon", ["concept_peche"])
    assert [p.asin for p in fetched] == ["A1", "A2"]


def test_catalog_cache_limit_parameter():
    settings = Settings()
    cache = CatalogCache(settings)
    products = [_make_product(f"A{i}", f"Prod {i}") for i in range(5)]
    cache.store_products("amazon", "concept_limit", products)

    limited = cache.get_products("amazon", ["concept_limit"], limit=3)
    assert len(limited) == 3
    assert [p.asin for p in limited] == ["A0", "A1", "A2"]
