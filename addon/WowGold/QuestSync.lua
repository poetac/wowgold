-- Goblin Ledger: the quests you are carrying. The game's own quest log (not the ledger window, which QuestLog.lua
-- draws), written into your character's record so a route can start from what is really in your log: each quest's
-- id, title, level, zone header, objective progress and whether it is ready to turn in.
--
-- Read only: every call here asks the client a question about the log. Nothing is accepted, abandoned, tracked,
-- shared, selected or turned in, and no header is opened or closed (quests under a folded header are still listed
-- by the client, so nothing needs opening). The game's own C_QuestLog is the source: no addon he has keeps the log
-- in its saved file (RestedXP keeps its guide steps, Dungeon Journal the dungeon quests already done).
--
-- One reading is small and bounded (the log holds at most a few dozen quests, each with a handful of objectives),
-- and the log's events arrive in bursts (every kill that counts fires one), so a change only marks the log as
-- changed and one reading follows a few seconds later: never more than one reading in READ_GAP seconds.
--
-- Saved on the character (docs/ADDON.md "Quest log"):
--   questlog {n = quests in the log, max = the most it holds,
--             q = {{i = quest id, t = title, l = level, z = zone header, k = tag ("Dungeon", "Elite", "Raid"),
--                   g = suggested group size, f = frequency (1 daily, 2 weekly), c = 1 ready to turn in,
--                   x = 1 failed, o = {{t = objective text, h = have, r = required, d = 1 done}}}}},
--   questlogAt
--   sheetApi.questlog: which client call answered, or "missing"

local ADDON, ns = ...
local WG = ns.WG

local Q = {}
WG.QuestSync = Q
Q.READ_GAP = 5          -- seconds between a change and the reading that follows it
Q.ENTRY_CAP = 120       -- log lines looked at (headers included)
Q.QUEST_CAP = 60        -- quests kept
Q.OBJECTIVE_CAP = 12    -- objectives kept for one quest
Q.TEXT_CAP = 120

local function now() return time() end
local function call(fn, ...)
	if type(fn) ~= "function" then return nil end
	local ok, a, b, c = pcall(fn, ...)
	if ok then return a, b, c end
	return nil
end
local function num(v) return type(v) == "number" and v or nil end
local function text(v, cap) return type(v) == "string" and v ~= "" and v:sub(1, cap or Q.TEXT_CAP) or nil end
local function api(how)
	local c = WG.Char and WG.Char()
	if not c then return end
	c.sheetApi = type(c.sheetApi) == "table" and c.sheetApi or {}
	c.sheetApi.questlog = how
end

local function objectives(QL, id)
	local list = call(QL.GetQuestObjectives, id)
	if type(list) ~= "table" then return nil end
	local out = {}
	for i = 1, math.min(#list, Q.OBJECTIVE_CAP) do
		local o = list[i]
		if type(o) == "table" then
			local row = { t = text(o.text), d = o.finished and 1 or nil }
			-- a counted objective ("Blackrock Slayer slain: 3/15"); a yes-or-no one says 0 of 1 and only d matters
			if num(o.numRequired) and o.numRequired > 1 then row.h, row.r = num(o.numFulfilled) or 0, o.numRequired end
			if row.t or row.d or row.r then table.insert(out, row) end
		end
	end
	return #out > 0 and out or nil
end

-- One quest line of the log as a saved row, or nil for a line that is not a quest he carries.
local function questRow(QL, info, zone)
	local id = num(info.questID)
	if not id or id <= 0 or info.isHidden or info.isTask or info.isBounty or info.isInternalOnly then return nil end
	local row = { i = id, t = text(info.title), l = num(info.level), z = zone }
	if num(info.suggestedGroup) and info.suggestedGroup > 1 then row.g = info.suggestedGroup end
	if num(info.frequency) and info.frequency > 0 then row.f = info.frequency end
	local tag = call(QL.GetQuestTagInfo, id)
	if type(tag) == "table" then row.k = text(tag.tagName, 30) end
	if call(QL.IsFailed, id) then
		row.x = 1
	elseif call(QL.IsComplete, id) or call(QL.ReadyForTurnIn, id) then
		row.c = 1
	end
	row.o = objectives(QL, id)
	return row
end

function Q.Scan()
	Q.pending, Q.dirty = nil, nil
	local c = WG.Char and WG.Char()
	if not c then return end
	local QL = rawget(_G, "C_QuestLog")
	if not (type(QL) == "table" and QL.GetNumQuestLogEntries and QL.GetInfo) then
		api((rawget(_G, "GetNumQuestLogEntries") and "GetQuestLogTitle only") or "missing")
		return
	end
	local entries, count = call(QL.GetNumQuestLogEntries)
	entries = num(entries) or 0
	-- an empty log before the client has said the log is loaded is a log not read yet: keep the last reading
	if entries == 0 and not Q.loaded then return end
	local quests, zone = {}, nil
	for index = 1, math.min(entries, Q.ENTRY_CAP) do
		local info = call(QL.GetInfo, index)
		if type(info) == "table" then
			if info.isHeader then
				zone = text(info.title, 60)
			elseif #quests < Q.QUEST_CAP then
				local row = questRow(QL, info, zone)
				if row then table.insert(quests, row) end
			end
		end
	end
	c.questlog = { n = num(count) or #quests, max = num(call(QL.GetMaxNumQuestsCanAccept)), q = quests }
	c.questlogAt = now()
	api("C_QuestLog.GetInfo")
end

-- The log changed: one reading READ_GAP seconds from now, however many changes arrive before it.
function Q.Changed()
	Q.dirty = true
	if Q.pending then return end
	Q.pending = true
	WG.After(Q.READ_GAP, "questlog", Q.Scan)
end

-------------------------------------------------------------------------------- events
local frame = CreateFrame("Frame")
local handlers = {}
function handlers.PLAYER_LOGIN() Q.Changed() end
-- the client's word that the log is loaded (and every change to it after that)
function handlers.QUEST_LOG_UPDATE() Q.loaded = true; Q.Changed() end
handlers.QUEST_ACCEPTED = Q.Changed
handlers.QUEST_REMOVED = Q.Changed
handlers.QUEST_TURNED_IN = Q.Changed
handlers.QUEST_WATCH_UPDATE = Q.Changed
function handlers.UNIT_QUEST_LOG_CHANGED(unit) if unit == nil or unit == "player" then Q.Changed() end end
-- the game saves addon data at logout: a change still waiting for its reading is read now (one bounded reading)
function handlers.PLAYER_LOGOUT() if Q.dirty then Q.Scan() end end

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
