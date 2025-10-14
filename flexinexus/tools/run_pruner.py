from __future__ import annotations

import argparse
import json
from pathlib import Path
import yaml
from ..config import get_settings
from ..services.pruner import suggest_prune, PruneThresholds


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Concept Pruner")
    parser.add_argument("--platform", required=True)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    settings = get_settings()
    plat = args.platform.lower()
    th = PruneThresholds(min_coverage=5, min_ctr=settings.pruner_ctr_thresholds.get(plat, 0.05), max_p95_ms=settings.pruner_max_p95_ms)
    report = suggest_prune(plat, th)
    if args.write:
        # Set status=inactive in versioned concepts.yml if present
        concepts_path = Path(settings.ontology_base_dir) / plat / settings.ontology_version / "concepts.yml"
        if concepts_path.exists():
            data = yaml.safe_load(concepts_path.read_text(encoding="utf-8")) or {}
            cs = data.get("concepts") or []
            pruned = set(report.get("suggest_prune", {}).get("concepts", []))
            for c in cs:
                if c.get("id") in pruned:
                    c["status"] = "inactive"
            concepts_path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    print(json.dumps({"status": "ok", "report": report}, indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()

