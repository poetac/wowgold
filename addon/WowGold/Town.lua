-- Goblin Ledger: the town check. When you walk into a city or an inn (the game's rest area), one chat line lists
-- what is worth doing before you leave: the consumables your kit is short of and what they cost, the training
-- your class trainer has waiting, a repair when a piece is worn down, gear worth disenchanting before a merchant
-- gets it, and bags that are nearly full. Nothing to do: nothing is said. /gl town prints it any time.
--
-- Read only (rule 3): every part is something the addon already knows (the kit, the trainer's last reading, the
-- character sheet's durability, the bags). It prints; you do the errands.
--
-- At most one line every 15 minutes, only on arriving (walking in, a hearthstone, a boat), not at login, where
-- the login summary speaks.

local ADDON, ns = ...
local WG = ns.WG
local fmt = WG.FormatMoney

local N = {}
WG.Town = N
N.EVERY = 15 * 60      -- seconds between two town lines
N.WORN = 0.4           -- a piece under this share of its durability asks for a repair
N.FULL = 3             -- free bag slots at or under this are said

local function num(v) return type(v) == "number" and v == v and v or nil end
local function call(fn, ...)
	if type(fn) ~= "function" then return nil end
	local ok, a, b = pcall(fn, ...)
	if ok then return a, b end
	return nil
end
local function g(name) return rawget(_G, name) end
local function plural(n, word) return n .. " " .. word .. (n == 1 and "" or "s") end

-- The most worn piece you wear: its share of durability left (0-1), or nil when nothing wears.
function N.Durability()
	local c = WG.Char and WG.Char()
	local worst
	for _, piece in pairs((c and type(c.gear) == "table" and c.gear) or {}) do
		local d, dm = type(piece) == "table" and num(piece.d), type(piece) == "table" and num(piece.dm)
		if d and dm and dm > 0 then
			local share = d / dm
			if not worst or share < worst then worst = share end
		end
	end
	return worst
end

-- What there is to do: a list of short phrases, the most pressing first.
function N.Parts()
	local parts = {}
	local C, T, L = WG.Consumables, WG.Trainer, WG.Loot
	if C and C.Plan then
		local plan = C.Plan()
		if #plan.lines > 0 then
			local n, cost = #plan.lines, plan.total
			if plan.budget and plan.fit < n then n, cost = plan.fit, plan.cost end
			if n > 0 then
				local hint = C.ClockHint and C.ClockHint()
				table.insert(parts, string.format("restock %s under %s min (~%s%s; /gl kit)", plural(n, "consumable"),
					n == 1 and "its" or "their", fmt(cost), hint and (", " .. hint) or ""))
			end
		end
	end
	local due = T and T.Due and T.Due()
	if due and due.n > 0 then
		local have = num(call(g("GetMoney"))) or 0
		table.insert(parts, string.format("train %s (%s%s)", plural(due.n, "spell"), fmt(due.cost),
			due.cost > have and (", you have " .. fmt(have)) or ""))
	end
	local worn = N.Durability()
	if worn and worn < N.WORN then
		table.insert(parts, string.format("repair (your most worn piece is at %d%%)", math.floor(worn * 100 + 0.5)))
	end
	if L and L.Summary and WG.UI and WG.UI().lootHint then
		local de = L.Summary().de
		if de and de.n > 0 then
			table.insert(parts, string.format("disenchant %s before you sell (~%s)", plural(de.n, "piece"), fmt(de.value)))
		end
	end
	local c = WG.Char and WG.Char()
	local free = c and type(c.bags) == "table" and num(c.bags.free)
	if free and free <= N.FULL then
		table.insert(parts, free == 0 and "your bags are full" or ("only " .. plural(free, "bag slot") .. " free"))
	end
	return parts
end

function N.Line()
	local parts = N.Parts()
	if #parts == 0 then return nil end
	return "In town: " .. table.concat(parts, ", ") .. "."
end

function N.ChatLines()
	return { N.Line() or "Town check: nothing waiting. Your kit is stocked, no training is due, nothing needs a repair." }
end

-- The rest area changed: say the line on walking in, not more often than every 15 minutes.
function N.OnResting()
	local resting = call(g("IsResting")) and true or false
	local was = N.resting
	N.resting = resting
	if was ~= false or not resting then return end
	if not (WG.UI and WG.UI().nudges) then return end
	local t = time()
	if N.saidAt and t - N.saidAt < N.EVERY then return end
	local line = N.Line()
	if line then
		N.saidAt = t
		WG:Print(line)
	end
end

-------------------------------------------------------------------------------- events
local frame = CreateFrame("Frame")
frame:SetScript("OnEvent", function(_, event, isInitialLogin, isReloadingUi)
	local ok, err = pcall(function()
		if event == "PLAYER_UPDATE_RESTING" then
			N.OnResting()
		elseif event == "PLAYER_ENTERING_WORLD" then
			if isInitialLogin or isReloadingUi or N.resting == nil then
				-- where you stand after a login is the starting point, not a walk into town
				N.resting = call(g("IsResting")) and true or false
			else
				N.OnResting()   -- a loading screen: a hearthstone or a boat into town counts
			end
		end
	end)
	if not ok and WG.ReportError then WG:ReportError("town", err) end
end)
for _, e in ipairs({ "PLAYER_UPDATE_RESTING", "PLAYER_ENTERING_WORLD" }) do
	pcall(frame.RegisterEvent, frame, e)
end
