local RunService = game:GetService("RunService")
local events = game:GetService("ReplicatedStorage"):WaitForChild("Events")

while true do
	local part = Instance.new("Part", workspace)
	part.Anchored = true
end

RunService.Heartbeat:Connect(function()
	local marker = Instance.new("Part")
	marker.Parent = workspace
	events.Sync:FireAllClients(os.clock())
end)

spawn(function()
	wait(5)
	print("started")
end)
