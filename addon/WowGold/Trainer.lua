-- Goblin Ledger: the trainer's bill. When you open a trainer's window the addon reads the list the window already
-- shows (each spell or recipe, its rank, the level it needs, what it costs, and whether you can learn it now) and
-- keeps it on your character, so the next sync tells the toolkit what training really costs from here to 60
-- instead of a guide's estimate (Dec 18: "class training 48-60 ~60g, ESTIMATE 40-110g"). One chat line a visit says
-- what you can learn now, what it costs against your gold, and what the levels ahead will cost. /gl train prints
-- the bill level by level from the last reading.
--
-- Read only (rule 3): nothing is learned, bought or clicked, and the window's filters are left as you set them.
-- With "Unavailable" unticked in the trainer's filter the window lists only what you can learn now, and the line
-- says so.
--
-- Saved on the character (docs/ADDON.md "The trainer's bill"):
--   trainers  {[npc name] = {at, npc, ts = true for a profession trainer, line = its skill line, lvl = your level
--              then, un = false when the Unavailable filter was off, api = which call answered,
--              s = {{n = name, r = rank text, lv = level needed, c = copper, s = "a" available | "u" unavailable |
--                    "d" already known, x = true when it hangs on an ability you don't have (a talent's later
--                    rank)}, ...}}}
-- The eight newest trainers are kept, 250 lines each.

local ADDON, ns = ...
local WG = ns.WG
local fmt = WG.FormatMoney

local T = {}
WG.Trainer = T
T.KEEP = 8             -- trainers kept on a character
T.CAP = 250            -- lines kept of one trainer
T.CLASS_MIN = 8        -- a trainer with at least this many lines that is not a profession's is the class trainer
T.DELAY = 0.4          -- seconds after the window's last update before it is read (the list arrives in pieces)

local STATUS = { available = "a", unavailable = "u", used = "d" }

local function now() return time() end
local function num(v) return type(v) == "number" and v == v and v or nil end
local function call(fn, ...)
	if type(fn) ~= "function" then return nil end
	local ok, a, b, c, d = pcall(fn, ...)
	if ok then return a, b, c, d end
	return nil
end
local function g(name) return rawget(_G, name) end

-- Whether the player's spellbook has a spell of this name (GetSpellInfo by name answers only for known spells).
local function knows(name)
	if type(name) ~= "string" or name == "" then return false end
	local CS = g("C_Spell")
	if type(CS) == "table" and type(CS.GetSpellInfo) == "function" then
		local ok, info = pcall(CS.GetSpellInfo, name)
		if ok and info ~= nil then return true end
	end
	local known = call(g("GetSpellInfo"), name)
	return known ~= nil
end

-- One line of the window: Classic answers (name, rank text, kind, expanded), later clients (name, kind, texture,
-- level). The kind is the string that is one of available / unavailable / used / header; another string is the
-- rank; a number is the level.
function T.ReadService(i)
	local a, b, c, d = call(g("GetTrainerServiceInfo"), i)
	if type(a) ~= "string" or a == "" then return nil end
	local kind, rank, lvl
	local rest = { b, c, d }
	for k = 1, 3 do   -- not ipairs: a line without a rank has a nil in the middle
		local v = rest[k]
		if type(v) == "string" then
			if STATUS[v] or v == "header" then kind = kind or v
			elseif v ~= "" and not v:find("[\\/]") then rank = rank or v end   -- a texture path is not a rank
		elseif type(v) == "number" then
			lvl = lvl or v
		end
	end
	if not kind or kind == "header" then return nil end
	local row = { n = a:sub(1, 60), s = STATUS[kind] }
	if rank then row.r = rank:sub(1, 30) end
	local need = num(call(g("GetTrainerServiceLevelReq"), i)) or lvl
	if need and need > 0 then row.lv = need end
	local cost = num(call(g("GetTrainerServiceCost"), i))
	row.c = (cost and cost > 0) and math.floor(cost + 0.5) or 0
	-- an ability it hangs on that you don't have: a talent's later rank when you never took the talent
	if row.s == "u" then
		local nReq = num(call(g("GetTrainerServiceNumAbilityReq"), i)) or 0
		for r = 1, math.min(nReq, 4) do
			local ability, has = call(g("GetTrainerServiceAbilityReq"), i, r)
			if type(ability) == "string" and not has then row.need = ability:sub(1, 60) end
		end
	end
	return row
end

-- A missing ability only blocks the bill when nothing in the window teaches it: rank 3 waiting on rank 2 is two
-- purchases, rank 2 of a talent you never took is none. A line is fine when another line of the window, at its
-- level or below, teaches the ability it misses and is itself not blocked.
local function markLocked(list)
	local changed = true
	while changed do
		changed = false
		for _, s in ipairs(list) do
			if s.need and not s.ok then
				for _, o in ipairs(list) do
					if o ~= s and o.n == s.need and o.s ~= "d" and (o.lv or 0) <= (s.lv or 0) and (not o.need or o.ok) then
						s.ok = true; changed = true
						break
					end
				end
			end
		end
	end
	for _, s in ipairs(list) do
		if s.need and not s.ok and not knows(s.need) then s.x = true end
		s.need, s.ok = nil, nil
	end
