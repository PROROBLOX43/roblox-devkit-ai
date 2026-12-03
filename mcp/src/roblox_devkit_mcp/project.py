"""Loads a Roblox project into a common model, whatever its shape:

- a Rojo project (`default.project.json` or any `*.project.json`)
- a plain folder of .luau / .lua files
- a place or model file saved as XML (`.rbxlx` / `.rbxmx`)

Binary `.rbxl` / `.rbxm` files can't be read; the model reports them so the user can
re-save as XML or use Rojo.
"""
from __future__ import annotations

import fnmatch
import json
import os
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from .luau_text import strip_comments_and_strings

SCRIPT_CLASSES = {"Script", "LocalScript", "ModuleScript"}
LUAU_EXTS = (".luau", ".lua")
SKIP_DIRS = {".git", "node_modules", ".devkit", ".venv", "__pycache__", "Packages", "ServerPackages",
             "DevPackages", "_Index", "build", "dist"}
SERVER_SERVICES = {"ServerScriptService", "ServerStorage"}
CLIENT_SERVICES = {"StarterPlayer", "StarterPlayerScripts", "StarterCharacterScripts", "StarterGui", "ReplicatedFirst",
                   "StarterPack"}
MAX_SCRIPT_BYTES = 2_000_000


@dataclass
class Script:
    path: str  # DataModel-style path where known (game.ServerScriptService.Shop), else relative file path
    file: Optional[str]  # filesystem path relative to project root (None for scripts inside a place file)
    class_name: str  # Script / LocalScript / ModuleScript
    context: str  # server / client / shared
    source: str
    run_context: Optional[str] = None  # Script.RunContext from place files (Legacy/Server/Client)
    _stripped: Optional[str] = field(default=None, repr=False)
    _no_comments: Optional[str] = field(default=None, repr=False)

    @property
    def code(self) -> str:
        """Source with comments and string contents blanked (line numbers preserved)."""
        if self._stripped is None:
            self._stripped = strip_comments_and_strings(self.source)
        return self._stripped

    @property
    def code_with_strings(self) -> str:
        """Source with only comments blanked; use for patterns that need string literals (GetService("X"))."""
        if self._no_comments is None:
            self._no_comments = strip_comments_and_strings(self.source, keep_strings=True)
        return self._no_comments

    @property
    def where(self) -> str:
        return self.file or self.path

    @property
    def lines(self) -> int:
        return self.source.count("\n") + 1 if self.source else 0


@dataclass
class PlaceStats:
    file: str
    class_counts: Counter = field(default_factory=Counter)
    unanchored_parts: int = 0
    shadow_lights: int = 0
    high_rate_emitters: List[str] = field(default_factory=list)
    streaming_enabled: Optional[bool] = None
    remote_names: List[str] = field(default_factory=list)
    generic_names: Counter = field(default_factory=Counter)

    def as_dict(self) -> dict:
        parts = sum(v for k, v in self.class_counts.items() if k in BASE_PART_CLASSES)
        return {
            "file": self.file,
            "instances": sum(self.class_counts.values()),
            "base_parts": parts,
            "unanchored_parts": self.unanchored_parts,
            "mesh_parts": self.class_counts.get("MeshPart", 0),
            "scripts": sum(self.class_counts.get(c, 0) for c in SCRIPT_CLASSES),
            "lights_with_shadows": self.shadow_lights,
            "particle_emitters": self.class_counts.get("ParticleEmitter", 0),
            "high_rate_emitters": self.high_rate_emitters[:20],
            "decals_and_textures": self.class_counts.get("Decal", 0) + self.class_counts.get("Texture", 0),
            "streaming_enabled": self.streaming_enabled,
            "remotes": len(self.remote_names),
            "top_classes": self.class_counts.most_common(12),
        }


BASE_PART_CLASSES = {"Part", "MeshPart", "WedgePart", "CornerWedgePart", "TrussPart", "UnionOperation",
                     "SpawnLocation", "Seat", "VehicleSeat", "NegateOperation", "IntersectOperation", "PartOperation"}
GENERIC_NAMES = {"Part", "Model", "Script", "LocalScript", "ModuleScript", "MeshPart", "Union", "Folder"}


@dataclass
class Project:
    root: Path
    kind: str  # rojo / folder / place
    scripts: List[Script] = field(default_factory=list)
    places: List[PlaceStats] = field(default_factory=list)
    rojo_project: Optional[str] = None
    rojo_tree: Optional[dict] = None
    unreadable: List[str] = field(default_factory=list)
    config: dict = field(default_factory=dict)
    problems: List[dict] = field(default_factory=list)

    def rel(self, p: Path) -> str:
        try:
            return p.relative_to(self.root).as_posix()
        except ValueError:
            return p.as_posix()

    def scripts_in(self, context: Optional[str] = None) -> List[Script]:
        return [s for s in self.scripts if context is None or s.context == context]


