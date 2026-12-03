local ReplicatedStorage = game:GetService("ReplicatedStorage")
local shoot = ReplicatedStorage:WaitForChild("Shoot")

local function fire(target)
	local damage = 100
	shoot:FireServer(target, damage)
end

return fire
