"""Roblox DevKit MCP server.

Local, read-mostly tools that complement (and don't duplicate) the official Roblox Studio MCP
and Blender MCP: project analysis, validation, lint/typecheck, security and performance audits,
asset checks, snapshots and release validation.

Safety:
- No shell. External tools are fixed executables with fixed arguments (see externals.py).
- Reads only inside approved roots (sandbox.py); writes only to <project>/.devkit/.
- No network access except a localhost port probe in devkit_doctor.
- Nothing here publishes, deletes, or touches credentials or live game data.
"""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import __version__, externals
from .checks import assets, deps, doctor, lint, naming, performance, security, snapshot, structure, studio
from .findings import Finding, summarize
from .project import load_config, load_project
from .sandbox import SandboxError, devkit_dir, resolve

try:  # mcp >= 2
    from mcp.server.mcpserver import MCPServer as _Server
    from mcp.server.mcpserver.exceptions import ToolError
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Server  # type: ignore[no-redef]
    from mcp.server.fastmcp.exceptions import ToolError  # type: ignore[no-redef]

try:
    from mcp.types import ToolAnnotations
except ImportError:  # pragma: no cover
    ToolAnnotations = None  # type: ignore[assignment]

logging.getLogger("httpx").setLevel(logging.WARNING)

BUDGETS_FILE = Path(__file__).resolve().parent / "data" / "asset-budgets.json"

INSTRUCTIONS = """Roblox DevKit tools work on project files on disk (Rojo projects, folders of .luau files,
.rbxlx/.rbxmx place files). For the place open in Studio use the Roblox Studio MCP; for Blender use the
Blender MCP. Start with devkit_doctor if anything fails. All audits are static analysis: report findings
as 'likely' issues, and never claim a game is exploit-proof or quote FPS gains without measurements."""

mcp = _Server(name="roblox-devkit", instructions=INSTRUCTIONS)


def _ann(read_only: bool = True):
    if ToolAnnotations is None:
        return None
    return ToolAnnotations(readOnlyHint=read_only, destructiveHint=False, idempotentHint=read_only,
                           openWorldHint=False)


def _resolve(path: Optional[str]) -> Path:
    try:
        return resolve(path)
    except SandboxError as e:
        raise ToolError(str(e)) from e


def _project(path: Optional[str]):
    target = _resolve(path)
    return load_project(target), target


def _rel_paths(project, target: Path) -> List[str]:
    if target.is_file():
        return [target.name]
    rel = target.relative_to(project.root).as_posix() if target != project.root else "."
    return [rel]


def _dedupe(items: List[Dict]) -> List[Dict]:
    seen, out = set(), []
    for i in items:
        key = (i.get("rule"), i.get("where"), i.get("line"), i.get("message"))
        if key not in seen:
            seen.add(key)
            out.append(i)
    return out


def _external_findings(items: List[Dict]) -> List[Finding]:
    return [Finding(i["severity"], i["rule"], i["message"], i.get("where", "."), i.get("line")) for i in _dedupe(items)]


# ---------------------------------------------------------------- health

@mcp.tool(annotations=_ann())
def devkit_doctor() -> Dict[str, Any]:
    """Check the DevKit installation and integrations: Python, MCP SDK, Rojo/StyLua/Selene/luau-lsp/Lune,
    the project folder, the Roblox Studio MCP launcher and the Blender MCP add-on port.
    Every problem comes with the exact fix. Run this first when something doesn't work."""
    return doctor.doctor()


# ---------------------------------------------------------------- project

@mcp.tool(annotations=_ann())
def project_analyze(path: Optional[str] = None) -> Dict[str, Any]:
    """Summarize a Roblox project: Rojo tree or folder layout, scripts by class and server/client/shared
    context, line counts, services used, DataStores, remotes, ProcessReceipt, and place-file statistics
    (parts, unanchored parts, lights, particles, StreamingEnabled). `path` may be a folder or .rbxlx file."""
    project, _ = _project(path)
    return structure.analyze(project)


@mcp.tool(annotations=_ann())
def project_validate(path: Optional[str] = None) -> Dict[str, Any]:
    """Check project structure: Rojo $path entries exist, JSON configs parse, two files don't map to the same
    instance, require() paths point at real modules, ModuleScripts return a value, configs for Selene/StyLua."""
    project, _ = _project(path)
    findings = structure.validate(project)
    findings += [f for f in lint.lint(project) if f.rule == "module-no-return"]
    return summarize(findings)


