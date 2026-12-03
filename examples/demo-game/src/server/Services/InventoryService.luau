--!strict
-- Shop and inventory. Clients ask for an item by id; the server checks everything else.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Net = require(ReplicatedStorage.Shared.Net)

local InventoryService = {}

local DataService
local EconomyService
local lastRequest: { [Player]: number } = {}

local function isRateLimited(player: Player): boolean
	local now = os.clock()
	if now - (lastRequest[player] or 0) < Config.PurchaseCooldown then
		return true
	end
	lastRequest[player] = now
	return false
end

-- Mirrors ownership into attributes so the client UI can show it (read-only for clients).
local function publishOwnership(player: Player)
	local data = DataService.get(player)
	if not data then
		return
	end
	for itemId in Config.ShopItems do
		player:SetAttribute("Owns_" .. itemId, data.Owned[itemId] == true)
	end
	player:SetAttribute("Equipped", data.Equipped)
end

local function applyEquipped(player: Player)
	local data = DataService.get(player)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not data or not humanoid then
		return
	end
	humanoid.WalkSpeed = if data.Equipped == "SpeedBoots" then 22 else 16
	humanoid.UseJumpPower = false
	humanoid.JumpHeight = if data.Equipped == "JumpCoil" then 10 else 7.2

	local root = character:FindFirstChild("HumanoidRootPart")
	local existing = root and root:FindFirstChild("GoldTrail")
	if existing then
		existing:Destroy()
	end
	if data.Equipped == "GoldTrail" and root then
		local top = Instance.new("Attachment")
		top.Name = "TrailTop"
		top.Position = Vector3.new(0, 1, 0)
		top.Parent = root
		local bottom = Instance.new("Attachment")
		bottom.Name = "TrailBottom"
		bottom.Position = Vector3.new(0, -1, 0)
		bottom.Parent = root
		local trail = Instance.new("Trail")
		trail.Name = "GoldTrail"
		trail.Attachment0 = top
		trail.Attachment1 = bottom
		trail.Color = ColorSequence.new(Color3.fromRGB(255, 205, 60))
		trail.Lifetime = 0.4
		trail.Parent = root
	end
end

local function onBuy(player: Player, itemId: unknown)
	if typeof(itemId) ~= "string" or isRateLimited(player) then
		return
	end
	local item = Config.ShopItems[itemId]
	local data = DataService.get(player)
	if not item or not data or data.Owned[itemId] then
		return
	end
	if not EconomyService.spend(player, item.price) then
		return
	end
	data.Owned[itemId] = true
	data.Equipped = itemId
	publishOwnership(player)
	applyEquipped(player)
end

local function onEquip(player: Player, itemId: unknown)
	if isRateLimited(player) then
		return
	end
	local data = DataService.get(player)
	if not data then
		return
	end
	if itemId == nil then
		data.Equipped = nil
	elseif typeof(itemId) == "string" and data.Owned[itemId] then
		data.Equipped = itemId
	else
		return
	end
	publishOwnership(player)
	applyEquipped(player)
end

function InventoryService.start(services)
	DataService = services.DataService
	EconomyService = services.EconomyService

	Net.get("BuyItem").OnServerEvent:Connect(onBuy)
	Net.get("EquipItem").OnServerEvent:Connect(onEquip)

	DataService.Loaded:Connect(function(player: Player)
		publishOwnership(player)
		applyEquipped(player)
		player.CharacterAdded:Connect(function(character)
			character:WaitForChild("Humanoid")
			applyEquipped(player)
		end)
	end)

	Players.PlayerRemoving:Connect(function(player)
		lastRequest[player] = nil
	end)
end

return InventoryService
