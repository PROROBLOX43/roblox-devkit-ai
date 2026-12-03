# Verify an imported model (Studio MCP `execute_luau`, Edit datamodel, read-only)

```lua
local model = workspace:FindFirstChild("Crate")
if not model then
	return "Model not found"
end

local cf, size = model:GetBoundingBox()
local report = {
	size = { math.round(size.X * 100) / 100, math.round(size.Y * 100) / 100, math.round(size.Z * 100) / 100 },
	pivot = tostring(model:GetPivot().Position),
	primaryPart = model.PrimaryPart and model.PrimaryPart.Name or "none",
	parts = {},
}
for _, part in model:GetDescendants() do
	if part:IsA("BasePart") then
		table.insert(report.parts, {
			name = part.Name,
			class = part.ClassName,
			anchored = part.Anchored,
			canCollide = part.CanCollide,
			collision = part:IsA("MeshPart") and part.CollisionFidelity.Name or nil,
			material = part.Material.Name,
			hasSurfaceAppearance = part:FindFirstChildOfClass("SurfaceAppearance") ~= nil,
		})
	end
end
return report
```

Compare `size` with the export manifest's `size_studs` (Roblox X/Y/Z = Blender X/Z/Y). A ~100× mismatch means the export used the wrong scale option; a 90° error means the axes were wrong.

## Typical fixes (in one ChangeHistory recording)

```lua
local CHS = game:GetService("ChangeHistoryService")
local id = CHS:TryBeginRecording("DevKit: configure Crate")
for _, part in workspace.Crate:GetDescendants() do
	if part:IsA("MeshPart") then
		part.Anchored = true
		part.CollisionFidelity = Enum.CollisionFidelity.Hull
	end
end
if id then
	CHS:FinishRecording(id, Enum.FinishRecordingOperation.Commit)
end
return "configured"
```

Note: `CollisionFidelity` may only apply after re-import on some Studio versions; if it doesn't change, set it in the 3D Importer or re-import.
