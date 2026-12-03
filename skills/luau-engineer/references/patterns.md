# Patterns

## Cleanup bag (for anything that connects or creates)

```lua
local Bag = {}
Bag.__index = Bag

function Bag.new()
	return setmetatable({ items = {} }, Bag)
end

function Bag:add<T>(item: T): T
	table.insert(self.items, item)
	return item
end

function Bag:clean()
	for i = #self.items, 1, -1 do
		local item = self.items[i]
		if typeof(item) == "RBXScriptConnection" then
			item:Disconnect()
		elseif typeof(item) == "Instance" then
			item:Destroy()
		elseif type(item) == "function" then
			item()
		end
		self.items[i] = nil
	end
end

return Bag
```

Use one bag per character/round/UI screen and `clean()` it when that thing ends.

## Retry with backoff (DataStores, HTTP)

```lua
local function retry<T...>(attempts: number, fn: () -> T...): (boolean, T...)
	local delaySeconds = 1
	for attempt = 1, attempts do
		local results = table.pack(pcall(fn))
		if results[1] then
			return table.unpack(results, 1, results.n)
		end
		if attempt < attempts then
			task.wait(delaySeconds)
			delaySeconds = math.min(delaySeconds * 2, 8)
		end
	end
	return false
end
```

## Validated remote handler

```lua
remote.OnServerEvent:Connect(function(player: Player, itemId: unknown, amount: unknown)
	if typeof(itemId) ~= "string" or typeof(amount) ~= "number" then
		return
	end
	if amount ~= amount or amount % 1 ~= 0 or amount < 1 or amount > 99 then
		return -- NaN, fractions and silly counts
	end
	if not Cooldowns.try(player, "Buy") then
		return
	end
	Economy.buy(player, itemId, amount) -- prices looked up server-side
end)
```

Or use a validator module such as RemoteGuard (github.com/PROROBLOX43/remote-guard).

## Signals without a library

Use `BindableEvent` for cross-module events if the project has no signal library; keep the event object private and expose `connect` only.

## Object pooling

Reuse projectiles/effects: keep a free list, `Parent = nil` (or move far away) when returned, reset properties on take. Pool size grows on demand; cap it.

## Server-authoritative timers

Store end times (`workspace:GetServerTimeNow() + duration`) in attributes; clients render countdowns from that. No per-second remote spam.
