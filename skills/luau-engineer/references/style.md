# Luau style guide

## A module the way it should look

```lua
--!strict
-- Cooldowns keyed by player and action. Server-side; the client never decides cooldowns.
local Players = game:GetService("Players")

export type Cooldowns = {
	try: (player: Player, action: string) -> boolean,
}

local Cooldowns = {}

local DURATIONS: { [string]: number } = {
	Attack = 0.6,
	Dash = 2,
}

local lastUsed: { [Player]: { [string]: number } } = {}

function Cooldowns.try(player: Player, action: string): boolean
	local duration = DURATIONS[action]
	if not duration then
		return false
	end

	local now = os.clock()
	local byAction = lastUsed[player]
	if not byAction then
		byAction = {}
		lastUsed[player] = byAction
	end

	if now - (byAction[action] or -math.huge) < duration then
		return false
	end
	byAction[action] = now
	return true
end

Players.PlayerRemoving:Connect(function(player)
	lastUsed[player] = nil
end)

return Cooldowns
```

What makes it read like a person wrote it: one job, a header comment that explains the *decision* (server-side), constants named for what they are, early returns, cleanup for leaving players, no noise.

## Do / don't

| Do | Don't |
|---|---|
| `if not character then return end` | `if character then ... 40 lines ... end` |
| `local DAMAGE = 25` | magic numbers in the middle of logic |
| `for _, player in Players:GetPlayers() do` | `for i, v in pairs(game.Players:GetChildren()) do` |
| `task.delay(3, respawn, player)` | `spawn(function() wait(3) respawn(player) end)` |
| Comment: `-- Raycast from the server's copy of the head; the client's can be spoofed.` | Comment: `-- create a part` above `Instance.new("Part")` |
| One clear `warn` when something unexpected happens | `print("here")`, `print("test 2")` |
| Return early on invalid remote input | Trusting arguments because "the client UI only sends good values" |

## Formatting

StyLua decides (`stylua.toml` in the repo). Tabs by default, 120 columns. Don't hand-align.

## Types

- Export types for data that crosses modules (`export type ItemData = { id: string, price: number }`).
- Type remote handler parameters as `unknown` and narrow with `typeof` checks: that's both correct typing and validation.
- Avoid casts unless you've checked the value at runtime first.

## Errors

- Expected failures (DataStore, HTTP, Marketplace): `pcall`, retry with backoff, then degrade gracefully and tell the player if needed.
- Programmer errors: `assert`/`error` with a message that names the problem (`error(`Unknown item "{itemId}"`)`).
