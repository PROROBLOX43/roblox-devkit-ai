"""Dependency audit: toolchain pins (Rokit/Aftman/Foreman), Wally packages, and code that pulls
code in at runtime (require by asset id, InsertService)."""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Dict, List

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover
    import tomli as tomllib

from ..findings import Finding
from ..project import Project

TOOL_FILES = ("rokit.toml", "aftman.toml", "foreman.toml")
# Latest releases checked when this release was made (see docs/compatibility.md). Older pins work,
# but you miss fixes; this is advice, not an error.
KNOWN_LATEST = {"rojo": "7.7.1", "stylua": "2.6.0", "selene": "0.33.0", "luau-lsp": "1.70.1", "lune": "0.11.2",
                "wally": None, "darklua": None}
SPEC = re.compile(r"^\s*([\w.-]+)/([\w.-]+)@([^\s\"']+)")


def _ver(v: str):
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3])


def _read_toml(path: Path, out: List[Finding]) -> Dict:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, OSError) as e:
        out.append(Finding("error", "invalid-toml", f"Can't parse {path.name}: {e}", path.name))
        return {}


def audit(project: Project) -> Dict:
    out: List[Finding] = []
    tools: List[Dict] = []
    packages: List[Dict] = []
    root = project.root

    for name in TOOL_FILES:
        path = root / name
        if not path.is_file():
            continue
        data = _read_toml(path, out)
        for tool, spec in (data.get("tools") or {}).items():
            spec_str = spec if isinstance(spec, str) else str(spec)
            m = SPEC.match(spec_str)
            version = m.group(3) if m else spec_str
            tools.append({"file": name, "tool": tool, "spec": spec_str})
            latest = KNOWN_LATEST.get(tool.lower())
            if latest and m and _ver(version) < _ver(latest):
                out.append(Finding("info", "tool-outdated", f"{tool} pinned at {version}; {latest} is available.",
                                   name, fix=f"Update the pin and run `{name.split('.')[0]} install`."))
    if not any((root / n).is_file() for n in TOOL_FILES) and project.kind == "rojo":
        out.append(Finding("info", "no-toolchain-file", "No rokit.toml/aftman.toml: teammates and CI may run "
                           "different Rojo/StyLua/Selene versions.", ".",
                           fix="Run `rokit init` and `rokit add rojo-rbx/rojo` (etc.) to pin versions."))

    wally = root / "wally.toml"
    if wally.is_file():
        data = _read_toml(wally, out)
        for section in ("dependencies", "server-dependencies", "dev-dependencies"):
            for alias, spec in (data.get(section) or {}).items():
                packages.append({"section": section, "alias": alias, "spec": spec})
                if isinstance(spec, str) and re.search(r"@\s*\*\s*$|@\s*>=", spec):
                    out.append(Finding("warning", "unpinned-package", f"{alias} = \"{spec}\" accepts any future "
                                       "version.", "wally.toml", fix="Pin a semver range like @1.2.3 (caret by default)."))
        if not (root / "wally.lock").is_file():
            out.append(Finding("info", "no-lockfile", "wally.toml without wally.lock; installs aren't reproducible.",
                               "wally.toml", fix="Run `wally install` and commit wally.lock."))
        packages_dir = root / "Packages"
        if packages_dir.is_dir() and (root / ".gitignore").is_file() and \
                "Packages" not in (root / ".gitignore").read_text(encoding="utf-8", errors="replace"):
            out.append(Finding("info", "packages-committed", "Packages/ isn't in .gitignore.", ".gitignore",
                               fix="Ignore Packages/ and let `wally install` restore it."))

    for script in project.scripts:
        for m in re.finditer(r"\brequire\s*\(\s*(\d{5,})\s*\)", script.code):
            out.append(Finding("error", "runtime-asset-require", f"Loads module asset {m.group(1)} at runtime: its "
                               "code isn't reviewed or versioned with your game.", script.where,
                               script.code.count("\n", 0, m.start()) + 1,
                               fix="Vendor the module (or install it with Wally) so its code is in your repo."))
        for m in re.finditer(r":\s*LoadAsset(Version)?\s*\(", script.code):
            out.append(Finding("warning", "insertservice-loadasset", "InsertService loads assets at runtime.",
                               script.where, script.code.count("\n", 0, m.start()) + 1,
                               fix="Make sure the asset ids are yours and pinned; prefer packaged assets."))
    return {"tools": tools, "packages": packages, "findings": out}
