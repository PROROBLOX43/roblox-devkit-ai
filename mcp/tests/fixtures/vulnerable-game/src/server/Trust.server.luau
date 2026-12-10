-- Server code that trusts things the client controls. Every block here is a deliberate mistake.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local HttpService = game:GetService("HttpService")
local DataStoreService = game:GetService("DataStoreService")

local claims = DataStoreService:GetDataStore("DailyClaims")

-- yield-before-grant: the DataStore read yields before the reward, so spamming the remote dupes it.
ReplicatedStorage.ClaimDaily.OnServerEvent:Connect(function(player)
	local ok, last = pcall(function()
		return claims:GetAsync(tostring(player.UserId))
	end)
	if ok and (last or 0) < os.time() - 86400 then
		player.leaderstats.Coins.Value += 100
		pcall(function()
			claims:SetAsync(tostring(player.UserId), os.time())
		end)
	end
end)

-- client-controlled-http: the client picks the URL.
ReplicatedStorage.FetchProfile.OnServerEvent:Connect(function(player, url)
	if typeof(url) ~= "string" then
		return
	end
	local body = HttpService:GetAsync(url)
	print(player.Name, #body)
end)

-- teleport-data-trust: rank comes from TeleportData.
Players.PlayerAdded:Connect(function(player)
	local joinData = player:GetJoinData()
	local data = joinData.TeleportData
	if data and data.rank then
		player:SetAttribute("Rank", data.rank)
	end
end)

-- touch-damage-unchecked: a sword that damages anything it touches.
local blade = workspace:WaitForChild("Sword"):WaitForChild("Blade")
blade.Touched:Connect(function(hit)
	local humanoid = hit.Parent and hit.Parent:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid:TakeDamage(25)
	end
end)

-- client-network-ownership: the ball's position later decides goals.
local ball = workspace:WaitForChild("Ball")
Players.PlayerAdded:Connect(function(player)
	ball:SetNetworkOwner(player)
end)
