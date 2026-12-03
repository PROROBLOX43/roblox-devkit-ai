---
name: bug-fixer
description: Debug and fix Roblox bugs systematically - reproduce in Studio, read console output and stack traces, isolate the cause, make the smallest correct fix, and verify with a playtest without breaking other systems. Use for errors, broken features, desyncs, data issues, or "it doesn't work".
license: MIT
---

# Bug fixer

## Steps

1. **Pin down the symptom**: what happens, what should happen, when (server/client, join/respawn/round end), how often. Ask for the console output if the user has it.
2. **Reproduce**: Studio MCP `start_stop_play` → drive the scenario (`character_navigation`, `user_keyboard_input`, `user_mouse_input`) → `get_console_output` → `screen_capture`. Multiplayer bugs need a multi-client test.
3. **Read the evidence**: the first error usually matters most; follow the stack trace to the line (`script_read` with line ranges). Note warnings about infinite yield, nil indexing, and remote errors.
4. **Find the cause, not the symptom**: check assumptions (does the instance exist yet? streaming? character respawned? race between client and server? data loaded?). Add a temporary targeted `warn` if needed, and remove it after.
5. **Fix minimally** in the project's style. Don't refactor unrelated code in the same change. Snapshot first for file-based projects (`project_snapshot`).
6. **Verify**: reproduce again: the bug is gone, the console is clean, and related features still work (quick regression pass). For data bugs, rejoin and confirm persistence.
7. **Report**: cause in one or two sentences, the fix, how it was verified, anything still unverified.

## Frequent Roblox causes

- `WaitForChild`/streaming: instance not replicated yet; or `FindFirstChild` used where it may legitimately be nil.
- Character respawn: references to the old character/humanoid; connections not re-made in `CharacterAdded`.
- Client/server mix-ups: LocalScript changing something that only changes locally; Script in the wrong container (doesn't run).
- `ResetOnSpawn` UI recreated on death, breaking references.
- Remote argument order/type mismatches between client and server.
- DataStore failures not handled (pcall missing) or data used before it loaded.
- Deprecated `wait()` timing assumptions; race conditions on `PlayerAdded` for players already in game (loop over `Players:GetPlayers()` too).
