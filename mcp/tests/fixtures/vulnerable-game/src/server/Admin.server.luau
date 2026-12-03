local ReplicatedStorage = game:GetService("ReplicatedStorage")
local giveCoins = ReplicatedStorage:WaitForChild("GiveCoins")

local function onGiveCoins(player, target, amount)
	target.leaderstats.Coins.Value += amount
end
giveCoins.OnServerEvent:Connect(onGiveCoins)

game.Players.PlayerAdded:Connect(function(player)
	if player.Name == "Builderman" then -- admin check
		player:SetAttribute("Admin", true)
	end
end)
