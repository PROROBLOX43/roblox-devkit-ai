--!strict
-- Tuning for the kart rig. Speeds are in studs per second, distances in studs.
return {
	MaxSpeed = 60,
	ReverseSpeed = 20,
	MaxSteerDegrees = 28,
	SteerSpeed = 6, -- how fast the wheels turn toward the target angle (per second)
	MotorTorque = 3000, -- per driven wheel; raise for heavier vehicles
	BrakeTorque = 6000,

	SuspensionTravel = 0.4, -- studs up and down from rest
	SuspensionStiffness = 1.6, -- multiplier on the stiffness needed to hold the car up
	SuspensionDamping = 0.12, -- multiplier on stiffness

	DriveWheels = { "WheelRL", "WheelRR" },
	SteerWheels = { "WheelFL", "WheelFR" },

	-- If the kart drives backwards when you press W, set this to true. It depends on how the model
	-- was imported; the Blender kart in this example should not need it.
	InvertDrive = false,

	-- Where the VehicleSeat goes, relative to the Body part, if the model doesn't have one.
	SeatOffset = CFrame.new(0, 0.3, 0.8),
	SeatSize = Vector3.new(1.4, 0.4, 1.3),
}
