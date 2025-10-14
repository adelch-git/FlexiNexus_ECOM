from __future__ import annotations

import json
import logging
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import yaml

from ..utils.normalizer import normalize_text, slugify, strip_accents
from ..config import get_settings
import httpx
import math

logger = logging.getLogger("app.services.synonyms_builder")


@dataclass
class SynonymSuggestion:
    concept: str
    aliases: List[str]
    source: str = "heuristic"


def _load_fixture_products() -> List[dict]:
    here = Path(__file__).resolve()
    for parent in list(here.parents)[:6]:
        p = parent / "fixtures" / "products_sample.json"
        if p.exists():
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                return []
    return []


def suggest_synonyms(platform: str, concepts: Optional[List[str]] = None) -> Dict[str, List[SynonymSuggestion]]:
    """Build naive synonym suggestions from fixture tags/brands/options.

    This is intentionally lightweight and deterministic for tests.
    """
    items = _load_fixture_products()
    by_concept: Dict[str, List[SynonymSuggestion]] = defaultdict(list)
    if not items:
        return dict(by_concept)

    # Extract tag-like facets
    for entry in items:
        concept = (entry.get("concept") or "").strip()
        if not concept:
            continue
        if concepts and concept not in concepts:
            continue
        tokens: set[str] = set()
        for key in ("tags", "features", "brand", "material", "style"):
            val = entry.get(key)
            if not val:
                continue
            if isinstance(val, list):
                for it in val:
                    t = normalize_text(str(it))
                    if t and len(t) > 2:
                        tokens.add(t)
            else:
                t = normalize_text(str(val))
                if t and len(t) > 2:
                    tokens.add(t)
        # normalisation linguistique simple
        norm = lambda t: strip_accents(t).lower().strip()
        tokens = {norm(t) for t in tokens}
        # turn into suggestions with basic filtering of too-generic terms
        aliases = [tok for tok in tokens if tok not in {"gift", "bundle", "sale", "discount", "new"}]
        if aliases:
            by_concept[concept].append(SynonymSuggestion(concept=concept, aliases=sorted(aliases)))

    # If LLM embeddings are configured, refine by clustering similar terms
    try:
        settings = get_settings()
        if settings.llm_enabled and (settings.llm_provider or "openai").lower() == "openai":
            for concept, suggs in list(by_concept.items()):
                terms = sorted({a for s in suggs for a in s.aliases})
                if not terms:
                    continue
                vectors = _embed_openai(terms, settings)
                if not vectors:
                    continue
                clusters = _greedy_cluster(vectors, 0.86)
                clustered_aliases: List[str] = []
                for cluster in clusters:
                    # keep full set; could also pick medoid
                    for idx in cluster:
                        clustered_aliases.append(terms[idx])
                merged = sorted(list(dict.fromkeys(clustered_aliases)))
                by_concept[concept] = [SynonymSuggestion(concept=concept, aliases=merged, source="embeddings")]
    except Exception as exc:
        logger.debug("synonyms.embeddings_fallback %s", exc)

    return dict(by_concept)


def merge_write_synonyms(platform: str, suggestions: Dict[str, List[SynonymSuggestion]], out_path: Optional[str] = None) -> Dict[str, object]:
    plat = platform.lower()
    base = Path(out_path) if out_path else (Path("ontology") / plat / "synonyms.yml")
    base.parent.mkdir(parents=True, exist_ok=True)
    existing: Dict[str, object] = {}
    if base.exists():
        try:
            existing = yaml.safe_load(base.read_text(encoding="utf-8")) or {}
        except Exception:
            existing = {}
    cur = dict(existing.get("synonyms", {})) if isinstance(existing, dict) else {}

    # Merge
    for concept, suggs in suggestions.items():
        merged = set(cur.get(concept, []) or [])
        for s in suggs:
            for alias in s.aliases:
                merged.add(alias)
        if merged:
            cur[concept] = sorted(merged)

    payload = {"synonyms": cur}
    base.write_text(yaml.safe_dump(payload, sort_keys=True, allow_unicode=True), encoding="utf-8")
    return {"written": str(base.resolve()), "concepts": len(cur)}


