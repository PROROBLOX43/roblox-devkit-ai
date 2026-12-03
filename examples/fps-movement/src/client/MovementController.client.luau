--!strict
-- First-person movement: sprint, crouch, slide, FOV kick and a light camera bob.
-- Lives in StarterCharacterScripts, so it restarts cleanly with every new character.
-- Works on keyboard, gamepad and touch (ContextActionService adds on-screen buttons on phones).
local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage:WaitForChild("MovementShared"):WaitForChild("MovementConfig"))

local player = Players.LocalPlayer
local character = script.Parent :: Model
local humanoid = character:WaitForChild("Humanoid") :: Humanoid
local root = character:WaitForChild("HumanoidRootPart") :: BasePart
local camera = Workspace.CurrentCamera

local baseHipHeight = humanoid.HipHeight
local sprintHeld = false
local crouched = false
local sliding = false
local lastSlide = -math.huge
local fovTween: Tween? = nil

player.CameraMode = Enum.CameraMode.LockFirstPerson

local function targetSpeed(): number
	if crouched then
		return Config.CrouchSpeed
	elseif sprintHeld and humanoid.MoveDirection.Magnitude > 0.1 then
		return Config.SprintSpeed
	end
	return Config.WalkSpeed
end

local function setFov(fov: number)
	if math.abs(camera.FieldOfView - fov) < 0.5 then
		return
	end
	if fovTween then
		fovTween:Cancel()
	end
	fovTween = TweenService:Create(camera, TweenInfo.new(0.2, Enum.EasingStyle.Quad), { FieldOfView = fov });
	(fovTween :: Tween):Play()
end

local function applyState()
	if sliding then
		return -- the slide manages speed itself until it ends
	end
	humanoid.WalkSpeed = targetSpeed()
	humanoid.HipHeight = baseHipHeight + (if crouched then Config.CrouchHipHeight else 0)
	setFov(if humanoid.WalkSpeed >= Config.SprintSpeed then Config.SprintFieldOfView else Config.FieldOfView)
end

local function slide()
	local now = os.clock()
	if sliding or now - lastSlide < Config.SlideCooldown or humanoid.FloorMaterial == Enum.Material.Air then
		return
	end
	lastSlide = now
	sliding = true
	humanoid.HipHeight = baseHipHeight + Config.CrouchHipHeight
	local started = os.clock()
	while os.clock() - started < Config.SlideSeconds and humanoid.Health > 0 do
		local t = (os.clock() - started) / Config.SlideSeconds
		-- Ease the boost out so the slide ends at crouch speed instead of stopping dead.
		humanoid.WalkSpeed = Config.CrouchSpeed
			+ (Config.SprintSpeed + Config.SlideBoost - Config.CrouchSpeed) * (1 - t) ^ 2
		task.wait()
	end
	sliding = false
	crouched = true
	applyState()
end

local function onSprint(_: string, state: Enum.UserInputState): Enum.ContextActionResult
	sprintHeld = state == Enum.UserInputState.Begin
	if sprintHeld then
		crouched = false
	end
	applyState()
	return Enum.ContextActionResult.Pass
end

local function onCrouch(_: string, state: Enum.UserInputState): Enum.ContextActionResult
	if state ~= Enum.UserInputState.Begin then
		return Enum.ContextActionResult.Pass
	end
	if sprintHeld and humanoid.MoveDirection.Magnitude > 0.1 then
		task.spawn(slide)
	else
		crouched = not crouched
		applyState()
	end
	return Enum.ContextActionResult.Sink
end

ContextActionService:BindAction("Sprint", onSprint, true, Enum.KeyCode.LeftShift, Enum.KeyCode.ButtonL3)
ContextActionService:BindAction(
	"Crouch",
	onCrouch,
	true,
	Enum.KeyCode.C,
	Enum.KeyCode.LeftControl,
	Enum.KeyCode.ButtonB
)
ContextActionService:SetTitle("Sprint", "Run")
ContextActionService:SetTitle("Crouch", "Duck")
ContextActionService:SetPosition("Sprint", UDim2.new(1, -170, 1, -150))
ContextActionService:SetPosition("Crouch", UDim2.new(1, -110, 1, -210))

-- Re-check sprint speed when the player starts or stops moving.
humanoid:GetPropertyChangedSignal("MoveDirection"):Connect(applyState)

-- Camera bob: a small offset driven by speed, applied once per frame on the camera step only.
local bobTime = 0
RunService:BindToRenderStep("MovementBob", Enum.RenderPriority.Camera.Value + 1, function(dt)
	if Config.BobAmount <= 0 then
		return
	end
	local speed = Vector3.new(root.AssemblyLinearVelocity.X, 0, root.AssemblyLinearVelocity.Z).Magnitude
	if speed > 1 and humanoid.FloorMaterial ~= Enum.Material.Air then
		bobTime += dt * speed * 0.6
		humanoid.CameraOffset = Vector3.new(0, math.sin(bobTime) * Config.BobAmount, 0)
	else
		humanoid.CameraOffset = humanoid.CameraOffset:Lerp(Vector3.zero, math.min(1, dt * 10))
	end
end)

humanoid.Died:Connect(function()
	ContextActionService:UnbindAction("Sprint")
	ContextActionService:UnbindAction("Crouch")
	RunService:UnbindFromRenderStep("MovementBob")
	setFov(Config.FieldOfView)
end)

applyState()
