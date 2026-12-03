"""Filesystem boundary for every tool.

The server only reads inside approved roots, and only ever writes inside `<root>/.devkit/`.
Roots come from, in order:
  1. ROBLOX_DEVKIT_ROOTS  (os.pathsep-separated list)
  2. CLAUDE_PROJECT_DIR   (set by Claude Code for plugin MCP servers)
  3. the current working directory
There is no delete operation and no shell anywhere in this server.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional


class SandboxError(Exception):
    """A path is outside the approved project roots."""


def approved_roots() -> List[Path]:
    raw = os.environ.get("ROBLOX_DEVKIT_ROOTS", "").strip()
    if raw:
        roots = [Path(p).expanduser() for p in raw.split(os.pathsep) if p.strip()]
    elif os.environ.get("CLAUDE_PROJECT_DIR"):
        roots = [Path(os.environ["CLAUDE_PROJECT_DIR"])]
    else:
        roots = [Path.cwd()]
    return [r.resolve() for r in roots]


def _inside(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def resolve(path: Optional[str] = None, *, must_exist: bool = True) -> Path:
    """Resolve a user-supplied path (relative paths are relative to the first root) and make sure
    it stays inside an approved root, following symlinks."""
    roots = approved_roots()
    if not path:
        candidate = roots[0]
    else:
        p = Path(path).expanduser()
        candidate = p if p.is_absolute() else roots[0] / p
    real = candidate.resolve()
    if not any(_inside(real, r) for r in roots):
        allowed = ", ".join(str(r) for r in roots)
        raise SandboxError(f"'{path}' is outside the approved project folders ({allowed}). "
                           "Set ROBLOX_DEVKIT_ROOTS to allow another folder.")
    if must_exist and not real.exists():
        raise SandboxError(f"'{path}' does not exist.")
    return real


def root_for(path: Path) -> Path:
    for r in approved_roots():
        if _inside(path, r):
            return r
    raise SandboxError(f"'{path}' is outside the approved project folders.")


def devkit_dir(project: Path) -> Path:
    """The only place this server writes: <project>/.devkit/ (created on demand)."""
    d = resolve(str(project)) / ".devkit"
    d.mkdir(exist_ok=True)
    return d
