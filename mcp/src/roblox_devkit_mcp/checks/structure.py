"""project_analyze and project_validate: what's in the project, and is its structure sound."""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from typing import Dict, List, Optional

from ..findings import Finding
from ..luau_text import line_of, line_text
from ..project import Project, Script

SERVICE = re.compile(r"game\s*:\s*GetService\s*\(\s*[\"'](\w+)[\"']\s*\)")
DATASTORE = re.compile(r":\s*Get(Ordered)?DataStore\s*\(\s*[\"']([^\"']+)[\"']")
DATASTORE_BY_NAME = re.compile(r":\s*Get(Ordered)?DataStore\s*\(\s*([A-Za-z_]\w*)\s*[,)]")
REMOTE_NEW = re.compile(r"Instance\.new\s*\(\s*[\"'](RemoteEvent|RemoteFunction|UnreliableRemoteEvent)[\"']")
REQUIRE = re.compile(r"\brequire\s*\(")
# script.Parent.Foo:WaitForChild("Bar").Baz  /  game:GetService("ReplicatedStorage").Shared.Util
REQ_EXPR = re.compile(
    r"\brequire\s*\(\s*((?:script|game\s*:\s*GetService\s*\(\s*[\"']\w+[\"']\s*\)|game\.\w+)"
    r"(?:\s*\.\s*\w+|\s*:\s*(?:WaitForChild|FindFirstChild)\s*\(\s*[\"'][^\"']+[\"'][^)]*\))*)\s*\)")
STEP = re.compile(r"\.\s*(\w+)|:\s*(?:WaitForChild|FindFirstChild)\s*\(\s*[\"']([^\"']+)[\"']")


def analyze(project: Project) -> Dict:
    classes = Counter(s.class_name for s in project.scripts)
    contexts = Counter(s.context for s in project.scripts)
    services: Counter = Counter()
    datastores: Counter = Counter()
    remotes_created = 0
    requires = 0
    marketplace = False
    for s in project.scripts:
        text = s.code_with_strings
        services.update(SERVICE.findall(text))
        datastores.update(m[1] for m in DATASTORE.findall(text))
        for m in DATASTORE_BY_NAME.finditer(text):
            # local STORE_NAME = "PlayerData_v1" ... GetDataStore(STORE_NAME)
            const = re.search(r"\blocal\s+" + m[2] + r"\s*(?::\s*\w+)?\s*=\s*[\"']([^\"']+)[\"']", text)
            datastores[const[1] if const else f"<{m[2]}>"] += 1
        remotes_created += len(REMOTE_NEW.findall(text))
        requires += len(REQUIRE.findall(s.code))
        marketplace = marketplace or "ProcessReceipt" in s.code
    largest = sorted(project.scripts, key=lambda s: s.lines, reverse=True)[:8]
    return {
        "root": str(project.root),
        "kind": project.kind,
        "rojo_project": project.rojo_project,
        "scripts": {"total": len(project.scripts), "by_class": dict(classes), "by_context": dict(contexts),
                    "lines": sum(s.lines for s in project.scripts)},
        "largest_scripts": [{"where": s.where, "lines": s.lines, "class": s.class_name} for s in largest],
        "services_used": dict(services.most_common(25)),
        "datastores": dict(datastores),
        "remotes_created_in_code": remotes_created,
        "require_calls": requires,
        "has_process_receipt": marketplace,
        "places": [p.as_dict() for p in project.places],
        "unreadable_files": project.unreadable[:30],
        "notes": _notes(project),
    }


def _notes(project: Project) -> List[str]:
    notes = []
    if project.unreadable:
        notes.append("Binary .rbxl/.rbxm files can't be read. Re-save as .rbxlx/.rbxmx, use Rojo, or inspect "
                     "the open place through the Roblox Studio MCP.")
    if project.kind == "rojo":
        notes.append("Rojo project: treat the files as the source of truth; don't edit synced scripts in Studio.")
    if not project.scripts:
        notes.append("No scripts found. Check the path, or that scripts end in .luau/.lua.")
    return notes


def _resolve_require(script: Script, expr: str) -> Optional[str]:
    """Turn a require expression into a DataModel path string, or None if it can't be followed."""
    expr = expr.strip()
    m = re.match(r"game\s*:\s*GetService\s*\(\s*[\"'](\w+)[\"']\s*\)|game\.(\w+)", expr)
    if m:
        parts = ["game", m.group(1) or m.group(2)]
        rest = expr[m.end():]
    elif expr.startswith("script"):
        if not script.path:
            return None
        parts = script.path.split(".")
        rest = expr[len("script"):]
    else:
        return None
    for step in STEP.finditer(rest):
        name = step.group(1) or step.group(2)
        if name == "Parent":
            if len(parts) <= 1:
                return None
            parts = parts[:-1]
        else:
            parts.append(name)
    path = ".".join(parts)
    return path[5:] if path.startswith("game.") else path


def validate(project: Project) -> List[Finding]:
    out: List[Finding] = [Finding(p["severity"], p["code"], p["message"], p["where"]) for p in project.problems]

    cfg_file = project.root / ".devkit.json"
    if cfg_file.is_file():
        try:
            json.loads(cfg_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            out.append(Finding("error", "invalid-config", f".devkit.json isn't valid JSON: {e}", ".devkit.json"))

    if project.kind == "rojo":
        if not (project.root / "selene.toml").is_file():
            out.append(Finding("info", "no-selene-config", "No selene.toml; Selene won't know the Roblox standard "
                               "library.", ".", fix="Add selene.toml with `std = \"roblox\"`."))
        if not any((project.root / n).is_file() for n in ("stylua.toml", ".stylua.toml")):
            out.append(Finding("info", "no-stylua-config", "No stylua.toml; formatting falls back to defaults.", ".",
                               fix="Add a stylua.toml so everyone formats the same way."))

    # Two files mapping to the same instance (e.g. Foo.luau and Foo/init.luau).
    by_path = defaultdict(list)
    for s in project.scripts:
        if s.file:
            by_path[s.path].append(s.file)
    for path, files in by_path.items():
        if len(files) > 1:
            out.append(Finding("error", "duplicate-instance-path", f"{len(files)} files map to {path}: "
                               f"{', '.join(files)}. Rojo will only keep one.", files[0]))

    # require() targets that don't exist (filesystem projects only, where we know every module's path).
    known = {s.path for s in project.scripts}
    prefixes = set()
    for p in known:
        bits = p.split(".")
        prefixes.update(".".join(bits[:i]) for i in range(1, len(bits)))
    if project.kind in ("rojo", "folder") and known:
        for s in project.scripts:
            for m in REQ_EXPR.finditer(s.code_with_strings):
                expr = s.source[m.start(1):m.end(1)]
                target = _resolve_require(s, expr)
                if not target or "Packages" in target.split(".") or "_Index" in target:
                    continue
                if target in known:
                    continue
                if target in prefixes:
                    continue  # a folder or a script with children; can't tell, don't guess
                top = target.split(".")[0]
                if not any(k.startswith(top + ".") or k == top for k in known):
                    continue  # points into a part of the DataModel this project doesn't manage
                line = line_of(s.code, m.start())
                out.append(Finding("warning", "require-not-found", f"require() target '{target}' doesn't match any "
                                   "module in the project.", s.where, line, line_text(s.source, line)[:160],
                                   "Check the path/name, or add the module."))
    if project.unreadable:
        out.append(Finding("info", "binary-files", f"{len(project.unreadable)} binary place/model file(s) skipped.",
                           project.unreadable[0], fix="Save as .rbxlx/.rbxmx or manage the code with Rojo."))
    return out
