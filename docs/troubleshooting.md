# Troubleshooting

Start with **`devkit_doctor`**. It checks every piece and prints the fix.

| Symptom | Cause | Fix |
| --- | --- | --- |
| `roblox-devkit` tools don't appear | `uv` isn't installed or not on PATH | Install uv, restart Claude Code, then `/mcp` to see server status |
| "is outside the approved project folders" | The path isn't under `ROBLOX_DEVKIT_ROOTS` or the folder Claude Code was started in | Start Claude Code in your game's folder, or set `ROBLOX_DEVKIT_ROOTS` |
| `luau_lint` says Selene/StyLua "not installed" | They aren't on PATH | `rokit add Kampfkarren/selene` / `rokit add JohnnyMorganz/StyLua`. Built-in rules still run |
| Selene: "Could not collect standard library" | Selene downloads Roblox's API dump on first run and couldn't reach it | Run it once with internet access; it caches the result |
| `luau_typecheck` reports missing definitions | No Roblox type definitions yet | `python scripts/fetch_roblox_types.py --project .` |
| Studio tools missing | Studio's MCP server is off, or Studio is closed | Studio → Assistant → ⋯ → Manage MCP Servers → Enable Studio as MCP server; keep the place open |
| Claude edits the wrong place | More than one Studio is open | The skills tell Claude to list sessions and confirm; say which place you mean |
| `blender_mcp: Nothing is listening` | Blender closed or its MCP add-on server not started | Start the add-on's server; set `BLENDER_MCP_PORT` if you changed it |
| Imported model is huge or tiny | Export scale or import unit | FBX "Apply Scalings: FBX Units Scale"; Studio Import 3D "Scale Unit: Stud" |
| Imported model faces the wrong way | Forward axis differs between Blender and the import | Rotate the Model in Studio once, or rotate it in Blender before the next export. Rigs in this repo (e.g. the vehicle starter) work out direction from the model itself |
| The hook never reports syntax errors | StyLua isn't on PATH, so the hook skips its syntax check | Install StyLua; the backdoor check runs either way |
| `release_validate` says NOT READY | At least one error-level finding | Fix the items under `blocking`; each has a `fix` |
