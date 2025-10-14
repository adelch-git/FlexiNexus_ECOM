from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from ..adapters.shopify import ShopifyAdapter


def _slug(text: str) -> str:
    return "-".join(str(text or "").strip().lower().split())


async def build_shopify_ontology(
    out_dir: str | Path,
    adapter: ShopifyAdapter,
    *,
    max_concepts: int = 500,
) -> Dict[str, Any]:
    """Auto-generate a minimal plug-and-play ontology for Shopify.

    - Concepts mapped from Collections and Product Types
    - Seasonal occasion rules (Noël/Christmas)
    - Simple personas (kids/teens/senior)
    - Mapping uses collection IDs/handles and product_type slugs
    """

    taxonomy = await adapter.extract_taxonomy()
    collections = list(taxonomy.get("collections", []) or [])
    product_types = list(taxonomy.get("product_types", []) or [])

    # Cap to avoid exploding
    collections = collections[:max_concepts]
    product_types = product_types[:max_concepts]

    # Build concepts.yml
    concepts: Dict[str, Any] = {}

    def _kw_from_handle(handle: str) -> List[str]:
        parts = [p for p in (handle or "").replace("_", "-").split("-") if p]
        return list(dict.fromkeys([handle, *parts]))

    for col in collections:
        title = str(col.get("title") or "").strip() or "collection"
        handle = str(col.get("handle") or _slug(title))
        name = title
        include_keywords = _kw_from_handle(handle)
        if title:
            include_keywords.append(title)
        concepts[name] = {
            "synonyms": [handle, title],
            "include_keywords": list(dict.fromkeys([kw for kw in include_keywords if kw])),
            "categories_ref": [],
            "exclude_keywords": [],
        }

    for pt in product_types:
        title = str(pt.get("title") or pt.get("handle") or "").strip()
        if not title:
            continue
        handle = str(pt.get("handle") or _slug(title))
        include_keywords = _kw_from_handle(handle)
        include_keywords.append(title)
        if title not in concepts:
            concepts[title] = {
                "synonyms": [handle, title],
                "include_keywords": list(dict.fromkeys([kw for kw in include_keywords if kw])),
                "categories_ref": [],
                "exclude_keywords": [],
            }

    concepts_yaml = {
        "concepts": concepts,
        "relations": {
            "pere": {"synonyms": ["papa", "father"]},
            "mere": {"synonyms": ["maman", "mother"]},
            "ami": {"synonyms": ["friend"]},
        },
        "occasions": {
            "noel": {
                "synonyms": ["christmas", "xmas", "fêtes"],
                "prefer": ["gift", "bundle", "festive", "stocking", "advent"],
                "categories": [],
            }
        },
        "personas": {
            "kids": {"rules": {"prefer": ["kids", "enfant"], "avoid": ["sharp", "fragile"], "max_weight_kg": 1.5}},
            "teens": {"rules": {"prefer": ["gaming", "photo", "fashion"]}},
            "senior": {"rules": {"prefer": ["easy", "simple"], "avoid": ["complex"]}},
        },
    }

    # Build mapping.yml (concept -> list of category identifiers)
    # Use collection handles and product_type handles as identifiers
    categories_map: Dict[str, List[str]] = {}
    for col in collections:
        title = str(col.get("title") or "").strip()
        handle = str(col.get("handle") or _slug(title))
        if not title:
            continue
        categories_map.setdefault(title, []).append(f"collection:{handle}")

    for pt in product_types:
        title = str(pt.get("title") or pt.get("handle") or "").strip()
        handle = str(pt.get("handle") or _slug(title))
        if not title:
            continue
        categories_map.setdefault(title, []).append(f"product_type:{handle}")

    mapping_yaml = {
        "concept_mapping": {},
        "categories": categories_map,
    }

    # Write to disk
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "concepts.yml").open("w", encoding="utf-8") as fh:
        yaml.safe_dump(concepts_yaml, fh, sort_keys=True, allow_unicode=True)
    with (out / "mapping.yml").open("w", encoding="utf-8") as fh:
        yaml.safe_dump(mapping_yaml, fh, sort_keys=True, allow_unicode=True)

    return {
        "collections": len(collections),
        "product_types": len(product_types),
        "concepts": len(concepts),
        "out_dir": str(out.resolve()),
    }