end

-- Read the open window into the character's record. Returns the reading, or nil when the window has nothing.
function T.Scan()
	local c = WG.Char and WG.Char()
	if not c then return nil end
	local n = num(call(g("GetNumTrainerServices"))) or 0
	if n <= 0 then return nil end
	local list = {}
	for i = 1, math.min(n, 600) do
		local row = T.ReadService(i)
		if row and #list < T.CAP then table.insert(list, row) end
	end
	if #list == 0 then return nil end
	markLocked(list)
	local npc = call(g("UnitName"), "npc")
	-- a name the client won't let an addon read (a secret string, 0.9.1) is no name
	if WG.IsSecret and WG.IsSecret(npc) then npc = nil end
	if type(npc) ~= "string" or npc == "" then npc = "trainer" end
	local ts = call(g("IsTradeskillTrainer")) and true or nil
	local line = ts and call(g("GetTrainerServiceSkillLine"), 1) or nil
	local un
	local filter = g("GetTrainerServiceTypeFilter")
	if type(filter) == "function" then
		local ok, v = pcall(filter, "unavailable")
		if ok then un = (v and v ~= 0) and true or false end
	end
	local reading = { at = now(), npc = npc:sub(1, 60), ts = ts, line = type(line) == "string" and line:sub(1, 40) or nil,
		lvl = num(call(g("UnitLevel"), "player")), un = un, s = list,
		api = g("GetTrainerServiceLevelReq") and "classic" or "info" }
	if type(c.trainers) ~= "table" then c.trainers = {} end
	c.trainers[reading.npc] = reading
	-- keep the newest few
	local names = {}
	for name, r in pairs(c.trainers) do
		if type(r) ~= "table" then c.trainers[name] = nil else table.insert(names, name) end
	end
	table.sort(names, function(x, y) return (num(c.trainers[x].at) or 0) > (num(c.trainers[y].at) or 0) end)
	for i = T.KEEP + 1, #names do c.trainers[names[i]] = nil end
	return reading
end

-- The class trainer's last reading: the newest trainer that is not a profession's and has a real list (a riding or
-- weapon trainer has a line or two).
function T.ClassReading(c)
	c = c or (WG.Char and WG.Char())
	local best
	for _, r in pairs((c and type(c.trainers) == "table" and c.trainers) or {}) do
		if type(r) == "table" and not r.ts and type(r.s) == "table" and #r.s >= T.CLASS_MIN then
			if not best or (num(r.at) or 0) > (num(best.at) or 0) then best = r end
		end
	end
	return best
end

-- What a reading asks for: { now = {n, cost}, due = {n, cost} (unavailable lines your level has since reached),
-- ahead = {n, cost} (to `target`), levels = { {lv, n, cost}, ... } in order, locked = n, wait = {n, cost} (a
-- profession trainer's recipes you can't learn yet) }.
function T.Bill(reading, level, target)
	local out = { now = { n = 0, cost = 0 }, due = { n = 0, cost = 0 }, ahead = { n = 0, cost = 0 }, levels = {}, locked = 0,
		wait = { n = 0, cost = 0 } }
	if type(reading) ~= "table" or type(reading.s) ~= "table" then return out end
	level = level or num(call(g("UnitLevel"), "player")) or num(reading.lvl) or 0
	target = target or 60
	local by = {}
	local function add(slot, cost) slot.n = slot.n + 1; slot.cost = slot.cost + cost end
	for _, s in ipairs(reading.s) do
		if type(s) == "table" and s.s ~= "d" then
			local cost, lv = num(s.c) or 0, num(s.lv) or 0
			if s.x then
				out.locked = out.locked + 1
			elseif s.s == "a" then
				add(out.now, cost)
			elseif reading.ts then
				add(out.wait, cost)   -- a profession's recipe waits on skill, not on your level
			elseif lv <= level then
				add(out.due, cost)   -- your level has reached it since the reading (or it waits on an earlier rank)
			elseif lv <= target then
				add(out.ahead, cost)
				local row = by[lv]
				if not row then row = { lv = lv, n = 0, cost = 0 }; by[lv] = row; table.insert(out.levels, row) end
				add(row, cost)
			end
		end
	end
	table.sort(out.levels, function(a, b) return a.lv < b.lv end)
	return out
end

-- What training is waiting at your level, from the class trainer's last reading: n and cost, or nil with no reading.
function T.Due(level)
	local r = T.ClassReading()
	if not r then return nil end
	local b = T.Bill(r, level)
	return { n = b.now.n + b.due.n, cost = b.now.cost + b.due.cost, at = r.at, npc = r.npc }
