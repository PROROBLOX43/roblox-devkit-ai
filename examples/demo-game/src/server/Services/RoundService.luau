--!strict
-- Round loop: Intermission -> Round (collect coins) -> Results.
-- State is published as attributes on ReplicatedStorage; clients render it, they never drive it.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)

local RoundService = {}

local EconomyService
local arena: Model
local coinZone: BasePart
local coinFolder: Folder
local roundCoins: { [Player]: number } = {}

local function setState(state: string, seconds: number)
	ReplicatedStorage:SetAttribute("RoundState", state)
	ReplicatedStorage:SetAttribute("RoundEndsAt", workspace:GetServerTimeNow() + seconds)
end

-- Uses the Blender-made coin from ReplicatedStorage.Assets.Coin when it exists (see examples/blender-prop),
-- otherwise a simple placeholder so the demo runs out of the box.
local function makeCoin(): BasePart
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local template = assets and assets:FindFirstChild("Coin")
	if template and template:IsA("BasePart") then
		return template:Clone()
	end
	local coin = Instance.new("Part")
	coin.Name = "PLACEHOLDER_Coin"
	coin.Shape = Enum.PartType.Cylinder
	coin.Size = Vector3.new(0.4, 2.4, 2.4)
	coin.Color = Color3.fromRGB(255, 196, 40)
	coin.Material = Enum.Material.Neon
	return coin
end

local function randomPointInZone(): Vector3
	local size = coinZone.Size
	local offset = Vector3.new((math.random() - 0.5) * size.X, 0, (math.random() - 0.5) * size.Z)
	return (coinZone.CFrame * CFrame.new(offset)).Position
end

local function playerFromHit(hit: BasePart): Player?
	local character = hit:FindFirstAncestorOfClass("Model")
	return character and Players:GetPlayerFromCharacter(character)
end

local function spawnCoin()
	local coin = makeCoin()
	coin.Anchored = true
	coin.CanCollide = false
	-- The Blender coin already stands upright; the placeholder cylinder lies on its side until rotated.
	local upright = if coin.Name == "PLACEHOLDER_Coin" then CFrame.Angles(0, 0, math.rad(90)) else CFrame.identity
	coin.CFrame = CFrame.new(randomPointInZone()) * CFrame.Angles(0, math.random() * math.pi * 2, 0) * upright
	local collected = false
	coin.Touched:Connect(function(hit)
		if collected then
			return
		end
		local player = playerFromHit(hit)
		local character = player and player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		if not player or not root or not humanoid or humanoid.Health <= 0 then
			return
		end
		-- Touch events can be faked by exploiters; only accept pickups from someone actually nearby.
		if ((root :: BasePart).Position - coin.Position).Magnitude > Config.PickupRange then
			return
		end
		collected = true
		coin:Destroy()
		roundCoins[player] = (roundCoins[player] or 0) + Config.CoinValue
		player:SetAttribute("RoundCoins", roundCoins[player])
		EconomyService.add(player, Config.CoinValue)
	end)
	coin.Parent = coinFolder
end

local function clearCoins()
	coinFolder:ClearAllChildren()
end

local function runRound()
	table.clear(roundCoins)
	for _, player in Players:GetPlayers() do
		player:SetAttribute("RoundCoins", 0)
	end

	setState("Round", Config.RoundSeconds)
	local endsAt = os.clock() + Config.RoundSeconds
	while os.clock() < endsAt do
		if #coinFolder:GetChildren() < Config.MaxCoinsInArena then
			spawnCoin()
		end
		task.wait(Config.CoinSpawnInterval)
	end
	clearCoins()

	local winner, best = nil, 0
	for player, count in roundCoins do
		if player.Parent and count > best then
			winner, best = player, count
		end
	end
	if winner then
		EconomyService.add(winner, Config.WinnerBonus)
	end
	ReplicatedStorage:SetAttribute("LastWinner", if winner then winner.DisplayName else "")
	setState("Results", Config.ResultsSeconds)
	task.wait(Config.ResultsSeconds)
end

function RoundService.start(services)
	EconomyService = services.EconomyService
	arena = workspace:WaitForChild("Arena") :: Model
	coinZone = arena:WaitForChild("CoinZone") :: BasePart
	coinFolder = Instance.new("Folder")
	coinFolder.Name = "Coins"
	coinFolder.Parent = arena

	Players.PlayerRemoving:Connect(function(player)
		roundCoins[player] = nil
	end)

	task.spawn(function()
		while true do
			setState("Intermission", Config.IntermissionSeconds)
			task.wait(Config.IntermissionSeconds)
			if #Players:GetPlayers() >= Config.MinPlayers then
				runRound()
			end
		end
	end)
end

return RoundService
