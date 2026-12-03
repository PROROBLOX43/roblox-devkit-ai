# FPS movement controller

First-person sprint, crouch and slide with an FOV kick and a light camera bob, plus a server-side speed
check. Keyboard, gamepad and touch all work: ContextActionService adds **Run** and **Duck** buttons on phones.

| Input | Keyboard | Gamepad | Touch |
| --- | --- | --- | --- |
| Sprint (hold) | Left Shift | L3 | Run button |
| Crouch (toggle) | C or Left Ctrl | B | Duck button |
| Slide | Crouch while sprinting | B while sprinting | Duck while running |

## Use it in your game

1. `rokit install`, then `rojo serve` (or `rojo build -o FPSMovement.rbxlx`).
2. Tune everything in `src/shared/MovementConfig.luau`. The server guard reads the same numbers.
3. If your own code teleports players, set `player:SetAttribute("MovedByServer", true)` right after,
   so the guard doesn't pull them back.

## Files

- `src/client/MovementController.client.luau` → `StarterCharacterScripts` (restarts with every character).
- `src/server/MovementGuard.server.luau` → `ServerScriptService`. Samples positions twice a second and pulls
  back anyone moving faster than `(SprintSpeed + SlideBoost) × SpeedTolerance`. Vertical movement is ignored,
  so falls and jump pads are fine.
- `src/shared/MovementConfig.luau` → `ReplicatedStorage.MovementShared`.

## Limits

The guard catches speed hacks, not teleport-to-coordinate hacks along a legal path or fly hacks. It is a
starting point, not a full anti-cheat. Not playtested in Studio as part of CI; StyLua, Rojo and the DevKit
checks run on it.