# ---------------------------------------------------------------- config

DEFAULT_CONFIG = {
    "ignore": [],
    "conventions": {"module_case": "PascalCase", "script_case": "PascalCase", "remote_case": "PascalCase",
                    "extension": ".luau"},
    "budgets": {"profile": "mobile", "importance": "standard"},
    "max_prints": 10,
}


def load_config(root: Path) -> dict:
    """Optional `.devkit.json` in the project root, merged over defaults."""
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    path = root / ".devkit.json"
    if path.is_file():
        user = json.loads(path.read_text(encoding="utf-8"))
        for key, value in user.items():
            if isinstance(value, dict) and isinstance(cfg.get(key), dict):
                cfg[key].update(value)
            else:
                cfg[key] = value
    return cfg


def _ignored(rel: str, patterns: Iterable[str]) -> bool:
    return any(fnmatch.fnmatch(rel, pat) for pat in patterns)


# ---------------------------------------------------------------- filesystem scripts

def classify_file(name: str) -> str:
    stem = name.rsplit(".", 1)[0]
    if stem.endswith(".server"):
        return "Script"
    if stem.endswith(".client"):
        return "LocalScript"
    return "ModuleScript"


def _context_for(class_name: str, datamodel_path: str) -> str:
    if class_name == "LocalScript":
        return "client"
    parts = set(datamodel_path.replace("/", ".").split("."))
    if class_name == "Script":
        return "client" if parts & CLIENT_SERVICES - {"StarterGui"} else "server"
    if parts & SERVER_SERVICES:
        return "server"
    if parts & CLIENT_SERVICES:
        return "client"
    lowered = {p.lower() for p in parts}
    if lowered & {"server", "servers"}:
        return "server"
    if lowered & {"client", "clients"}:
        return "client"
    return "shared"


def _instance_name(file: Path) -> str:
    stem = file.name.rsplit(".", 1)[0]
    for suffix in (".server", ".client"):
        if stem.endswith(suffix):
            stem = stem[: -len(suffix)]
    return stem


def _read_script(file: Path) -> Optional[str]:
    try:
        if file.stat().st_size > MAX_SCRIPT_BYTES:
            return None
        return file.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def _walk_luau(directory: Path) -> Iterable[Path]:
    for dirpath, dirnames, filenames in os.walk(directory):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        for fn in sorted(filenames):
            if fn.endswith(LUAU_EXTS):
                yield Path(dirpath) / fn


def _add_dir_scripts(project: Project, directory: Path, datamodel_prefix: str) -> None:
    for file in _walk_luau(directory):
        rel = project.rel(file)
        if _ignored(rel, project.config["ignore"]):
            continue
        source = _read_script(file)
        if source is None:
            project.unreadable.append(rel)
            continue
        inner = file.relative_to(directory).parent.parts
        name = _instance_name(file)
        if name == "init":  # init.server.luau -> the folder itself is the script
            dm_parts = [datamodel_prefix, *inner]
        else:
            dm_parts = [datamodel_prefix, *inner, name]
        dm_path = ".".join(p for p in dm_parts if p)
        cls = classify_file(file.name)
        project.scripts.append(Script(path=dm_path, file=rel, class_name=cls, context=_context_for(cls, dm_path),
                                      source=source))


def _walk_rojo_tree(project: Project, node: dict, dm_path: str, base: Path) -> None:
    if not isinstance(node, dict):
        return
    if "$path" in node:
        target = (base / node["$path"]).resolve()
        if not target.exists():
            project.problems.append({"severity": "error", "code": "rojo_missing_path", "where": dm_path,
                                     "message": f"$path '{node['$path']}' does not exist"})
        elif target.is_dir():
            _add_dir_scripts(project, target, dm_path)
        elif target.suffix in LUAU_EXTS:
            source = _read_script(target) or ""
            cls = classify_file(target.name)
            project.scripts.append(Script(path=dm_path, file=project.rel(target), class_name=cls,
                                          context=_context_for(cls, dm_path), source=source))
    for key, child in node.items():
        if key.startswith("$") or not isinstance(child, dict):
            continue
        _walk_rojo_tree(project, child, f"{dm_path}.{key}" if dm_path else key, base)


