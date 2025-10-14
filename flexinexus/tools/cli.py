from __future__ import annotations

import argparse
import asyncio
import json
import sys
from typing import Any, Dict

from ..config import get_settings


async def cmd_adapters_health(args: argparse.Namespace) -> int:
    from ..adapters import get_adapter
    settings = get_settings()
    plat = args.platform.lower()
    try:
        adapter = get_adapter(plat, settings)
    except Exception as exc:
        print(json.dumps({"status": "error", "error": f"adapter_unavailable: {exc}"}))
        return 2
    # Basic smoke: taxonomy extraction if supported
    status: Dict[str, Any] = {"platform": plat, "status": "ok"}
    try:
        if hasattr(adapter, "extract_taxonomy"):
            tx = await adapter.extract_taxonomy()  # type: ignore
            status["taxonomy_keys"] = list((tx or {}).keys())
    except Exception as exc:
        status["status"] = "degraded"
        status["error"] = str(exc)
    print(json.dumps(status, ensure_ascii=False))
    return 0 if status.get("status") == "ok" else 1


async def cmd_ontology_generate(args: argparse.Namespace) -> int:
    from ..adapters import get_adapter
    from wrappers.gift_genie.engine.ontology.universal_generator import UniversalOntologyGenerator, GenerationConfig
    from ..services.ontology_builder import write_yaml_from_ontology

    settings = get_settings()
    plat = args.platform.lower()
    out = args.out or f"ontology/{plat}"

    try:
        adapter = get_adapter(plat, settings)
    except Exception as exc:
        print(json.dumps({"status": "error", "error": f"adapter_unavailable: {exc}"}))
        return 2

    cfg = GenerationConfig(
        max_concepts=args.max_concepts,
        use_embeddings=True,
        use_ml_clustering=True,
        clustering_method=args.clustering_method,
    )
    gen = UniversalOntologyGenerator(cfg)
    ontology = await gen.generate_ontology(adapter)
    report = write_yaml_from_ontology(plat, ontology, out)
    print(json.dumps({"status": "success", "report": report}, ensure_ascii=False))
    return 0


async def cmd_preheat(args: argparse.Namespace) -> int:
    # Simple placeholder: can be extended per platform
    from ..admin.preheat import preheat_ebay
    from ..services.ontology import map_slots_to_queries
    from ..models.slots import SlotResponse
    plat = args.platform.lower()
    if plat != "ebay":
        print(json.dumps({"status": "error", "error": "preheat currently supports ebay only"}))
        return 2
    concept = args.concept
    slot = SlotResponse(relation="autre", interests=[concept], occasion="none", mode="gift")
    mapped = map_slots_to_queries(slot, plat, concept)
    kws = mapped.get("keywords_inc") or [concept]
    cats = mapped.get("category_ids") or []
    n = preheat_ebay(concept, kws, cats, args.top)
    print(json.dumps({"status": "success", "platform": plat, "concept": concept, "items": n}))
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="GiftGenie CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_health = sub.add_parser("adapters:health", help="Check adapter health")
    p_health.add_argument("--platform", required=True, choices=["amazon", "ebay", "shopify"])
    p_health.set_defaults(func=cmd_adapters_health)

    p_gen = sub.add_parser("ontology:generate", help="Generate ontology and write YAML")
    p_gen.add_argument("--platform", required=True, choices=["amazon", "ebay", "shopify"])
    p_gen.add_argument("--out", default=None)
    p_gen.add_argument("--max-concepts", type=int, default=200)
    p_gen.add_argument("--clustering-method", choices=["kmeans", "dbscan", "hierarchical"], default="kmeans")
    p_gen.set_defaults(func=cmd_ontology_generate)

    p_pre = sub.add_parser("preheat", help="Preheat catalog cache")
    p_pre.add_argument("--platform", required=True, choices=["ebay"])
    p_pre.add_argument("--concept", required=True)
    p_pre.add_argument("--top", type=int, default=50)
    p_pre.set_defaults(func=cmd_preheat)

    args = parser.parse_args()
    try:
        rc = asyncio.run(args.func(args))
    except KeyboardInterrupt:
        rc = 130
    sys.exit(rc)


if __name__ == "__main__":  # pragma: no cover
    main()

