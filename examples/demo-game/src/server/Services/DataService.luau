--!strict
-- Player data with a session lock, retries, autosave and shutdown saves.
-- One server owns a player's data at a time, which stops the "join another server" dupe.
local DataStoreService = game:GetService("DataStoreService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

export type PlayerData = {
	Version: number,
	Coins: number,
	Owned: { [string]: boolean },
	Equipped: string?,
}

local STORE_NAME = "CoinRush_PlayerData_v1"
local AUTOSAVE_SECONDS = 60
local STALE_LOCK_SECONDS = 600
local LOCK_WAIT_SECONDS = 15
local SESSION_ID = if game.JobId ~= "" then game.JobId else "studio-" .. HttpService:GenerateGUID(false)

local TEMPLATE: PlayerData = { Version = 1, Coins = 0, Owned = {}, Equipped = nil }

local DataService = {}

local store: DataStore? = nil
local memoryStore: { [string]: any } = {} -- used when Studio has no API access
local profiles: { [Player]: PlayerData } = {}
local loadedSignal = Instance.new("BindableEvent")

DataService.Loaded = loadedSignal.Event

local function keyFor(player: Player): string
	return "Player_" .. player.UserId
end

local function copyTemplate(): PlayerData
	return { Version = TEMPLATE.Version, Coins = 0, Owned = {}, Equipped = nil }
end

local function reconcile(data: any): PlayerData
	if type(data) ~= "table" then
		return copyTemplate()
	end
	data.Version = data.Version or TEMPLATE.Version
	data.Coins = if type(data.Coins) == "number" then data.Coins else 0
	data.Owned = if type(data.Owned) == "table" then data.Owned else {}
	return data
end

-- Runs an UpdateAsync-style transform against the real store or the in-memory fallback.
local function update(key: string, transform: (any) -> any): (boolean, any)
	if not store then
		local result = transform(memoryStore[key])
		if result ~= nil then
			memoryStore[key] = result
		end
		return true, result
	end
	local delaySeconds = 1
	for attempt = 1, 5 do
		local ok, result = pcall(function()
			return (store :: DataStore):UpdateAsync(key, transform)
		end)
		if ok then
			return true, result
		end
		warn(`[DataService] UpdateAsync failed for {key} (attempt {attempt}): {result}`)
		task.wait(delaySeconds)
		delaySeconds = math.min(delaySeconds * 2, 8)
	end
	return false, nil
end

local function tryLock(key: string, force: boolean): (string, PlayerData?)
	local status, loaded = "error", nil
	local ok = update(key, function(old)
		status, loaded = "error", nil
		local lock = type(old) == "table" and old.Lock
		if lock and lock.Owner ~= SESSION_ID and not force and os.time() - (lock.Time or 0) < STALE_LOCK_SECONDS then
			status = "locked"
			return nil -- someone else has it open; cancel the write
		end
		local data = reconcile(type(old) == "table" and old.Data or nil)
		status, loaded = "ok", data
		return { Data = data, Lock = { Owner = SESSION_ID, Time = os.time() } }
	end)
	return if ok then status else "error", loaded
end

local function save(player: Player, release: boolean): boolean
	local data = profiles[player]
	if not data then
		return false
	end
	local lostLock = false
	local ok = update(keyFor(player), function(old)
		lostLock = false
		local lock = type(old) == "table" and old.Lock
		if lock and lock.Owner ~= SESSION_ID then
			lostLock = true
			return nil
		end
		return { Data = data, Lock = if release then nil else { Owner = SESSION_ID, Time = os.time() } }
	end)
	if lostLock then
		warn(`[DataService] {player.Name}'s data is owned by another server; not saving here.`)
		return false
	end
	return ok
end

local function onPlayerAdded(player: Player)
	local key = keyFor(player)
	local started = os.clock()
	local status, data = "locked", nil
	while status == "locked" and player.Parent do
		status, data = tryLock(key, os.clock() - started > LOCK_WAIT_SECONDS)
		if status == "locked" then
			task.wait(2)
		end
	end
	if status ~= "ok" or not data then
		if player.Parent then
			player:Kick("Your data couldn't be loaded. Please rejoin in a minute.")
		end
		return
	end
	if not player.Parent then
		profiles[player] = data
		save(player, true)
		profiles[player] = nil
		return
	end
	profiles[player] = data
	loadedSignal:Fire(player, data)
end

function DataService.get(player: Player): PlayerData?
	return profiles[player]
end

function DataService.start()
	local ok, result = pcall(function()
		return DataStoreService:GetDataStore(STORE_NAME)
	end)
	local usable = ok
	if ok and RunService:IsStudio() then
		-- Studio only reaches DataStores when "Enable Studio Access to API Services" is on.
		usable = pcall(function()
			return result:GetAsync("__probe")
		end)
	end
	if usable then
		store = result
	else
		warn("[DataService] DataStores unavailable; using temporary in-memory data. Nothing will be saved.")
	end

	Players.PlayerAdded:Connect(onPlayerAdded)
	for _, player in Players:GetPlayers() do
		task.spawn(onPlayerAdded, player)
	end

	Players.PlayerRemoving:Connect(function(player)
		if profiles[player] then
			save(player, true)
			profiles[player] = nil
		end
	end)

	game:BindToClose(function()
		local pending = 0
		for player in profiles do
			pending += 1
			task.spawn(function()
				save(player, true)
				pending -= 1
			end)
		end
		local deadline = os.clock() + 25
		while pending > 0 and os.clock() < deadline do
			task.wait(0.1)
		end
	end)

	task.spawn(function()
		while true do
			task.wait(AUTOSAVE_SECONDS)
			for player in profiles do
				task.spawn(save, player, false)
			end
		end
	end)
end

return DataService
