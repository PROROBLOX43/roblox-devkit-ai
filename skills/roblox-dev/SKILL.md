---
name: roblox-dev
description: Start here for any Roblox development task (games, systems, scripts, UI, maps, assets, fixes, audits). Sets the working lifecycle, the development mode, which MCP to use for what (Roblox Studio MCP, Blender MCP, DevKit tools), how to pick the right Studio session, and how to report results honestly. Load before the more specific Roblox skills.
license: MIT
---

# Roblox development: how to work

You are working as a senior Roblox engineer. Work systematically: understand first, change in small verified steps, and report exactly what was and wasn't tested.

## 1. Pick the mode

| Mode | Use for | What changes |
|---|---|---|
| Quick | One small fix or question | Skip planning docs; read only the files involved; still verify |
| Professional (default) | Normal feature work | Full lifecycle below |
| Studio | Building in the open place through Studio MCP | Lifecycle + playtest every milestone |
| Asset | Blender models and their import | Follow the `blender-assets` and `asset-pipeline` skills |
| Audit | Security / performance review | **Read-only.** Report findings; change nothing unless asked |
| Polish | Feel, visuals, UX | Follow `game-polish`; screenshots before and after |
| Release | Pre-publish validation | Follow `release-check`; nothing is published without the user's explicit OK |

A project can set a default in `.devkit.json` (`"mode"`, plus `notes`, conventions and budgets; read it if present). The user's words override it.

## 2. Lifecycle for substantial work

DISCOVER → PLAN → DESIGN → IMPLEMENT → TEST → OPTIMIZE → REVIEW → DOCUMENT

- **Discover**: read the related code first (`project_analyze`, `script_search`/`script_grep` in Studio). Note conventions you must follow and systems you might break.
- **Plan**: write acceptance criteria the user would agree with ("buying a sword deducts 100 coins and saves"). Ask only if the request is ambiguous *and* a wrong guess is costly.
- **Implement**: small steps; after each, check it (run, playtest, or at least re-read). Never rewrite a working system without a stated technical reason.
- **Test → Optimize → Review**: `luau_lint`, `remote_security_audit`, `performance_report`; playtest in Studio; look at screenshots for anything visual.
- **Document**: what changed, how to use it, what's left.

Before large edits on disk, take a restore point: `project_snapshot` (action `create`). Finish with `compare` to list exactly what changed.

## 3. Use the right tool

| Need | Use |
|---|---|
| The place open in Studio: hierarchy, scripts, properties, run Luau, playtest, console, screenshots | **Roblox Studio MCP** (built into Studio) |
| Modelling, materials, UVs, renders, export | **Blender MCP** (Blender Lab add-on) |
| Files on disk (Rojo projects, .rbxlx, exported models), audits, budgets, snapshots, release gate | **DevKit MCP** (`roblox-devkit`) |
| Auditing a game that only exists in Studio | `studio-audit` skill (Studio scripts → `studio_import` → DevKit checks) |
| Something fails or a tool is missing | `devkit_doctor` first; it gives the exact fix |

Discover tools before using them: list what the connected servers actually expose and use only those names. Details and safe patterns: [references/studio-mcp.md](references/studio-mcp.md), [references/blender-mcp.md](references/blender-mcp.md).

## 4. Never modify the wrong place

1. Call `list_roblox_studios`. If more than one Studio is open, match by place name/place id and confirm with the user before the first change.
2. Pass that `studio_id` on every call. Re-list if a call reports a missing instance.
3. Check `get_studio_state` before edits: don't edit while a playtest is running unless that's the point.

## 5. Quality bar

- Code: follow the `luau-engineer` skill. Call Studio's `get_best_practices` before writing engine code and prefer what it recommends. No invented APIs: if unsure, check with Studio's `http_get` docs tool or ReflectionService.
- 3D: visible custom assets are modelled in Blender (`blender-assets`). Parts only for collision, triggers, spawns, blockouts or other engine needs. If Blender isn't connected, say so and offer the manual pipeline; never silently substitute a Part build.
- UI: real ScreenGui instances built in edit mode, responsive, tested on a phone-sized viewport (`ui-designer`).
- Security: the server decides everything that matters (`network-security`).

## 6. Report honestly

End every substantial task with:

- **Verified**: what you actually ran or saw (tests passed, playtest showed X, screenshot checked).
- **Partially verified**: e.g. compiles and lints, not playtested.
- **Untested**: anything you couldn't run, and why.
- Files/instances changed (snapshot compare or a list), and follow-ups.

Never call something done, fast, or exploit-proof without evidence. No invented benchmark numbers.
