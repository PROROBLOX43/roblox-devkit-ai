--!strict
-- Turns an imported Blender vehicle (Body + WheelFL/FR/RL/RR MeshParts) into a drivable car.
--
-- Per wheel: a CylindricalConstraint (slides along the car's up axis for suspension, spins about its
-- right axis) and a SpringConstraint. Front wheels steer by rotating their chassis-side attachment.
-- Directions are worked out from where the wheels actually are, so it doesn't matter which way the
-- model was facing when it was imported.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage:WaitForChild("VehicleShared"):WaitForChild("VehicleConfig"))

local VehicleRig = {}

local WHEEL_NAMES = { "WheelFL", "WheelFR", "WheelRL", "WheelRR" }

local function midpoint(a: BasePart, b: BasePart): Vector3
	return (a.Position + b.Position) / 2
end

local function wheelRadius(wheel: BasePart): number
	-- The wheel's axle is its shortest side; the other two sides are the diameter.
	local s = wheel.Size
	local sides = { s.X, s.Y, s.Z }
	table.sort(sides)
	return sides[3] / 2
end

local function attachment(parent: BasePart, name: string, world: CFrame): Attachment
	local a = Instance.new("Attachment")
	a.Name = name
	a.CFrame = parent.CFrame:ToObjectSpace(world)
	a.Parent = parent
	return a
end

-- Returns an error message instead of throwing, so one broken model doesn't stop the others.
function VehicleRig.rig(model: Model): (boolean, string?)
	if model:GetAttribute("VehicleRigged") then
		return true, nil
	end
	local body = model:FindFirstChild("Body")
	if not body or not body:IsA("BasePart") then
		return false, `{model:GetFullName()} has no BasePart named Body`
	end
	local wheels: { [string]: BasePart } = {}
	for _, name in WHEEL_NAMES do
		local wheel = model:FindFirstChild(name)
		if not wheel or not wheel:IsA("BasePart") then
			return false, `{model:GetFullName()} is missing {name}`
		end
		wheels[name] = wheel
	end

	-- Directions from the wheel layout.
	local up = body.CFrame.UpVector
	local frontMid = midpoint(wheels.WheelFL, wheels.WheelFR)
	local rearMid = midpoint(wheels.WheelRL, wheels.WheelRR)
	local forwardRaw = frontMid - rearMid
	local forward = (forwardRaw - up * forwardRaw:Dot(up)).Unit
	local right = forward:Cross(up)

	-- Everything that isn't a wheel becomes part of the chassis.
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.Anchored = true
			if part ~= body and not wheels[part.Name] then
				local weld = Instance.new("WeldConstraint")
				weld.Part0 = body
				weld.Part1 = part
				weld.Parent = body
			end
		end
	end

	-- Seat: use the model's own VehicleSeat if it has one.
	local seat = model:FindFirstChildWhichIsA("VehicleSeat", true)
	if not seat then
		local newSeat = Instance.new("VehicleSeat")
		newSeat.Name = "DriverSeat"
		newSeat.Size = Config.SeatSize
		newSeat.Transparency = 1
		newSeat.MaxSpeed = 0 -- the rig drives the wheels; stop the seat's own legacy motor logic
		local ground = (frontMid + rearMid) / 2 - up * wheelRadius(wheels.WheelRL)
		newSeat.CFrame = CFrame.lookAt(ground, ground + forward, up) * Config.SeatOffset
		newSeat.Parent = model
		local weld = Instance.new("WeldConstraint")
		weld.Part0 = body
		weld.Part1 = newSeat
		weld.Parent = newSeat
		seat = newSeat
	end

	local driven = table.clone(Config.DriveWheels)
	local totalMass = 0
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") and not part.Massless then
			totalMass += part.Mass
		end
	end
	local weightPerWheel = totalMass * Workspace.Gravity / 4
	local stiffness = weightPerWheel / Config.SuspensionTravel * Config.SuspensionStiffness

	for name, wheel in wheels do
		-- X axis = car up (slide axis), Y axis = car right (spin axis via InclinationAngle 90).
		local world = CFrame.fromMatrix(wheel.Position, up, right)
		local chassisAttachment = attachment(body, "Chassis_" .. name, world)
		chassisAttachment:SetAttribute("BaseCFrame", chassisAttachment.CFrame)
		local wheelAttachment = attachment(wheel, "Hub", world)

		local cylinder = Instance.new("CylindricalConstraint")
		cylinder.Name = "Wheel_" .. name
		cylinder.Attachment0 = chassisAttachment
		cylinder.Attachment1 = wheelAttachment
		cylinder.InclinationAngle = 90
		cylinder.LimitsEnabled = true
		cylinder.LowerLimit = -Config.SuspensionTravel
		cylinder.UpperLimit = Config.SuspensionTravel
		cylinder.Restitution = 0
		if table.find(driven, name) then
			cylinder.AngularActuatorType = Enum.ActuatorType.Motor
			cylinder.MotorMaxTorque = Config.BrakeTorque
			cylinder.AngularVelocity = 0
			cylinder:SetAttribute("Radius", wheelRadius(wheel))
		end
		cylinder.Parent = body

		-- Spring from a point above the wheel down to the hub, pre-loaded to hold the car at rest height.
		local top = attachment(body, "SpringTop_" .. name, world + up * (Config.SuspensionTravel * 3))
		local spring = Instance.new("SpringConstraint")
		spring.Name = "Spring_" .. name
		spring.Attachment0 = top
		spring.Attachment1 = wheelAttachment
		spring.Stiffness = stiffness
		spring.Damping = stiffness * Config.SuspensionDamping
		spring.FreeLength = Config.SuspensionTravel * 3 + weightPerWheel / stiffness
		spring.Parent = body

		wheel.CustomPhysicalProperties = PhysicalProperties.new(0.9, 1.6, 0.1, 1, 1)
	end

	-- The client needs "forward" too (the Body's own LookVector may point anywhere after import).
	body:SetAttribute("Forward", body.CFrame:VectorToObjectSpace(forward))
	model:SetAttribute("VehicleRigged", true)
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.Anchored = false
		end
	end

	-- Hand physics to the driver so steering feels instant; give it back to the server when they leave.
	local driverSeat = seat :: VehicleSeat
	driverSeat:GetPropertyChangedSignal("Occupant"):Connect(function()
		local occupant = driverSeat.Occupant
		local driver = occupant and Players:GetPlayerFromCharacter(occupant.Parent)
		for _, part in { body, wheels.WheelFL, wheels.WheelFR, wheels.WheelRL, wheels.WheelRR } do
			if part:CanSetNetworkOwnership() then
				if driver then
					part:SetNetworkOwner(driver)
				else
					part:SetNetworkOwnershipAuto()
				end
			end
		end
	end)
	return true, nil
end

return VehicleRig