@mcp.tool(annotations=_ann())
def luau_lint(path: Optional[str] = None, use_external: bool = True, limit: int = 200) -> Dict[str, Any]:
    """Lint Luau code. Uses Selene (if installed) and StyLua (syntax errors + formatting) plus built-in
    Roblox rules (deprecated APIs, Instance.new parent argument, :Remove(), TODO markers, modules without
    return). Reports which external tools ran so you know how thorough the result is."""
    project, target = _project(path)
    code_rules = {"deprecated-api", "while-wait-loop", "unyielding-loop"}
    findings = lint.lint(project) + [f for f in performance.audit(project) if f.rule in code_rules]
    ran, skipped = [], []
    if use_external:
        paths = _rel_paths(project, target)
        if externals.which("selene"):
            findings += _external_findings(externals.selene(project.root, paths))
            ran.append("selene")
        else:
            skipped.append("selene")
        if externals.which("stylua"):
            findings += _external_findings(externals.stylua_check(project.root, paths))
            ran.append("stylua")
        else:
            skipped.append("stylua")
    result = summarize(findings, limit)
    result["external_tools"] = {"ran": ran, "not_installed": skipped}
    if skipped:
        result["note"] = "Syntax errors are only detected when StyLua or Selene is installed (see devkit_doctor)."
    return result


@mcp.tool(annotations=_ann(read_only=False))
def luau_typecheck(path: Optional[str] = None, limit: int = 200) -> Dict[str, Any]:
    """Type-check with luau-lsp using Roblox type definitions and a Rojo sourcemap (written to .devkit/).
    Needs luau-lsp on PATH and the definitions file from scripts/fetch_roblox_types.py; devkit_doctor
    shows what's missing."""
    project, target = _project(path)
    if not externals.which("luau-lsp"):
        raise ToolError("luau-lsp isn't installed. Install it with Rokit (`rokit add JohnnyMorganz/luau-lsp`) "
                        "and run devkit_doctor.")
    types = Path(os.environ.get("ROBLOX_DEVKIT_TYPES") or project.root / ".devkit" / "globalTypes.d.luau")
    if not types.is_file():
        raise ToolError(f"Roblox type definitions not found at {types}. Run `python scripts/fetch_roblox_types.py` "
                        "from the DevKit (it downloads them into .devkit/).")
    sourcemap = None
    notes = []
    if project.rojo_project and externals.which("rojo"):
        sm = devkit_dir(project.root) / "sourcemap.json"
        err = externals.rojo_sourcemap(project.root, project.rojo_project, sm)
        if err:
            notes.append(f"rojo sourcemap failed: {err}")
        else:
            sourcemap = sm
    elif project.rojo_project:
        notes.append("Rojo isn't installed, so requires across the DataModel can't be resolved.")
    issues = externals.luau_lsp_analyze(project.root, _rel_paths(project, target), types, sourcemap)
    result = summarize(_external_findings(issues), limit)
    if notes:
        result["notes"] = notes
    return result


# ---------------------------------------------------------------- audits

@mcp.tool(annotations=_ann())
def remote_security_audit(path: Optional[str] = None, limit: int = 200) -> Dict[str, Any]:
    """Static security audit: RemoteEvent/RemoteFunction handlers that skip validation or rate limits,
    client-sent prices/damage applied directly, privileged remotes without permission checks, unsafe
    ProcessReceipt, DataStore race conditions and missing pcall, InvokeClient, name-based admin checks,
    backdoors (require(id), loadstring, getfenv) and exposed webhooks. Heuristic: a clean result means
    none of these patterns were found, not that the game is exploit-proof."""
    project, _ = _project(path)
    result = summarize(security.audit(project), limit)
    result["disclaimer"] = "Static heuristics. Review each finding; no tool can prove a game is exploit-proof."
    return result


@mcp.tool(annotations=_ann())
def performance_report(path: Optional[str] = None, limit: int = 200) -> Dict[str, Any]:
    """Static performance review: unyielding loops, heavy work in RenderStepped/Heartbeat, per-frame network
    sends, connections created in loops, deprecated wait/spawn/delay, print spam, and place-file costs
    (part counts vs StreamingEnabled, unanchored parts, shadow-casting lights, particle rates). Does not
    measure; confirm with the MicroProfiler and Performance Simulator before claiming improvements."""
    project, _ = _project(path)
    result = summarize(performance.audit(project), limit)
    result["places"] = [p.as_dict() for p in project.places]
    result["disclaimer"] = "Likely costs from static analysis, not measurements."
    return result


