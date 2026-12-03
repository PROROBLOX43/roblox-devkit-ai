# Configuration

Put a `.devkit.json` in your project's root. Every field is optional; the schema is
[`config/devkit.schema.json`](../config/devkit.schema.json) and a full example is
[`config/devkit.example.json`](../config/devkit.example.json).

| Field | Type | Used by | Meaning |
| --- | --- | --- | --- |
| `mode` | `quick`, `professional`, `studio`, `asset`, `audit`, `polish`, `release` | skills | Default working mode. What you say in the chat overrides it. |
| `art_style` | string | `blender-assets`, `ui-designer` | E.g. `stylized`, `low-poly`, `realistic`, `simulator` |
| `target_devices` | list of `low_mobile`, `mobile`, `console`, `pc` | UI and performance skills | Devices you must test for |
| `ignore` | list of globs | all checks | Files to skip, e.g. vendored code |
| `conventions` | object | `naming_convention_check` | `module_case`, `script_case`, `remote_case` (`PascalCase`, `camelCase`, `snake_case`, `kebab-case`), `extension` (`.luau` or `.lua`) |
| `budgets` | object | `asset_budget_check` | Default `profile` and `importance` when the tool call doesn't give them |
| `asset_budgets` | object | `asset_budget_check` | Override any budget number; merged into the defaults, so you only list what changes |
| `max_prints` | number | `performance_report` | Print statements allowed per script before it's flagged (default 10) |
| `notes` | list of strings | skills | Facts about the project every agent should know ("Rojo owns src/, Studio owns Workspace") |

## Modes

| Mode | Use for |
| --- | --- |
| Quick | One small fix or question; minimal planning, still verified |
| Professional | Normal feature work with the full lifecycle (default) |
| Studio | Building directly in the open place, playtesting every milestone |
| Asset | Blender models and their import |
| Audit | Read-only security/performance review |
| Polish | Feel, visuals and UX, with before/after screenshots |
| Release | Pre-publish validation; nothing is published without your explicit OK |

## Environment variables

| Variable | Default | Meaning |
| --- | --- | --- |
| `ROBLOX_DEVKIT_ROOTS` | Claude Code's project folder | Folders the MCP server may read |
| `ROBLOX_DEVKIT_TYPES` | `<project>/.devkit/globalTypes.d.luau` | Roblox type definitions for `luau_typecheck` |
| `BLENDER_MCP_HOST` / `BLENDER_MCP_PORT` | `127.0.0.1` / `9876` | Where `devkit_doctor` looks for the Blender add-on |

## Default asset budgets

Starting points, not measured limits. Tune them for your game with the MicroProfiler and real devices.

| Profile | Max texture | Hero | Standard | Environment | Background |
| --- | --- | --- | --- | --- | --- |
| `low_mobile` | 512 px | 5,000 | 1,500 | 3,000 | 300 |
| `mobile` | 1024 px | 8,000 | 2,500 | 6,000 | 600 |
| `console` | 2048 px | 15,000 | 5,000 | 12,000 | 1,500 |
| `pc` | 2048 px | 20,000 | 6,000 | 15,000 | 2,000 |

Triangle numbers are per mesh. Every profile also allows one material per mesh. Roblox's own hard limit is
20,000 triangles per mesh and 4096 px per texture.
