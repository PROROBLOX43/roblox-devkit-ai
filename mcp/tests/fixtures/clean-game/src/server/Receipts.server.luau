local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local DataStoreService = game:GetService("DataStoreService")

local purchases = DataStoreService:GetDataStore("Purchases")

MarketplaceService.ProcessReceipt = function(receiptInfo)
	local player = Players:GetPlayerByUserId(receiptInfo.PlayerId)
	if not player then
		return Enum.ProductPurchaseDecision.NotProcessedYet
	end
	local ok = pcall(function()
		purchases:UpdateAsync(receiptInfo.PurchaseId, function(previous)
			return previous or true
		end)
	end)
	if not ok then
		return Enum.ProductPurchaseDecision.NotProcessedYet
	end
	player:SetAttribute("Coins", (player:GetAttribute("Coins") or 0) + 100)
	return Enum.ProductPurchaseDecision.PurchaseGranted
end