async def suggest_synonyms_live(platform: str, concepts: Optional[List[str]] = None, per_concept_limit: int = 30) -> Dict[str, List[SynonymSuggestion]]:
    """Collect facet-like tokens using platform adapters for richer suggestions.

    Best-effort; gracefully degrades if adapter or network is unavailable.
    """
    from ..adapters.factory import get_adapter  # local import to avoid cycles
    settings = get_settings()
    by_concept: Dict[str, List[SynonymSuggestion]] = defaultdict(list)
    try:
        adapter = get_adapter(platform, settings)
    except Exception:
        return dict(by_concept)

    targets = concepts or (settings.preheat_concepts or [])
    for concept in targets:
        query = concept
        try:
            Filters = type("F", (), {"query": query, "limit": per_concept_limit, "price_min": None, "price_max": None, "offset": 0})
            results = await adapter.search_products(Filters())  # type: ignore
        except Exception:
            results = []
        tokens: set[str] = set()
        for entry in results or []:
            if not isinstance(entry, dict):
                continue
            for key in ("brand", "tags", "features", "options", "material", "style", "vendor", "categories"):
                val = entry.get(key)
                if not val:
                    continue
                if isinstance(val, list):
                    for it in val:
                        t = normalize_text(str(it))
                        if t and len(t) > 2:
                            tokens.add(t)
                elif isinstance(val, dict):
                    edges = val.get("edges") or []
                    for edge in edges:
                        node = edge.get("node", {}) if isinstance(edge, dict) else {}
                        for k in ("title", "name", "value"):
                            v = node.get(k)
                            if v:
                                t = normalize_text(str(v))
                                if t and len(t) > 2:
                                    tokens.add(t)
                else:
                    t = normalize_text(str(val))
                    if t and len(t) > 2:
                        tokens.add(t)
        aliases = [tok for tok in tokens if tok not in {"gift", "bundle", "sale", "discount", "new"}]
        if aliases:
            by_concept[concept].append(SynonymSuggestion(concept=concept, aliases=sorted(set(aliases)), source="adapter"))
    return dict(by_concept)


def _embed_openai(terms: List[str], settings) -> List[List[float]]:
    model = settings.llm_model or "text-embedding-3-small"
    headers = {"Authorization": f"Bearer {settings.llm_api_key}", "Content-Type": "application/json"}
    body = {"model": model, "input": terms}
    try:
        with httpx.Client(timeout=settings.paapi_timeout_seconds) as client:
            resp = client.post("https://api.openai.com/v1/embeddings", headers=headers, json=body)
            resp.raise_for_status()
            data = resp.json()
        return [row["embedding"] for row in data.get("data", [])]
    except Exception as exc:
        logger.warning("synonyms.embed_failed %s", exc)
        return []


def _cosine(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x*y for x, y in zip(a, b))
    na = math.sqrt(sum(x*x for x in a))
    nb = math.sqrt(sum(y*y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def _greedy_cluster(vectors: List[List[float]], thr: float = 0.86) -> List[List[int]]:
    n = len(vectors)
    if n == 0:
        return []
    unassigned = set(range(n))
    clusters: List[List[int]] = []
    while unassigned:
        i = unassigned.pop()
        cluster = [i]
        to_add = []
        for j in list(unassigned):
            if _cosine(vectors[i], vectors[j]) >= thr:
                to_add.append(j)
        for j in to_add:
            unassigned.discard(j)
            cluster.append(j)
        clusters.append(cluster)
    return clusters


__all__ = ["SynonymSuggestion", "suggest_synonyms", "merge_write_synonyms", "suggest_synonyms_live"]
