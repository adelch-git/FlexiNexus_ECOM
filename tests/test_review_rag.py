import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "flexinexus"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from flexinexus.core.config import Settings
from flexinexus.core.services.rag import ReviewRAG


def test_review_rag_highlights_are_trimmed_and_deduplicated():
    settings = Settings()
    rag = ReviewRAG(settings)

    highlights = rag.highlights_for("B00FISH001", max_items=2)
    assert highlights
    assert len(highlights) <= 2
    for item in highlights:
        assert len(item) <= 143

    batch = rag.batch_highlights(["B00FISH001", "UNKNOWN"], max_items=2)
    assert "B00FISH001" in batch
    assert "UNKNOWN" not in batch
    assert batch["B00FISH001"] == highlights
