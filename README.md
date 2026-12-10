![Roblox DevKit AI](assets/banner.png)

# Roblox DevKit AI

[![CI](https://github.com/PROROBLOX43/roblox-devkit-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/PROROBLOX43/roblox-devkit-ai/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

An open-source [Claude Code](https://code.claude.com) plugin for building Roblox games the way an experienced
team would: server-authoritative code, real editable UI, Blender-made assets, playtests through Roblox Studio,
and a release gate that tells you plainly what is and isn't ready.

It bundles **20 skills**, **15 agents**, a **Luau safety hook**, a local **MCP server with 15 tools** and a
**GitHub Action**. It audits Rojo projects, place files and games that only live in Studio. It works alongside Roblox's own Studio MCP server and the Blender MCP add-on instead of
replacing them.

> **Status: 0.2.0, early.** Everything that runs on files is tested (53 automated tests, five examples, a real
> audit report). The Studio and Blender MCP integrations follow the official tool listings but haven't been
> exercised live yet. See [compatibility](docs/compatibility.md) for exactly what was tested.

## What it does

- **Builds whole features, not snippets.** A lifecycle (discover → plan → implement → test → review → document),
  seven working modes and specialist agents that each own one area.
- **Catches the mistakes that get games exploited.** Client-sent prices, admin remotes anyone can fire, missing
  rate limits, remotes that can be spammed to dupe rewards, unsafe `ProcessReceipt`, DataStore races, trusted
  TeleportData, Touched damage with no distance check, backdoors like `require(assetId)` and `loadstring`.
- **Warns about Roblox engine changes** before they break your game, like the R15 avatar joint upgrade on
  18 February 2027 that breaks Motor6D `C0`/`C1` edits.
- **Keeps Luau human-quality.** Idiomatic, typed where it helps, small modules, no invented APIs. Every saved
  `.luau` file is checked for syntax errors and backdoor patterns automatically.
- **Treats 3D art properly.** Visible assets are modelled in Blender, exported as one combined FBX with Roblox's
  settings, and checked against triangle and texture budgets before import.
- **Builds UI as real ScreenGuis** you can open and edit in Studio, scaled for phones.
- **Says what it didn't test.** Reports separate "verified" from "not verified" every time.

## Quick start

You need Claude Code and [uv](https://docs.astral.sh/uv/).

```bash
claude plugin marketplace add PROROBLOX43/roblox-devkit-ai
claude plugin install roblox-devkit-ai@roblox-devkit
```

Open Claude Code in your game's folder and try:

- *"Run devkit_doctor"*: checks your setup and tells you how to fix anything missing.
- *"Audit this game for exploits"*: read-only security review with file and line references.
- *"Add a shop with three items, saved with session locking, and a mobile-friendly UI"*.
- *"Model a low-poly treasure chest in Blender and get it into Studio"*.
- *"Is this ready to publish?"*: runs the release gate.

Full setup, including the Studio and Blender MCP servers: [docs/installation.md](docs/installation.md).

## How it fits together

```mermaid
flowchart LR
  You([You]) --> CC[Claude Code]
  CC --> P
  subgraph P[Roblox DevKit AI]
    direction TB
    S[20 skills] --- A[15 agents]
    H[Luau hook] --- D[DevKit MCP<br/>15 tools]
  end
  CC --> RS[Roblox Studio MCP]
  CC --> BM[Blender MCP]
  D --> F[(Project files)]
  RS --> ST[(Open place)]
  BM --> BL[(Blender)]
  BL -- one combined FBX --> F
  F -- Rojo / Import 3D --> ST
```

More detail: [docs/architecture.md](docs/architecture.md).

## Skills

Claude loads these automatically when a task matches. `roblox-dev` is the entry point.

| Skill | For |
| --- | --- |
| `roblox-dev` | Start here: modes, lifecycle, which MCP to use, picking the right Studio session, honest reporting |
| `game-architect` | Client/server split, services, folder layout, remote contract, data schema |
| `luau-engineer` | Writing Luau that reads like an experienced developer wrote it |
| `network-security` | Remote validation, rate limits, dupes, purchase safety, backdoor sweeps |
| `data-persistence` | DataStores with session locks, retries, autosave, migrations |
| `economy-designer` | Currencies, sinks, pricing, passes and products, paid random item rules |
| `combat-systems` | Server-authoritative hits, damage, cooldowns, projectiles |
| `vehicle-systems` | Constraint-based cars, karts, bikes and boats with network ownership |
| `animation-engineer` | Animations, Blender rigs, Animator setup, events |
| `ui-designer` | Real ScreenGui UI built in edit mode, responsive, tested on phone sizes |
| `map-builder` | Layout, blockouts, modular Blender kits, lighting |
| `blender-assets` | Modelling original assets in Blender through the Blender MCP |
| `asset-pipeline` | Export, validate, import and verify Blender assets in Studio |
| `game-polish` | Feedback, juice, onboarding, sound and camera |
| `performance-audit` | Measuring and fixing frame time, memory, network and physics |
| `bug-fixer` | Reproduce, isolate, fix and verify |
| `playtest` | Driving playtests through the Studio MCP with screenshots and console checks |
| `code-review` | Senior-level review of a change set |
| `release-check` | The pre-publish gate and sign-off |
| `studio-audit` | Auditing a game that only lives in Studio, through the Studio MCP |

## Agents

`devkit-orchestrator` plans multi-step work and hands pieces to these specialists:
`game-architect`, `luau-engineer`, `gameplay-engineer`, `network-engineer`, `ui-ux-designer`, `blender-artist`,
`environment-designer`, `animation-specialist`, `economy-designer`, `documentation-writer`, and four reviewers that
can't quietly change code: `security-auditor` and `qa-tester` (no Write or Edit), `performance-engineer` and
`release-manager` (no Write).

## DevKit MCP tools

| Tool | What it checks |
| --- | --- |
| `devkit_doctor` | Your setup: Python, tools, Studio MCP launcher, Blender add-on port |
| `project_analyze` | Scripts, contexts, services, DataStores, remotes, place-file stats |
| `project_validate` | Rojo paths, `require()` targets, duplicate instance paths, configs |
| `luau_lint` | Built-in Roblox rules plus Selene and StyLua when installed |
| `luau_typecheck` | luau-lsp with Roblox definitions and a Rojo sourcemap |
| `remote_security_audit` | Remote handlers, purchases, DataStores, backdoors, webhooks |
| `performance_report` | Unyielding loops, per-frame work, network spam, place costs |
| `naming_convention_check` | Naming conventions, default names, duplicate remotes |
| `dependency_audit` | Tool pins, Wally packages, code loaded at runtime |
| `asset_manifest` | Triangles, materials, textures and sizes of exported models |
| `asset_export_validate` | Roblox limits before import: triangles, textures, UVs |
| `asset_budget_check` | Assets against device budgets (low-end phone to PC) |
| `project_snapshot` | Restore points and "what changed" reports |
| `studio_import` | Scripts copied out of an open Studio place, so every check above can run on them |
| `release_validate` | Everything above, as a READY / NOT READY verdict |

The server never runs a shell, only reads folders you approve, writes only to `<project>/.devkit/`, never deletes
and never publishes. Details: [docs/mcp-tools.md](docs/mcp-tools.md).

## Audit a game that lives in Studio

Most games aren't in Rojo files. With Studio open and its MCP server on, ask Claude *"audit this place for
exploits"*. The `studio-audit` skill copies every script out of the place through the Studio MCP (without
changing anything), hands them to `studio_import`, and runs the security, performance and lint checks.
Findings point at instance paths like `game.ServerScriptService.Shop`, line by line.

## GitHub Action

Run the same checks on every push and pull request, with findings shown on the changed lines:

```yaml
# .github/workflows/devkit.yml
name: DevKit audit
on: [push, pull_request]
jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: PROROBLOX43/roblox-devkit-ai@v0.2.0
        with:
          path: .           # your Rojo project, .luau folder, or a folder with .rbxlx files
          fail-on: error    # error, warning or never
```

The report goes to the job summary. Options and outputs: [docs/github-action.md](docs/github-action.md).

## Blender workflow

Reference → blockout → model (one material and one UV set per mesh, no floating parts) → renders from four
angles, fixed until they look right → one combined FBX with Roblox's export settings → `asset_export_validate`
and `asset_budget_check` → Studio's **Import 3D** → check scale, pivots and collision in a playtest.

The [coin](examples/blender-prop) and [go-kart](examples/vehicle-starter) in the examples were built this way,
and the budget check caught the coin at 1,508 triangles (just over budget for low-end phones) before it shipped
at 1,348. Full guide: [docs/blender-pipeline.md](docs/blender-pipeline.md).

<p>
  <img src="examples/blender-prop/Coin_preview.png" width="49%" alt="Coin renders from four angles">
  <img src="examples/vehicle-starter/blender/Kart_preview.png" width="49%" alt="Go-kart renders from four angles">
</p>

## Examples

| Example | Shows |
| --- | --- |
| [demo-game](examples/demo-game) | **Coin Rush**, a complete round-based minigame: secure shop and inventory, session-locked saving, a HUD made of real ScreenGui instances |
| [fps-movement](examples/fps-movement) | Sprint, crouch, slide, FOV kick and camera bob, with a server-side speed check |
| [vehicle-starter](examples/vehicle-starter) | A Blender go-kart and a constraint rig with suspension, steering and drive |
| [blender-prop](examples/blender-prop) | A prop built, exported and budget-checked end to end |
| [audit-report](examples/audit-report) | Real DevKit output on a deliberately vulnerable project |

Every Luau example passes StyLua, builds with Rojo and gets READY from `release_validate`. None of them has been
playtested in Studio by the automated checks; each README says what still needs a Studio test.

## Configuration

Optional `.devkit.json` in your project root sets the default mode, art style, target devices, naming conventions,
asset budgets and notes every agent should know. See [docs/configuration.md](docs/configuration.md).

## Compatibility

Tested with Claude Code 2.1.335, Python 3.13, Rojo 7.7.1, StyLua 2.6.0, Selene 0.33.0 and Blender 5.3 on Linux.
Roblox Studio MCP and Blender MCP integration haven't been tested live yet. Full matrix:
[docs/compatibility.md](docs/compatibility.md).

## Troubleshooting

Run `devkit_doctor` first. Common problems and fixes: [docs/troubleshooting.md](docs/troubleshooting.md).

## Roadmap

See [ROADMAP.md](ROADMAP.md). Next up: live-tested Studio and Blender workflows, `.rbxl` (binary) place files, SARIF
output for GitHub code scanning, and luau-lsp in CI.

## Contributing and security

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). Please report security problems privately as
described in [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE) © QuartzGamesStudios. Roblox and Roblox Studio are trademarks of Roblox Corporation; this project
isn't affiliated with or endorsed by Roblox or Blender.
