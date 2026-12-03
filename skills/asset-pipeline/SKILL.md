---
name: asset-pipeline
description: Move a Blender asset into Roblox Studio correctly - export (one combined FBX or GLB with Roblox's recommended settings), validate the file, import (3D Importer, Open Cloud upload + insert_asset, or user hand-off), then configure MeshParts and verify scale, orientation, materials, pivots, collisions and anchoring in Studio. Use after modelling, or when an imported asset looks wrong.
license: MIT
---

# Asset pipeline: Blender → Roblox

## 1. Export

Recommended: the **Roblox Export Kit** add-on (github.com/PROROBLOX43/blender-roblox-export): it validates first and writes a manifest. Manually, Roblox's documented FBX settings are:

- Apply Scalings: **FBX Unit Scale** (scene Unit Scale left at 1.0), Forward **Z**, Up **Y**
- Path Mode **Copy** + **Embed Textures**; no leaf bones; Bake Animation only for animated exports
- Or export **glTF/GLB** (no scale tweaks needed)

Default to **one combined file per asset or set** so the user imports once. Keep the `.blend` next to it.

```python
# Blender MCP: export the selection with Roblox's settings
import bpy
bpy.ops.export_scene.fbx(filepath=r"<out>/Crate.fbx", use_selection=True, apply_scale_options="FBX_SCALE_UNITS",
                         axis_forward="Z", axis_up="Y", path_mode="COPY", embed_textures=True,
                         add_leaf_bones=False, bake_anim=False)
result = {"exported": True}
```

## 2. Validate before importing

`asset_export_validate` on the file or folder (format, 20k triangle limit, textures ≤4096px and embedded, missing UVs, errors from the add-on manifest), then `asset_budget_check` with the right device profile and importance. Fix in Blender, re-export, re-check.

## 3. Import (pick what's available, say which you used)

The Studio MCP has no "import this file from disk" tool. Options:

1. **3D Importer (manual, always works):** ask the user to use Studio's **Import 3D** with the exported file. Give them the exact file path and the settings: keep scale in studs, World Forward **Front**, World Up **Top**; import as a Model. Wait for them, then continue with step 4.
2. **Open Cloud Assets API:** if the user has an API key with asset write permission, the model can be uploaded as an asset, then placed with Studio MCP `insert_asset` by its id. Never ask the user to paste keys into chat; they set them up locally.
3. **Already uploaded:** `search_asset` (Creator Inventory) then `insert_asset`.

## 4. Configure and verify in Studio (Studio MCP)

Run a read-only `execute_luau` check, then fix what's wrong. See [references/verify.md](references/verify.md) for the script. Verify:

- **Scale**: bounding box in studs matches the Blender dimensions/manifest (±1%).
- **Orientation**: up is up, front faces the intended way.
- **Pivot**: `Model.PrimaryPart`/`WorldPivot` where it should be (wheels at axles).
- **Materials/textures** applied; SurfaceAppearance where PBR was intended.
- **Collisions**: `CollisionFidelity` (Box/Hull for props, Default/Precise only when gameplay needs it); `CanCollide/CanQuery/CanTouch` off on decoration.
- **Anchoring/welds**: static props anchored; moving assemblies welded with one unanchored root.
- **Naming**: instances keep their Blender names; organised under one Model.

Then `screen_capture` from a couple of angles next to a character for scale. Report what you verified, with images.

## Fallback when Blender isn't connected

Tell the user Blender MCP isn't reachable (`devkit_doctor` shows why). Offer to write the Blender script for them to run, or wait. Don't substitute a Part model unless they explicitly accept a placeholder; if they do, name it `PLACEHOLDER_<Asset>`.
