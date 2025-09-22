from __future__ import annotations

import logging
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List

import yaml
from fastapi import APIRouter, Depends, HTTPException

from ..config import Settings, get_settings
from ..models.products import Product
from ..services.paapi_client import AmazonPAAPIClient
from ..utils.normalizer import normalize_text

logger = logging.getLogger("app.admin.generate")

router = APIRouter(tags=["admin"])

GENERATION_SEEDS: List[Dict[str, object]] = [
    {
        "category_ref": "SportsAndOutdoors>Fishing",
        "keywords": ["cadeau peche", "accessoires peche"],
        "browse_nodes": [340924031],
    },
    {
        "category_ref": "Grocery>GourmetFood",
        "keywords": ["coffret gastronomie luxe", "caviar truffe"],
        "browse_nodes": [3760909031],
    },
    {
        "category_ref": "Kitchen>PremiumCookware",
        "keywords": ["cuisine premium", "robot cuisine haut de gamme"],
        "browse_nodes": [57686031],
    },
    {
        "category_ref": "Electronics>SimpleTech",
        "keywords": ["gadgets simples", "technologie facile"],
        "browse_nodes": [13921051],
    },
    {
        "category_ref": "Beauty>Wellness",
        "keywords": ["coffret bien-etre", "spa detente"],
        "browse_nodes": [1924203031],
    },
]

STOP_WORDS = {"the", "for", "and", "avec", "pour", "kit", "set", "lot"}

ATTRIBUTE_KEYWORDS = {
    "premium": ["premium", "luxe", "haut de gamme", "deluxe"],
    "material": ["acier", "inox", "bois", "cuivre", "coton", "lin", "soie", "cuir"],
    "audience": ["senior", "adulte", "enfant", "ado"],
    "experience": ["coffret", "degustation", "artisan", "bio"],
}


def _tokenize(text: str) -> List[str]:
    clean = re.sub(r"[^a-zA-Z0-9\s]", " ", normalize_text(text))
    return [tok for tok in clean.split() if tok and tok not in STOP_WORDS]


def _ngrams(tokens: List[str], n: int) -> Iterable[str]:
    for idx in range(len(tokens) - n + 1):
        yield " ".join(tokens[idx : idx + n])


def _collect_keywords(products: List[Product]) -> List[str]:
    counter: Counter[str] = Counter()
    for product in products:
        tokens = _tokenize(product.title)
        for feature in product.features:
            tokens += _tokenize(feature)
        for n in (1, 2, 3):
            for gram in _ngrams(tokens, n):
                if len(gram) < 3:
                    continue
                counter[gram] += 1
    return [kw for kw, _ in counter.most_common(25)]


def _collect_attributes(products: List[Product]) -> Dict[str, List[str]]:
    attributes: Dict[str, set] = defaultdict(set)
    for product in products:
        text_blobs = [product.title, *product.features]
        for blob in text_blobs:
            lowered = normalize_text(blob)
            for label, variants in ATTRIBUTE_KEYWORDS.items():
                for variant in variants:
                    if variant in lowered:
                        attributes[label].add(variant)
    return {label: sorted(values) for label, values in attributes.items()}


def _collect_browse_nodes(products: List[Product]) -> List[int]:
    nodes: set[int] = set()
    for product in products:
        for node in product.browse_node_ids:
            nodes.add(node)
    return sorted(nodes)


def _build_category_payload(settings: Settings, client: AmazonPAAPIClient) -> Dict[str, object]:
    categories: Dict[str, Dict[str, object]] = {}
    keyword_map: Dict[str, Dict[str, List[str]]] = {}
    attributes_map: Dict[str, Dict[str, List[str]]] = {}

    for seed in GENERATION_SEEDS:
        category_ref = str(seed["category_ref"])
        products = client.search_products(
            browse_nodes=seed.get("browse_nodes"),
            keywords=seed.get("keywords"),
            max_pages=2,
            marketplace="FR",
        )
        if not products:
            logger.warning("admin.generate.no_products %s", category_ref)
            continue
        keywords = _collect_keywords(products)
        attrs = _collect_attributes(products)
        browse_nodes = _collect_browse_nodes(products)
        categories[category_ref] = {
            "browse_nodes": browse_nodes,
            "sample_size": len(products),
        }
        keyword_map[category_ref] = {
            "include": keywords[:20],
            "exclude": [],
        }
        preferred = set(attrs.get("premium", [])) | set(attrs.get("experience", [])) | set(attrs.get("material", []))
        avoidance = set(attrs.get("audience", []))
        attributes_map[category_ref] = {
            "prefer": sorted(preferred),
            "avoid": sorted(avoidance),
        }

    generated_at = datetime.utcnow().isoformat() + "Z"
    return {
        "generated_at": generated_at,
        "categories": categories,
        "keywords": keyword_map,
        "attributes": attributes_map,
    }


def write_generated_files(base_dir: Path, data: Dict[str, object]) -> None:
    base_dir.mkdir(parents=True, exist_ok=True)
    categories_path = base_dir / "categories.yml"
    keywords_path = base_dir / "keywords_by_category.yml"
    attributes_path = base_dir / "attribute_hints.yml"

    categories_payload = {
        "generated_at": data.get("generated_at"),
        "categories": data.get("categories", {}),
    }
    keywords_payload = {
        "generated_at": data.get("generated_at"),
        "keywords": data.get("keywords", {}),
    }
    attributes_payload = {
        "generated_at": data.get("generated_at"),
        "attributes": data.get("attributes", {}),
    }

    categories_path.write_text(yaml.safe_dump(categories_payload, sort_keys=True, allow_unicode=True), encoding="utf-8")
    keywords_path.write_text(yaml.safe_dump(keywords_payload, sort_keys=True, allow_unicode=True), encoding="utf-8")
    attributes_path.write_text(yaml.safe_dump(attributes_payload, sort_keys=True, allow_unicode=True), encoding="utf-8")


def rebuild_generated(settings: Settings, *, dry_run: bool = False) -> Dict[str, object]:
    client = AmazonPAAPIClient(settings)
    data = _build_category_payload(settings, client)
    base_dir = Path(settings.generated_dir or "generated")
    if not dry_run:
        write_generated_files(base_dir, data)
    return {
        "categories": len(data.get("categories", {})),
        "generated_at": data.get("generated_at"),
        "output": str(base_dir.resolve()),
        "dry_run": dry_run,
    }


@router.post("/rebuild-generated")
def rebuild_generated_endpoint(settings: Settings = Depends(get_settings)) -> Dict[str, object]:
    if not settings.enable_admin:
        raise HTTPException(status_code=403, detail="Admin endpoints disabled")
    if not settings.paapi_enabled:
        raise HTTPException(status_code=412, detail="PA-API credentials missing")
    result = rebuild_generated(settings)
    return {"status": "ok", **result}


__all__ = ["router", "rebuild_generated"]
