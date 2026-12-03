# Project layout

A layout that scales from a jam game to a large project. Rename freely; keep the split.

```text
ServerScriptService/
  Server/
    init.server.luau        -- boot: requires services in order, starts them
    Services/
      DataService.luau      -- load/save/session lock (see data-persistence)
      EconomyService.luau   -- currency, prices, purchases, ProcessReceipt
      InventoryService.luau
      RoundService.luau
      ...
ServerStorage/
  Assets/                   -- server-only templates (tools, NPCs) cloned on demand
ReplicatedStorage/
  Shared/
    Config/                 -- item tables, prices, tuning (read-only data, safe to replicate)
    Types.luau              -- shared Luau types
    Net.luau                -- creates/returns every remote in one place
    Util/                   -- small, focused helpers
  Assets/                   -- meshes/VFX the client clones
StarterPlayer/
  StarterPlayerScripts/
    Client/
      init.client.luau      -- boot: controllers
      Controllers/
        InputController.luau
        CameraController.luau
        UIController.luau
StarterGui/                 -- real ScreenGuis built in edit mode (see ui-designer)
```

## Boot pattern (no framework required)

```lua
-- ServerScriptService/Server/init.server.luau
local Services = script.Services
local order = { "DataService", "EconomyService", "InventoryService", "RoundService" }

local loaded = {}
for _, name in order do
	loaded[name] = require(Services[name])
end
for _, name in order do
	local service = loaded[name]
	if service.start then
		service.start(loaded)
	end
end
```

Each service exposes `start(services)` and a small API. Pass dependencies in instead of requiring each other.

## Net module (one place for remotes)

```lua
-- ReplicatedStorage/Shared/Net.luau
local RunService = game:GetService("RunService")

local REMOTES = { "BuyItem", "EquipItem", "RoundState" }
local folder: Folder

if RunService:IsServer() then
	folder = Instance.new("Folder")
	folder.Name = "Net"
	for _, name in REMOTES do
		local remote = Instance.new("RemoteEvent")
		remote.Name = name
		remote.Parent = folder
	end
	folder.Parent = script
else
	folder = script:WaitForChild("Net")
end

return function(name: string): RemoteEvent
	return folder:WaitForChild(name) :: RemoteEvent
end
```

## Rojo project skeleton

```json
{
  "name": "MyGame",
  "tree": {
    "$className": "DataModel",
    "ServerScriptService": { "Server": { "$path": "src/server" } },
    "ReplicatedStorage": { "Shared": { "$path": "src/shared" } },
    "StarterPlayer": { "StarterPlayerScripts": { "Client": { "$path": "src/client" } } }
  }
}
```

Keep `selene.toml` (`std = "roblox"`), `stylua.toml` and `rokit.toml` in the repo so every machine and CI uses the same tools.
