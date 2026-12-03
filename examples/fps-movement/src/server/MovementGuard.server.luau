--!strict
-- Light server-side speed check. Roblox characters are moved by their own client, so an exploiter can
-- set any WalkSpeed locally. This samples each character twice a second and pulls back anyone who
-- travelled much further than the fastest legal speed allows. It ignores falls and server teleports.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage:WaitForChild("MovementShared"):WaitForChild("MovementConfig"))

local SAMPLE_SECONDS = 0.5
local STRIKES_BEFORE_LOG = 3
local MAX_SPEED = (Config.SprintSpeed + Config.SlideBoost) * Config.SpeedTolerance

type Track = { position: Vector3, time: number, strikes: number }
local tracks: { [Player]: Track } = {}

-- After moving a player on purpose (teleports, launch pads), set the player attribute "MovedByServer" to true.
local function forgetPosition(player: Player)
	tracks[player] = nil
end

local function check(player: Player)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not root or not humanoid or humanoid.Health <= 0 then
		forgetPosition(player)
		return
	end
	if player:GetAttribute("MovedByServer") then
		player:SetAttribute("MovedByServer", nil)
		forgetPosition(player)
	end

	local now = os.clock()
	local track = tracks[player]
	if not track then
		tracks[player] = { position = root.Position, time = now, strikes = 0 }
		return
	end
	local elapsed = now - track.time
	local flat = Vector3.new(root.Position.X - track.position.X, 0, root.Position.Z - track.position.Z)
	local speed = flat.Magnitude / math.max(elapsed, 1e-3)

	if speed > MAX_SPEED then
		track.strikes += 1
		root.CFrame = CFrame.new(track.position) * root.CFrame.Rotation
		root.AssemblyLinearVelocity = Vector3.zero
		if track.strikes == STRIKES_BEFORE_LOG then
			warn(
				`[MovementGuard] {player.Name} keeps moving at {math.floor(speed)} studs/s (limit {math.floor(MAX_SPEED)}).`
			)
		end
	else
		track.position = root.Position
		track.strikes = math.max(0, track.strikes - 1)
	end
	track.time = now
end

Players.PlayerRemoving:Connect(forgetPosition)

while true do
	task.wait(SAMPLE_SECONDS)
	for _, player in Players:GetPlayers() do
		check(player)
	end
end
