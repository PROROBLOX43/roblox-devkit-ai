---
name: blender-assets
description: Model original 3D assets for Roblox in Blender through the Blender MCP - weapons, vehicles, buildings, furniture, booths, props, pets, creatures, characters, machines and map pieces - in any art style (low-poly, stylized, stud-style, realistic, simulator, cartoon, competitive FPS), with clean topology, UVs, pivots, budgets and multi-angle visual inspection. Use for any custom visible 3D asset.
license: MIT
---

# Blender assets

Visible custom assets are modelled in Blender. Studio Parts are for collision, triggers, spawns, blockouts and engine needs, not for faking a model. If the Blender MCP isn't connected, say so and offer the manual route (`asset-pipeline`); never silently downgrade to Parts.

Tools: see the `roblox-dev` skill's `references/blender-mcp.md`. Discover the live tool list first.

## Workflow

1. **Brief.** What it is, where it's seen (hero item in hand vs background prop), the game's art style, target devices. Find references the user gave; if it's a 1:1 recreation, the reference is the source of truth.
2. **Style + scale.** Pick the style sheet from [references/styles.md](references/styles.md). Work in studs: 1 Blender unit = 1 stud. A Roblox character is about 5 studs tall; check proportions against a 2×5×1 stud stand-in box.
3. **Budget.** Pick the device profile and importance tier and get the triangle/texture budget (`asset_budget_check` defaults in `config`, or the project's `.devkit.json`). Hard limit: 20,000 triangles per mesh.
4. **List components** (body, handle, wheels, trim...) and decide which are separate objects (anything that moves or gets scripted: wheels, doors, triggers).
5. **Blockout** with simple shapes at final scale. Render front/side/top/3-4 and compare with the brief before detailing.
6. **Model the detail** the style needs: bevels only where they catch light (1–2 segments for stylized, more only for realistic hero items), supporting loops, no hidden interior faces, no overlapping duplicate faces.
7. **Clean up**: merge by distance, recalculate normals (outside), remove loose verts, apply scale/rotation, check non-manifold edges (watertight unless it's deliberately a plane).
8. **UVs** when textured: one UV set, inside 0–1, texel density appropriate to size (Roblox guidance: ~256px for 5 studs, 512 for 10, 1024 for 20).
9. **Materials**: one material per mesh where possible (each extra material becomes another MeshPart). PBR maps for realistic; flat colours/palette texture for low-poly/stylized.
10. **Pivots**: wheels/doors/rotors at their rotation centre; props at the base centre so they sit on the floor.
11. **Collision**: plan a simple collision (box/hull or `CollisionFidelity` choice in Studio). LODs only if the asset is large and frequent.
12. **Inspect**: render front, back, sides, top and 3/4; zoom on joins. Check: nothing floating, nothing intersecting badly, silhouette reads at gameplay distance, style consistent with the rest of the game. Fix and re-render: see [references/checklist.md](references/checklist.md).
13. **Export** via the `asset-pipeline` skill (one combined file by default) and save the `.blend`.

## Scripted example (scale + base pivot)

```python
import bpy
obj = bpy.context.active_object
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
# pivot at bottom centre so it sits on the floor in Roblox
min_z = min((obj.matrix_world @ v.co).z for v in obj.data.vertices)
bpy.context.scene.cursor.location = (obj.location.x, obj.location.y, min_z)
bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
result = {"name": obj.name, "dims_studs": list(obj.dimensions), "tris": sum(len(p.vertices) - 2 for p in obj.data.polygons)}
```

## Report

Images from each angle, triangle counts per mesh vs budget, texture sizes, what was inferred vs given in the reference, known compromises, and whether it was actually checked in Studio.
