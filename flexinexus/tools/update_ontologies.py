from __future__ import annotations

import argparse
import json
from pathlib import Path
from ..config import get_settings
from ..services.ontology_updater import rotate_prototypes


def main() -> None:
    parser = argparse.ArgumentParser(description="Incrementally update ontologies")
    parser.add_argument("--platform", required=True)
    parser.add_argument("--percent", type=float, default=0.1)
    args = parser.parse_args()
    settings = get_settings()
    base = Path(settings.ontology_base_dir) / args.platform / settings.ontology_version
    report = rotate_prototypes(str(base), args.percent)
    print(json.dumps({"status": "ok", "report": report}, indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()

