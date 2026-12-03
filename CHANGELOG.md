# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and the project uses [Semantic Versioning](https://semver.org/).

## [0.1.0] - unreleased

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
