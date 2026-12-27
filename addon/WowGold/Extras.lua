-- Goblin Ledger: the rest of what a route or a gear answer starts from, read from the client and from two addons
-- you already run, written into your character's record:
--   from the game: the quests already done (ids), where you are and where your hearthstone is set, your character
--     sheet's numbers (the five stats, health, mana, healing and spell power, spell crit, mana regeneration), your
--     dungeon and raid lockouts, and /played when the client announces it;
--   from RestedXP Guides: the guide and step you are on, and the flight points you have;
--   from Dungeon Journal: the flight points too (when RestedXP has none) and its measured flight times.
--
-- Read only: every call asks the client a question or reads another addon's table in memory. Nothing is requested
-- from the server (no /played request, no raid info request: the client's own events bring them), nothing in the
-- other addons changes, and no other player's name is read (Dungeon Journal's party lists and RestedXP's comms
-- are never touched).
--
-- Bounded: each reading is one pass over a short list (the caps below), read a few seconds after login, when its
-- own event says it changed (one reading READ_GAP seconds after the last change), and once at logout.
--
-- Saved on the character (docs/ADDON.md "The rest of the character"):
--   done     {n = quests done, ids = {quest id, ...} sorted}, doneAt
--   where    {z = zone, s = subzone, m = map id, h = hearthstone inn, r = 1 resting}, whereAt
--   stats    {str, agi, sta, int, spi, hp, mana, armor, heal = bonus healing, sp = {[school] = spell power},
--             crit = spell crit %, regen = mana a second not casting, regenCast = while casting, haste = %},
--            statsAt (as worn and buffed at that moment)
--   lockouts {{n = instance, d = difficulty, raid = 1, r = unix time it resets, k = bosses down, of = bosses}},
--            lockoutsAt
--   played   {t = seconds played in all, l = seconds at this level}, playedAt
--   guide    {g = guide group, n = guide name, s = step}, guideAt             (RestedXP)
--   flights  {names of the flight points you have}, flightsAt, sheetApi.flights (RestedXP or Dungeon Journal)
-- Saved on the account: WowGoldDB.flightTimes {["from>to"] = seconds}, flightTimesAt (Dungeon Journal)

local ADDON, ns = ...
local WG = ns.WG

local unpack = unpack or table.unpack

local X = {}
WG.Extras = X
X.READ_GAP = 5
X.DONE_CAP = 8000        -- quest ids kept (Forever has a few thousand quests)
X.LOCKOUT_CAP = 40
X.FLIGHT_CAP = 200       -- flight points
X.FLIGHT_TIME_CAP = 1500 -- measured flights (from>to pairs)
X.SCHOOLS = { 2, 3, 4, 5, 6, 7 }   -- holy, fire, nature, frost, shadow, arcane

local function now() return time() end
local function call(fn, ...)
	if type(fn) ~= "function" then return nil end
	local r = { pcall(fn, ...) }
	if r[1] then return unpack(r, 2, 13) end
	return nil
end
local function G(name) return rawget(_G, name) end
local function num(v) return (type(v) == "number" and v == v) and v or nil end
local function text(v, cap) return type(v) == "string" and v ~= "" and v:sub(1, cap or 60) or nil end
local function round(v, places)
	if not num(v) then return nil end
	local m = 10 ^ (places or 0)
	return math.floor(v * m + 0.5) / m
end
local function api(kind, how)
	local c = WG.Char and WG.Char()
	if not c then return end
	c.sheetApi = type(c.sheetApi) == "table" and c.sheetApi or {}
	c.sheetApi[kind] = how
end
local function char() return WG.Char and WG.Char() end

