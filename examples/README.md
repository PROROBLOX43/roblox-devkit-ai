# Examples

| Example | What it shows | Requirement it covers |
| --- | --- | --- |
| [demo-game](demo-game) | **Coin Rush**: a complete, small round-based minigame | complete playable demo, round-based minigame, secure currency and inventory, secure DataStore (session lock), responsive HUD as a real ScreenGui |
| [fps-movement](fps-movement) | Sprint, crouch, slide, FOV kick, camera bob, server speed check | FPS movement controller |
| [vehicle-starter](vehicle-starter) | Blender go-kart (one combined FBX) + constraint rig with suspension and steering | vehicle starter |
| [blender-prop](blender-prop) | The demo's coin built in Blender by script, exported and budget-checked | Blender prop ready for Studio import |
| [audit-report](audit-report) | Real DevKit output on a deliberately vulnerable project | performance and security audit report |

Every Luau example passes StyLua, builds with Rojo 7.7.1 and gets a **READY** verdict from the DevKit's own
`release_validate`. None of them has been playtested in Roblox Studio as part of this repository's automated
checks; each README says what still needs a Studio test.
