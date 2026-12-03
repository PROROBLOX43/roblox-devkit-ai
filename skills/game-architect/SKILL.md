---
name: game-architect
description: Design or restructure a Roblox game's architecture - client/server split, folder layout, services and modules, data flow, remotes, and how Rojo/Git or Studio-only workflows fit. Use when starting a game, adding a major system (inventory, combat, rounds, trading...), or untangling an existing codebase.
license: MIT
---

# Game architecture

Goal: a structure a new teammate understands in ten minutes, where the server owns every decision that matters.

## Steps

1. **Discover.** `project_analyze` (files) or `search_game_tree` + `script_search` (Studio). Map what exists: where scripts live, how they talk, what's saved. Respect existing conventions unless they're the problem.
2. **List the systems** the game needs and, for each: who owns the state (server), what the client may *request*, what it may only *display*.
3. **Choose the layout** from [references/layout.md](references/layout.md). One place per responsibility; shared code in ReplicatedStorage; secrets and authority in ServerScriptService/ServerStorage.
4. **Define the network contract** before coding: every RemoteEvent/RemoteFunction, its arguments and types, rate limit, and what the server validates. Fewer, well-named remotes beat one per button.
5. **Pick system designs** from [references/systems.md](references/systems.md) (player data, inventory, currency, shop, combat, matchmaking, rounds, quests, trading, daily rewards, settings, localization, analytics, cross-server, admin, onboarding).
6. **Write it down** in `docs/architecture.md` (or the project's equivalent): diagram of services, the remote contract table, data schema with version number.

## Rules

- Server: data, currency, inventory, damage, cooldowns, rewards, purchases, matchmaking. Client: input, camera, UI, effects, prediction that the server confirms.
- One module per system with a small public API; avoid "Utils" dumping grounds and deep inheritance.
- No circular requires. If two systems need each other, one exposes an event/signal instead.
- Data schema has a `version` field and a migration function from day one.
- Plan for StreamingEnabled: clients must not assume distant parts exist (`WaitForChild` with care, or streaming-aware patterns).
- Don't build a framework the game doesn't need. A small game can be five modules.

## Rojo vs Studio-only

- **Rojo + Git**: files are the source of truth for code. Never edit synced scripts in Studio; map/UI/lighting usually stay in the place file (or are exported as `.rbxmx` models). Write this decision into the README.
- **Studio-only**: use Studio MCP for code edits; save versions often; consider `project_snapshot` on an exported `.rbxlx` before big changes.
- Mixed teams: decide per folder (e.g. `ServerScriptService` and `ReplicatedStorage.Shared` from Rojo, `Workspace` from Studio) and put it in `default.project.json` comments/README.

## Output

Architecture doc + remote contract + list of modules to create, each with acceptance criteria. Then hand implementation to `luau-engineer` and system skills (`combat-systems`, `data-persistence`, ...).
