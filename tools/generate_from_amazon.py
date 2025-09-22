from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "curateur-cadeaux" / "backend"
sys.path.insert(0, str(BACKEND_ROOT))

from app.admin.generate_from_amazon import rebuild_generated  # type: ignore  # noqa: E402
from app.config import Settings, get_settings  # type: ignore  # noqa: E402

log = logging.getLogger("tools.generate_from_amazon")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Regenerate generated/* data for Amazon using PA-API SearchItems."
    )
    parser.add_argument(
        "--generated-dir",
        dest="generated_dir",
        help="Override output directory (defaults to settings.GENERATED_DIR).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run queries but do not write files (logs only).",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    settings = get_settings()
    if args.generated_dir:
        settings = settings.model_copy(update={"generated_dir": args.generated_dir})

    log.info(
        "generating metadata",
        extra={"generated_dir": settings.generated_dir, "paapi_enabled": settings.paapi_enabled},
    )

    if not settings.paapi_enabled:
        log.warning("PA-API credentials incomplete. Aborting generation.")
        sys.exit(1)

    if args.dry_run:
        log.info("Dry-run enabled; the Amazon generator will not write any files.")

    result = rebuild_generated(settings, dry_run=args.dry_run)
    if args.dry_run:
        log.info("Dry-run result: %s", result)
    else:
        log.info("Generated data written", extra=result)
        print(f"generated_at: {result.get('generated_at')}")
        print(f"categories: {result.get('categories')}")
        print(f"output: {result.get('output')}")


if __name__ == "__main__":
    main()
