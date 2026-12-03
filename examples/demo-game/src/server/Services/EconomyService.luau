--!strict
-- The only code that changes a player's coins. Amounts come from server config, never from clients.
local Players = game:GetService("Players")

local EconomyService = {}

local DataService

local function updateLeaderstats(player: Player, coins: number)
	local leaderstats = player:FindFirstChild("leaderstats")
	local value = leaderstats and leaderstats:FindFirstChild("Coins")
	if value and value:IsA("IntValue") then
		value.Value = coins
	end
end

function EconomyService.balance(player: Player): number
	local data = DataService.get(player)
	return if data then data.Coins else 0
end

-- Adds a whole, positive number of coins. Returns false if the player's data isn't loaded.
function EconomyService.add(player: Player, amount: number): boolean
	local data = DataService.get(player)
	if not data or amount <= 0 or amount % 1 ~= 0 then
		return false
	end
	data.Coins += amount
	updateLeaderstats(player, data.Coins)
	return true
end

-- Spends coins only if the player can afford it; check and change happen together.
function EconomyService.spend(player: Player, amount: number): boolean
	local data = DataService.get(player)
	if not data or amount <= 0 or data.Coins < amount then
		return false
	end
	data.Coins -= amount
	updateLeaderstats(player, data.Coins)
	return true
end

function EconomyService.start(services)
	DataService = services.DataService

	DataService.Loaded:Connect(function(player: Player, data)
		local leaderstats = Instance.new("Folder")
		leaderstats.Name = "leaderstats"
		local coins = Instance.new("IntValue")
		coins.Name = "Coins"
		coins.Value = data.Coins
		coins.Parent = leaderstats
		leaderstats.Parent = player
	end)

	Players.PlayerRemoving:Connect(function(player)
		local leaderstats = player:FindFirstChild("leaderstats")
		if leaderstats then
			leaderstats:Destroy()
		end
	end)
end

return EconomyService