@mcp.tool(annotations=_ann())
def naming_convention_check(path: Optional[str] = None, limit: int = 200) -> Dict[str, Any]:
    """Check script/file naming against the project's conventions (.devkit.json), mixed .lua/.luau,
    default names like 'Script', remote naming and duplicate remotes, and generic instance names in place files."""
    project, _ = _project(path)
    return summarize(naming.check(project), limit)


@mcp.tool(annotations=_ann())
def dependency_audit(path: Optional[str] = None) -> Dict[str, Any]:
    """Audit dependencies: Rokit/Aftman/Foreman tool pins (and newer versions available), Wally packages and
    lockfile, and code that loads unreviewed code at runtime (require(assetId), InsertService:LoadAsset)."""
    project, _ = _project(path)
    data = deps.audit(project)
    result = summarize(data.pop("findings"))
    result.update(data)
    return result


# ---------------------------------------------------------------- assets

def _model_files(target: Path) -> List[Path]:
    if target.is_file():
        return [target]
    files = []
    for dirpath, dirnames, filenames in os.walk(target):
        dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in ("node_modules",)]
        files += [Path(dirpath) / f for f in sorted(filenames) if f.lower().endswith(assets.MODEL_EXTS)]
    return files


@mcp.tool(annotations=_ann())
def asset_manifest(path: Optional[str] = None) -> Dict[str, Any]:
    """List exported 3D assets (.glb/.gltf/.obj/.fbx) under a folder with triangles per mesh, materials,
    embedded texture sizes and dimensions. FBX details come from the Blender export manifest when present."""
    target = _resolve(path)
    items = []
    for f in _model_files(target)[:200]:
        rel = f.relative_to(target).as_posix() if target.is_dir() else f.name
        try:
            info = assets.read_model(f)
            info["total_triangles"] = sum(m.get("triangles") or 0 for m in info.get("meshes", []))
            items.append({"file": rel, "bytes": f.stat().st_size, **info})
        except (ValueError, OSError, KeyError, json.JSONDecodeError) as e:
            items.append({"file": rel, "error": str(e)})
    return {"assets": items, "count": len(items)}


@mcp.tool(annotations=_ann())
def asset_export_validate(path: str) -> Dict[str, Any]:
    """Validate exported model files before importing to Studio: format/header, empty files, meshes over
    Roblox's 20,000-triangle limit, textures over 4096px or not embedded, missing UVs, and errors recorded
    by the Blender export manifest."""
    target = _resolve(path)
    findings: List[Finding] = []
    files = _model_files(target)
    if not files:
        raise ToolError("No .fbx/.glb/.gltf/.obj files found there.")
    for f in files:
        where = f.relative_to(target).as_posix() if target.is_dir() else f.name
        try:
            findings += assets.check_asset(f, assets.read_model(f), None, where)
        except (ValueError, OSError, KeyError, json.JSONDecodeError) as e:
            findings.append(Finding("error", "unreadable-asset", str(e), where))
    return summarize(findings)


@mcp.tool(annotations=_ann())
def asset_budget_check(path: str, profile: Optional[str] = None, importance: Optional[str] = None) -> Dict[str, Any]:
    """Check exported assets against a performance budget for a device profile ('low_mobile', 'mobile',
    'console', 'pc') and asset importance ('hero', 'standard', 'environment', 'background'). Budgets are
    defaults from the bundled data/asset-budgets.json and can be overridden per project in .devkit.json
    ("asset_budgets"). Without profile/importance, uses .devkit.json "budgets" (default mobile/standard).
    Tune budgets with real measurements."""
    target = _resolve(path)
    root = _resolve(None)
    defaults = load_config(root).get("budgets", {})
    profile = profile or defaults.get("profile", "mobile")
    importance = importance or defaults.get("importance", "standard")
    budgets = assets.load_budgets(BUDGETS_FILE, root)
    try:
        budget = assets.budget_for(budgets, profile, importance)
    except ValueError as e:
        raise ToolError(str(e)) from e
    findings: List[Finding] = []
    totals = []
    for f in _model_files(target):
        where = f.relative_to(target).as_posix() if target.is_dir() else f.name
        try:
            info = assets.read_model(f)
            findings += assets.check_asset(f, info, budget, where)
            totals.append({"file": where, "triangles": info.get("total_triangles"),
                           "recommended_texture_px": assets.recommended_texture_px(info.get("size"))})
        except (ValueError, OSError, KeyError, json.JSONDecodeError) as e:
            findings.append(Finding("error", "unreadable-asset", str(e), where))
    result = summarize(findings)
    result.update({"budget": budget, "profile": profile, "importance": importance, "assets": totals})
    return result