-------------------------------------------------------------------------------- quests already done
function X.ScanDone()
	local c = char()
	if not c then return end
	local QL = G("C_QuestLog")
	local ids = QL and call(QL.GetAllCompletedQuestIDs)
	if type(ids) ~= "table" then api("done", "missing"); return end
	local out = {}
	for i = 1, math.min(#ids, X.DONE_CAP) do
		if num(ids[i]) then out[#out + 1] = ids[i] end
	end
	-- none at all on a character past its first quest is a list not loaded yet: keep the last reading
	if #out == 0 and type(c.done) == "table" and (c.done.n or 0) > 0 then return end
	table.sort(out)
	c.done, c.doneAt = { n = #ids, ids = out }, now()
	api("done", "C_QuestLog.GetAllCompletedQuestIDs")
end

-------------------------------------------------------------------------------- where you are
function X.ScanWhere()
	local c = char()
	if not c then return end
	local zone = text(call(G("GetRealZoneText"))) or text(call(G("GetZoneText")))
	if not zone then return end
	local M = G("C_Map")
	local w = { z = zone, s = text(call(G("GetSubZoneText"))), m = M and num(call(M.GetBestMapForUnit, "player")),
		h = text(call(G("GetBindLocation"))), r = call(G("IsResting")) and 1 or nil }
	c.where, c.whereAt = w, now()
end

-------------------------------------------------------------------------------- the character sheet's numbers
function X.ScanStats()
	local c = char()
	if not c then return end
	local UnitStat = G("UnitStat")
	if not UnitStat then api("stats", "missing"); return end
	local s = {}
	for i, key in ipairs({ "str", "agi", "sta", "int", "spi" }) do
		local _, effective = call(UnitStat, "player", i)
		s[key] = num(effective)
	end
	if not s.int then return end
	s.hp = num(call(G("UnitHealthMax"), "player"))
	s.mana = num(call(G("UnitPowerMax"), "player", 0))
	-- While logging out the client answers 0 for every stat (0.11.0 and 0.11.1 saved five such sheets over good
	-- ones on Dec 25, 2026). A character with no health or no Intellect is not a reading: keep the last one.
	if s.int == 0 or not s.hp or s.hp == 0 then api("stats", "zero"); return end
	local _, armor = call(G("UnitArmor"), "player")
	s.armor = num(armor)
	s.heal = num(call(G("GetSpellBonusHealing")))
	local sp = {}
	for _, school in ipairs(X.SCHOOLS) do sp[school] = num(call(G("GetSpellBonusDamage"), school)) end
	if next(sp) then s.sp = sp end
	s.crit = round(call(G("GetSpellCritChance"), 2), 2)
	local base, casting = call(G("GetManaRegen"))
	s.regen, s.regenCast = round(base, 2), round(casting, 2)
	s.haste = round(call(G("UnitSpellHaste"), "player"), 2)
	c.stats, c.statsAt = s, now()
	api("stats", "UnitStat")
end

-------------------------------------------------------------------------------- dungeon and raid lockouts
-- What the client already knows (it asks the server when you open the raid window, and at login): never requested.
function X.ScanLockouts()
	local c = char()
	if not c then return end
	local count, info = G("GetNumSavedInstances"), G("GetSavedInstanceInfo")
	if not (count and info) then api("lockouts", "missing"); return end
	local out, t = {}, now()
	for i = 1, math.min(num(call(count)) or 0, X.LOCKOUT_CAP) do
		-- name, id, seconds to reset, difficulty, locked, extended, _, isRaid, maxPlayers, difficultyName, bosses, down
		local name, _, reset, _, locked, _, _, isRaid, _, difficulty, bosses, down = call(info, i)
		if text(name) and locked and num(reset) and reset > 0 then
			table.insert(out, { n = text(name), d = text(difficulty, 30), raid = isRaid and 1 or nil, r = t + reset,
				k = num(down), of = num(bosses) })
		end
	end
	c.lockouts, c.lockoutsAt = out, t
	api("lockouts", "GetSavedInstanceInfo")
end

-------------------------------------------------------------------------------- from RestedXP and Dungeon Journal
local function names(list, cap)
	local seen, out = {}, {}
	for k, v in pairs(type(list) == "table" and list or {}) do
		-- RestedXP: {[node id] = "Name, Zone"}; Dungeon Journal: {["name, zone"] = true}
		local name = text(type(v) == "string" and v or (v == true and type(k) == "string" and k) or nil, 80)
		if name and not seen[name:lower()] and #out < cap then
			seen[name:lower()] = true
			table.insert(out, name)
		end
	end
	table.sort(out, function(a, b) return a:lower() < b:lower() end)
	return out
end

function X.CopyGuide()
	local c = char()
	local rxp = G("RXPCData")
	if not (c and type(rxp) == "table") then return end
	local name = text(rxp.currentGuideName, 80)
	if name then
		c.guide, c.guideAt = { g = text(rxp.currentGuideGroup, 80), n = name, s = num(rxp.currentStep) }, now()
	end
end

function X.CopyFlights()
	local c = char()
	if not c then return end
	local rxp, dj = G("RXPCData"), G("ForeverDungeonJournalCharacterDB")
	local list, how = names(type(rxp) == "table" and rxp.flightPaths, X.FLIGHT_CAP), "RXPGuides"
	local theirs = names(type(dj) == "table" and dj.flightPoints, X.FLIGHT_CAP)
	-- the longer list: each addon learns a flight point when you meet its master with the addon running
	if #theirs > #list then list, how = theirs, "ForeverDungeonJournal" end
	if #list == 0 then return end
	c.flights, c.flightsAt = list, now()
	api("flights", how)
end

function X.CopyFlightTimes()
	local db, dj = G("WowGoldDB"), G("ForeverDungeonJournalDB")
	local times = type(dj) == "table" and dj.flightTimes
	if type(db) ~= "table" or type(times) ~= "table" then return end
	local out, n = {}, 0
	for route, seconds in pairs(times) do
		if n >= X.FLIGHT_TIME_CAP then break end
		if type(route) == "string" and route:find(">", 1, true) and num(seconds) and seconds > 0 then
			out[route:sub(1, 160)] = math.floor(seconds + 0.5)
			n = n + 1
		end
	end
	if n > 0 then db.flightTimes, db.flightTimesAt = out, now() end
end

function X.CopyAddons()
	WG.Try("extras:guide", X.CopyGuide)
	WG.Try("extras:flights", X.CopyFlights)
	WG.Try("extras:flightTimes", X.CopyFlightTimes)
end

function X.ScanAll()
	WG.Try("extras:done", X.ScanDone)
	WG.Try("extras:where", X.ScanWhere)
	WG.Try("extras:stats", X.ScanStats)
	WG.Try("extras:lockouts", X.ScanLockouts)
	X.CopyAddons()
end

-- One reading of `what` READ_GAP seconds from now, however many changes arrive before it.
local pending = {}
local function soon(what, fn)
	if pending[what] then return end
	pending[what] = true
	WG.After(X.READ_GAP, "extras:" .. what, function() pending[what] = nil; fn() end)
end

-------------------------------------------------------------------------------- events
local frame = CreateFrame("Frame")
local handlers = {}
function handlers.PLAYER_LOGIN()
	-- after the login rush, and after the other addons have loaded their saved tables
	WG.After(10, "extras", X.ScanAll)
end
function handlers.PLAYER_LOGOUT() X.ScanAll() end
function handlers.ZONE_CHANGED_NEW_AREA() soon("where", X.ScanWhere) end
handlers.ZONE_CHANGED = handlers.ZONE_CHANGED_NEW_AREA
handlers.HEARTHSTONE_BOUND = handlers.ZONE_CHANGED_NEW_AREA
handlers.PLAYER_UPDATE_RESTING = handlers.ZONE_CHANGED_NEW_AREA
function handlers.PLAYER_EQUIPMENT_CHANGED() soon("stats", X.ScanStats) end
handlers.PLAYER_LEVEL_UP = handlers.PLAYER_EQUIPMENT_CHANGED
function handlers.QUEST_TURNED_IN() soon("done", X.ScanDone) end
function handlers.UPDATE_INSTANCE_INFO() soon("lockouts", X.ScanLockouts) end
function handlers.TAXIMAP_CLOSED() soon("flights", X.CopyAddons) end
-- the client announces /played when something asks for it (RestedXP does at login; you typing /played does)
function handlers.TIME_PLAYED_MSG(total, level)
	local c = char()
	if c and num(total) then c.played, c.playedAt = { t = total, l = num(level) }, now() end
end

frame:SetScript("OnEvent", function(_, event, ...)
	local h = handlers[event]
	if h then
		local ok, err = pcall(h, ...)
		if not ok then WG:ReportError(event, err) end
	end
end)
for event in pairs(handlers) do
	pcall(frame.RegisterEvent, frame, event)
end
