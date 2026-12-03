"""Runs the community Luau tools (Selene, StyLua, luau-lsp, Rojo) safely.

- Only these executables, found on PATH (where Rokit/Aftman/Foreman put them).
- Fixed argument lists built here; nothing from the model is passed to a shell.
- Always a timeout, always run inside the project folder.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ALLOWED = ("selene", "stylua", "luau-lsp", "rojo", "lune", "rokit", "aftman", "uv", "blender")
DEFAULT_TIMEOUT = 120


class ToolMissing(Exception):
    pass


def which(name: str) -> Optional[str]:
    assert name in ALLOWED, name
    return shutil.which(name)


def run(name: str, args: List[str], cwd: Path, timeout: int = DEFAULT_TIMEOUT) -> Tuple[int, str, str]:
    exe = which(name)
    if not exe:
        raise ToolMissing(name)
    try:
        proc = subprocess.run([exe, *args], cwd=str(cwd), capture_output=True, text=True, timeout=timeout,
                              encoding="utf-8", errors="replace", env={**os.environ, "NO_COLOR": "1"})
    except subprocess.TimeoutExpired:
        return 124, "", f"{name} timed out after {timeout}s"
    return proc.returncode, proc.stdout, proc.stderr


def version(name: str) -> Optional[str]:
    if not which(name):
        return None
    try:
        code, out, err = run(name, ["--version"], Path.cwd(), timeout=15)
    except ToolMissing:
        return None
    text = (out or err).strip().splitlines()
    return text[0] if text else "unknown"


# ---------------------------------------------------------------- selene

def selene(project: Path, paths: List[str]) -> List[Dict]:
    """Run selene with JSON output. Uses the project's selene.toml if present (std = roblox)."""
    args = ["--display-style=json2", "--no-summary", *paths]
    code, out, err = run("selene", args, project)
    issues = []
    for raw in out.splitlines():
        raw = raw.strip()
        if not raw.startswith("{"):
            continue
        try:
            item = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if item.get("type") != "Diagnostic":
            continue
        label = item.get("primary_label", {})
        span = label.get("span", {})
        issues.append({
            "severity": "error" if item.get("severity") == "Error" else "warning",
            "rule": f"selene:{item.get('code') or 'parse'}",
            "message": item.get("message", ""),
            "where": label.get("filename", ""),
            "line": span.get("start_line", 0) + 1,
        })
    if code not in (0, 1) and not issues:
        issues.append({"severity": "error", "rule": "selene:failed", "message": (err or out).strip()[:500], "where": "."})
    return issues


# ---------------------------------------------------------------- stylua

def stylua_check(project: Path, paths: List[str]) -> List[Dict]:
    """Formatting differences and syntax errors via StyLua, which parses full Luau syntax
    (types, string interpolation, if-expressions, compound assignment)."""
    code, out, err = run("stylua", ["--check", "--output-format=summary", *paths], project)
    issues = []
    for line in out.splitlines():
        line = line.strip()
        if not line or line[0] in "!✕✓×" or line.lower().startswith(("checked", "warning", "code style")):
            continue
        issues.append({"severity": "info", "rule": "stylua:format", "message": "File isn't formatted with StyLua.",
                       "where": line.removeprefix("./")})
    current = None
    for line in err.splitlines():
        m = re.search(r"could not format file (.+?): (.*)$", line)
        if m:
            current = m.group(1).strip().removeprefix("./")
            if m.group(2).strip() and "error parsing" not in m.group(2):
                issues.append({"severity": "error", "rule": "syntax", "message": m.group(2).strip()[:300],
                               "where": current})
            continue
        m = re.match(r"\s*-\s*(.*?)\s*\((\d+):(\d+) to", line)
        if m and current:
            issues.append({"severity": "error", "rule": "syntax", "message": m.group(1)[:300], "where": current,
                           "line": int(m.group(2))})
    return issues


# ---------------------------------------------------------------- luau-lsp

_GNU = re.compile(r"^(?P<file>.+?):(?P<line>\d+)\.(?P<col>\d+)-\d+\.\d+: (?P<kind>[^:]+): (?P<msg>.*)$")


def luau_lsp_analyze(project: Path, paths: List[str], definitions: Optional[Path], sourcemap: Optional[Path],
                     timeout: int = 300) -> List[Dict]:
    args = ["analyze", "--platform=roblox", "--formatter=gnu"]
    if definitions:
        args.append(f"--definitions={definitions}")
    if sourcemap:
        args.append(f"--sourcemap={sourcemap}")
    args.extend(paths)
    code, out, err = run("luau-lsp", args, project, timeout=timeout)
    issues = []
    for line in (err + "\n" + out).splitlines():
        m = _GNU.match(line.strip())
        if not m:
            continue
        kind = m.group("kind").strip()
        issues.append({
            "severity": "warning" if kind.lower().startswith(("lint", "warning")) else "error",
            "rule": f"luau:{kind}",
            "message": m.group("msg").strip()[:400],
            "where": m.group("file"),
            "line": int(m.group("line")),
        })
    if code == 124:
        issues.append({"severity": "error", "rule": "luau:timeout", "message": err, "where": "."})
    return issues


def rojo_sourcemap(project: Path, rojo_project: str, output: Path) -> Optional[str]:
    """Write a sourcemap for luau-lsp. Returns an error message or None."""
    code, out, err = run("rojo", ["sourcemap", rojo_project, "--output", str(output)], project, timeout=60)
    return None if code == 0 else (err or out).strip()[:400]
