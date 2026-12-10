---
name: studio-audit
description: Audit a Roblox game that lives in Studio rather than in Rojo files - pull every script out of the open place through the Roblox Studio MCP, hand them to the DevKit's studio_import tool, then run the security, performance and lint checks with findings at instance paths. Use for "audit my game", "check my place for exploits/backdoors" or a release check when the project isn't on disk.
license: MIT
---

# Audit a game that lives in Studio

The DevKit checks read files. Most games only exist in Studio, so this skill copies their scripts out first. It is **read-only for the place**: nothing in Studio is changed.

## 1. Pick the right place

Call `list_roblox_studios`. If more than one Studio is open, ask which place to audit, by name. Never guess. If the user wants an audit of a place that isn't open, ask them to open it (or use `open_place` with their OK; it replaces whatever place that Studio has open, so they must save first).

## 2. Pull the scripts out (batches)

Run this with `execute_luau` on the **Edit** DataModel. It reads every Script, LocalScript and ModuleScript in the game's services and returns one batch of about 60,000 characters as JSON. Run it again with `START` set to the returned `nextIndex` until `nextIndex > total`.

```lua
local HttpService = game:GetService("HttpService")
local START = 1 -- set to the previous batch's nextIndex
local BUDGET = 60000 -- characters per batch

local SERVICES = {
	"Workspace",
	"ReplicatedFirst",
	"ReplicatedStorage",
	"ServerScriptService",
	"ServerStorage",
	"StarterGui",
	"StarterPack",
	"StarterPlayer",
	"Lighting",
	"SoundService",
	"Teams",
	"TextChatService",
}

local scripts = {}
for _, serviceName in SERVICES do
	local ok, service = pcall(game.GetService, game, serviceName)
	if ok and service then
		for _, item in service:GetDescendants() do
			if item:IsA("LuaSourceContainer") and not item:IsA("CoreScript") then
				table.insert(scripts, item)
			end
		end
	end
end

local function pathOf(item: Instance): { string }
	local path = {}
	local current: Instance? = item
	while current and current ~= game do
		table.insert(path, 1, current.Name)
		current = current.Parent
	end
	return path
end

local batch, size, index = {}, 0, START
while index <= #scripts do
	local item = scripts[index]
	local readOk, source = pcall(function()
		return (item :: any).Source
	end)
	local entry = {
		path = pathOf(item),
		class = item.ClassName,
		source = if readOk then source else "",
		runContext = if item:IsA("Script") then item.RunContext.Name else nil,
	}
	local length = #HttpService:JSONEncode(entry)
	if size + length > BUDGET and #batch > 0 then
		break
	end
	table.insert(batch, entry)
	size += length
	index += 1
end

return HttpService:JSONEncode({ total = #scripts, nextIndex = index, scripts = batch })
```

Pass each batch's `scripts` array straight to `studio_import` with the same `label` (the place's name). Use `replace: true` on the first batch so an older import of the same place is cleared. A single script bigger than the budget comes through alone in its own batch.

For a very large game (hundreds of scripts), say how many batches it will take before starting, and offer the cheaper route: *File → Save to File As… → .rbxlx* into the project folder, then run the checks on that file directly.

## 3. Run the checks

Use the `audit_path` that `studio_import` returns (`.devkit/studio/<label>`):

- `remote_security_audit` and `performance_report` first;
- `luau_lint` (built-in rules; Selene/StyLua can't run on a place file);
- `release_validate` for a READY / NOT READY verdict. Its *hygiene* section (README, LICENSE, CHANGELOG) doesn't apply to a Studio place; say so and ignore it.

Before reporting a finding, open the code with `script_read` (the `where` field is the instance path, e.g. `game.ServerScriptService.Shop`) and confirm it's real. Drop false positives and say you did.

## 4. Report

Group by severity, each with the instance path, line, what an exploiter can do, and the fix. Say plainly that this is static analysis of the scripts only: it doesn't see place settings, models from the Toolbox that haven't loaded, or code that `require()`s assets at runtime (those are flagged separately as `remote-require`).

Fixes are a separate step: ask before editing any script, and use `multi_edit` so the user can undo in Studio.
