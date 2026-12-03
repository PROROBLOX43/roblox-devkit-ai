---
name: luau-engineer
description: Write or modify Luau for Roblox the way an experienced Roblox developer would - idiomatic, typed where it helps, small focused functions, correct services and task library, no invented APIs, no filler. Use whenever creating or editing scripts, modules or Luau code in Studio or a Rojo project.
license: MIT
---

# Luau engineering

## Before writing

- Read the surrounding code. Match its naming, module pattern, typing level and formatting. Don't "modernize" unrelated code.
- Know where it runs: Script (server), LocalScript (client), ModuleScript (shared). Put authority on the server.
- If you're not sure an API exists or how it behaves, check it (Studio MCP `http_get` on the Roblox docs, or `execute_luau` with ReflectionService) before using it.

## How the code should read

- Services at the top: `local Players = game:GetService("Players")`.
- `--!strict` for new modules when the project uses types; annotate public functions and data shapes; don't fight the type checker with `:: any` everywhere.
- Early returns instead of nesting. Small functions with names that say what they do.
- Names: `PascalCase` modules/types, `camelCase` locals/functions, `UPPER_SNAKE` constants. No `temp`, `data2`, `myFunc`.
- Comments explain *why* (a decision, a Roblox quirk), not what the next line does.
- No print debugging left behind; use `warn` for real problems.
- No TODOs or stub functions presented as done. If something is out of scope, say so in your report.

Full guide with examples: [references/style.md](references/style.md). Common patterns (modules, signals, cleanup, typed data, retries): [references/patterns.md](references/patterns.md).

## Roblox specifics that matter

- `task.wait/spawn/defer/delay`, never `wait/spawn/delay`.
- Set properties, then `Parent` last; never `Instance.new(class, parent)`.
- Disconnect connections you own; `Destroy()` instances you create; clean up on `PlayerRemoving`.
- Per-frame code (`RunService.Heartbeat`/`RenderStepped`) stays tiny: no instance creation, no `GetDescendants`, no network sends.
- Wrap DataStore/HTTP/Marketplace calls in `pcall` with retries; they fail in normal operation.
- Remotes: the server validates type, range, ownership, distance and rate for every argument (see `network-security`).
- Prefer attributes and `CollectionService` tags over deep name lookups and long `.Parent` chains.

## After writing

1. Run `luau_lint` (and `luau_typecheck` if luau-lsp is set up) on the changed files; fix errors and warnings you introduced.
2. For server code touching remotes, data or purchases: `remote_security_audit`.
3. Run it: playtest through Studio MCP and read `get_console_output`, or the project's tests.
4. Report what you verified and what you didn't.