end

local function plural(n, word) return n .. " " .. word .. (n == 1 and "" or "s") end

-- The line a visit prints: "Aelthalyste: 3 to learn now for 4g 20s (you have 10g 3s). Levels 49-60: 31 more, 58g."
function T.VisitLine(reading)
	local b = T.Bill(reading)
	local have = num(call(g("GetMoney"))) or 0
	local nowN, nowCost = b.now.n + b.due.n, b.now.cost + b.due.cost
	local parts = {}
	if nowN > 0 then
		local s = string.format("%s to learn now for %s", plural(nowN, reading.ts and "recipe" or "spell"), fmt(nowCost))
		if nowCost > have then
			s = s .. string.format(" (you have %s: %s short)", fmt(have), fmt(nowCost - have))
		else
			s = s .. string.format(" (you have %s)", fmt(have))
		end
		table.insert(parts, s)
	else
		table.insert(parts, "nothing to learn now")
	end
	if b.ahead.n > 0 then
		local first, last = b.levels[1].lv, b.levels[#b.levels].lv
		table.insert(parts, string.format("Level%s: %d more, %s", first == last and (" " .. first) or ("s " .. first .. "-" .. last),
			b.ahead.n, fmt(b.ahead.cost)))
	elseif b.wait.n > 0 then
		table.insert(parts, string.format("%d more wait on skill, %s", b.wait.n, fmt(b.wait.cost)))
	elseif reading.un == false then
		table.insert(parts, "Tick Unavailable in the window's filter and I'll read the levels ahead too")
	end
	local tail = (not reading.ts and #reading.s >= T.CLASS_MIN and b.ahead.n > 0) and " /gl train lists it by level." or ""
	return reading.npc .. ": " .. table.concat(parts, ". ") .. "." .. tail
end

-- What /gl train prints: the class trainer's bill by level, then one line for each profession trainer seen.
function T.ChatLines()
	local c = WG.Char and WG.Char()
	local out = {}
	local level = num(call(g("UnitLevel"), "player")) or (c and num(c.level)) or 0
	local r = T.ClassReading(c)
	if r then
		local b = T.Bill(r, level)
		local due = b.now.n + b.due.n
		table.insert(out, string.format("Training (%s's list, read %s at level %s): %s now%s; %s",
			tostring(r.npc), date("%b %d", num(r.at) or 0), tostring(r.lvl or "?"),
			due > 0 and (plural(due, "spell") .. " for " .. fmt(b.now.cost + b.due.cost)) or "nothing",
			b.locked > 0 and string.format(" (%d left out: later ranks of talents you don't have)", b.locked) or "",
			b.ahead.n > 0 and (plural(b.ahead.n, "more spell") .. " to level 60, " .. fmt(b.ahead.cost) .. ".")
				or (r.un == false and "the levels ahead weren't listed (tick Unavailable in the trainer's filter)."
					or "nothing more to level 60.")))
		local row = {}
		for _, l in ipairs(b.levels) do
			table.insert(row, string.format("%d: %s", l.lv, fmt(l.cost)))
			if #row == 6 then table.insert(out, "  " .. table.concat(row, " · ")); row = {} end
		end
		if #row > 0 then table.insert(out, "  " .. table.concat(row, " · ")) end
	else
		table.insert(out, "No class trainer read yet on this character: open your class trainer's window once and the "
			.. "bill to level 60 is kept (leave Unavailable ticked in its filter).")
	end
	local names = {}
	for name, t in pairs((c and type(c.trainers) == "table" and c.trainers) or {}) do
		if type(t) == "table" and t.ts and type(t.s) == "table" then table.insert(names, name) end
	end
	table.sort(names)
	for _, name in ipairs(names) do
		local t = c.trainers[name]
		local b = T.Bill(t, level, 99)
		table.insert(out, string.format("  %s (%s, %s): %s to learn now, %s; %d waiting on skill, %s.",
			name, tostring(t.line or "profession"), date("%b %d", num(t.at) or 0), plural(b.now.n, "recipe"),
			fmt(b.now.cost), b.wait.n, fmt(b.wait.cost)))
	end
	return out
end

-------------------------------------------------------------------------------- events
local frame = CreateFrame("Frame")
local handlers = {}
local function read()
	T.pending = nil
	if not T.open then return end
	local reading = T.Scan()
	if reading and not T.said then
		T.said = true
		WG:Print(T.VisitLine(reading))
	end
end
local function queue()
	if T.pending then return end
	T.pending = true
	WG.After(T.DELAY, "trainer", read)
end
function handlers.TRAINER_SHOW() T.open, T.said = true, nil; queue() end
function handlers.TRAINER_UPDATE() if T.open then queue() end end
function handlers.TRAINER_CLOSED() T.open = nil end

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
