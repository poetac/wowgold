-- Goblin Ledger: your leveling pace, live. The toolkit's level-60 date is worked out after each sync from XP
-- samples; this file counts the XP of the session you are playing now, so /gl xp (and the leveling row's tooltip)
-- can say what an hour is paying right now, when the next level comes at that pace, how much rested XP is left,
-- and how many hours of play level 60 still is. On a level up, one or two chat lines say what is left to 60, what
-- the class trainer has waiting (from the trainer's last reading, Trainer.lua) and what joins your consumables kit
-- at the new level.
--
-- Read only, and no polling: it listens to the XP events the game sends anyway.
--
-- Two rates, because much of his logged-in time is away from the keyboard (Dec 18: about 3.5 hours of XP-earning
-- play in 5 days of logins):
--   logged in   XP gained / time since login. This is the toolkit's basis (XP per logged-in hour).
--   in play     XP gained / the time between XP gains, leaving out any gap over five minutes.

local ADDON, ns = ...
local WG = ns.WG
local fmt = WG.FormatMoney

local P = {}
WG.Pace = P
P.GAP = 300            -- seconds: a longer pause between two XP gains is time away, not play
P.MIN_PLAY = 300       -- seconds of play before a rate is said
P.CAP = 60

-- XP from level L to L+1 (Classic's table, unchanged in Forever: src/wowgold/xp.py, a test keeps the two equal)
P.TO_NEXT = {
	400, 900, 1400, 2100, 2800, 3600, 4500, 5400, 6500, 7600,
	8800, 10100, 11400, 12900, 14400, 16000, 17700, 19400, 21300, 23200,
	25200, 27300, 29400, 31700, 34000, 36400, 38900, 41400, 44300, 47400,
	50800, 54500, 58600, 62800, 67100, 71600, 76100, 80800, 85700, 90700,
	95800, 101000, 106300, 111800, 117500, 123200, 129100, 135100, 141200,
	147500, 153900, 160400, 167100, 173900, 180800, 187900, 195000, 202300,
	209800,
}

local function num(v) return type(v) == "number" and v == v and v or nil end
local function call(fn, ...)
	if type(fn) ~= "function" then return nil end
	local ok, a, b, c = pcall(fn, ...)
	if ok then return a, b, c end
	return nil
end
local function g(name) return rawget(_G, name) end

-- XP from `xp` into `level` to the start of `target`.
function P.Left(level, xp, target)
	target = math.min(target or P.CAP, P.CAP)
	if not level or level >= target then return 0 end
	local left = (P.TO_NEXT[level] or 0) - (xp or 0)
	for l = level + 1, target - 1 do left = left + (P.TO_NEXT[l] or 0) end
	return math.max(0, left)
end

-- 12400 -> "12.4k", 2130000 -> "2.13M"
function P.Short(n)
	n = n or 0
	if n >= 1000000 then return string.format("%.2fM", n / 1000000) end
	if n >= 10000 then return string.format("%.0fk", n / 1000) end
	if n >= 1000 then return string.format("%.1fk", n / 1000) end
	return tostring(math.floor(n + 0.5))
end

-- 4980 s -> "1 h 23 min", 1500 s -> "25 min", 400000 s -> "111 h"
function P.Span(seconds)
	local m = math.floor((seconds or 0) / 60 + 0.5)
	if m < 60 then return m .. " min" end
	if m >= 600 then return math.floor(m / 60 + 0.5) .. " h" end
	return string.format("%d h %02d min", math.floor(m / 60), m % 60)
end

local function read()
	local xp = num(call(g("UnitXP"), "player"))
	if not xp then return nil end
	return { xp = xp, max = num(call(g("UnitXPMax"), "player")), lvl = num(call(g("UnitLevel"), "player")),
		rested = num(call(g("GetXPExhaustion"))) }
end

-- Start (or restart) the session's count from where the character stands now.
function P.Start()
	local r = read()
	if not r then return end
	P.s = { t0 = time(), gained = 0, play = 0, lastT = time(), xp = r.xp, max = r.max, lvl = r.lvl, gains = 0 }
end

-- An XP event: add what was gained since the last one, and the time it took when that was play.
function P.OnXP(level)
	local r = read()
	if not r then return end
	if level and r.lvl and level > r.lvl then r.lvl = level end   -- PLAYER_LEVEL_UP can come before the unit's level moves
	local s = P.s
	if not s then P.Start(); return end
	local gain = 0
	if r.lvl and s.lvl and r.lvl > s.lvl then
		gain = math.max(0, (s.max or P.TO_NEXT[s.lvl] or 0) - (s.xp or 0))
		for l = s.lvl + 1, r.lvl - 1 do gain = gain + (P.TO_NEXT[l] or 0) end
		-- at the level-up event the bar may still read the old level's XP: it starts again from 0 then
		if r.max and s.max and r.max == s.max and r.xp >= (s.xp or 0) then r.xp = 0; r.max = P.TO_NEXT[r.lvl] end
		gain = gain + r.xp
	elseif r.lvl == s.lvl and r.max and s.max and r.max ~= s.max and r.xp < (s.xp or 0) and s.lvl < P.CAP then
		-- the bar already shows the next level before the level itself moved: count the level up now, so the
		-- level-up event that follows adds nothing
		gain = math.max(0, s.max - (s.xp or 0)) + r.xp
		r.lvl = s.lvl + 1
	elseif r.lvl == s.lvl then
		gain = r.xp - (s.xp or 0)
	end
	local t = time()
	if gain > 0 then
		local gap = t - (s.lastT or t)
		if gap <= P.GAP then s.play = s.play + math.max(0, gap) end
		s.gained, s.gains, s.lastT = s.gained + gain, s.gains + 1, t
	end
	s.xp, s.max, s.lvl = r.xp, r.max or s.max, r.lvl or s.lvl
end

-- The session so far: { gained, seconds (logged in), play, hour (XP an hour logged in), playHour, level, xp, max,
-- rested, toNext, toCap, target }.
function P.Now()
	local r = read()
	if not r or not r.lvl then return nil end
	local s = P.s or { t0 = time(), gained = 0, play = 0 }
	local QL = WG.QuestLog
	local lv = QL and QL.Leveling and QL.Leveling() or nil
	local target = (lv and lv.target) or P.CAP
	local out = { gained = s.gained, seconds = math.max(0, time() - s.t0), play = s.play, level = r.lvl, xp = r.xp,
		max = r.max or P.TO_NEXT[r.lvl], rested = r.rested, target = target, goal = lv }
	if out.seconds >= P.MIN_PLAY and s.gained > 0 then out.hour = s.gained / out.seconds * 3600 end
	if s.play >= P.MIN_PLAY and s.gained > 0 then out.playHour = s.gained / s.play * 3600 end
	out.toNext = out.max and math.max(0, out.max - r.xp) or nil
	out.toCap = P.Left(r.lvl, r.xp, target)
	return out
end

-- What /gl xp prints (and, from the second line, what the leveling row's tooltip adds).
function P.ChatLines()
	local v = P.Now()
	if not v then return { "No XP reading yet." } end
	if v.level >= v.target then return { string.format("Level %d: nothing left to level.", v.level) } end
	local out = {}
	local head = string.format("Level %d, %s of %s (%d%%): %s to %d.", v.level, P.Short(v.xp), P.Short(v.max or 0),
		(v.max and v.max > 0) and math.floor(v.xp / v.max * 100) or 0, P.Short(v.toNext or 0), v.level + 1)
	if v.rested and v.rested > 0 then
		head = head .. string.format(" Rested %s: kills pay double until it is spent (quests don't use it).", P.Short(v.rested))
	else
		head = head .. " No rested XP."
	end
	table.insert(out, head)
	if v.gained > 0 and v.hour then
		local s = string.format("This session: +%s XP in %s, %s an hour logged in", P.Short(v.gained), P.Span(v.seconds),
			P.Short(v.hour))
		if v.playHour and v.playHour > v.hour * 1.15 then s = s .. string.format(" (%s an hour in play)", P.Short(v.playHour)) end
		s = s .. string.format(". Level %d in about %s at that.", v.level + 1, P.Span((v.toNext or 0) / v.hour * 3600))
		table.insert(out, s)
	elseif v.gained > 0 then
		table.insert(out, string.format("This session: +%s XP so far (a rate after five minutes).", P.Short(v.gained)))
	else
		table.insert(out, "This session: no XP yet.")
	end
	local lv = v.goal
	local s = string.format("To %d: %s XP", v.target, P.Short(v.toCap))
	local rates = {}
	if v.hour then table.insert(rates, string.format("%s at this session's pace", P.Span(v.toCap / v.hour * 3600))) end
	if lv and lv.xph and lv.xph > 0 then
		table.insert(rates, string.format("%s at %s an hour (%s)", P.Span(v.toCap / lv.xph * 3600), P.Short(lv.xph),
			lv.own and "your measured rate" or "a guide's rate"))
	end
	if #rates > 0 then s = s .. ", " .. table.concat(rates, ", ") end
	s = s .. "."
	local rate = v.hour or (lv and lv.xph)
	if lv and lv.byLabel and lv.left and lv.left > 0 and rate and rate > 0 then
		s = s .. string.format(" %s is %d day%s away: %.1f hours a day.", lv.byLabel, math.floor(lv.left), lv.left == 1 and "" or "s",
			v.toCap / rate / lv.left)
	end
	table.insert(out, s)
	return out
end

-- The leveling row's tooltip: the session line, once there is one.
function P.DetailLines()
	local v = P.Now()
	if not v or v.gained <= 0 or not v.hour or v.level >= v.target then return {} end
	local lines = P.ChatLines()
	return { lines[2] }
end

-- What joins the consumables kit at `level` (lines that start there): { {n, q}, ... }.
function P.KitNews(level)
	local out = {}
	local C = WG.Consumables
	if not (C and C.Kits and level) then return out end
	local had = {}
	for _, k in ipairs(C.Kits(level - 1)) do
		for _, e in ipairs(k.lines) do had[e.line.i] = true end
	end
	for _, k in ipairs(C.Kits(level)) do
		for _, e in ipairs(k.lines) do
			local l = e.line
			if not had[l.i] and not l.o then
				had[l.i] = true
				table.insert(out, { n = l.n or ("item " .. tostring(l.i)), q = l.q })
			end
		end
	end
	return out
end

-- The lines a level up prints.
function P.LevelUpLines(level)
	local out = {}
	local QL = WG.QuestLog
	local lv = QL and QL.Leveling and QL.Leveling() or nil
	local target = (lv and lv.target) or P.CAP
	if not level or level < 2 then return out end
	if level >= target then
		table.insert(out, string.format("Level %d. That is the goal%s.", level,
			(lv and lv.byLabel) and (", before the raid week of " .. lv.byLabel) or ""))
	else
		local left = P.Left(level, 0, target)
		local s = string.format("Level %d. %d to go to %d, %s XP", level, target - level, target, P.Short(left))
		local rate = (P.Now() or {}).hour or (lv and lv.xph)
		if rate and rate > 0 then s = s .. string.format(", about %s of play", P.Span(left / rate * 3600)) end
		s = s .. "."
		if lv and lv.byLabel and lv.left and lv.left > 0 and rate and rate > 0 then
			s = s .. string.format(" %s needs %.1f hours a day.", lv.byLabel, left / rate / lv.left)
		end
		table.insert(out, s)
	end
	local parts = {}
	local due = WG.Trainer and WG.Trainer.Due and WG.Trainer.Due(level)
	if due and due.n > 0 then
		local have = num(call(g("GetMoney"))) or 0
		table.insert(parts, string.format("training: %d spell%s waiting, %s (you have %s)", due.n, due.n == 1 and "" or "s",
			fmt(due.cost), fmt(have)))
	elseif not due and level % 2 == 0 then
		table.insert(parts, "training: open your class trainer once and I'll keep the bill to 60")
	end
	local news = {}
	for _, k in ipairs(P.KitNews(level)) do
		table.insert(news, k.n .. (k.q and (" x" .. k.q) or ""))
		if #news >= 4 then break end
	end
	if #news > 0 then table.insert(parts, "new in your kit: " .. table.concat(news, ", ")) end
	if #parts > 0 then
		local s = table.concat(parts, "; ")
		table.insert(out, s:sub(1, 1):upper() .. s:sub(2) .. ".")
	end
	return out
end

-------------------------------------------------------------------------------- events
local frame = CreateFrame("Frame")
local handlers = {}
function handlers.PLAYER_LOGIN() P.Start() end
function handlers.PLAYER_XP_UPDATE(unit) if unit == nil or unit == "player" then P.OnXP() end end
function handlers.PLAYER_LEVEL_UP(level)
	level = num(level)
	P.OnXP(level)
	if not (WG.UI and WG.UI().nudges) then return end
	-- a moment later, after the game's own level-up lines (and the talent and bag scans)
	WG.After(2, "levelup", function()
		for _, l in ipairs(P.LevelUpLines(level)) do WG:Print(l) end
	end)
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
