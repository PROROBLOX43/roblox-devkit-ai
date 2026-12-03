---
name: code-review
description: Review Roblox Luau code or a change set like a senior reviewer - correctness, security, performance, readability, consistency with the project, and test coverage - with prioritized, actionable findings. Use for pull requests, "review my script", or before merging a feature.
license: MIT
---

# Code review

## Scope

Review what changed (diff, `project_snapshot` compare, or the files named) plus whatever it touches. Read callers and the remote contract before judging a handler.

## Automated pass first

`luau_lint` → `luau_typecheck` (if set up) → `remote_security_audit` → `performance_report` → `naming_convention_check` on the changed paths. Use these as leads, not verdicts.

## Manual pass (in priority order)

1. **Correctness**: does it do what the feature needs? Edge cases (nil, empty, player left, character respawned, data not loaded, streaming)? Races between client and server?
2. **Security**: server authority, argument validation, rate limits, purchase handling (see `network-security`).
3. **Data safety**: no data loss paths; saves use the project's persistence layer correctly.
4. **Performance**: per-frame work, leaks (connections, per-player tables), network chatter.
5. **Readability**: names, function size, comments explain why, no dead code or debug prints, matches project style.
6. **Tests/verification**: was it playtested? Are there tests where the project has them?

## Output

Group by severity: **Must fix** (bugs, exploits, data loss) → **Should fix** (performance, maintainability) → **Nits** (style). Each item: file:line, what's wrong, why it matters, a concrete fix (code if short). Mention what's good too, briefly. Don't rewrite the author's working code just to match your taste.
