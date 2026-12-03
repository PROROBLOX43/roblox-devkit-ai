# roblox-devkit-mcp

The local MCP server bundled with [Roblox DevKit AI](../README.md). It works on project files on disk
(Rojo projects, folders of `.luau`, `.rbxlx` place files and exported 3D assets) and complements the
official Roblox Studio MCP and Blender MCP instead of duplicating them.

See [docs/mcp-tools.md](../docs/mcp-tools.md) for every tool, its inputs and outputs, and the safety model.

```bash
uvx --from . roblox-devkit-mcp          # run from this folder
python -m unittest discover -s tests -v  # offline tests
```
