"""devkit_doctor: checks the toolchain and integrations and says exactly how to fix each problem."""
from __future__ import annotations

import json
import os
import platform
import socket
import sys
from pathlib import Path
from typing import Dict, List

from .. import __version__, externals
from ..project import find_rojo_project
from ..sandbox import approved_roots

OPTIONAL_TOOLS = {
    "rojo": "Syncs files into Studio. Install with Rokit: `rokit add rojo-rbx/rojo`.",
    "stylua": "Formatting + syntax checks. `rokit add JohnnyMorganz/StyLua`.",
    "selene": "Linting. `rokit add Kampfkarren/selene`.",
    "luau-lsp": "Type checking. `rokit add JohnnyMorganz/luau-lsp`.",
    "lune": "Runs Luau tests outside Studio. `rokit add lune-org/lune`.",
    "rokit": "Toolchain manager that installs the tools above per project. See github.com/rojo-rbx/rokit.",
}


def _check(name: str, status: str, detail: str, fix: str = "") -> Dict:
    item = {"check": name, "status": status, "detail": detail}
    if fix:
        item["fix"] = fix
    return item


def _studio_mcp() -> Dict:
    system = platform.system()
    if system == "Windows":
        path = Path(os.path.expandvars(r"%LOCALAPPDATA%\Roblox\mcp.bat"))
    elif system == "Darwin":
        path = Path("/Applications/RobloxStudio.app/Contents/MacOS/StudioMCP")
    else:
        return _check("roblox_studio_mcp", "skip", "Roblox Studio doesn't run on this OS, so its MCP server can't "
                      "either. Studio workflows need Windows or macOS.")
    if path.exists():
        return _check("roblox_studio_mcp", "ok", f"Studio MCP launcher found at {path}.",
                      "If tools are missing in Claude: in Studio open Assistant > ... > Manage MCP Servers and turn on "
                      "'Enable Studio as MCP server', then restart the client.")
    return _check("roblox_studio_mcp", "warn", "Studio MCP launcher not found.",
                  "Update Roblox Studio, open Assistant > ... > Manage MCP Servers, turn on 'Enable Studio as MCP "
                  "server', then use Quick connect for Claude Code.")


def _blender_mcp() -> Dict:
    host = os.environ.get("BLENDER_MCP_HOST", "127.0.0.1")
    port = int(os.environ.get("BLENDER_MCP_PORT", "9876"))
    if host not in ("127.0.0.1", "localhost", "::1"):
        return _check("blender_mcp", "skip", f"BLENDER_MCP_HOST={host} isn't local; not probing remote hosts.")
    try:
        with socket.create_connection((host, port), timeout=1.0):
            return _check("blender_mcp", "ok", f"Blender MCP add-on is listening on {host}:{port}.")
    except OSError:
        return _check("blender_mcp", "warn", f"Nothing is listening on {host}:{port} (Blender closed or the MCP "
                      "add-on's server isn't started).",
                      "Open Blender, enable the Blender MCP add-on (Blender Lab) and start its server from the add-on "
                      "preferences. If you changed its port, set BLENDER_MCP_PORT. Without it, asset work falls back "
                      "to the manual export flow in docs/blender-pipeline.md.")


def doctor() -> Dict:
    checks: List[Dict] = []
    py = sys.version_info
    checks.append(_check("python", "ok" if py >= (3, 10) else "fail", platform.python_version(),
                         "" if py >= (3, 10) else "Install Python 3.10+ (uv does this for you: `uv python install`)."))
    try:
        import importlib.metadata as md
        checks.append(_check("mcp_sdk", "ok", md.version("mcp")))
    except Exception:  # pragma: no cover
        checks.append(_check("mcp_sdk", "fail", "MCP SDK not importable", "Reinstall: `uv tool install --force`."))

    for tool, why in OPTIONAL_TOOLS.items():
        ver = externals.version(tool)
        checks.append(_check(f"tool:{tool}", "ok" if ver else "warn", ver or "not on PATH", "" if ver else why))

    roots = approved_roots()
    checks.append(_check("project_roots", "ok", ", ".join(str(r) for r in roots),
                         "Set ROBLOX_DEVKIT_ROOTS to change which folders the tools may read."))
    root = roots[0]
    rojo = find_rojo_project(root)
    if rojo:
        try:
            json.loads(rojo.read_text(encoding="utf-8"))
            checks.append(_check("rojo_project", "ok", rojo.name))
        except json.JSONDecodeError as e:
            checks.append(_check("rojo_project", "fail", f"{rojo.name} is invalid JSON: {e}", "Fix the JSON syntax."))
    else:
        checks.append(_check("rojo_project", "info", "No *.project.json in the project root (fine for Studio-only "
                             "projects).", "For file-based workflows run `rojo init`."))
    cfg = root / ".devkit.json"
    if cfg.is_file():
        try:
            json.loads(cfg.read_text(encoding="utf-8"))
            checks.append(_check("devkit_config", "ok", ".devkit.json"))
        except json.JSONDecodeError as e:
            checks.append(_check("devkit_config", "fail", f".devkit.json is invalid JSON: {e}", "Fix the JSON syntax."))
    types = os.environ.get("ROBLOX_DEVKIT_TYPES") or str(root / ".devkit" / "globalTypes.d.luau")
    checks.append(_check("luau_types", "ok" if Path(types).is_file() else "info",
                         types if Path(types).is_file() else "Roblox type definitions not downloaded",
                         "" if Path(types).is_file() else "Run `python scripts/fetch_roblox_types.py` in the project "
                         "to enable luau_typecheck."))
    checks.append(_studio_mcp())
    checks.append(_blender_mcp())

    worst = "ok"
    for c in checks:
        if c["status"] == "fail":
            worst = "fail"
        elif c["status"] == "warn" and worst == "ok":
            worst = "warn"
    return {"devkit_version": __version__, "platform": f"{platform.system()} {platform.release()}",
            "overall": worst, "checks": checks}
