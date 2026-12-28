-- Goblin Ledger: PvP kills. The client's own kill counters (honorable kills today, yesterday and in all, the highest
-- rank you ever held), your PvP rank and its progress, your Honor Points, a day-by-day count, and a short log of
-- the players you landed the killing blow on (their class and race, where, when: never their name).
--
-- Read only (rule 3): every call asks the client a question (GetPVPSessionStats, GetPVPYesterdayStats,
-- GetPVPLifetimeStats, Forever's PvP rank, which is a renown track, and the Honor currency) or reads an event's
-- payload (PARTY_KILL: who killed whom, as two GUIDs). Nothing is requested from the server, nothing is clicked.
--
-- Bounded: one reading a few seconds after login, one READ_GAP seconds after a kill or a rank change however many
-- arrive, one at logout. The day list keeps DAY_CAP days, the kill log the last KILL_CAP killing blows.
--
-- Saved on the character (docs/ADDON.md "PvP kills"):
--   pvp {hk = honorable kills in all, top = highest rank ever held, today = {hk, dk}, yday = {hk, dk} (the client's
--        "today" and "yesterday", dk = dishonorable kills), rank = PvP rank now, pts = rank points, next = points
--        the next rank needs, honor = Honor Points, season = PvP season,
--        days = {["y-m-d"] = {hk = honorable kills, kb = your killing blows on players}},
--        kills = {{t = unix time, c = class, r = race, z = zone, bg = 1 in a battleground}}}, pvpAt
--   sheetApi.pvp: which client call answered, or "missing"
-- `/gl pvp` prints it in two lines.

local ADDON, ns = ...
local WG = ns.WG

local P = {}
WG.Pvp = P
P.READ_GAP = 5
P.DAY_CAP = 120
P.KILL_CAP = 300
P.RANK_FACTION = 2800    -- Forever's PvP rank is this renown track (Blizzard_UIPanels_Game/Camelot/PVPRankFrame.lua)
P.HONOR = 1792           -- Honor Points (his synced currency list, Dec 28)

local function now() return time() end
local function call(fn, ...)
	if type(fn) ~= "function" then return nil end
	local ok, a, b, c, d, e, f = pcall(fn, ...)
	if ok then return a, b, c, d, e, f end
	return nil
end
local function G(name) return rawget(_G, name) end
local function num(v) return (type(v) == "number" and v == v) and v or nil end
local function text(v, cap) return type(v) == "string" and v ~= "" and v:sub(1, cap or 40) or nil end
local function char() return WG.Char and WG.Char() end
local function api(how)
	local c = char()
	if not c then return end
	c.sheetApi = type(c.sheetApi) == "table" and c.sheetApi or {}
	c.sheetApi.pvp = how
end
local function day(t, back) return date("%Y-%m-%d", (t or now()) - (back or 0) * 86400) end

local function record(c)
	c.pvp = type(c.pvp) == "table" and c.pvp or {}
	local p = c.pvp
	p.days = type(p.days) == "table" and p.days or {}
	p.kills = type(p.kills) == "table" and p.kills or {}
	return p
end

local function trimDays(days)
	local keys = {}
	for k in pairs(days) do keys[#keys + 1] = k end
	if #keys <= P.DAY_CAP then return end
	table.sort(keys)
	for i = 1, #keys - P.DAY_CAP do days[keys[i]] = nil end
end

-- a day's count never goes down: the client's "today" can reset before the calendar does
local function dayHK(p, key, hk)
	if not num(hk) then return end
	local d = p.days[key] or {}
	d.hk = math.max(d.hk or 0, hk)
	p.days[key] = d
end

-------------------------------------------------------------------------------- the reading
function P.Scan()
	local c = char()
	if not c then return end
	local hk, dk = call(G("GetPVPSessionStats"))
	local yhk, ydk = call(G("GetPVPYesterdayStats"))
	local life, top = call(G("GetPVPLifetimeStats"))
	if not (num(hk) or num(life)) then api("missing"); return end
	local p = record(c)
	p.hk, p.top = num(life), num(top)
	p.today = { hk = num(hk), dk = num(dk) }
	p.yday = { hk = num(yhk), dk = num(ydk) }
	local MF = G("C_MajorFactions")
	local r = MF and call(MF.GetMajorFactionProgressionInfo, P.RANK_FACTION)
	if type(r) == "table" then
		p.rank, p.pts, p.next = num(r.renownLevel), num(r.renownReputationEarned), num(r.renownLevelThreshold)
	end
	local CI = G("C_CurrencyInfo")
	local h = CI and call(CI.GetCurrencyInfo, P.HONOR)
	if type(h) == "table" then p.honor = num(h.quantity) end
	p.season = num(call(G("GetCurrentArenaSeason")))
	local t = now()
	dayHK(p, day(t), p.today.hk)
	dayHK(p, day(t, 1), p.yday.hk)
	trimDays(p.days)
	c.pvpAt = t
	api("GetPVPSessionStats")
end

-------------------------------------------------------------------------------- your killing blows
-- PARTY_KILL names the killer and the killed by GUID. Yours on a player is logged: class and race from the GUID
-- (GetPlayerInfoByGUID also answers the name; it is dropped here). In places where the client hides who is who
-- (a secret value), the comparison fails inside pcall and the kill is skipped.
function P.OnKill(attacker, target)
	local c = char()
	local me = call(G("UnitGUID"), "player")
	if not (c and me) then return end
	local ok, mine, player = pcall(function()
		return attacker == me, type(target) == "string" and target:find("^Player%-") ~= nil
	end)
	if not (ok and mine and player) then return end
	local _, class, race = call(G("GetPlayerInfoByGUID"), target)
	local _, kind = call(G("IsInInstance"))
	local p = record(c)
	local t = now()
	table.insert(p.kills, { t = t, c = text(class, 20), r = text(race, 30),
		z = text(call(G("GetRealZoneText")), 60), bg = (kind == "pvp" or kind == "arena") and 1 or nil })
	while #p.kills > P.KILL_CAP do table.remove(p.kills, 1) end
	local d = p.days[day(t)] or {}
	d.kb = (d.kb or 0) + 1
	p.days[day(t)] = d
	trimDays(p.days)
	c.pvpAt = t
end

-------------------------------------------------------------------------------- /gl pvp
local function ago(t)
	local m = math.max(0, math.floor((now() - t) / 60))
	if m < 60 then return m .. " min ago" end
	if m < 48 * 60 then return math.floor(m / 60) .. " h ago" end
	return math.floor(m / 1440) .. " days ago"
end

function P.ChatLines()
	local c = char()
	local p = c and c.pvp
	if type(p) ~= "table" or not (p.hk or p.today) then
		return { "PvP: no reading yet (the client gave no kill counts)." }
	end
	local today, yday = p.today or {}, p.yday or {}
	local d = (p.days or {})[day()] or {}
	local first = string.format("PvP: %d honorable kills today, %d yesterday, %d in all; your killing blows today: %d.",
		today.hk or 0, yday.hk or 0, p.hk or 0, d.kb or 0)
	local parts = {}
	if p.rank then
		parts[#parts + 1] = "rank " .. p.rank .. (p.next and p.next > 0 and string.format(" (%d/%d)", p.pts or 0, p.next) or "")
	end
	if p.honor then parts[#parts + 1] = p.honor .. " honor" end
	local last = p.kills and p.kills[#p.kills]
	if last then
		parts[#parts + 1] = "last: " .. table.concat({ last.r, last.c and last.c:sub(1, 1) .. last.c:sub(2):lower() }, " ")
			.. (last.z and (" in " .. last.z) or "") .. ", " .. ago(last.t)
	end
	local out = { first }
	if #parts > 0 then out[2] = table.concat(parts, "; ") .. "." end
	return out
end

-------------------------------------------------------------------------------- events
local pending = false
local function soon()
	if pending then return end
	pending = true
	WG.After(P.READ_GAP, "pvp", function() pending = false; P.Scan() end)
end

local frame = CreateFrame("Frame")
local handlers = {}
function handlers.PLAYER_LOGIN() WG.After(10, "pvp", P.Scan) end
function handlers.PLAYER_LOGOUT() P.Scan() end
function handlers.PLAYER_PVP_KILLS_CHANGED() soon() end
handlers.PLAYER_PVP_RANK_CHANGED = handlers.PLAYER_PVP_KILLS_CHANGED
function handlers.PARTY_KILL(attacker, target)
	P.OnKill(attacker, target)
	soon()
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
