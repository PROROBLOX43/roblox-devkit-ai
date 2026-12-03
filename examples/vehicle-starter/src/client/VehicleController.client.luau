--!strict
-- Drives the kart you're sitting in. The server gives the driver network ownership, so changes made here
-- to the wheel constraints take effect immediately for the physics this client simulates.
-- Works with keyboard (WASD/arrows), gamepad and the touch thumbstick: VehicleSeat reads all of them.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage:WaitForChild("VehicleShared"):WaitForChild("VehicleConfig"))

local player = Players.LocalPlayer
local COAST_TORQUE = 60

type Rig = {
	seat: VehicleSeat,
	body: BasePart,
	forward: Vector3, -- in Body space
	drive: { CylindricalConstraint },
	steer: { { attachment: Attachment, base: CFrame } },
}

local current: Rig? = nil
local steerAngle = 0

local function findRig(seat: VehicleSeat): Rig?
	local model = seat:FindFirstAncestorWhichIsA("Model")
	local body = model and model:FindFirstChild("Body")
	if not model or not model:GetAttribute("VehicleRigged") or not body or not body:IsA("BasePart") then
		return nil
	end
	local forward = body:GetAttribute("Forward")
	local rig: Rig = {
		seat = seat,
		body = body,
		forward = if typeof(forward) == "Vector3" then forward else Vector3.new(0, 0, -1),
		drive = {},
		steer = {},
	}
	for _, name in Config.DriveWheels do
		local constraint = body:FindFirstChild("Wheel_" .. name)
		if constraint and constraint:IsA("CylindricalConstraint") then
			table.insert(rig.drive, constraint)
		end
	end
	for _, name in Config.SteerWheels do
		local attachment = body:FindFirstChild("Chassis_" .. name)
		local base = attachment and attachment:GetAttribute("BaseCFrame")
		if attachment and attachment:IsA("Attachment") and typeof(base) == "CFrame" then
			table.insert(rig.steer, { attachment = attachment, base = base })
		end
	end
	return rig
end

local function update(dt: number)
	local rig = current
	if not rig then
		return
	end
	local throttle = rig.seat.ThrottleFloat
	local speed = rig.body.AssemblyLinearVelocity:Dot(rig.body.CFrame:VectorToWorldSpace(rig.forward))
	local direction = if Config.InvertDrive then 1 else -1

	for _, constraint in rig.drive do
		local radius = constraint:GetAttribute("Radius")
		radius = if type(radius) == "number" and radius > 0 then radius else 1
		if throttle > 0 then
			constraint.MotorMaxTorque = if speed < -1 then Config.BrakeTorque else Config.MotorTorque
			constraint.AngularVelocity = direction * Config.MaxSpeed * throttle / radius
		elseif throttle < 0 then
			constraint.MotorMaxTorque = if speed > 1 then Config.BrakeTorque else Config.MotorTorque
			constraint.AngularVelocity = direction * Config.ReverseSpeed * throttle / radius
		else
			constraint.MotorMaxTorque = COAST_TORQUE
			constraint.AngularVelocity = 0
		end
	end

	-- Ease toward the target angle, and steer less at high speed so the kart doesn't flip.
	local speedFactor = 1 - math.clamp(math.abs(speed) / Config.MaxSpeed, 0, 1) * 0.5
	local target = -rig.seat.SteerFloat * math.rad(Config.MaxSteerDegrees) * speedFactor
	steerAngle += (target - steerAngle) * math.min(1, dt * Config.SteerSpeed)
	for _, wheel in rig.steer do
		wheel.attachment.CFrame = wheel.base * CFrame.Angles(steerAngle, 0, 0)
	end
end

local function release()
	local rig = current
	current = nil
	steerAngle = 0
	if not rig then
		return
	end
	for _, constraint in rig.drive do
		constraint.MotorMaxTorque = Config.BrakeTorque
		constraint.AngularVelocity = 0
	end
	for _, wheel in rig.steer do
		wheel.attachment.CFrame = wheel.base
	end
end

local function watchCharacter(character: Model)
	local humanoid = character:WaitForChild("Humanoid") :: Humanoid
	humanoid.Seated:Connect(function(active, seatPart)
		release()
		if active and seatPart and seatPart:IsA("VehicleSeat") then
			current = findRig(seatPart)
		end
	end)
end

if player.Character then
	task.spawn(watchCharacter, player.Character)
end
player.CharacterAdded:Connect(watchCharacter)
player.CharacterRemoving:Connect(release)

-- Runs every physics step only while driving; four property writes per step.
RunService.Heartbeat:Connect(update)
