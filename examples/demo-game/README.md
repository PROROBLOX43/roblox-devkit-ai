# Coin Rush (Roblox DevKit AI demo game)

A small, complete round-based minigame that shows how Roblox DevKit AI expects a game to be built:
server-authoritative economy, a validated and rate-limited shop remote, session-locked saving and a HUD made of
real, editable ScreenGui instances (no UI built from scripts).

**Loop:** 10 s intermission → 45 s round where coins spawn in the arena → the player who collected the most gets a
bonus → repeat. Coins buy Speed Boots, a Jump Coil or a Gold Trail in the shop.

## Run it

1. Install [Rokit](https://github.com/rojo-rbx/rokit), then run `rokit install` in this folder (pins Rojo, StyLua,
   Selene and luau-lsp).
2. Either build a place file: `rojo build -o CoinRush.rbxlx` and open it in Studio,
   or run `rojo serve` and connect with the Rojo Studio plugin.
3. Press Play. To test saving, turn on *Game Settings → Security → Enable Studio Access to API Services*;
   without it the game uses temporary in-memory data and says so in the Output window.

## Layout

| Path | Becomes | What it does |
| --- | --- | --- |
| `src/shared/Config.luau` | `ReplicatedStorage.Shared.Config` | Prices, rewards and round timings |
| `src/shared/Net.luau` | `ReplicatedStorage.Shared.Net` | Creates every remote in one place |
| `src/server/Services/DataService.luau` | `ServerScriptService.Server.Services` | Session lock, retries, autosave, shutdown save |
| `src/server/Services/EconomyService.luau` | 〃 | The only code that changes coins |
| `src/server/Services/InventoryService.luau` | 〃 | Shop: type-checked, rate-limited, server prices |
| `src/server/Services/RoundService.luau` | 〃 | Round state machine, coin spawns with distance checks |
| `src/client/init.client.luau` | `StarterPlayerScripts.Client` | Fills in the HUD, auto-scales it for phones |
| `src/ui/HUD.model.json` | `StarterGui.HUD` | The HUD as real Frames/TextLabels you can edit in Studio |
| `src/world/Arena.model.json` | `Workspace.Arena` | Gameplay blockout (floor, walls, coin zone, spawn) |

## Security choices

- Clients only send an item id. Price, ownership and balance are checked on the server.
- Purchases and equips are rate-limited per player (`Config.PurchaseCooldown`).
- Coin pickups are accepted only when the character is within `Config.PickupRange` studs of the coin.
- A session lock stops the same player's data being loaded by two servers at once.

## What is placeholder

- `Arena.model.json` is a part-based blockout. For a shipped game, replace the walls and floor with Blender meshes
  (see `examples/blender-prop`).
- If `ReplicatedStorage.Assets.Coin` exists (for example the Blender coin from `examples/blender-prop`, imported
  through the 3D Importer), rounds use it. Otherwise they spawn a part named `PLACEHOLDER_Coin`.

## Verified so far

The DevKit's own `release_validate` returns **READY** for this folder, StyLua parses every script, and
`rojo build` succeeds. It has **not** been playtested in Roblox Studio as part of this repository's CI;
do that before using it as a base for a real game.