# ---------------------------------------------------------------- Studio places

@mcp.tool(annotations=_ann(read_only=False))
def studio_import(scripts: List[Dict[str, Any]], label: str = "studio", replace: bool = False,
                  path: Optional[str] = None) -> Dict[str, Any]:
    """Audit a game that lives in Roblox Studio instead of files. Pass scripts read from the open place
    through the Roblox Studio MCP (the studio-audit skill has the execute_luau snippet), as a list of
    {"path": ["ServerScriptService", "Shop"], "class": "Script"|"LocalScript"|"ModuleScript",
    "source": "...", "runContext": "Legacy"|"Server"|"Client" (optional)}.
    Big games can be sent in batches with the same label (replace=false adds to what's stored; replace=true
    starts over). Writes only <project>/.devkit/studio/<label>/ and returns the path to pass to
    remote_security_audit, performance_report, luau_lint or release_validate."""
    root = _resolve(path)
    if root.is_file():
        root = root.parent
    try:
        return studio.import_scripts(devkit_dir(root), label, scripts, replace)
    except studio.ImportError_ as e:
        raise ToolError(str(e)) from e


# ---------------------------------------------------------------- snapshots & release

@mcp.tool(annotations=_ann(read_only=False))
def project_snapshot(action: str = "create", label: str = "", name: Optional[str] = None,
                     path: Optional[str] = None) -> Dict[str, Any]:
    """Snapshot project source into <project>/.devkit/snapshots (action='create'), list snapshots
    ('list'), or show added/changed/removed files since a snapshot ('compare', latest by default).
    Use before large changes to have a restore point and to report exactly what changed."""
    root = _resolve(path)
    if root.is_file():
        root = root.parent
    if action == "create":
        return snapshot.create(root, label)
    if action == "list":
        return {"snapshots": snapshot.list_snapshots(root)}
    if action == "compare":
        try:
            return snapshot.compare(root, name)
        except ValueError as e:
            raise ToolError(str(e)) from e
    raise ToolError("action must be 'create', 'list' or 'compare'.")


@mcp.tool(annotations=_ann())
def release_validate(path: Optional[str] = None, use_external: bool = True) -> Dict[str, Any]:
    """Pre-release gate. Runs structure validation, lint, security, performance, naming and dependency checks,
    plus release hygiene (README/LICENSE/CHANGELOG, TODO markers, print spam) and returns READY or NOT READY
    with the blocking reasons. It never publishes anything."""
    project, target = _project(path)
    sections: Dict[str, List[Finding]] = {
        "structure": structure.validate(project),
        "lint": lint.lint(project),
        "security": security.audit(project),
        "performance": performance.audit(project),
        "naming": naming.check(project),
        "dependencies": deps.audit(project)["findings"],
    }
    if use_external and externals.which("stylua"):
        sections["lint"] += [f for f in _external_findings(externals.stylua_check(project.root,
                                                                                  _rel_paths(project, target)))
                             if f.rule == "syntax"]
    if use_external and externals.which("selene"):
        sections["lint"] += _external_findings(externals.selene(project.root, _rel_paths(project, target)))
    hygiene: List[Finding] = []
    for doc in ("README.md", "LICENSE", "CHANGELOG.md"):
        if not (project.root / doc).exists() and not (project.root / (doc + ".txt")).exists():
            hygiene.append(Finding("warning", "missing-doc", f"{doc} is missing.", "."))
    sections["hygiene"] = hygiene

    blocking = [f for fs in sections.values() for f in fs if f.severity == "error"]
    report = {name: summarize(fs, 50) for name, fs in sections.items()}
    return {
        "verdict": "READY" if not blocking else "NOT READY",
        "blocking": [f.as_dict() for f in blocking[:50]],
        "sections": {k: v["counts"] for k, v in report.items()},
        "details": report,
        "note": "Static checks only. Also playtest on a phone-sized device in Studio and review the Developer "
                "Console before publishing.",
    }


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
