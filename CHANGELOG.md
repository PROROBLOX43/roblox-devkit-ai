# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and the project uses [Semantic Versioning](https://semver.org/).

## [0.2.0] - unreleased

### Added
- **Audit games that live in Studio.** New `studio-audit` skill and `studio_import` MCP tool: Claude copies
  every script out of the open place through the Roblox Studio MCP, and all DevKit checks run on it with
  findings at instance paths (`game.ServerScriptService.Shop`). Read-only for the place.
- **GitHub Action** (`uses: PROROBLOX43/roblox-devkit-ai@v0.2.0`): runs the DevKit checks on any repository,
  writes the report to the job summary, shows findings on the lines of pull requests, and fails on errors
  (or warnings, or never).
- Security rules: `yield-before-grant` (remote handlers that wait before granting, a common dupe),
  `client-controlled-http` (client values in HttpService URLs/bodies), `teleport-data-trust`,
  `touch-damage-unchecked` (Touched damage without a distance check) and `client-network-ownership`.
- Engine-change rules: `avatar-joint-upgrade` (Motor6D C0/C1 writes and `IsA("Motor6D")` checks that break
  when R15 avatars switch to AnimationConstraint joints on 18 February 2027) and `context-action-service`
  (ContextActionService is being sunset in favour of the Input Action System).
- `scripts/devkit_report.py`: `--fail-on error|warning|never` and `--annotations` for GitHub Actions.

### Changed
- Studio MCP reference checked against a live Studio connection: adds `open_place`/`list_place`/`close_place`,
  `get_best_practices`, Roblox's own skills, scene/texture generation, `segment_mesh`, `video_capture` and
  plugin tools. Skills now tell Claude to call `get_best_practices` before writing engine code.
- The security, performance and release agents use `studio-audit` when a game has no Rojo files.

## [0.1.0] - 2026-12-03

### Added
- Claude Code plugin with 19 skills, 15 agents (orchestrator plus specialists) and a PostToolUse hook that checks
  saved Luau files for syntax errors and backdoor patterns.
- `roblox-devkit` MCP server with 14 tools: setup doctor, project analysis and validation, lint, type check,
  security audit, performance report, naming and dependency checks, asset manifest/validation/budgets,
  snapshots and a release gate. No shell, sandboxed to approved folders, writes only to `.devkit/`.
- Examples: Coin Rush demo game, FPS movement controller, vehicle starter with a Blender go-kart, Blender coin
  prop, and a real audit report.
- `scripts/devkit_report.py` for Markdown audit reports and CI gating; `scripts/fetch_roblox_types.py` for
  luau-lsp definitions.
- Documentation, `.devkit.json` schema, CI, and community files.
