---
name: map-builder
description: Build Roblox maps and environments - layout and flow, blockouts, modular Blender kits, terrain, lighting and atmosphere, spawn and gameplay markers, and streaming/performance for mobile. Use when creating or reworking a level, lobby, island, city or any playable space.
license: MIT
---

# Map builder

## Workflow

1. **Gameplay first.** Write down what the space is for: routes, sightlines, cover, objectives, spawn safety, where players wait. Sketch zones and paths before any art.
2. **Blockout** with anchored grey Parts at true scale (character ≈ 5 studs, doors ≥ 8 studs tall, corridors ≥ 10 studs wide for groups). Playtest the blockout (`start_stop_play`, `character_navigation`) for distances, jumps and timing. Parts are fine here; they get replaced.
3. **Modular kit in Blender** (`blender-assets`): walls, floors, corners, stairs, props snapped to a grid (4 or 8 studs). Reuse pieces; consistent texel density and palette.
4. **Dress the map**: replace blockout pieces with kit MeshParts; terrain for ground/water when it suits the style; props last. Keep gameplay collision simple (invisible Parts or box/hull collision).
5. **Light and atmosphere**: one lighting setup per mood (Lighting technology, ambient, `Atmosphere`, `Sky`, a few key lights). Limit shadow-casting local lights.
6. **Markers**: spawns, triggers, checkpoints as tagged Parts (`CollectionService` tags) or attributes, invisible and non-colliding where appropriate.
7. **Performance pass**: `performance_report` on an exported `.rbxlx` or check counts with `execute_luau`; StreamingEnabled on for large maps; anchor static parts; test on a phone-sized device in Studio's emulator and the Performance Simulator.
8. **Screenshots** from player height at each key area, before/after.

## Rules

- Nothing floating, nothing z-fighting, no gaps players can fall through or get stuck in.
- Out-of-bounds: invisible walls or kill planes where players could escape the map.
- Readability: important paths and objectives lit and contrasted; decoration quieter.
- Streaming: don't let scripts assume faraway parts exist; use `WaitForChild` with timeouts, `StreamingEnabled`-aware patterns, or persistent models only where truly needed.
- Organise: `Workspace/Map/<Zone>/<Category>`; name things; no thousands of loose parts at the root.
