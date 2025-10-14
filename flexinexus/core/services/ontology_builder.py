from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from ..config import get_settings
from ..utils.fileio import atomic_write_text
from ..utils.yaml_schemas import Skeleton, ConceptsYAML, ConceptEntry, MappingsYAML, SynonymsYAML


@dataclass
class BuildReport:
    platform: str
    out_dir: str
    concepts: int
    files_created: List[str]
    coverage_estimate: float


def _ensure_dirs(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def _write_yaml(path: Path, data: dict) -> None:
    import yaml
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")


def generate_versioned_structure(platform: str, out_dir: str, concepts_source: Optional[Dict[str, object]] = None, dry_run: bool = False) -> Dict[str, object]:
    """Create versioned ontology structure and minimal skeletons from existing concept config.

    This is a pragmatic builder: if 'concepts_source' provided, use its keys as base concepts.
    Otherwise, create a couple of placeholder concepts to satisfy pipeline.
    """
    settings = get_settings()
    plat = platform.lower()
    base = Path(out_dir)
    if not dry_run:
        _ensure_dirs(base / "skeletons")
        _ensure_dirs(base / "delta")

    # Build concepts list
    concept_ids: List[str] = []
    files: List[str] = []
    if concepts_source and isinstance(concepts_source, dict):
        concept_ids = [str(k).replace(" ", "_") for k in list(concepts_source.keys())[: settings.ontology_max_concepts]]
    else:
        concept_ids = ["starter-concept-a", "starter-concept-b"]

    # concepts.yml
    concepts_yaml = ConceptsYAML(version=settings.ontology_version, concepts=[
        ConceptEntry(id=cid, label=cid.replace("_", " ").title(), status="active", tags=[plat]) for cid in concept_ids
    ])
    if not dry_run:
        atomic_write_text(base / "concepts.yml", _to_yaml(concepts_yaml.model_dump()))
        files.append("concepts.yml")

    # mappings.yml
    mappings = MappingsYAML(canonical={cid: {plat: [cid]} for cid in concept_ids})
    if not dry_run:
        atomic_write_text(base / "mappings.yml", _to_yaml(mappings.model_dump()))
        files.append("mappings.yml")

    # synonyms.yml
    synonyms = SynonymsYAML(concepts={cid: {"include": [cid.replace("_", " ")], "exclude": []} for cid in concept_ids}, facets={})
    if not dry_run:
        atomic_write_text(base / "synonyms.yml", _to_yaml(synonyms.model_dump()))
        files.append("synonyms.yml")

    # skeletons
    for cid in concept_ids:
        sk = Skeleton(
            version=settings.ontology_version,
            platform=plat,  # type: ignore[arg-type]
            skeleton_id=cid,
            intention={
                "label": cid.replace("_", " ").title(),
                "description": f"Auto-generated skeleton for {cid}",
                "personas": [],
                "context": ["gift"],
                "constraints": {}
            },
            catalog_hooks={"categories": [], "facets": {"include": [], "exclude": []}},
            quality_gates={"min_rating": 4.0, "min_reviews": 10, "brand_whitelist": []},
            prototypes={"positive_item_ids": [], "negative_item_ids": []},
            signals={},
        )
        if not dry_run:
            atomic_write_text(base / "skeletons" / f"{cid}.yml", _to_yaml({"skeleton": sk.model_dump()}))
            files.append(f"skeletons/{cid}.yml")

    if not dry_run:
        delta_file = base / "delta" / "ontology_delta.yml"
        atomic_write_text(delta_file, _to_yaml({"candidates": []}))
        files.append("delta/ontology_delta.yml")

    return {
        "concepts": len(concept_ids),
        "files": files,
        "coverage_estimate": min(1.0, len(concept_ids) / float(settings.ontology_max_concepts or 1))
    }


def _to_yaml(data: dict) -> str:
    import yaml
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True)


def write_yaml_from_ontology(platform: str, ontology: object, out_dir: str) -> dict:
    """Write standardized YAML files from a generated ontology structure.

    Expected ontology object provides attributes:
      - concepts: Dict[str, ConceptCandidate-like with .keywords, .synonyms]
      - categories_mapping: Dict[str, List[str]]
      - quality_metrics: Dict[str, Any]
      - generation_metadata: Dict[str, Any]
    """
    from dataclasses import asdict, is_dataclass
    plat = str(platform).lower()
    base = Path(out_dir)
    _ensure_dirs(base)

    # Build concepts.yml
    concepts_map: dict = {}
    for name, concept in getattr(ontology, "concepts", {}).items():
        kw = []
        syns = []
        try:
            if is_dataclass(concept):
                d = asdict(concept)
            elif isinstance(concept, dict):
                d = concept
            else:
                d = concept.__dict__
        except Exception:
            d = {}
        kw = list(dict.fromkeys([str(x) for x in d.get("keywords", []) if x]))[:10]
        syns = list(dict.fromkeys([str(x) for x in d.get("synonyms", []) if x]))[:10]
        concepts_map[name] = {
            "synonyms": syns or [name],
            "include_keywords": kw,
            "categories_ref": [],
            "exclude_keywords": [],
        }

    concepts_yaml = {
        "version": "1.0",
        "concepts": concepts_map,
    }
    atomic_write_text(base / "concepts.yml", _to_yaml(concepts_yaml))

    # Build mapping.yml
    mapping = {
        "version": "1.0",
        "concept_mapping": {},
        "categories": getattr(ontology, "categories_mapping", {}),
    }
    atomic_write_text(base / "mapping.yml", _to_yaml(mapping))

    # Build synonyms.yml
    syn_concepts = {
        name: {"include": (conf.get("synonyms", []) or [name]) + (conf.get("include_keywords", []) or []), "exclude": []}
        for name, conf in concepts_map.items()
    }
    synonyms = {"concepts": syn_concepts, "facets": {}}
    atomic_write_text(base / "synonyms.yml", _to_yaml(synonyms))

    # Quality report
    try:
        quality = getattr(ontology, "quality_metrics", {})
        meta = getattr(ontology, "generation_metadata", {})
        atomic_write_text(base / "quality_report.json", json.dumps({"quality": quality, "meta": meta}, ensure_ascii=False, indent=2))
    except Exception:
        pass

    return {
        "concepts": len(concepts_map),
        "mappings": len(getattr(ontology, "categories_mapping", {})),
        "files": ["concepts.yml", "mapping.yml", "synonyms.yml", "quality_report.json"],
        "out_dir": str(base)
    }
