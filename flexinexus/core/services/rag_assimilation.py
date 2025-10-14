from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

from ..config import get_settings


STOPWORDS = {
    # FR & EN minimal set
    'the','and','a','an','of','to','in','on','for','avec','pour','les','des','une','un','du','de','la','le','et','ou','aux','vos','nos','par','plus','avec','sans','dans','sur','ce','cette','ces','est','sont'
}


def _load_review_corpus() -> Dict[str, List[str]]:
    # Reuse fixtures/product_reviews_sample.json if present
    here = Path(__file__).resolve()
    for parent in list(here.parents)[:6]:
        candidate = parent / "fixtures" / "product_reviews_sample.json"
        if candidate.exists():
            raw = json.loads(candidate.read_text(encoding="utf-8"))
            corpus: Dict[str, List[str]] = {}
            for entry in raw:
                asin = entry.get("asin")
                reviews = entry.get("reviews") or []
                if not asin:
                    continue
                cleaned = [str(s).strip() for s in reviews if str(s).strip()]
                if cleaned:
                    corpus[str(asin)] = cleaned
            return corpus
    return {}


def _extract_facets(corpus: Dict[str, List[str]], top_k: int = 50) -> List[Tuple[str, float]]:
    cnt = Counter()
    token_re = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ]{4,}")
    for reviews in corpus.values():
        for text in reviews:
            for tok in token_re.findall(text.lower()):
                if tok in STOPWORDS:
                    continue
                cnt[tok] += 1
    if not cnt:
        return []
    maxc = max(cnt.values())
    facets = [(w, round(c / maxc, 3)) for w, c in cnt.most_common(top_k)]
    return facets


def run_rag_assimilation(out_path: str | Path = "ontology/ontology_delta.yml") -> Dict[str, object]:
    corpus = _load_review_corpus()
    facets = _extract_facets(corpus, top_k=50)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "candidates": [
            {"facet": name, "confidence": conf, "source": "reviews", "status": "new"}
            for name, conf in facets
        ]
    }
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"written": str(out.resolve()), "count": len(facets)}


def promote_facets(names: List[str], delta_path: str | Path = "ontology/ontology_delta.yml") -> Dict[str, object]:
    p = Path(delta_path)
    if not p.exists():
        return {"written": False, "error": "delta_not_found"}
    data = json.loads(p.read_text(encoding="utf-8")) if p.suffix.lower() == ".json" else json.loads(p.read_text(encoding="utf-8"))
    updated = 0
    for cand in data.get("candidates", []):
        if cand.get("facet") in names:
            cand["status"] = "promoted"
            updated += 1
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"updated": updated}


__all__ = ["run_rag_assimilation", "promote_facets"]

