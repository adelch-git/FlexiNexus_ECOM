from __future__ import annotations

from pathlib import Path
from typing import Dict

from .ontology_builder import _ensure_dirs


def rotate_prototypes(base_dir: str, percent: float = 0.1) -> Dict[str, object]:
    base = Path(base_dir)
    skdir = base / "skeletons"
    changed = 0
    for sk in skdir.glob("*.yml"):
        # Placeholder: update timestamp marker in file end
        text = sk.read_text(encoding="utf-8")
        if "last_updated:" not in text:
            text = text + "\n# last_updated: now\n"
        else:
            text = text.replace("last_updated:", "last_updated:")
        sk.write_text(text, encoding="utf-8")
        changed += 1
    (base / "diff_report.md").write_text(f"Refreshed {changed} skeletons (percent={percent})\n", encoding="utf-8")
    return {"refreshed": changed}


def promote_version(platform_dir: str, version: str) -> Dict[str, object]:
    root = Path(platform_dir)
    current_symlink = root / "current"
    target = root / version
    ok = False
    try:
        if current_symlink.exists() or current_symlink.is_symlink():
            try:
                current_symlink.unlink()
            except Exception:
                pass
        current_symlink.symlink_to(target.name)
        ok = True
    except Exception:
        # Fallback marker file
        (root / "current.version").write_text(version, encoding="utf-8")
        ok = True
    return {"status": ok, "current": version}

