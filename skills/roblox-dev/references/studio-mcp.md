# Roblox Studio MCP: reference

The Studio MCP server is built into Roblox Studio (it replaced the old standalone `studio-rust-mcp-server`).
Tool names below were checked against a live Studio connection on 2026-12-10.
**Always check the live tool list first**; names and parameters change between Studio versions.

## Enable and connect

1. Studio → **Assistant** → **…** → **Manage MCP Servers** → turn on **Enable Studio as MCP server**.
2. Easiest: Assistant Settings → MCP Servers → **Quick connect** → Claude Code / Claude Desktop.
3. Manual: Windows `cmd.exe /c %LOCALAPPDATA%\Roblox\mcp.bat`, macOS `/Applications/RobloxStudio.app/Contents/MacOS/StudioMCP` (stdio).
4. Restart Studio and the client after config changes. Studio doesn't run on Linux.

## Tools by job

| Job | Tools |
|---|---|
| Pick the session | `list_roblox_studios` (name, studio id, place id) → pass `studio_id` everywhere |
| Open / switch places | `list_place` (recent, local files, your experiences, templates; only from the start page), `open_place` (place id or a local `.rbxl`/`.rbxlx` path), `close_place`. Opening replaces what that Studio has open: the user must save first and agree |
| State | `get_studio_state` (play state, available datamodel types) |
| Current Roblox guidance | `get_best_practices` (which APIs to use and what they replace), `list_roblox_skills` / `get_roblox_skill` (Roblox's step-by-step guides) |
| Read code | `script_search` (≤10 by name), `script_grep` (≤50 matches), `script_read` (whole or line range) |
| Edit code | `multi_edit` (several edits, creates the script if missing; needs `datamodel_type`) |
| Explore instances | `search_game_tree` (filters, depth), `inspect_instance` (properties, attributes, children) |
| Anything else | `execute_luau` (Edit / Client / Server datamodel) |
| Playtest | `start_stop_play`, `get_console_output`, `screen_capture`, `video_capture` |
| Drive a test player | `character_navigation`, `user_keyboard_input`, `user_mouse_input` |
| Plugins | `list_plugin_guis`, `capture_plugin_gui`, `list_plugin_actions`, `open_plugin` |
| Assets | `search_asset`, `insert_asset` (by id), `upload_image`, `store_image`, `generate_mesh`, `generate_material`, `generate_texture`, `generate_procedural_model`, `generate_scene`, `segment_mesh`, `generate_animation`, `generate_avatar`, `auto_setup_avatar`, `wait_job_finished` |
| Cloud | `open_cloud_invoke` (Open Cloud APIs; anything that changes live data needs the user's explicit OK) |
| Docs | `http_get` (Roblox docs) |
| Save | `save_place` (never publishes; a never-saved place must be saved manually once) |

## Check current guidance before writing engine code

Roblox replaces APIs often, and model training data lags. Before planning a system or writing Luau that touches engine APIs, call `get_best_practices` (filter with `query` or `area`) and prefer what it lists. At the time of writing it recommends, among others, the Input Action System over `ContextActionService:BindAction`, `UserInputService.PreferredInput` over `TouchEnabled` checks, the Audio API (`AudioPlayer`, `AudioEmitter`) over `Sound`, and Server Authority over `SetNetworkOwner`-based anti-cheat. Never use anything it marks deprecated.

## Safe patterns

**Inspect before editing.** `inspect_instance` or a read-only `execute_luau` that returns data:

```lua
-- Edit datamodel, read-only: count what's in a model
local m = workspace:FindFirstChild("Shop")
if not m then return "Shop not found" end
local counts = {}
for _, d in m:GetDescendants() do counts[d.ClassName] = (counts[d.ClassName] or 0) + 1 end
return counts
```

**Make changes undoable.** In Edit mode, wrap bulk changes in a ChangeHistoryService recording so the user can Ctrl+Z:

```lua
local CHS = game:GetService("ChangeHistoryService")
local id = CHS:TryBeginRecording("DevKit: build shop UI")
-- ...create/modify instances...
if id then CHS:FinishRecording(id, Enum.FinishRecordingOperation.Commit) end
```

**Big jobs in chunks.** `execute_luau` freezes Studio until it yields. Build large hierarchies in batches (build each chunk outside the DataModel, parent it, `task.wait()`).

**Verify by playtesting.** `start_stop_play` → reproduce the scenario (`character_navigation`, input tools) → `get_console_output` → `screen_capture` → stop. Read errors and warnings, not just "no crash".

**Don't fight Rojo.** If the project is Rojo-synced, edit the files on disk, not the synced scripts in Studio (Studio edits get overwritten on the next sync). Use Studio MCP for non-synced parts (map, UI instances, lighting) and for testing.

## When it's not connected

Run `devkit_doctor`. Common causes: Studio not open or not updated, the MCP toggle off, the client started before Studio, or a JSON typo in the client config. Say clearly that Studio work can't be verified until it's connected; don't pretend to edit.
