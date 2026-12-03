---
name: network-security
description: Security audit and hardening for Roblox games - RemoteEvent/RemoteFunction validation, rate limits, currency and inventory protection, purchase exploits, damage and cooldown cheats, movement abuse, trading dupes, DataStore races, admin permissions and backdoor detection. Use to audit a game, review remotes, or build any server-side handler that clients can reach.
license: MIT
---

# Network security

Exploiters control their client completely: they can fire any remote, with any arguments, at any rate, and change anything the client owns (including their character's physics). Design for that.

## Audit (read-only by default)

1. `remote_security_audit` on the project (files) or an exported `.rbxlx`. For the place open in Studio, use `script_grep` for `OnServerEvent`, `OnServerInvoke`, `ProcessReceipt`, `require(`, `loadstring`.
2. Read every flagged handler yourself; the tool is heuristic. Also review handlers it didn't flag but that change state.
3. Walk the threat list in [references/threats.md](references/threats.md) for this game's systems.
4. Report each finding with: what an exploiter can do, severity, the fix. Change code only when the user asked for fixes.

## Fix patterns

- **Validate every argument**: `typeof`, NaN/inf, integer, range, allow-list, ownership (`IsDescendantOf` the player's stuff), and **distance** to the player's server-side position.
- **Never accept outcomes** (price, damage, reward, position as truth) from the client; accept intent (item id, target, direction) and compute on the server.
- **Rate limit** per player per remote (`os.clock()`), and cap actions per minute for economy remotes.
- **State checks**: alive, in the right round state, not in a cooldown, has the item, is the trade still open.
- **Permissions** by `UserId` allow-list or group rank on the server for admin actions; re-check on every call.
- **Atomic economy**: check and change balances in one server function; save with session locking (`data-persistence`).
- **Movement**: the client owns its character's physics. Detect impossible states server-side (speed over max for a sustained period, teleports, noclip into solid parts) and respond proportionately (rubber-band, log, kick after repeated evidence). Expect false positives from lag; don't instant-ban.
- **Backdoors**: remove `require(<assetId>)`, `loadstring`, `getfenv` tricks and unknown free-model scripts; keep `LoadStringEnabled` off.
- Validation helpers: RemoteGuard (github.com/PROROBLOX43/remote-guard) or your own `typeof` checks.

## Honesty

Never claim a game is exploit-proof. Say "these exploit paths are closed; these remain (e.g. client-side visual cheats, aim assistance)". Never add backdoors, hidden telemetry, obfuscated code or remote-loaded modules, even "for admin convenience".
