local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Prices = require(ReplicatedStorage.Shared.Prices)

local buyItem = Instance.new("RemoteEvent")
buyItem.Name = "BuyItem"
buyItem.Parent = ReplicatedStorage

local COOLDOWN = 0.5
local lastPurchase: { [Player]: number } = {}

buyItem.OnServerEvent:Connect(function(player: Player, itemId: unknown)
	if typeof(itemId) ~= "string" then
		return
	end
	local price = Prices[itemId]
	if not price then
		return
	end
	local now = os.clock()
	if now - (lastPurchase[player] or 0) < COOLDOWN then
		return
	end
	lastPurchase[player] = now

	local coins = player:FindFirstChild("leaderstats") and player.leaderstats:FindFirstChild("Coins")
	if not coins or coins.Value < price then
		return
	end
	coins.Value -= price
end)

game:GetService("Players").PlayerRemoving:Connect(function(player)
	lastPurchase[player] = nil
end)
