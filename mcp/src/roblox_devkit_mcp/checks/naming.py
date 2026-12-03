"""Naming conventions: script and folder names, remotes, file extensions and default instance names.

Conventions come from `.devkit.json` ("conventions"), so a team can keep its own style.
"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import PurePosixPath
from typing import List

from ..findings import Finding
from ..project import Project

CASES = {
    "PascalCase": re.compile(r"^[A-Z][A-Za-z0-9]*$"),
    "camelCase": re.compile(r"^[a-z][A-Za-z0-9]*$"),
    "snake_case": re.compile(r"^[a-z][a-z0-9_]*$"),
    "kebab-case": re.compile(r"^[a-z][a-z0-9-]*$"),
}
REMOTE_NAME = re.compile(r"Instance\.new\s*\(\s*[\"'](RemoteEvent|RemoteFunction|UnreliableRemoteEvent)[\"']\s*\)"
                         r"[\s\S]{0,200}?\.Name\s*=\s*[\"']([^\"']+)[\"']")
SPECIAL = {"init", "main", "Main", "Packages", "Shared", "Server", "Client"}


def _base(file: str) -> str:
    name = PurePosixPath(file).name.rsplit(".", 1)[0]
    for suffix in (".server", ".client", ".spec", ".story"):
        if name.endswith(suffix):
            name = name[: -len(suffix)]
    return name


def check(project: Project) -> List[Finding]:
    conv = project.config.get("conventions", {})
    out: List[Finding] = []
    module_case = CASES.get(conv.get("module_case", "PascalCase"))
    script_case = CASES.get(conv.get("script_case", "PascalCase"))
    remote_case = CASES.get(conv.get("remote_case", "PascalCase"))

    exts = Counter(PurePosixPath(s.file).suffix for s in project.scripts if s.file)
    if len(exts) > 1:
        wanted = conv.get("extension", ".luau")
        odd = [s.file for s in project.scripts if s.file and not s.file.endswith(wanted)]
        out.append(Finding("info", "mixed-extensions", f"Mixed script extensions {dict(exts)}. "
                           f"{len(odd)} file(s) don't use {wanted}.", odd[0] if odd else ".", None, None,
                           f"Rename them to {wanted} for consistency."))

    for s in project.scripts:
        if not s.file:
            continue
        name = _base(s.file)
        if name in SPECIAL or name.startswith("_"):
            continue
        rule = module_case if s.class_name == "ModuleScript" else script_case
        if rule and not rule.match(name):
            style = conv.get("module_case" if s.class_name == "ModuleScript" else "script_case")
            out.append(Finding("info", "file-name-case", f"'{name}' isn't {style}.", s.file, None, None,
                               f"Rename to match the project's {style} convention."))
        if re.match(r"^(Script|LocalScript|ModuleScript|NewScript|Untitled)\d*$", name):
            out.append(Finding("warning", "default-script-name", f"Script still has a default name '{name}'.",
                               s.file, None, None, "Name it after what it does."))

    remotes = []
    for s in project.scripts:
        remotes.extend(m.group(2) for m in REMOTE_NAME.finditer(s.source))
    for place in project.places:
        remotes.extend(place.remote_names)
        generic = {k: v for k, v in place.generic_names.items() if v >= 5}
        if generic:
            out.append(Finding("info", "generic-instance-names",
                               f"Many instances keep default names: {generic}. Scripts that look things up by "
                               "name get ambiguous.", place.file, None, None,
                               "Give scripted instances descriptive names."))
    seen = Counter(remotes)
    for name, count in seen.items():
        if remote_case and not remote_case.match(name):
            out.append(Finding("info", "remote-name-case", f"Remote '{name}' isn't {conv.get('remote_case')}.",
                               "remotes", None, None, "Rename it consistently on the server and client."))
        if count > 1:
            out.append(Finding("warning", "duplicate-remote", f"{count} remotes named '{name}'. "
                               "FindFirstChild/WaitForChild will pick one at random.", "remotes", None, None,
                               "Give each remote a unique name."))
    return out
