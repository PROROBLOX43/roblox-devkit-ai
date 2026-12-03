local ReplicatedStorage = game:GetService("ReplicatedStorage")

local buyItem = Instance.new("RemoteEvent")
buyItem.Name = "BuyItem"
buyItem.Parent = ReplicatedStorage

-- The client tells us the price. Never do this.
buyItem.OnServerEvent:Connect(function(player, itemId, price)
	local coins = player.leaderstats.Coins
	coins.Value -= price
	local tool = ReplicatedStorage.Items[itemId]:Clone()
	tool.Parent = player.Backpack
end)
