---
name: animation-engineer
description: Create and wire Roblox animations - character and NPC animations, tool/weapon animations, rigs from Blender, Animator setup, priorities and blending, animation events, preloading, and Studio's generate_animation. Use when animating characters, NPCs, weapons, doors or creatures.
license: MIT
---

# Animation engineer

## Sources of animation

- **Studio MCP `generate_animation`**: R15 animation from a text prompt (or R6 → R15 conversion); up to 10 seconds. Good for quick character motions; review it in playtest.
- **Animation Editor** in Studio for hand-keyed motions on R15/custom rigs.
- **Blender**: rig + animate, export FBX with animation (Bake Animation on, armature + mesh), import through the 3D Importer as a rig, then publish the animation. Bones must match the rig in Roblox.
- **Non-character motion** (doors, platforms, UI): TweenService on CFrames/pivots is simpler than Animations.

## Wiring

- Always play through an `Animator`: `Humanoid.Animator` for characters, `AnimationController.Animator` for non-humanoid rigs.
- Load once, keep the track: `local track = animator:LoadAnimation(animation)`; reuse it; don't load every time you play.
- Set `track.Priority` deliberately (Core < Idle < Movement < Action < Action2–4) so attacks override walking.
- Use **animation events / markers** (`track:GetMarkerReachedSignal("Hit")`) to sync hitboxes, sounds and VFX to frames. On the server, still validate the hit (see `combat-systems`).
- Play local-player animations on the client (they replicate from the character's owner). NPC animations play on the server.
- Preload with `ContentProvider:PreloadAsync` for important animations to avoid the first-play pop.
- Stop/cleanup tracks when tools unequip or characters despawn.

## Check

Playtest and watch: no foot sliding at normal speed, transitions blend (fade times 0.1–0.2 s), priorities correct when moving + attacking, events fire once per swing. Screenshots or short `screen_capture` video for review.
