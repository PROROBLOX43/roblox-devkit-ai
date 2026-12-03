# Blender prop: the Coin Rush coin

![Coin renders](Coin_preview.png)

The coin used by the [demo game](../demo-game), built end to end by `build_coin.py`: modelled in Blender
from code, textured with a small palette, exported with Roblox settings and checked by the DevKit.

| Check | Result |
| --- | --- |
| Size | 2.4 × 2.4 × 0.44 studs |
| Triangles | 1,348 (one mesh) |
| Materials | 1, with one embedded 256×64 palette texture |
| UVs | one set, inside 0–1 |
| Floating parts | none: the stars are embedded 0.01 studs into the face, checked by blender-roblox-export |
| `asset_export_validate` (FBX and GLB) | 0 errors, 0 warnings |
| `asset_budget_check` (low_mobile, standard) | pass |

The first version used 48 segments around the edge and came out at **1,508 triangles**.
`asset_budget_check` flagged it as just over the 1,500-triangle budget for a standard prop on low-end phones
(the demo spawns up to 25 coins at once), so the edge was cut to 40 segments.

## Rebuild

```
blender --background --factory-startup --python build_coin.py -- --out export
# or, with the bpy module from PyPI:
python build_coin.py --out export
```

If [blender-roblox-export](https://github.com/PROROBLOX43/blender-roblox-export) is importable, the script uses its
validator and exporter, which adds the floating-part and pivot checks to `Coin.manifest.json`.

## Use it in the demo game

1. In Studio: **Import 3D** → `export/Coin.fbx` with the default settings (Forward: Front, Up: Top, Stud).
2. Rename the imported MeshPart to `Coin` and put it in `ReplicatedStorage.Assets` (create the folder).
3. Press Play: `RoundService` clones it instead of the placeholder part.

This import step needs Roblox Studio and was not run as part of this repository's checks.
