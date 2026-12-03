---
name: combat-systems
description: Build server-authoritative combat for Roblox - melee, guns/projectiles, abilities, hit detection, damage, cooldowns, hit feedback and anti-cheat validation - responsive for the attacker and fair for everyone. Use for any weapon, ability or damage system, including FPS games.
license: MIT
---

# Combat systems

The client makes it *feel* instant; the server decides what *happened*.

## Flow

1. **Client**: input → play animation/VFX/sound immediately → send intent: `Attack(weaponId, aimOrigin, aimDirection)` or `Hit(targetModel)` for melee.
2. **Server validates** (in this order, cheapest first): rate/cooldown (server clock), weapon owned and equipped, attacker alive, numbers sane (`typeof`, NaN, unit direction), origin near the server's head position (allow for latency, e.g. ≤ 6–10 studs), target exists and alive, in range, line of sight (server raycast), team rules.
3. **Server applies** damage from **server weapon config** (never the client's number), then broadcasts the result for effects.
4. **Clients** show confirmed hits (damage numbers, hitmarkers) from the server event.

## Hit detection choices

| Approach | Use when | Notes |
|---|---|---|
| Server raycast from validated origin | Hitscan guns | Simple, robust; add a little tolerance for latency |
| Client raycast + server verification | Fast FPS feel | Server re-raycasts or checks the claimed hit against range/LOS/rewind window |
| Spatial query hitbox (`GetPartBoundsInBox`) on the server | Melee swings | Run at the animation marker, once per swing |
| Projectiles simulated on server, rendered on clients | Slow projectiles | Server owns the authoritative path; clients render a cosmetic copy |

## Rules

- Cooldowns, ammo, reload, and damage live on the server.
- Never trust `damage`, `hit position`, or `target` alone from the client; verify each.
- Limit damage per second per attacker as a backstop against modified clients.
- Use `CollectionService` tags / attributes for "damageable", teams in config.
- Keep per-shot work small: one raycast, no instance creation per bullet on the server (pool tracers on clients).

## Test

Playtest with two players (Studio's multi-client test). Check: hits register at normal ping, can't hit through walls, can't fire faster than the weapon allows, damage numbers match config. Run `remote_security_audit` on the combat scripts.
