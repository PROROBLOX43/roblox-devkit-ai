---
name: performance-audit
description: Find and fix Roblox performance problems with measurements - frame time, memory, network, physics, instance and mesh counts, textures, lighting, particles, loops and connection leaks, replication and StreamingEnabled - for low-end phones up to PCs. Use when a game lags, before release, or when optimizing scripts, maps or assets.
license: MIT
---

# Performance audit

Measure → find the biggest cost → fix it → measure again. No guessed FPS claims.

## 1. Measure (baseline)

- **In Studio** (through Studio MCP or the user): Developer Console (F9) → Memory (by category), Scripts (activity %), Network (received/sent KB/s), Physics; **MicroProfiler** (Ctrl+F6) for frame breakdown; Studio's **Performance Simulator** / Device emulation for low-end phones.
- Quick numbers via `execute_luau` (Server or Client datamodel), e.g. instance and part counts, `Stats:GetTotalMemoryUsageMb()`, `workspace:GetRealPhysicsFPS()`, a `os.clock()` timing around a suspect function. Record the device/settings used.
- **Static review**: `performance_report` (scripts + `.rbxlx` place stats) lists likely costs.

## 2. Find the biggest cost

Common culprits, in rough order of how often they matter:

1. Per-frame scripts doing too much (instance creation, `GetDescendants`, many raycasts, network sends every frame).
2. Too many unanchored/physically simulated parts; complex collision on decoration.
3. Huge maps without StreamingEnabled; thousands of unique meshes/textures (texture memory).
4. Remote spam (state sent every frame instead of on change).
5. Lighting/VFX: many shadow-casting local lights, high particle rates, large transparent surfaces.
6. Leaks: connections never disconnected, tables keyed by players never cleared, instances never destroyed.

## 3. Fix (smallest effective change)

Throttle or event-drive per-frame logic; pool objects; anchor scenery and set `CanCollide/CanQuery/CanTouch` off on decoration; collision fidelity Box/Hull; enable StreamingEnabled (and make scripts streaming-aware); batch and diff network updates; reduce shadow lights and particle rates; reuse meshes/textures; clean up per-player state on leave.

## 4. Re-measure and report

Same scenario, same device setting. Report a before/after table with the actual numbers you measured and how. If you couldn't measure (no Studio), say the change is *expected* to help and why, and mark it unverified.

| Metric | Before | After | How measured |
|---|---|---|---|
| Client memory (MB) | | | Dev Console, phone emulation |
| Script activity (%) | | | Dev Console → Scripts |
| Network recv (KB/s) | | | Dev Console → Network |
