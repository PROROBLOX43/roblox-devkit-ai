---
name: game-polish
description: Polish a Roblox game's feel and presentation - feedback on every action (sound, VFX, tweens, camera), onboarding, juice, lighting and atmosphere, UI motion, accessibility and small quality-of-life fixes - without hurting performance. Use when a working game feels flat, before showcases, or in Polish mode.
license: MIT
---

# Game polish

Polish = the game answers every player action clearly and pleasantly. Work through the core loop, one action at a time.

## Pass

1. **Record the current state**: screenshots/short video of the core loop (`screen_capture`) and the first 60 seconds of a new player.
2. **For each core action** (jump, attack, collect, buy, level up, win/lose) add feedback in layers, smallest first:
   - Sound (short, varied pitch, correct volume group)
   - Visual (particles, flash, number pop, highlight)
   - Motion (tween scale/position 0.1–0.25 s, camera shake only for big moments and with a setting to reduce it)
   - UI response (button press state, counters that tick up)
3. **First minute**: the player knows what to do within 10 seconds; a short, skippable tutorial driven by real actions; an early reward.
4. **World**: lighting mood, atmosphere, ambient sound per zone; fix any floating, flickering or z-fighting parts you find.
5. **Quality of life**: clear spawn, respawn protection, readable fonts, settings (music, SFX, camera shake), mobile buttons where needed.
6. **Accessibility**: don't rely on colour alone; subtitles/captions for important audio; reduced-motion setting.

## Guardrails

- Every effect has a budget: pool particles, cap simultaneous sounds, no per-frame instance creation.
- Re-run `performance_report` and a phone-emulation playtest after polishing.
- Show before/after screenshots or clips and let the user judge; polish is taste-sensitive, so propose, don't impose, large visual changes.
