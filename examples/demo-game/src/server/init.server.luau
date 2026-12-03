-- Boots the server services in dependency order.
local Services = script.Services

local order = { "DataService", "EconomyService", "InventoryService", "RoundService" }
local loaded = {}

for _, name in order do
	loaded[name] = require(Services[name])
end
for _, name in order do
	loaded[name].start(loaded)
end
