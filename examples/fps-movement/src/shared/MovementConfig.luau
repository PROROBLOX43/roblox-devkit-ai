--!strict
-- One place for every movement number. The server guard reads the same values, so tuning stays in sync.
return {
	WalkSpeed = 16,
	SprintSpeed = 24,
	CrouchSpeed = 9,
	SlideBoost = 14, -- extra studs/s at the start of a slide
	SlideSeconds = 0.7,
	SlideCooldown = 1.0,

	CrouchHipHeight = -1.1, -- added to the character's normal HipHeight while crouched or sliding
	FieldOfView = 70,
	SprintFieldOfView = 78,
	BobAmount = 0.08, -- camera bob in studs while moving; 0 turns it off

	-- Anti-cheat: how far above the fastest legal speed a player may move before the server corrects them.
	SpeedTolerance = 1.35,
}
