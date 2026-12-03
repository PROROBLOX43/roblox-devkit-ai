# Blender MCP: reference

DevKit targets the **Blender Lab MCP server** (projects.blender.org/lab/blender_mcp): a Blender add-on plus an MCP
server (`blender-mcp`) that talk over a local TCP socket. Other community Blender MCPs exist with different tool
names; check the live tool list and adapt.

## Setup

1. Install the Blender MCP add-on/extension from the Blender Lab project and enable it.
2. Start its server from the add-on preferences (host/port are configured there; a common default is `localhost:9876`).
3. Register the `blender-mcp` server in your MCP client (see the project's documentation).
4. `devkit_doctor` probes the local port and tells you if Blender isn't listening.

## Tools (Blender Lab listing)

| Job | Tools |
|---|---|
| Run code in the open Blender | `execute_blender_code` (assign a JSON-serialisable dict to `result` to return data) |
| Run code in background Blender | `execute_blender_code_for_cli` (and `*_for_cli` variants of the summaries) |
| Scene | `get_objects_summary`, `get_object_detail_summary` |
| .blend file | `get_blendfile_summary_datablocks`, `..._missing_files`, `..._of_linked_libraries`, `..._path_info`, `..._usage_guess` |
| See the result | `get_screenshot_of_window_as_image`, `get_screenshot_of_area_as_image`, `render_viewport_to_path`, `render_thumbnail_to_path` |
| Navigate UI | `jump_to_tab_by_name`, `jump_to_view3d_object_by_name`, ... |
| Look things up | `search_api_docs`, `search_manual_docs`, `get_python_api_docs` |

## Patterns

- **Script in steps.** One `execute_blender_code` per logical step (blockout, detail pass, materials, UVs, export), each returning a small summary (`result = {"objects": [...], "tris": n}`), so failures are easy to locate.
- **Look at it.** After each visual step, render from front, side, back and 3/4 (`render_viewport_to_path` with the camera moved, or `get_screenshot_of_area_as_image`) and actually inspect the images before moving on.
- **Use the API docs tools** instead of guessing `bpy` signatures; Blender's API changes between versions (e.g. `Material.use_nodes` is deprecated in 5.x).
- **Keep the .blend.** Save the editable source next to the export.

## When it's not connected

Say so. Offer: (a) the user starts Blender + the add-on server, or (b) the manual pipeline in the `asset-pipeline` skill. Never replace a modelled asset with a pile of Studio Parts without the user agreeing to that downgrade.
