"""Turn scripts pulled out of an open Studio place into a place file the other checks can read.

Most Roblox games live only in Studio, not in Rojo files on disk. Claude reads their scripts through the
Roblox Studio MCP (execute_luau, see the studio-audit skill) and passes them here. This module checks the
data, keeps it in <project>/.devkit/studio/<label>/scripts.json (so a big game can arrive in several
batches), and writes <label>.rbxlx next to it. Every existing check can then run on that folder, with
findings pointing at instance paths like game.ServerScriptService.Shop.

It only writes inside .devkit/, never touches Studio, and stores nothing but what it was given.
"""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Tuple

SCRIPT_CLASSES = {"Script", "LocalScript", "ModuleScript"}
RUN_CONTEXTS = {"Legacy": "0", "Server": "1", "Client": "2", "Plugin": "3"}
KNOWN_SERVICES = {
    "Workspace", "ReplicatedFirst", "ReplicatedStorage", "ServerScriptService", "ServerStorage", "StarterGui",
    "StarterPack", "StarterPlayer", "Lighting", "SoundService", "Teams", "Chat", "TextChatService",
}
MAX_SCRIPTS = 5000
MAX_SOURCE_CHARS = 2_000_000
MAX_TOTAL_CHARS = 60_000_000
MAX_DEPTH = 64
MAX_NAME = 200


class ImportError_(ValueError):
    """Bad input from the caller; the message says what to fix."""


def safe_label(label: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "-", label or "").strip("-")[:60]
    return cleaned or "studio"


def _validate(entries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if not isinstance(entries, list):
        raise ImportError_("scripts must be a list of {path, class, source} objects.")
    clean = []
    for i, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ImportError_(f"scripts[{i}] isn't an object.")
        path = entry.get("path")
        cls = entry.get("class") or entry.get("class_name")
        source = entry.get("source", "")
        run_context = entry.get("runContext") or entry.get("run_context")
        if isinstance(path, str):
            path = [p for p in path.split(".") if p]
            if path and path[0] == "game":
                path = path[1:]
        if not isinstance(path, list) or not path or len(path) > MAX_DEPTH or \
                not all(isinstance(p, str) and 0 < len(p) <= MAX_NAME for p in path):
            raise ImportError_(f"scripts[{i}].path must be a list of instance names under game, "
                               f"e.g. [\"ServerScriptService\", \"Shop\"].")
        if cls not in SCRIPT_CLASSES:
            raise ImportError_(f"scripts[{i}].class must be Script, LocalScript or ModuleScript.")
        if not isinstance(source, str) or len(source) > MAX_SOURCE_CHARS:
            raise ImportError_(f"scripts[{i}].source must be a string under {MAX_SOURCE_CHARS} characters.")
        if run_context is not None and run_context not in RUN_CONTEXTS:
            raise ImportError_(f"scripts[{i}].runContext must be one of {', '.join(RUN_CONTEXTS)}.")
        clean.append({"path": path, "class": cls, "source": source, "runContext": run_context})
    return clean


def _build_place(scripts: List[Dict[str, Any]]) -> ET.ElementTree:
    root = ET.Element("roblox", {"version": "4"})
    nodes: Dict[Tuple[str, ...], ET.Element] = {}

    def item(parent: ET.Element, cls: str, name: str) -> ET.Element:
        element = ET.SubElement(parent, "Item", {"class": cls})
        props = ET.SubElement(element, "Properties")
        ET.SubElement(props, "string", {"name": "Name"}).text = name
        return element

    by_path = {tuple(s["path"]): s for s in scripts}
    for key in sorted(by_path, key=len):
        parent = root
        for depth in range(1, len(key)):
            prefix = key[:depth]
            if prefix not in nodes:
                cls = prefix[0] if depth == 1 and prefix[0] in KNOWN_SERVICES else "Folder"
                nodes[prefix] = item(parent, cls, prefix[-1])
            parent = nodes[prefix]
        script = by_path[key]
        element = item(parent, script["class"], key[-1])
        props = element.find("Properties")
        ET.SubElement(props, "ProtectedString", {"name": "Source"}).text = script["source"]
        if script["runContext"]:
            ET.SubElement(props, "token", {"name": "RunContext"}).text = RUN_CONTEXTS[script["runContext"]]
        nodes[key] = element  # children of a script (e.g. modules under it) nest inside it
    return ET.ElementTree(root)


def import_scripts(devkit: Path, label: str, entries: List[Dict[str, Any]], replace: bool) -> Dict[str, Any]:
    label = safe_label(label)
    folder = devkit / "studio" / label
    folder.mkdir(parents=True, exist_ok=True)
    store = folder / "scripts.json"

    incoming = _validate(entries)
    existing: Dict[str, Dict[str, Any]] = {}
    if store.is_file() and not replace:
        for s in json.loads(store.read_text(encoding="utf-8")):
            existing[json.dumps(s["path"])] = s
    for s in incoming:
        existing[json.dumps(s["path"])] = s
    scripts = list(existing.values())
    if len(scripts) > MAX_SCRIPTS:
        raise ImportError_(f"More than {MAX_SCRIPTS} scripts; audit one service at a time with separate labels.")
    if sum(len(s["source"]) for s in scripts) > MAX_TOTAL_CHARS:
        raise ImportError_("Too much source in one label; split the import by service.")

    store.write_text(json.dumps(scripts), encoding="utf-8")
    place = folder / f"{label}.rbxlx"
    tree = _build_place(scripts)
    ET.indent(tree)
    tree.write(place, encoding="utf-8", xml_declaration=False)

    by_class: Dict[str, int] = {}
    for s in scripts:
        by_class[s["class"]] = by_class.get(s["class"], 0) + 1
    return {
        "label": label,
        "imported_now": len(incoming),
        "stored": len(scripts),
        "by_class": by_class,
        "lines": sum(s["source"].count("\n") + 1 for s in scripts if s["source"]),
        "audit_path": f".devkit/studio/{label}",
        "next": f"Run remote_security_audit, performance_report, luau_lint or release_validate with "
                f"path='.devkit/studio/{label}'. Findings point at instance paths (game.Service.Script).",
    }
