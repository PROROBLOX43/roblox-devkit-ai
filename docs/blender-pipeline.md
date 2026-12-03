# Blender → Roblox pipeline

The DevKit's rule: visible custom 3D assets are modelled in Blender. Parts are for collision, triggers, spawns,
blockouts and engine needs. The `blender-assets` and `asset-pipeline` skills hold the full checklists; this page
is the short version.

```mermaid
flowchart LR
  A[Reference / brief] --> B[Blockout in Blender]
  B --> C[Model, UVs, one material per mesh]
  C --> D[Renders: front, side, back, 3/4]
  D -->|looks wrong| C
  D --> E[Validate + export one combined FBX]
  E --> F[asset_export_validate + asset_budget_check]
  F -->|over budget| C
  F --> G[Studio: Import 3D]
  G --> H[Check scale, pivots, anchoring, collision in a playtest]
```

## Modelling rules

- 1 Blender unit = 1 stud. A character is about 5 studs tall.
- One UV set with UVs inside 0–1, and one material per mesh (Roblox imports one material per MeshPart).
- Under 20,000 triangles per mesh (Roblox's limit) and inside the budget for the target devices
  (see [configuration.md](configuration.md#default-asset-budgets)).
- Every piece physically touches what holds it: no floating parts, no gaps. Moving parts (wheels, doors) are
  separate objects with their pivot where they turn.
- Apply rotation and scale before export.

## Export settings (FBX)

| Setting | Value |
| --- | --- |
| Apply Scalings | FBX Units Scale |
| Forward / Up | Z Forward / Y Up |
| Path Mode | Copy, with **Embed Textures** on |
| Add Leaf Bones | off |
| Bake Animation | only for animated rigs |

Export everything for one asset or one scene as **one combined FBX**, so Studio needs a single import.

[blender-roblox-export](https://github.com/PROROBLOX43/blender-roblox-export) is a Blender add-on that does these
checks (scale, rotation, pivots, floating parts, n-gons, materials, UVs, triangle counts) and exports with these
settings, writing a `.manifest.json` next to the FBX that `asset_export_validate` reads.

## Import into Studio

**Import 3D** with World Forward **Front**, World Up **Top**, Scale Unit **Stud**. Then check in Studio: size
against a 5-stud character, which way it faces (rotate the model in Studio if needed, or note the fix for the next export), pivots, Anchored/CanCollide, CollisionFidelity, and textures. Finish with a playtest.

The Studio MCP has no tool that imports a local FBX file, so this step is manual (or goes through Open Cloud
asset upload, then `insert_asset`). The skills say so instead of pretending.

## With and without the Blender MCP

With the Blender Lab MCP add-on running, Claude models, renders and inspects through `execute_blender_code`,
`get_objects_summary`, `render_viewport_to_path` and friends, and checks its own renders before saying it's done.

Without it, Claude can write a Blender Python script (like [`examples/blender-prop/build_coin.py`](../examples/blender-prop/build_coin.py))
that you run with `blender --background --python script.py`. Both examples in this repository were built that way.
