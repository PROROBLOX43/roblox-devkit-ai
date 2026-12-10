# DevKit MCP tools

The `roblox-devkit` MCP server works on files on disk: Rojo projects, folders of `.luau`/`.lua`, `.rbxlx`/`.rbxmx`
place and model files, and exported 3D models. It complements the official Roblox Studio MCP (the open place)
and the Blender MCP (modelling); it doesn't duplicate them.

## Safety model

- **No shell.** The server never runs a shell. It only starts these programs, by name, without a shell and
  with a timeout, if they're on PATH: `rojo`, `stylua`, `selene`, `luau-lsp`, `lune`, `rokit`, `aftman`, `uv`,
  `blender`. Missing ones are reported as skipped, not as errors.
- **Approved folders only.** Every path is resolved (symlinks included) and must be inside
  `ROBLOX_DEVKIT_ROOTS` or, if that's unset, the folder Claude Code was started in.
- **Read-only, except three tools.** `project_snapshot` (action `create`), `luau_typecheck` (sourcemap) and
  `studio_import` write, and only inside `<project>/.devkit/`. Nothing deletes files. Nothing publishes, uploads or uses the network.
- **Honest results.** Every check is static and heuristic. Results say which external tools ran, and the
  security tool says plainly that a clean result is not proof the game is exploit-proof.

All tools return JSON. Checks return `counts` (error/warning/info) and `findings`, each with `severity`, `rule`,
`message`, `where` (file or instance path), `line`, `snippet` and `fix`.

## Tools

| Tool | Inputs | What it does |
| --- | --- | --- |
| `devkit_doctor` | – | Checks Python, the MCP SDK, Rojo/StyLua/Selene/luau-lsp/Lune/Rokit, the approved folders, `default.project.json`, `.devkit.json`, Roblox type definitions, the Studio MCP launcher and the Blender add-on port. Every problem has a fix. |
| `project_analyze` | `path?` | Project summary: Rojo tree or folder, scripts by class and server/client/shared context, line counts, services, DataStore names, remotes created in code, ProcessReceipt, and place-file stats (parts, unanchored parts, shadow lights, particle rates, StreamingEnabled). |
| `project_validate` | `path?` | Rojo `$path` entries exist, JSON parses, no two files map to the same instance, `require()` paths resolve, Selene/StyLua configs present. |
| `luau_lint` | `path?`, `use_external=true`, `limit=200` | Built-in Roblox rules (deprecated APIs, `Instance.new` parent argument, `:Remove()`, modules without `return`, TODO markers, Motor6D `C0`/`C1` edits that break with the 2027 avatar joint upgrade, ContextActionService) plus Selene and StyLua when installed. |
| `luau_typecheck` | `path?`, `limit=200` | Runs `luau-lsp analyze` with Roblox definitions and a Rojo sourcemap written to `.devkit/`. |
| `remote_security_audit` | `path?`, `limit=200` | Remote handlers without type checks or rate limits, client-sent prices/damage applied directly, privileged remotes without permission checks, handlers that wait before granting (dupes), client values in HttpService calls, unsafe ProcessReceipt, DataStore races and missing `pcall`, `InvokeClient`, trusted TeleportData, Touched damage without a distance check, client network ownership, name-based admin checks, backdoors (`require(id)`, `loadstring`, `getfenv`), Discord webhooks. Follows named handler functions. |
| `performance_report` | `path?`, `limit=200` | Loops with no yield, heavy work in RenderStepped/Heartbeat, network sends per frame, connections in loops, deprecated `wait`/`spawn`/`delay`, print spam, and place-file costs. |
| `naming_convention_check` | `path?`, `limit=200` | File and script names against `.devkit.json` conventions, mixed `.lua`/`.luau`, default names, remote naming and duplicates, generic instance names. |
| `dependency_audit` | `path?` | Rokit/Aftman/Foreman pins and newer versions, Wally packages and lockfile, runtime `require(assetId)` and `InsertService:LoadAsset`. |
| `asset_manifest` | `path?` | Exported `.glb`/`.gltf`/`.obj`/`.fbx` files with triangles per mesh, materials, embedded texture sizes and dimensions in studs. FBX details come from the Blender export manifest. |
| `asset_export_validate` | `path` | Before importing to Studio: format, empty files, meshes over 20,000 triangles, textures over 4096 px or not embedded, missing UVs, more than one material per mesh, errors from the Blender manifest. |
| `asset_budget_check` | `path`, `profile?`, `importance?` | Triangles and texture sizes against a device profile (`low_mobile`, `mobile`, `console`, `pc`) and importance (`hero`, `standard`, `environment`, `background`). |
| `studio_import` | `scripts` (list of `{path, class, source, runContext?}`), `label`, `replace`, `path?` | Takes scripts copied out of an open Studio place (see the `studio-audit` skill), stores them in `.devkit/studio/<label>/` as a place file, and returns the path to run the other checks on. Findings then point at instance paths. Batches with the same label add up. |
| `project_snapshot` | `action` (`create`/`list`/`compare`), `label`, `name?`, `path?` | Zips the project's source into `.devkit/snapshots/` with a hash manifest, lists snapshots, or shows added/changed/removed files since one. |
| `release_validate` | `path?`, `use_external=true` | Runs structure, lint, security, performance, naming, dependency and hygiene (README/LICENSE/CHANGELOG) checks and returns **READY** or **NOT READY** with the blocking findings. Never publishes. |

## Rules by severity

**Errors block a release.** They're cases where the game is broken or exploitable as written: a client-sent
price applied directly, a privileged remote with no permission check, `loadstring`, `require(assetId)`,
ProcessReceipt that never returns `NotProcessedYet`, a `while true` with no yield, a module with no `return`,
a missing Rojo `$path`, a mesh over Roblox's limits.

**Warnings** need a look: missing rate limits or argument checks, DataStore calls without `pcall`, races between
servers, name-based admin checks, heavy per-frame work, deprecated APIs, budget overruns.

**Info** is advice: style, TODO markers, tool pins, connections made in a loop at start-up.

## Using it without Claude

The checks are plain Python. `scripts/devkit_report.py` writes the same results as a Markdown report and exits
with code 1 on NOT READY (or on warnings, with `--fail-on warning`), so it can gate CI. There's also a ready-made
[GitHub Action](github-action.md):

```bash
python scripts/devkit_report.py path/to/game --out REPORT.md
```

See [examples/audit-report](../examples/audit-report) for real output.
