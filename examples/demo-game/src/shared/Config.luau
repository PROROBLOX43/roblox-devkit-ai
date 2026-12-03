--!strict
-- Tuning for Coin Rush. Server code reads prices and rewards from here; never from the client.

export type ShopItem = {
	name: string,
	price: number,
	description: string,
}

local Config = {
	IntermissionSeconds = 10,
	RoundSeconds = 45,
	ResultsSeconds = 6,
	MinPlayers = 1,

	CoinValue = 1,
	MaxCoinsInArena = 25,
	CoinSpawnInterval = 0.75,
	-- How far (studs) a character's root may be from a coin when the server accepts the pickup.
	PickupRange = 10,
	WinnerBonus = 25,

	PurchaseCooldown = 0.5,

	ShopItems = {
		SpeedBoots = { name = "Speed Boots", price = 40, description = "Run faster in every round." },
		JumpCoil = { name = "Jump Coil", price = 60, description = "Jump higher to reach coins first." },
		GoldTrail = { name = "Gold Trail", price = 100, description = "A shiny trail. Pure style." },
	} :: { [string]: ShopItem },
}

return Config
