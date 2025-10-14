from __future__ import annotations

import argparse
import json
from pathlib import Path
from ..config import get_settings
from ..services.ontology_validation import run_validator


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate ontologies (syntax + empirical)")
    parser.add_argument("--platform", required=True)
    parser.add_argument("--version", required=False)
    parser.add_argument("--out", required=False)
    args = parser.parse_args()

    settings = get_settings()
    version = args.version or settings.ontology_version
    base = Path(settings.ontology_base_dir) / args.platform / version
    out_dir = args.out or str(base)
    result = run_validator(str(base), out_dir, settings.ontology_min_coverage)
    ok = bool(result.get("syntax", {}).get("ok", False)) and bool(result.get("empirical", {}).get("ok", False))
    print(json.dumps({"status": "ok" if ok else "error", "report": result}, indent=2))
    if not ok:
        raise SystemExit(1)


if __name__ == "__main__":  # pragma: no cover
    main()
