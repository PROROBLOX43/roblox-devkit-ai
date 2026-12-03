---
name: playtest
description: Playtest Roblox games through the Studio MCP - start and stop play, drive the character, simulate keyboard and mouse input, capture screenshots and video, read console output, test multiple devices and players, and write a clear test report. Use to verify any feature, UI or fix before calling it done.
license: MIT
---

# Playtest

## Plan the test (2 minutes)

Write the cases from the acceptance criteria: the happy path, edge cases (no money, full inventory, dying mid-action, rejoining), and the device sizes that matter (phone landscape, tablet, 1080p, gamepad).

## Run (Studio MCP)

1. `get_studio_state` → make sure you're in Edit mode on the right place (`studio_id`).
2. `start_stop_play` to start (solo) or the multi-client test for multiplayer features.
3. Drive it: `character_navigation` (to a position or instance), `user_keyboard_input`, `user_mouse_input`. Use `execute_luau` in the Server/Client datamodel to read state (attributes, leaderstats, data) rather than guessing from visuals.
4. Capture: `screen_capture` at each checkpoint (video only when motion matters; it costs more). Look at every image.
5. `get_console_output`: errors and warnings from both server and client.
6. `start_stop_play` to stop. Always stop before editing.

## Report

| Case | Steps | Expected | Actual | Evidence |
|---|---|---|---|---|
| Buy sword with enough coins | Walk to shop, click Buy | Coins −100, sword in backpack | ✅ as expected | screenshot 2, console clean |

Then list: errors seen in the console (even if unrelated), visual issues, what wasn't tested (e.g. real phone, real purchases, multiple servers) and why.

## Notes

- Real Robux purchases, real teleports between places and some platform features can't be fully tested in Studio; say so.
- Device emulation approximates phones; recommend a real-device test before release.