def find_rojo_project(root: Path) -> Optional[Path]:
    default = root / "default.project.json"
    if default.is_file():
        return default
    candidates = sorted(root.glob("*.project.json"))
    return candidates[0] if candidates else None


# ---------------------------------------------------------------- place files

def _props(item: ET.Element) -> ET.Element:
    p = item.find("Properties")
    return p if p is not None else ET.Element("Properties")


def _prop(props: ET.Element, name: str) -> Optional[str]:
    for child in props:
        if child.get("name") == name:
            return child.text or ""
    return None


def load_place(project: Project, file: Path) -> None:
    rel = project.rel(file)
    stats = PlaceStats(file=rel)
    try:
        tree = ET.parse(file)
    except ET.ParseError as e:
        project.problems.append({"severity": "error", "code": "place_parse_error", "where": rel, "message": str(e)})
        return

    def walk(item: ET.Element, parent_path: str, service: str) -> None:
        cls = item.get("class", "?")
        props = _props(item)
        name = _prop(props, "Name") or cls
        path = f"{parent_path}.{name}" if parent_path else name
        svc = service or name
        stats.class_counts[cls] += 1
        if cls in BASE_PART_CLASSES and _prop(props, "Anchored") == "false":
            stats.unanchored_parts += 1
        if cls in ("PointLight", "SpotLight", "SurfaceLight") and _prop(props, "Shadows") == "true":
            stats.shadow_lights += 1
        if cls == "ParticleEmitter":
            try:
                if float(_prop(props, "Rate") or 0) > 100:
                    stats.high_rate_emitters.append(path)
            except ValueError:
                pass
        if cls == "Workspace":
            se = _prop(props, "StreamingEnabled")
            if se is not None:
                stats.streaming_enabled = se == "true"
        if cls in ("RemoteEvent", "RemoteFunction", "UnreliableRemoteEvent"):
            stats.remote_names.append(name)
        if name in GENERIC_NAMES and cls not in ("Folder",):
            stats.generic_names[name] += 1
        if cls in SCRIPT_CLASSES:
            source = _prop(props, "Source") or ""
            run_context = None
            for child in props:
                if child.get("name") == "RunContext":
                    run_context = {"0": "Legacy", "1": "Server", "2": "Client"}.get((child.text or "").strip())
            context = _context_for(cls, f"{svc}.{path}")
            if cls == "Script" and run_context == "Client":
                context = "client"
            elif cls == "Script" and run_context == "Server":
                context = "server"
            project.scripts.append(Script(path=f"game.{path}" if service else path, file=None, class_name=cls,
                                          context=context, source=source, run_context=run_context))
        for child in item.findall("Item"):
            walk(child, path, svc)

    for top in tree.getroot().findall("Item"):
        walk(top, "", "")
    project.places.append(stats)


# ---------------------------------------------------------------- entry point

def load_project(root: Path) -> Project:
    """Load a project from a directory or a single .rbxlx/.rbxmx file."""
    if root.is_file():
        project = Project(root=root.parent, kind="place", config=load_config(root.parent))
        if root.suffix.lower() in (".rbxlx", ".rbxmx"):
            load_place(project, root)
        elif root.suffix.lower() in (".rbxl", ".rbxm"):
            project.unreadable.append(project.rel(root))
        elif root.suffix in LUAU_EXTS:
            source = _read_script(root) or ""
            cls = classify_file(root.name)
            project.kind = "folder"
            project.scripts.append(Script(path=root.name, file=root.name, class_name=cls,
                                          context=_context_for(cls, root.name), source=source))
        return project

    project = Project(root=root, kind="folder", config=load_config(root))
    rojo = find_rojo_project(root)
    if rojo:
        project.kind = "rojo"
        project.rojo_project = project.rel(rojo)
        try:
            data = json.loads(rojo.read_text(encoding="utf-8"))
            project.rojo_tree = data.get("tree", {})
            _walk_rojo_tree(project, project.rojo_tree, "", rojo.parent)
        except json.JSONDecodeError as e:
            project.problems.append({"severity": "error", "code": "rojo_invalid_json", "where": project.rojo_project,
                                     "message": f"Invalid JSON: {e}"})
    else:
        _add_dir_scripts(project, root, "")

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for fn in filenames:
            p = Path(dirpath) / fn
            low = fn.lower()
            if low.endswith((".rbxlx", ".rbxmx")) and not _ignored(project.rel(p), project.config["ignore"]):
                load_place(project, p)
            elif low.endswith((".rbxl", ".rbxm")):
                project.unreadable.append(project.rel(p))
    if project.places and project.kind == "folder" and not any(s.file for s in project.scripts):
        project.kind = "place"
    return project
