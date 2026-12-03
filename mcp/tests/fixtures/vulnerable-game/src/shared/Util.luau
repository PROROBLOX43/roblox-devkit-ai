local Config = require(script.Parent.Config)
local Missing = require(script.Parent.DoesNotExist)

local Util = {}
-- TODO: finish rounding helpers
function Util.round(n)
	return math.floor(n + 0.5)
end
