"""Built-in Luau lint rules that need no external tools.

Selene and luau-lsp are far more thorough; these rules fill the gap when they aren't installed
and catch Roblox-specific style issues they don't cover.
"""
from __future__ import annotations

import re
from typing import List

from ..findings import Finding
from ..luau_text import line_of, line_text
from ..project import Project, Script

RULES = [
    (re.compile(r"\bInstance\.new\s*\(\s*[^,()]+,\s*[^)]+\)"), "warning", "instance-new-parent",
     "Instance.new(class, parent) parents before properties are set, which replicates every property change.",
     "Create the instance, set its properties, then set .Parent last."),
    (re.compile(r"\bgame\.Workspace\b"), "info", "game-workspace", "Use the `workspace` global.", "Replace game.Workspace with workspace."),
    (re.compile(r"\bgame\.(Players|ReplicatedStorage|ServerStorage|ServerScriptService|RunService|TweenService|"
                r"UserInputService|DataStoreService|MarketplaceService|HttpService|Lighting|SoundService|Debris)\b"),
     "info", "direct-service-index", "Services are indexed directly instead of with GetService.",
     "Use game:GetService(\"...\") once at the top of the script."),
    (re.compile(r"(?<![\w.:])tick\s*\(\s*\)"), "info", "tick", "tick() is discouraged: it depends on the local timezone and is less precise for timing.",
     "Use os.clock() for durations and os.time()/DateTime for timestamps."),
    (re.compile(r":\s*Remove\s*\(\s*\)"), "warning", "remove", ":Remove() is deprecated and leaks connections.", "Use :Destroy()."),
    (re.compile(r"\.Parent\.Parent\.Parent\.Parent\b"), "info", "deep-parent-chain",
     "Long .Parent chains break as soon as the hierarchy changes.", "Reference the target through a known service or attribute."),
]
MARKER = re.compile(r"--\s*(TODO|FIXME|XXX|HACK)\b[:\s]*(.*)", re.I)


def lint_script(script: Script) -> List[Finding]:
    out: List[Finding] = []
    code = script.code
    for pattern, severity, rule, message, fix in RULES:
        for m in pattern.finditer(code):
            line = line_of(code, m.start())
            out.append(Finding(severity, rule, message, script.where, line, line_text(script.source, line)[:160], fix))
    for m in MARKER.finditer(script.source):
        line = line_of(script.source, m.start())
        out.append(Finding("info", "todo-marker", f"{m.group(1).upper()}: {m.group(2).strip()[:120]}", script.where,
                           line, None, "Finish it or track it in an issue before release."))
    if script.class_name == "ModuleScript" and script.source.strip() and not re.search(r"^return\b", code, re.M):
        out.append(Finding("error", "module-no-return", "ModuleScript never returns a value; require() will error.",
                           script.where, None, None, "Return the module table at the end."))
    return out


def lint(project: Project) -> List[Finding]:
    out: List[Finding] = []
    for script in project.scripts:
        out.extend(lint_script(script))
    return out
