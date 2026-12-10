-- Aims the head at the mouse by writing Motor6D C0, which breaks with the 2027 avatar joint upgrade.
local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")

local character = Players.LocalPlayer.Character or Players.LocalPlayer.CharacterAdded:Wait()
local neck = character:WaitForChild("Head"):WaitForChild("Neck")

for _, joint in character:GetDescendants() do
	if joint:IsA("Motor6D") then
		joint:SetAttribute("Original", joint.C0)
	end
end

ContextActionService:BindAction("Aim", function()
	neck.C0 = CFrame.Angles(0, math.rad(20), 0)
end, true, Enum.UserInputType.MouseButton2)
