# Installation

## Requirements

| Needed for | What | Notes |
| --- | --- | --- |
| Everything | [Claude Code](https://code.claude.com) | The plugin system and `claude plugin` commands |
| DevKit MCP server and hook | [uv](https://docs.astral.sh/uv/) | Runs the bundled Python server with `uvx`; it installs Python 3.10+ and the `mcp` package by itself |
| Working with Studio | Roblox Studio with its built-in MCP server enabled | See [studio-integration](#roblox-studio-mcp) below |
| Blender assets | Blender 4.2+ with the Blender Lab MCP add-on | See [blender-pipeline.md](blender-pipeline.md) |
| Better lint / type checks (optional) | Rojo, StyLua, Selene, luau-lsp | Install with [Rokit](https://github.com/rojo-rbx/rokit); the DevKit works without them and tells you what it skipped |

## Install the plugin

From GitHub:

```bash
claude plugin marketplace add PROROBLOX43/roblox-devkit-ai
claude plugin install roblox-devkit-ai@roblox-devkit
```

From a local clone (for development):

```bash
git clone https://github.com/PROROBLOX43/roblox-devkit-ai
claude plugin marketplace add ./roblox-devkit-ai
claude plugin install roblox-devkit-ai@roblox-devkit
```

Check it:

```bash
claude plugin details roblox-devkit-ai@roblox-devkit
```

You should see 19 skills, 15 agents, 1 hook and 1 MCP server. Then, inside Claude Code in your game's
folder, ask: *"run devkit_doctor"*. It checks every piece below and prints the fix for anything missing.

## Roblox Studio MCP

Studio ships its own MCP server; the DevKit doesn't replace it.

1. Open Studio → **Assistant** → **⋯** → **Manage MCP Servers** → turn on **Enable Studio as MCP server**.
2. Register it with Claude Code (once per machine):

   - Windows: `claude mcp add roblox-studio -- cmd.exe /c %LOCALAPPDATA%\Roblox\mcp.bat`
   - macOS: `claude mcp add roblox-studio -- /Applications/RobloxStudio.app/Contents/MacOS/StudioMCP`

3. Keep Studio open with your place. Claude lists open Studio sessions and asks which one to use when there
   is more than one.

## Blender MCP

1. Install the Blender Lab MCP add-on in Blender and start its server (it listens on `localhost`).
2. Register the `blender-mcp` server with Claude Code following the add-on's instructions.
3. `devkit_doctor` checks that the port answers. If your add-on uses a different port, set
   `BLENDER_MCP_PORT` (and `BLENDER_MCP_HOST` if it isn't local).

## Optional tools

```bash
rokit add rojo-rbx/rojo
rokit add JohnnyMorganz/StyLua
rokit add Kampfkarren/selene
rokit add JohnnyMorganz/luau-lsp
```

For type checking, download the Roblox type definitions into your project once:

```bash
python scripts/fetch_roblox_types.py --project .
```

This writes `.devkit/globalTypes.d.luau`, which `luau_typecheck` uses. Add `.devkit/` to `.gitignore`.

## Which folders the DevKit may read

The MCP server only touches the folders in `ROBLOX_DEVKIT_ROOTS` (separated by `:` on macOS/Linux and `;` on
Windows). If that isn't set it uses the project folder Claude Code was started in. Anything outside is
refused, symlinks included. The only place it writes is `<project>/.devkit/`.
