"""project_snapshot: zip the project's source into <root>/.devkit/snapshots and compare against it.

Gives a cheap undo point before big changes and a precise list of what a session changed.
Never deletes anything.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import zipfile
from pathlib import Path
from typing import Dict, List, Optional

from ..project import SKIP_DIRS
from ..sandbox import devkit_dir

INCLUDE_EXT = (".luau", ".lua", ".json", ".toml", ".md", ".rbxlx", ".rbxmx", ".txt", ".yml", ".yaml", ".csv")
MAX_FILE = 20_000_000


def _files(root: Path) -> List[Path]:
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        for fn in sorted(filenames):
            p = Path(dirpath) / fn
            if fn.endswith(INCLUDE_EXT) or fn in (".devkit.json", ".gitignore", ".luaurc"):
                try:
                    if p.stat().st_size <= MAX_FILE:
                        out.append(p)
                except OSError:
                    pass
    for extra in (".devkit.json", ".gitignore", ".luaurc"):
        p = root / extra
        if p.is_file() and p not in out:
            out.append(p)
    return out


def _hash(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def create(root: Path, label: str = "") -> Dict:
    snaps = devkit_dir(root) / "snapshots"
    snaps.mkdir(exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    safe = re.sub(r"[^\w-]+", "-", label).strip("-")[:40]
    name = f"{stamp}-{safe}" if safe else stamp
    files = _files(root)
    manifest = {"created": stamp, "label": label, "files": {}}
    zpath = snaps / f"{name}.zip"
    with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for p in files:
            rel = p.relative_to(root).as_posix()
            z.write(p, rel)
            manifest["files"][rel] = _hash(p)
        z.writestr(".devkit-snapshot.json", json.dumps(manifest, indent=1))
    (snaps / f"{name}.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return {"snapshot": name, "zip": str(zpath), "files": len(files), "bytes": zpath.stat().st_size}


def list_snapshots(root: Path) -> List[str]:
    snaps = root / ".devkit" / "snapshots"
    if not snaps.is_dir():
        return []
    return sorted(p.stem for p in snaps.glob("*.json"))


def compare(root: Path, name: Optional[str] = None) -> Dict:
    names = list_snapshots(root)
    if not names:
        raise ValueError("No snapshots yet. Create one first.")
    name = name or names[-1]
    if name not in names:
        raise ValueError(f"No snapshot named '{name}'. Available: {', '.join(names[-10:])}")
    old = json.loads((root / ".devkit" / "snapshots" / f"{name}.json").read_text(encoding="utf-8"))["files"]
    now = {p.relative_to(root).as_posix(): _hash(p) for p in _files(root)}
    return {
        "snapshot": name,
        "added": sorted(set(now) - set(old)),
        "removed": sorted(set(old) - set(now)),
        "changed": sorted(k for k in set(now) & set(old) if now[k] != old[k]),
        "unchanged": len([k for k in set(now) & set(old) if now[k] == old[k]]),
    }
