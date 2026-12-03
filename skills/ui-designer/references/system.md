# UI system: tokens and building blocks

## Theme module (tokens)

```lua
-- ReplicatedStorage/Shared/Theme.luau
local Theme = {
	Font = Enum.Font.GothamBold,
	BodyFont = Enum.Font.Gotham,
	Colors = {
		Background = Color3.fromRGB(24, 26, 33),
		Surface = Color3.fromRGB(36, 39, 49),
		Text = Color3.fromRGB(240, 242, 245),
		TextMuted = Color3.fromRGB(160, 166, 178),
		Accent = Color3.fromRGB(255, 184, 46), -- the one "do this" colour
		Danger = Color3.fromRGB(230, 72, 72),
		Success = Color3.fromRGB(70, 200, 120),
	},
	Radius = UDim.new(0, 8),
	Stroke = 2,
	Space = { XS = 4, S = 8, M = 12, L = 20, XL = 32 }, -- padding/gaps in px before UIScale
	TextSize = { Caption = 14, Body = 18, Title = 28, Hero = 40 },
}
return Theme
```

Change the values to fit the game; keep the *structure* so every screen pulls from it.

## Build-in-Edit-mode helper (run through Studio MCP `execute_luau`, Edit datamodel)

```lua
local CHS = game:GetService("ChangeHistoryService")
local StarterGui = game:GetService("StarterGui")
local id = CHS:TryBeginRecording("DevKit: build HUD")

local gui = Instance.new("ScreenGui")
gui.Name = "HUD"
gui.ResetOnSpawn = false
gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
gui.ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets

local coins = Instance.new("Frame")
coins.Name = "Coins"
coins.AnchorPoint = Vector2.new(1, 0)
coins.Position = UDim2.new(1, -16, 0, 16)
coins.Size = UDim2.fromOffset(180, 48)
coins.BackgroundColor3 = Color3.fromRGB(36, 39, 49)
local corner = Instance.new("UICorner")
corner.CornerRadius = UDim.new(0, 8)
corner.Parent = coins
local label = Instance.new("TextLabel")
label.Name = "Amount"
label.BackgroundTransparency = 1
label.Size = UDim2.fromScale(1, 1)
label.Font = Enum.Font.GothamBold
label.TextSize = 24
label.TextColor3 = Color3.fromRGB(240, 242, 245)
label.Text = "0"
label.Parent = coins
coins.Parent = gui

gui.Parent = StarterGui
if id then
	CHS:FinishRecording(id, Enum.FinishRecordingOperation.Commit)
end
return "HUD created"
```

## Responsive rules

- Anchor to corners with `AnchorPoint` + offset from the edge; avoid absolute centring for HUD items.
- Size with Scale + `UIAspectRatioConstraint` for panels; Offset + `UIScale` for fixed-design widgets.
- `UISizeConstraint` to stop panels getting huge on 4K or tiny on phones.
- Use `GuiService:GetGuiInset()`/`ScreenInsets` for notches and the Roblox top bar.
- Test: phone landscape (~844×390), tablet (~1024×768), 1080p, and gamepad navigation.
