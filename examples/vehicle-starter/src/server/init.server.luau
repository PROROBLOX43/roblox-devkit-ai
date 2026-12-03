-- Rigs every vehicle model placed in Workspace.Vehicles, including ones added while the game runs.
local Workspace = game:GetService("Workspace")

local VehicleRig = require(script.VehicleRig)

local folder = Workspace:WaitForChild("Vehicles")

local function onChild(child: Instance)
	if child:IsA("Model") then
		local ok, problem = VehicleRig.rig(child)
		if not ok then
			warn(`[Vehicles] Can't rig {child.Name}: {problem}`)
		end
	end
end

folder.ChildAdded:Connect(onChild)
for _, child in folder:GetChildren() do
	task.spawn(onChild, child)
end
