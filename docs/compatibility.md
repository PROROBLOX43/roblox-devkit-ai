# Compatibility

"Tested" means it ran during development of this version. "Not tested" means the code or instructions follow the
official documentation but haven't been run against the real thing yet. Reports and fixes are welcome.

| Component | Version | Status |
| --- | --- | --- |
| Claude Code | 2.1.335 | Tested: `claude plugin validate`, `marketplace add`, `install`, `details` |
| Python (MCP server, hook) | 3.10, 3.13 | Tested (3.11 and 3.12 not run, expected to work) |
| MCP Python SDK | 1.30.0, 2.3.0 | Tested (1.x through a fallback import) |
| uv | 0.11.32 | Tested (`uvx --from ./mcp roblox-devkit-mcp`) |
| Linux | x86_64 | Tested (server, hook, tests, examples) |
| Windows, macOS | – | Not tested. Paths use `pathlib`/`os.pathsep`; no shell commands |
| Rojo | 7.7.1 | Tested: all examples build |
| StyLua | 2.6.0 | Tested: hook, `luau_lint`, all examples |
| Selene | 0.33.0 | Tested with the hand-written `roblox_base` std only (the full Roblox std needs a download that was blocked in the test environment) |
| luau-lsp | 1.70.1 | Not tested. `luau_typecheck` parses its documented output format |
| Lune, Rokit | 0.11.2, 1.2.0 | Detected by `devkit_doctor`; not otherwise used |
| Roblox Studio MCP | built into Studio | Not tested live. Tool names and parameters come from Roblox's documentation |
| Blender | 5.3 (`bpy` module) | Tested: both example assets built, exported and rendered |
| Blender Lab MCP add-on | – | Not tested live. Tool names come from the add-on's tool listing |
