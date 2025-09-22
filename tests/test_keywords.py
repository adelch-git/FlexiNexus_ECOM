import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "curateur-cadeaux" / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.services.keywords import build_search_keywords  # type: ignore


def test_build_search_keywords_combines_terms_and_filters():
    include = ["canne", "leurre", "accessoire peche"]
    exclude = ["jouet"]
    query = "Cadeau peche pour mon pere passionne"

    keywords = build_search_keywords(query=query, include=include, exclude=exclude, language="fr")

    assert "canne" in keywords
    assert "leurre" in keywords
    assert all("jouet" not in term for term in keywords)
    assert any(term.startswith("cadeau") for term in keywords)
