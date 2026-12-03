--!strict
-- HUD and shop controller. The HUD itself is a real ScreenGui in StarterGui (src/ui/HUD.model.json);
-- this script only fills in text and sends shop requests. The server decides everything.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local Net = require(ReplicatedStorage.Shared.Net)

local player = Players.LocalPlayer
local hud = player:WaitForChild("PlayerGui"):WaitForChild("HUD") :: ScreenGui
local uiScale = hud:WaitForChild("UIScale") :: UIScale
local topBar = hud:WaitForChild("TopBar") :: Frame
local stateLabel = topBar:WaitForChild("StateLabel") :: TextLabel
local timerLabel = topBar:WaitForChild("TimerLabel") :: TextLabel
local coinsLabel = hud:WaitForChild("CoinsPanel"):WaitForChild("CoinsLabel") :: TextLabel
local roundLabel = hud:WaitForChild("CoinsPanel"):WaitForChild("RoundLabel") :: TextLabel
local shopButton = hud:WaitForChild("ShopButton") :: TextButton
local shop = hud:WaitForChild("Shop") :: Frame
local closeButton = shop:WaitForChild("CloseButton") :: TextButton
local itemList = shop:WaitForChild("Items") :: Frame
local banner = hud:WaitForChild("ResultsBanner") :: TextLabel

local buyRemote = Net.get("BuyItem")
local equipRemote = Net.get("EquipItem")

local STATE_TEXT = {
	Intermission = "Next round in",
	Round = "Collect coins!",
	Results = "Round over",
}

-- Auto-scale: designed at 1280x720; shrinks on phones, never grows past 1.
local function updateScale()
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local viewport = camera.ViewportSize
	uiScale.Scale = math.clamp(math.min(viewport.X / 1280, viewport.Y / 720), 0.55, 1)
end

local function refreshRound()
	local state = ReplicatedStorage:GetAttribute("RoundState") or "Intermission"
	stateLabel.Text = STATE_TEXT[state] or state
	local winner = ReplicatedStorage:GetAttribute("LastWinner")
	banner.Visible = state == "Results"
	banner.Text = if type(winner) == "string" and winner ~= ""
		then `{winner} wins +{Config.WinnerBonus} coins!`
		else "No coins collected this round"
	roundLabel.Visible = state == "Round"
end

local function refreshTimer()
	local endsAt = ReplicatedStorage:GetAttribute("RoundEndsAt")
	local seconds = if type(endsAt) == "number"
		then math.max(0, math.ceil(endsAt - Workspace:GetServerTimeNow()))
		else 0
	timerLabel.Text = string.format("%d:%02d", seconds // 60, seconds % 60)
end

local function refreshCoins()
	local leaderstats = player:FindFirstChild("leaderstats")
	local coins = leaderstats and leaderstats:FindFirstChild("Coins")
	coinsLabel.Text = if coins and coins:IsA("IntValue") then tostring(coins.Value) else "..."
	roundLabel.Text = `+{player:GetAttribute("RoundCoins") or 0} this round`
end

local function refreshShop()
	local equipped = player:GetAttribute("Equipped")
	for _, row in itemList:GetChildren() do
		local itemId = row:GetAttribute("ItemId")
		local button = row:FindFirstChild("BuyButton")
		local item = type(itemId) == "string" and Config.ShopItems[itemId]
		if item and button and button:IsA("TextButton") then
			local owned = player:GetAttribute("Owns_" .. itemId) == true
			if not owned then
				button.Text = `{item.price} coins`
			elseif equipped == itemId then
				button.Text = "Equipped"
			else
				button.Text = "Equip"
			end
		end
	end
end

local function onRowButton(itemId: string)
	if player:GetAttribute("Owns_" .. itemId) == true then
		equipRemote:FireServer(if player:GetAttribute("Equipped") == itemId then nil else itemId)
	else
		buyRemote:FireServer(itemId)
	end
end

for _, row in itemList:GetChildren() do
	local itemId = row:GetAttribute("ItemId")
	local button = row:FindFirstChild("BuyButton")
	if type(itemId) == "string" and button and button:IsA("TextButton") then
		button.Activated:Connect(function()
			onRowButton(itemId)
		end)
	end
end

shopButton.Activated:Connect(function()
	shop.Visible = not shop.Visible
end)
closeButton.Activated:Connect(function()
	shop.Visible = false
end)

ReplicatedStorage:GetAttributeChangedSignal("RoundState"):Connect(refreshRound)
ReplicatedStorage:GetAttributeChangedSignal("LastWinner"):Connect(refreshRound)
player.AttributeChanged:Connect(function(name)
	if name == "RoundCoins" then
		refreshCoins()
	else
		refreshShop()
	end
end)

local function watchLeaderstats(leaderstats: Instance)
	local coins = leaderstats:WaitForChild("Coins") :: IntValue
	coins.Changed:Connect(refreshCoins)
	refreshCoins()
end
player.ChildAdded:Connect(function(child)
	if child.Name == "leaderstats" then
		watchLeaderstats(child)
	end
end)
local existing = player:FindFirstChild("leaderstats")
if existing then
	task.spawn(watchLeaderstats, existing)
end

local camera = Workspace.CurrentCamera
if camera then
	camera:GetPropertyChangedSignal("ViewportSize"):Connect(updateScale)
end

updateScale()
refreshRound()
refreshCoins()
refreshShop()

-- The countdown only needs a few updates per second, not one per frame.
while true do
	refreshTimer()
	task.wait(0.25)
end
