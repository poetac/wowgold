-- Goblin Ledger: the ledger window (the Quest Log). Six pages behind tabs along the bottom, like the game's own windows:
--   Quests  today's plan: your next 10 minutes, what to sell, farming, wagers to place, holds, crafting, alerts
--   Wagers  each wager's chance, what it makes if right, the bad case, expected gold and trust, with Place / Skip
--   Flips   the merchant floor: AH listings under what a merchant pays, and bag items to vendor instead of posting
--   Bags    what all your characters hold (bags, bank, mail) and what it's worth
--   Arena   the Gurubashi Arena's best challengers, and Gladiators waiting to be hired (Hire / Pass)
--   Scout   scout report findings waiting for your decision (Accept / Ignore)
-- Hover a line for details, click it at the auction house to search it in Auctionator, shift-click to link the item.
-- Buttons only write your decision into WowGoldDB.decisions; the toolkit acts on it after the next sync.

local ADDON, ns = ...
local WG = ns.WG
local W = WG.W
local coins = W.Coins

local QL = { tab = "quests" }
WG.QuestLog = QL

local NAME = "GoblinLedgerQuestLog"
local TABS = { "quests", "wagers", "flips", "bags", "arena", "scout" }
local LABEL = { quests = "Quests", wagers = "Wagers", flips = "Flips", bags = "Bags", arena = "Arena", scout = "Scout" }
QL.TABS, QL.LABEL = TABS, LABEL
local W_DEF, H_DEF, W_MIN, H_MIN, W_MAX, H_MAX = 640, 480, 560, 380, 1100, 900
local STRIP_H, STRIP2_H, COLS_H = 24, 36, 18
-- where a new ledger opens: the game's left panel spot, so it doesn't cover your character
local DEFAULT_POINT = { "TOPLEFT", "TOPLEFT", 16, -116 }
local SAVED_MSG = "Saved. /reload sends it now (or it goes when you log out)."
local DONE_WORD = { place = "Placed", skip = "Skipped", accept = "Accepted", ignore = "Ignored" }
local HIRE_WORD = { accept = "Hired", ignore = "Passed" }
local READY = "|TInterface\\RaidFrame\\ReadyCheck-Ready:0|t"
local NOT_READY = "|TInterface\\RaidFrame\\ReadyCheck-NotReady:0|t"
local MINUS = "|TInterface\\Buttons\\UI-MinusButton-Up:0|t "
local PLUS = "|TInterface\\Buttons\\UI-PlusButton-Up:0|t "
QL.SORTS = {
	wagers = { { "ev", "expected gold" }, { "ph", "chance" }, { "tr", "trust" }, { "up", "upside" } },
	flips = { { "gain", "gold each" }, { "total", "total gold" } },
	bags = { { "value", "value" }, { "count", "count" }, { "name", "name" } },
}

local win

-------------------------------------------------------------------------------- shared bits
local function name(id, fallback) return (W.ItemText(id, fallback)) end

local function empty(text) return { kind = "empty", text = text, height = 64 } end

local function sortKey(tab)
	local s = QL.SORTS[tab]
	if not s then return nil end
	local ui = WG.UI()
	local k = ui.sort and ui.sort[tab]
	for _, e in ipairs(s) do if e[1] == k then return k, e[2] end end
	return s[1][1], s[1][2]
end

-- Sections folded until you open them (alerts: one line unless you want them; the wagers you are only watching,
-- a dozen dense lines with nothing to do: owner, Dec 26, "Clean up the in game addon ui").
local FOLDED = { q_alerts = true, q_hold = true, q_craft = true, w_watch = true }

local function sectionOpen(key)
	local v = WG.UI().collapsed[key]
	if v == nil then return not FOLDED[key] end
	return not v
end

local function toggleSection(d)
	WG.UI().collapsed[d.key] = sectionOpen(d.key)
	if d.after then d.after() else QL:Render(true) end
end
QL.ToggleSection = toggleSection

-- A section title; returns whether the section is open (click the title to fold it, remembered).
function QL.Header(rows, key, title, count, after)
	local open = sectionOpen(key)
	table.insert(rows, { kind = "header", key = key, text = (open and MINUS or PLUS) .. title,
		right = count and tostring(count) or nil, onClick = toggleSection, after = after,
		detail = open and "Click to fold this section." or "Click to open this section." })
	return open
end
local header = QL.Header

-- What a decision line shows: buttons, or the decision already made: in this client (newest; this session's can be
-- undone), processed by the toolkit, or carried on the card (decided in Discord, maybe under an earlier day's id).
local function decision(kind, target, labels, words, card)
	words = words or DONE_WORD
	local d = WG.Data()
	local mine, undoable = WG:DecisionFor(target)
	if mine then
		local icon = (mine.action == "place" or mine.action == "accept") and READY or NOT_READY
		local word = words[mine.action] or DONE_WORD[mine.action] or mine.action
		if undoable then return { { label = "Undo", undo = true, target = target } }, icon .. " " .. word end
		return nil, icon .. " " .. word .. W.Color(W.GRAY, " (sent)")
	end
	local remote = (d.done and d.done[target]) or card
	if remote then
		local word = type(remote) == "string" and (words[remote] or DONE_WORD[remote] or remote) or "Decided"
		return nil, W.Color(W.GRAY, word)
	end
	local acts = {}
	for _, l in ipairs(labels) do table.insert(acts, { label = l[1], kind = kind, target = target, action = l[2] }) end
	return acts, nil
end
QL.Decision = decision

local function undecided(target, card)
	local d = WG.Data()
	if card or (d.done and d.done[target]) then return false end
	return WG:DecisionFor(target) == nil
end
QL.Undecided = undecided

-- A card you skipped (here, in Discord, or carried on the card): it stays listed and stakes nothing.
local function skipped(target, card)
	local mine = WG:DecisionFor(target)
	if mine then return mine.action == "skip" end
	local d = WG.Data()
	return ((d.done and d.done[target]) or card) == "skip"
end

-- Auctionator's last scanned price next to a max price: green when you can buy at it now.
function QL.NowText(itemID, maxPrice)
	local price, age = WG.AuctionatorPrice(itemID)
	if not price or not maxPrice then return "" end
	if age and age > 1 then return W.Color(W.GRAY, " · scan " .. math.floor(age) .. "d old") end
	if price <= maxPrice then return " · " .. W.Color(W.GREEN, "now " .. W.Plain(coins(price)) .. ", in range") end
	return " · " .. W.Color(W.GRAY, "now " .. W.Plain(coins(price)))
end

-------------------------------------------------------------------------------- Quests
local function splitAlert(a)
	local head, rest = a:match("^(.-):%s+(.+)$")
	if head and #head < 90 then return head, rest end
	return a, nil
end

local STEP_ICON = { ah = W.COIN_ICON, wager = W.COIN_ICON, riding = "Interface\\Icons\\Ability_Mount_RidingHorse",
	leveling = "Interface\\Icons\\Ability_Rogue_Sprint", gold = W.COIN_ICON,
	farm = "Interface\\Icons\\INV_Misc_Herb_07", craft = "Interface\\Icons\\INV_Misc_Food_15",
	fish = "Interface\\Icons\\Trade_Fishing" }

-- The riding goal, live: your gold now against the goal, and the days left at the toolkit's pace.
function QL.Riding()
	local n10 = (WG.Data().plan or {}).n10
	local r = n10 and n10.riding
	if type(r) ~= "table" or not r.g or r.g <= 0 then return nil end
	-- the fund without the War Chest's free part, like the plan's own number (r.h) it stands in for
	local live = WG.TotalGold()
	local have = (live and live > 0) and WG.GoalGold() or (r.h or 0)
	local eta = r.e
	if r.p and r.p > 0 then eta = math.max(0, (r.g - have) / r.p) end
	if have >= r.g then eta = 0 end
	return { goal = r.g, have = have, eta = eta, pace = r.p, e10 = r.e10, e50 = r.e50, e90 = r.e90, lv = r.lv }
end

-- The riding outlook's date range from the last sync ("about Jan 9 (Dec 30 to Jan 24)"), or nil without one.
local MONTHS = { "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec" }
local function dayIn(days)
	local t = date("*t", time() + math.floor(days + 0.5) * 86400)
	return MONTHS[t.month] .. " " .. t.day
end
function QL.RidingRange(r)
	if not r or type(r.e50) ~= "number" then return nil end
	local s = "about " .. dayIn(r.e50)
	if type(r.e10) == "number" and type(r.e90) == "number" and r.e90 > r.e10 then
		s = s .. " (" .. dayIn(r.e10) .. " to " .. dayIn(r.e90) .. ")"
	end
	if type(r.lv) == "number" and r.lv > 0 then
		s = s .. string.format("; level 40 in about %d days", math.ceil(r.lv))
	end
	return s
end

-- With the gold in hand, what still stands between you and riding: the level the goal names ("(level 40)") against
-- your highest character, and whether one character holds enough (the trainer takes it from the one who trains).
function QL.RidingReady(r)
	if not r or r.have < r.goal then return nil end
	local p = WG.Data().plan or {}
	local named = (type(p.goal) == "table" and p.goal.n) or (type(p.wc) == "table" and type(p.wc.p) == "table" and p.wc.p.n) or ""
	local need = tonumber(tostring(named):lower():match("level%s*(%d+)") or "")
	local top, topName, rich, richName = 0, nil, 0, nil
	local me = WG.Char and WG.Char()
	for key, ch in pairs((WowGoldDB and WowGoldDB.chars) or {}) do
		if type(ch) == "table" then
			local nm = type(ch.name) == "string" and ch.name or tostring(key)
			local m = ch.money
			if ch == me and GetMoney then m = GetMoney() end
			if type(ch.level) == "number" and ch.level > top then top, topName = ch.level, nm end
			if type(m) == "number" and m > rich then rich, richName = m, nm end
		end
	end
	if need and top > 0 and top < need then
		return string.format("you have the gold; riding opens at level %d (%s is %d): keep it for the trainer", need, topName, top)
	end
	if richName and rich < r.goal then
		return "you have the gold across your characters: mail it to the one who trains first"
	end
	return "you have the gold: buy it at the riding trainer"
end

-- The leveling goal, live (n10.lv from the last sync: {l = level, t = target, b = "YYYY-MM-DD" to reach it by,
-- p = pace and n = needed levels a day x100, e = days to the target at that pace, d = days left, o = 1 on track}).
-- Your level now is the game's own (or the synced one, if higher: an alt logged in); while it is still the synced
-- level the toolkit's own numbers stand, after a level up they are worked out again from the levels left.
local function parseDay(s)
	local y, m, d = tostring(s or ""):match("^(%d%d%d%d)-(%d%d)-(%d%d)$")
	y, m, d = tonumber(y), tonumber(m), tonumber(d)
	if not (y and m and d and m >= 1 and m <= 12) then return nil end
	return y, m, d
end
-- Days since 1970-01-01 of a calendar date (Howard Hinnant's days_from_civil): whole days between two dates, with
-- no clock or time zone in it.
local function civilDays(y, m, d)
	if m <= 2 then y = y - 1 end
	local era = math.floor(y / 400)
	local yoe = y - era * 400
	local mp = (m + 9) % 12
	local doy = math.floor((153 * mp + 2) / 5) + d - 1
	local doe = yoe * 365 + math.floor(yoe / 4) - math.floor(yoe / 100) + doy
	return era * 146097 + doe - 719468
end
function QL.DayLabel(s)
	local _, m, d = parseDay(s)
	return m and (MONTHS[m] .. " " .. d) or nil
end
function QL.Leveling()
	local n10 = (WG.Data().plan or {}).n10
	local lv = type(n10) == "table" and n10.lv
	if type(lv) ~= "table" then return nil end
	local target = (type(lv.t) == "number" and lv.t > 0) and lv.t or 60
	local synced = type(lv.l) == "number" and lv.l or nil
	local live = UnitLevel and tonumber(UnitLevel("player")) or nil
	local level = math.max(live or 0, synced or 0)
	if level <= 0 then return nil end
	local togo = math.max(0, target - level)
	local left = type(lv.d) == "number" and lv.d or nil
	local y, m, d = parseDay(lv.b)
	if y then
		local now = date("*t", time())
		left = math.max(0, civilDays(y, m, d) - civilDays(now.year, now.month, now.day))
	end
	local pace = (type(lv.p) == "number" and lv.p > 0) and lv.p / 100 or nil
	local same = synced ~= nil and level == synced
	local need = (same and type(lv.n) == "number") and lv.n / 100 or nil
	if not need and left and left > 0 then need = togo / left end
	local eta = (same and type(lv.e) == "number") and lv.e or nil
	if not eta and pace then eta = togo / pace end
	if togo == 0 then eta, need = 0, 0 end
	local ok
	if togo == 0 then ok = true
	elseif pace and need then ok = pace >= need
	elseif lv.o ~= nil then ok = lv.o == 1 end
	-- hours of play left at the hours a week he plays (the toolkit counts XP: the levels in the 50s are bigger)
	local hours = (same and type(lv.h) == "number" and lv.h >= 0) and lv.h or nil
	local week = (type(lv.w) == "number" and lv.w > 0) and lv.w or nil
	return { level = level, target = target, togo = togo, by = lv.b, byLabel = QL.DayLabel(lv.b), left = left,
		pace = pace, need = need, eta = eta, etaLabel = eta and dayIn(eta) or nil, ok = ok,
		hours = hours, week = week, xph = type(lv.x) == "number" and lv.x or nil, own = lv.m == 1 }
end

local function perDay(x) return string.format("%.2f", x) end

-- "about Jan 9 at your pace; Jan 12 needs 0.52 a day"
function QL.LevelingSub(v)
	if not v then return nil end
	if v.togo == 0 then
		return "level " .. v.target .. " reached" .. (v.byLabel and ("; the first raid week starts " .. v.byLabel) or "")
	end
	local parts = {}
	if v.eta and v.pace then
		local at = v.week and string.format("at %d h a week", v.week) or "at your pace"
		table.insert(parts, "about " .. v.etaLabel .. " " .. at .. (v.ok == false and " (behind)" or ""))
	end
	if v.need and v.byLabel then table.insert(parts, v.byLabel .. " needs " .. perDay(v.need) .. " a day") end
	if #parts == 0 then return "no pace yet" end
	return table.concat(parts, "; ")
end

function QL.LevelingDetail(v)
	local out = { string.format("Your level now, live, against level %d%s.", v.target,
		v.byLabel and (" by " .. v.byLabel .. ", the first raid week") or "") }
	if v.togo == 0 then return out end
	if v.hours and v.week then
		local rate = v.xph and string.format(" at %dk XP an hour%s", math.floor(v.xph / 1000 + 0.5),
			v.own and " (yours)" or " (a guide's, until your XP samples sync)") or ""
		table.insert(out, string.format("About %d hours of play left%s: %d hours a week makes it %s.", v.hours, rate,
			v.week, v.etaLabel or "?"))
	elseif v.pace then
		table.insert(out, string.format("Your pace: %s levels a day (the toolkit's count from your XP since the last syncs).", perDay(v.pace)))
	end
	if v.need and v.left then
		table.insert(out, string.format("Needed: %s a day for the %d level%s in the %d day%s left.", perDay(v.need), v.togo,
			v.togo == 1 and "" or "s", math.floor(v.left + 0.5), math.floor(v.left + 0.5) == 1 and "" or "s"))
	end
	if v.ok == true then
		table.insert(out, "On track: keep this pace and you're there before the raid week.")
	elseif v.ok == false then
		table.insert(out, "Behind: a little more each day (rested XP, dungeons, quest hubs) closes the gap.")
	end
	-- this session's own pace, once it has one (Pace.lua)
	if WG.Pace and WG.Pace.DetailLines then
		for _, l in ipairs(WG.Pace.DetailLines()) do table.insert(out, l) end
	end
	return out
end

-- Your gold (n10.gd from the last sync: {h = gold, w = made this week, p = per day, s = "YYYY-MM-DD" the week counts
-- from}). The total is live (every character's gold as the addon last saw it, this one's now), else the synced one.
function QL.Gold()
	local n10 = (WG.Data().plan or {}).n10
	local gd = type(n10) == "table" and n10.gd
	if type(gd) ~= "table" then return nil end
	local live = WG.TotalGold and WG.TotalGold() or 0
	local have = (live and live > 0) and live or gd.h
	if type(have) ~= "number" and type(gd.w) ~= "number" then return nil end
	return { have = have, week = type(gd.w) == "number" and gd.w or nil, day = type(gd.p) == "number" and gd.p or nil,
		since = gd.s, sinceLabel = QL.DayLabel(gd.s) }
end

function QL.Next10Rows(rows)
	local n10 = (WG.Data().plan or {}).n10
	if type(n10) ~= "table" then return false end
	local lv, gd = QL.Leveling(), QL.Gold()
	if not ((n10.steps and #n10.steps > 0) or QL.Riding() or lv or gd) then return false end
	local minutes = n10.m and n10.m > 0 and string.format("~%d min", n10.m) or nil
	if not header(rows, "q_next", "Your next 10 minutes", minutes) then return true end
	-- mount first: with the gold in hand, riding is the first thing on the page
	local r = QL.Riding()
	local ready = QL.RidingReady(r)
	local function ridingRow()
		local sub
		if ready then
			sub = W.Color(W.GREEN, ready)
		else
			sub = QL.RidingRange(r)
			if not sub then
				sub = r.eta and string.format("about %d days at this week's pace", math.ceil(r.eta)) or "no pace yet"
				if r.pace and r.pace > 0 then sub = sub .. " (" .. W.Plain(coins(r.pace)) .. " a day)" end
			end
		end
		table.insert(rows, { icon = STEP_ICON.riding, text = "Riding: " .. coins(r.have) .. " of " .. coins(r.goal),
			right = W.Pct(math.min(1, r.have / r.goal)), sub = sub,
			detail = { "Your gold on every character, live, against the riding goal.", "Mount first: wagers never touch this gold." } })
	end
	if ready then ridingRow() end
	-- the goal since riding (Dec 12): level 60 by the first raid week, and gold
	if lv then
		table.insert(rows, { icon = STEP_ICON.leveling, text = string.format("Level %d of %d", lv.level, lv.target),
			right = lv.togo > 0 and string.format("%d to go", lv.togo) or nil,
			sub = (lv.ok == false and lv.togo > 0) and W.Color(W.ORANGE, QL.LevelingSub(lv)) or QL.LevelingSub(lv),
			detail = QL.LevelingDetail(lv) })
	end
	if gd then
		local text = "Gold: " .. (gd.have and coins(gd.have) or "?")
		local sub, detail = nil, { "Your gold on every character, live (as the addon last saw each one)." }
		if gd.week then
			text = text .. " · " .. coins(gd.week, true) .. " this week"
			local since = gd.sinceLabel and (" since " .. gd.sinceLabel) or ""
			table.insert(detail, "Made this week" .. since .. ": " .. coins(gd.week, true) .. " (the toolkit's count at the last sync).")
			if gd.day then sub = "about " .. W.Plain(coins(gd.day)) .. " a day" .. since end
		elseif gd.day then
			sub = "about " .. W.Plain(coins(gd.day)) .. " a day"
		end
		table.insert(rows, { icon = STEP_ICON.gold, text = text, sub = sub, detail = detail })
	end
	local shown = 0
	for _, st in ipairs(n10.steps or {}) do
		-- the riding step comes from the last sync; the live riding row below shows your gold right now instead
		if st.k == "riding" and QL.Riding() then st = nil end
		-- the same for the leveling and gold steps: the live rows above say them
		if st and ((st.k == "leveling" and lv) or (st.k == "gold" and gd)) then st = nil end
		if st then
		shown = shown + 1
		local i = shown
		local items = st.items or {}
		local first = items[1]
		local detail = { st.d or "" }
		local names = {}
		for _, it in ipairs(items) do
			table.insert(detail, string.format("%s x%d at %s", it.n or ("item " .. tostring(it.i)), it.q or 0, coins(it.p)))
			if it.n and it.n ~= "" then table.insert(names, it.n) end
		end
		local acts
		if (st.k == "ah" or st.k == "wager") and #names > 0 then acts = { { label = "Search", searchAll = names } } end
		local title = string.format("%d. %s", i, st.t or "?")
		if st.m and st.m > 0 then title = title .. W.Color(W.GRAY, string.format("  %d min", st.m)) end
		table.insert(rows, { icon = (first and first.i and W.ItemIcon(first.i)) or STEP_ICON[st.k] or W.COIN_ICON,
			text = title, right = (st.g and st.g ~= 0) and ("~" .. coins(st.g)) or nil, sub = (st.d ~= "" and st.d) or nil,
			actions = acts, detail = detail, item = (#items == 1 and first and first.i) or nil })
		end
	end
	if r and not ready then ridingRow() end
	return true
end

-- A sell line whose price, after the auction house's 5% cut, is no more than what a merchant pays (the client's own
-- vendor price, the ground truth): the merchant's price each, else nil. Forever changed some vendor prices, so the
-- plan can still say "post them" for an item a merchant pays more for.
function QL.MerchantBeats(s)
	if not (s and s.i and s.p and WG.Merchant) then return nil end
	local v, source = WG.Merchant.VendorPrice(s.i)
	if v and source == "client" and v >= math.floor(s.p * 0.95) then return v end
	return nil
end

local function questRows()
	local d = WG.Data()
	local p = d.plan or {}
	local rows = {}
	local function n(t) return t and #t or 0 end
	QL.Next10Rows(rows)
	if n(p.sell) > 0 and header(rows, "q_sell", "Sell", #p.sell) then
		for _, s in ipairs(p.sell) do
			local v = QL.MerchantBeats(s)
			local row = { item = s.i, text = name(s.i, s.n) .. " x" .. (s.q or 0),
				right = coins(s.p) .. " each" .. (s.h and ("  " .. W.Color(W.GRAY, s.h .. " h")) or ""),
				sub = s.w, search = s.n, detail = s.w }
			if v then
				local say = string.format("A merchant pays %s each, %s the auction house after its cut: sell them to a merchant.",
					W.Plain(coins(v)), v > math.floor(s.p * 0.95) and "more than" or "as much as")
				row.right = W.Color(W.ORANGE, "merchant " .. W.Plain(coins(v)))
				row.sub = W.Color(W.ORANGE, say) .. ((s.w and s.w ~= "") and (" " .. s.w) or "")
				row.detail = { say, s.w or "" }
			end
			table.insert(rows, row)
		end
	end
	if n(p.farm) > 0 and header(rows, "q_farm", "Farm today", #p.farm) then
		local tag = { hold = W.Color(W.YELLOW, "hold"), rising = W.Color(W.GREEN, "rising"), sell = W.Color(W.RED, "sell now"),
			vendor = W.Color(W.GRAY, "vendor it"), split = W.Color(W.RED, "sell half"), steady = W.Color(W.GRAY, "steady") }
		for _, f in ipairs(p.farm) do
			table.insert(rows, { item = f.i, text = name(f.i, f.n) .. W.Color(W.GRAY, "  " .. (f.g or "")),
				right = coins(f.p) .. "  " .. (tag[f.a] or (f.a or "")), search = f.n,
				detail = { (f.g or "") .. ": " .. (f.a or ""), f.nd and ("Needs " .. f.nd) or "" } })
		end
	end
	local buys, longs = {}, {}
	for _, b in ipairs(WG.BuyList()) do
		if b.long then table.insert(longs, b) else table.insert(buys, b) end
	end
	local function buyRow(b)
		local by = (b.by and b.by > 0) and (" by " .. W.When(b.by)) or ""
		return { item = b.i, text = name(b.i, b.n) .. " x" .. (b.q or 0), right = "max " .. coins(b.p),
			state = b.placed and READY or nil,
			sub = "sell at " .. coins(b.t) .. by .. QL.NowText(b.i, b.p) .. (b.w and b.w ~= "" and (" · " .. b.w) or ""),
			search = b.n, detail = { b.w or "", b.placed and "You placed this wager." or "",
				WG.Auctionator() and ("Also in Auctionator's \"" .. WG.BUY_LIST .. "\" list with this max price and quantity.") or "" } }
	end
	if #buys > 0 and header(rows, "q_buy", "Wagers to place", #buys) then
		for _, b in ipairs(buys) do table.insert(rows, buyRow(b)) end
	elseif WG.ChestPaused() and #(d.wagers or {}) > 0 then
		table.insert(rows, { kind = "note", text = W.Color(W.YELLOW, "Wagers: " .. WG.PausedText() .. "."),
			detail = "Every card is still tracked on the training dummy; see the Wagers page." })
	end
	if #longs > 0 and header(rows, "q_wild", "Long shots", #longs) then
		for _, b in ipairs(longs) do table.insert(rows, buyRow(b)) end
	end
	if n(p.hold) > 0 and header(rows, "q_hold", "Hold", #p.hold) then
		for _, h in ipairs(p.hold) do
			table.insert(rows, { item = h.i, text = name(h.i, h.n) .. " x" .. (h.q or 0), right = W.Color(W.YELLOW, "hold"),
				sub = h.w, detail = h.w })
		end
	end
	if n(p.craft) > 0 and header(rows, "q_craft", "Workshop: worth more crafted", #p.craft) then
		for _, c in ipairs(p.craft) do
			table.insert(rows, { item = c.i, text = name(c.i, c.n) .. " -> " .. (c.pn or "?"),
				right = coins(c.c) .. W.Color(W.GRAY, " (raw " .. W.Plain(coins(c.r)) .. ")"), search = c.pn,
				detail = c.pr and ("Needs " .. c.pr) or nil })
		end
	end
	if n(p.alerts) > 0 and header(rows, "q_alerts", "Alerts", #p.alerts) then
		for _, a in ipairs(p.alerts) do
			local head, rest = splitAlert(a)
			table.insert(rows, { icon = W.ALERT_ICON, text = W.Color(W.ORANGE, head), sub = rest, detail = a })
		end
	end
	if #rows == 0 then table.insert(rows, empty("No quests right now. The plan refreshes with every sync.")) end
	-- the window's header already shows today's headline: the page says how fresh the plan is instead
	local strip = "Today's quests"
	if type(d.generated) == "number" and d.generated > 0 then
		-- the time alone when the plan is today's; the day too when it isn't, in orange when it is stale
		local today = date("%Y%m%d", time()) == date("%Y%m%d", d.generated)
		local when = today and date("%H:%M", d.generated) or (W.When(d.generated) .. " " .. date("%H:%M", d.generated))
		strip = strip .. W.Color(WG.DataStale() and W.ORANGE or W.GRAY, "  · plan from " .. when)
	end
	if WG.DataStale() and #rows > 0 and rows[1].kind ~= "empty" then
		table.insert(rows, 1, { kind = "note", text = W.Color(W.ORANGE, "This plan is " .. WG.AgeText(d.dataAsOf)
				.. ": prices have moved since. Is the Mac sync running?"),
			detail = "The Mac sync brings a new plan about every 15 minutes while the Mac is awake. Until then, check Auctionator's prices before you buy or post." })
	end
	return rows, { strip = strip }
end

-------------------------------------------------------------------------------- Wagers
local function wagerDetail(w)
	local t = {}
	if w.w and w.w ~= "" then table.insert(t, w.w) end
	if w.ph then
		table.insert(t, string.format("Chance it reaches the target: %s. Any profit: %s. Doubles: %s. Halves: %s.",
			W.Pct(w.ph), W.Pct(w.pp), W.Pct(w.pd), W.Pct(w.pv)))
	end
	if w.pf and w.pf < 0.9 then
		local given = w.pg and (" Once you have it at your price, it hits " .. W.Pct(w.pg) .. " of the time.") or ""
		table.insert(t, "Not on offer now: the price comes down to yours in " .. W.Pct(w.pf) .. " of simulated weeks." .. given)
	end
	if w.ut then table.insert(t, W.Color(W.GRAY, "Odds untested past " .. w.ut .. " days: the backtest graded shorter wagers only.")) end
	if w.evs and #w.evs > 0 then table.insert(t, "Driven by: " .. table.concat(w.evs, ", ") .. ".") end
	if w.an and w.an > 0 then table.insert(t, "Read at " .. coins(w.an) .. " (today's lowest listings, steadied).") end
	if w.sm then table.insert(t, "No stake: too little gold to be worth a trip to the auction house.") end
	if w.pu then table.insert(t, "The gold numbers are for one unit (no stake today).") end
	if WG.ChestPaused() then table.insert(t, WG.PausedText() .. ".") end
	if (w.hq or 0) > 0 then
		table.insert(t, "You hold " .. w.hq .. " as a wager (paid " .. W.Coins(w.hc, false, true) .. "): this card is today's estimate for them, not the one you placed. See Your wagers.")
	end
	if (w.q or 0) > 0 and w.c and w.c > 0 then table.insert(t, "Stake: " .. coins(w.c) .. " of the War Chest for " .. w.q .. ".") end
	if (w.q or 0) <= 0 then table.insert(t, "Watching only: no stake today (the War Chest can't fit one, or the edge is too thin).") end
	if w.f and w.f > 0 then table.insert(t, "Merchant floor: " .. coins(w.f) .. " each, so the most you can lose per unit is down to that.") end
	if w.st and w.st > 0 then table.insert(t, "Stop: sell if it falls to " .. coins(w.st) .. ".") end
	if w.tr then table.insert(t, "Trust " .. w.tr .. "/100: how well the data, the market's depth, the assumption and the record back it.") end
	if w.src and w.src ~= "" then table.insert(t, "From: " .. w.src) end
	table.insert(t, "Every wager goes on the training dummy (the paper record), placed or not.")
	return t
end

local function chanceText(p)
	local rgb = W.ChanceRGB(p)
	local function hex(x) return math.floor(x * 255 + 0.5) end
	return string.format("|cff%02x%02x%02x%s|r", hex(rgb[1]), hex(rgb[2]), hex(rgb[3]), W.Pct(p))
end

-- Two lines, numbers first: "trust 38 · 44% · +1g 92s / bad week — · expected +1g 47s", then what to do.
function QL.WagerRow(w)
	local acts, state = decision("wager", w.id, { { "Place", "place" }, { "Skip", "skip" } }, nil, w.dc)
	local staked = (w.q or 0) > 0 and not WG.ChestPaused()
	if not staked then acts = nil; state = state or W.Color(W.GRAY, "watching") end
	-- you already hold a wager on this item: the card is today's estimate for it (your own row is under Your wagers)
	local held = (w.hq or 0) > 0
	if held then acts = nil; state = W.Color(W.GRAY, "yours x" .. w.hq) end
	local by = (w.by and w.by > 0) and (" by " .. W.When(w.by)) or ""
	local nums = {}
	if w.tr then table.insert(nums, "trust " .. w.tr) end
	table.insert(nums, chanceText(w.ph))
	local bad = w.db or w.dn   -- a bad week once you've bought it (the card's own number when it has one)
	local badText = (bad == nil or math.floor((bad or 0) + 0.5) ~= 0) and W.Gain(bad) or W.Color(W.GREEN, "no loss")
	table.insert(nums, (w.pu and "per unit " or "") .. W.Gain(w.up) .. " / bad week " .. badText)
	table.insert(nums, "expected " .. W.Gain(w.ev))
	local plan = name(w.i, w.n) .. ((staked and not held) and (" x" .. w.q) or "") .. "  buy max " .. coins(w.e) .. ", sell " .. coins(w.t) .. by
	if held then plan = name(w.i, w.n) .. "  today's estimate: " .. coins(w.t) .. by end
	if w.pf and w.pf < 0.9 then plan = plan .. " · " .. W.Color(W.ORANGE, "not on offer now (" .. W.Pct(w.pf) .. ")") end
	if w.ut then plan = plan .. " · " .. W.Color(W.GRAY, "odds untested past " .. w.ut .. " days") end
	return { item = w.i, text = table.concat(nums, " · "), sub = plan, actions = acts, state = state,
		detail = wagerDetail(w), search = w.n, wager = w }
end

local ODDS = { ["too early"] = W.GRAY, ["honest so far"] = W.GREEN, ["too optimistic"] = W.ORANGE, ["too cautious"] = W.BLUE }

function QL.OddsLine()
	local oc = (WG.Data().plan or {}).oc
	if type(oc) ~= "table" or not oc.v then return nil end
	local v = oc.v
	local txt
	if v == "too early" then
		-- graded: wagers that have reached their date. Too early for one of three reasons: too few of them, too few
		-- weeks they opened in (w of wn), or the days do not settle it yet.
		local g, n = oc.g or 0, oc.n or 0
		if g < n then
			txt = string.format("Odds check: too early (%d of %d wagers graded so far).", g, n)
		elseif not (oc.w and oc.wn) then
			txt = string.format("Odds check: too early (%d wagers graded so far).", g)
		elseif oc.w < oc.wn then
			txt = string.format("Odds check: too early (%d wagers graded, from %d of the %d weeks it takes).", g, oc.w, oc.wn)
		else
			txt = string.format("Odds check: too early (%d wagers graded, the days do not settle it yet).", g)
		end
	else
		txt = string.format("Odds check: %s. The cards said %s, %s happened (%d graded).", v, W.Pct(oc.s), W.Pct(oc.h), oc.g or 0)
		if v == "too optimistic" then txt = txt .. " Read the chances as a bit lower." end
		if v == "too cautious" then txt = txt .. " Read the chances as a bit higher." end
	end
	return W.Color(ODDS[v] or W.GRAY, txt)
end

-- One of your own wagers (what you bought for a card you placed): paid, where it stands, the card's terms.
function QL.MineRow(m)
	local hold
	for _, h in ipairs((WG.Data().plan or {}).hold or {}) do
		if h.i == m.i then hold = h.w end
	end
	local paid = W.Coins(m.c, false, true)   -- to the copper, as the mail's Amount Paid says it
	if m.o ~= 1 then   -- settled: every unit is gone
		local sub = "paid " .. paid .. " · sold " .. (m.sq or 0) .. " for " .. coins(m.sn or 0) .. " after the cut"
		if (m.un or 0) > 0 then sub = sub .. " · " .. m.un .. " left your bags unsold" end
		return { item = m.i, text = name(m.i, m.n) .. " x" .. (m.qb or 0) .. W.Color(W.GRAY, "  settled"),
			right = W.Gain(m.rz or 0), sub = sub, search = m.n,
			detail = { "What the sold units brought after the cut, less what they cost.",
				(m.un or 0) > 0 and (m.un .. " left your bags with no sale logged (used, sold to a merchant, mailed away): what they brought isn't known.") or "" } }
	end
	local parts = {}
	if m.now then table.insert(parts, "lowest " .. coins(m.now)) end
	if m.be then table.insert(parts, "break even " .. coins(m.be)) end
	if m.t then
		local card = (m.tm == "p") and "you placed " or "target "
		local by = (m.by and m.by > 0) and (" by " .. W.When(m.by)) or ""
		table.insert(parts, card .. (m.ph and (W.Pct(m.ph) .. " of ") or "") .. coins(m.t) .. by)
	end
	if m.mb then table.insert(parts, W.Color(W.ORANGE, "in the mail until " .. W.When(m.mb))) end
	local each = (m.q or 0) > 0 and math.floor((m.c or 0) / m.q + 0.5) or 0
	local detail = {}
	if hold then table.insert(detail, hold) end
	if (m.lots or 1) > 1 then
		local lo, hi = W.Plain(coins(m.lo or each)), W.Plain(coins(m.hi or each))
		table.insert(detail, string.format("Paid %s for %d in %d purchases (%s each): the Amount Paid on their auction mails.",
			paid, m.q or 0, m.lots, lo == hi and lo or (lo .. " to " .. hi)))
	else
		table.insert(detail, "Paid " .. paid .. " for " .. (m.q or 0) .. " (" .. coins(each) .. " each): the Amount Paid on its auction mail.")
	end
	if m.t and m.tm ~= "p" then
		table.insert(detail, "The target is the card's for this item when you bought it: you didn't click Place on a card for it.")
	end
	if m.g then
		table.insert(detail, "Sold at today's lowest listing they bring " .. coins((m.c or 0) + m.g) .. " after the auction house's cut: " .. W.Plain(W.Coins(m.g, true)) .. ".")
	end
	if (m.sq or 0) > 0 then table.insert(detail, "Sold " .. m.sq .. " so far for " .. coins(m.sn or 0) .. " after the cut.") end
	if m.mb then
		table.insert(detail, (m.im or m.q or 0) .. " are in your mail. An auction's mail is deleted when it runs out (" .. W.When(m.mb) .. "), with what is still in it: take them out before then.")
	end
	return { item = m.i, text = name(m.i, m.n) .. " x" .. (m.q or 0) .. W.Color(W.GRAY, "  paid ") .. paid,
		right = m.g and (W.Gain(m.g) .. W.Color(W.GRAY, " now")) or nil, sub = table.concat(parts, " · "),
		detail = detail, search = m.n }
end

-- Purchases of one item for the same card are one wager: twelve single Writs bought one by one read as one line
-- ("x12 paid 35s 44c"), not twelve. Counts and gold add up; break-even is the average a unit needs.
local SUM = { "q", "qb", "c", "g", "im", "sq", "sn", "rz", "un" }
local function groupMine(list)
	local out, by = {}, {}
	for _, m in ipairs(list) do
		local key = table.concat({ tostring(m.i), tostring(m.o), tostring(m.t), tostring(m.by), tostring(m.tm),
			tostring(m.ph), tostring(m.mb) }, "|")
		local each = (m.q or 0) > 0 and math.floor((m.c or 0) / m.q + 0.5) or nil
		local gr = by[key]
		if not gr then
			gr = {}
			for k, v in pairs(m) do gr[k] = v end
			gr.lots, gr.lo, gr.hi, gr.beq = 1, each, each, (m.be or 0) * (m.q or 0)
			by[key] = gr
			table.insert(out, gr)
		else
			for _, k in ipairs(SUM) do
				if m[k] ~= nil or gr[k] ~= nil then gr[k] = (gr[k] or 0) + (m[k] or 0) end
			end
			gr.lots = gr.lots + 1
			gr.beq = gr.beq + (m.be or 0) * (m.q or 0)
			if each then
				gr.lo, gr.hi = math.min(gr.lo or each, each), math.max(gr.hi or each, each)
			end
			if gr.be and (gr.q or 0) > 0 then gr.be = math.floor(gr.beq / gr.q + 0.5) end
		end
	end
	return out
end
QL.GroupMine = groupMine

-- Your own wagers first: "Your wagers" (open) and "Settled". Returns how many are open, their cost and gain now.
function QL.MineRows(rows)
	local open, settled = {}, {}
	for _, m in ipairs(groupMine(WG.Data().mine or {})) do
		if m.o == 1 then table.insert(open, m) else table.insert(settled, m) end
	end
	local cost, gain = 0, 0
	for _, m in ipairs(open) do cost, gain = cost + (m.c or 0), gain + (m.g or 0) end
	if #open > 0 and header(rows, "w_mine", "Your wagers", #open) then
		for _, m in ipairs(open) do table.insert(rows, QL.MineRow(m)) end
	end
	if #settled > 0 and header(rows, "w_settled", "Settled", #settled) then
		for _, m in ipairs(settled) do table.insert(rows, QL.MineRow(m)) end
	end
	return #open, cost, gain
end

local function wagerRows()
	local d = WG.Data()
	local list = d.wagers or {}
	local rows = {}
	local mine, mineCost, mineGain = QL.MineRows(rows)
	local mineStrip = mine > 0 and string.format("%d of yours open: %s in, %s now", mine, W.Plain(W.Coins(mineCost, false, true)),
		W.Plain(W.Coins(mineGain, true))) or nil
	if #list == 0 then
		if #rows == 0 then table.insert(rows, empty("No wagers today. The bookkeeper only offers one when the odds are worth it.")) end
		return rows, { strip = mineStrip or "Wagers" }
	end
	if WG.ChestPaused() then
		table.insert(rows, { kind = "note", text = W.Color(W.YELLOW, WG.PausedText() .. "."),
			detail = "The owner's choice: every card is still tracked on the training dummy (the paper record), so the odds keep getting graded; nothing new is staked until then." })
	end
	local odds = QL.OddsLine()
	if odds then table.insert(rows, { kind = "note", text = odds, detail = "How honest the cards' chances have been: paper trades that have reached their date, graded against the chance their card showed. A wager that hits early counts on its date." }) end
	local key = sortKey("wagers")
	local solid, long, watch = {}, {}, {}
	local staked, cost, ev, todo = 0, 0, 0, 0
	local paused = WG.ChestPaused()
	for _, w in ipairs(list) do
		if (w.q or 0) <= 0 or paused then
			table.insert(watch, w)
		else
			-- the sums are the cards still yours to buy, like "Staked on today's cards" on the dashboard
			if not skipped(w.id, w.dc) then staked, cost, ev = staked + 1, cost + (w.c or 0), ev + (w.ev or 0) end
			if undecided(w.id, w.dc) then todo = todo + 1 end
			if w.k == "wild-cap" then table.insert(long, w) else table.insert(solid, w) end
		end
	end
	local function order(a, b)
		local x, y = a[key] or -1e12, b[key] or -1e12
		if x ~= y then return x > y end
		return (a.n or "") < (b.n or "")
	end
	for _, t in ipairs({ solid, long, watch }) do table.sort(t, order) end
	if #solid > 0 and header(rows, "w_solid", "Wagers to place", #solid) then
		for _, w in ipairs(solid) do table.insert(rows, QL.WagerRow(w)) end
	end
	if #long > 0 and header(rows, "w_long", "Long shots", #long) then
		for _, w in ipairs(long) do table.insert(rows, QL.WagerRow(w)) end
	end
	if #watch > 0 and header(rows, "w_watch", "Watching", #watch) then
		for _, w in ipairs(watch) do table.insert(rows, QL.WagerRow(w)) end
	end
	local strip = string.format("%d staked for %s · expected %s", staked, W.Plain(coins(cost)), W.Plain(W.Coins(ev, true)))
	if todo > 0 then strip = strip .. " · " .. W.Color(W.YELLOW, todo .. " to decide") end
	if paused then strip = string.format("%d cards on the training dummy · nothing staked: the War Chest is waiting", #list) end
	if mineStrip then
		strip = mineStrip .. " · " .. (paused and string.format("%d cards on the training dummy", #list) or strip)
	end
	return rows, { strip = strip }
end

-------------------------------------------------------------------------------- Flips
local function flipTotal(r)
	local units = (r.held and r.held > 0) and r.held or (r.unitsSeen and r.unitsSeen > 0 and r.unitsSeen) or 1
	return r.gain * units
end
QL.FlipTotal = flipTotal

function QL.FlipRow(r)
	local sub
	if r.held and r.held > 0 then
		sub = string.format("In your bags: vendor your %d, don't post them (AH %s, merchant %s)", r.held,
			W.Plain(coins(r.ah)), W.Plain(coins(r.vendor)))
	else
		sub = "AH " .. W.Plain(coins(r.ah)) .. " -> merchant " .. W.Plain(coins(r.vendor))
		if r.unitsSeen and r.unitsSeen > 0 then sub = sub .. string.format(" · ~%d listed under", r.unitsSeen) end
	end
	if r.stale then sub = sub .. W.Color(W.GRAY, string.format(" · scan %dd old", math.floor(r.age or 0))) end
	if r.unconfirmed then sub = sub .. W.Color(W.GRAY, " · merchant price not confirmed in game yet: hover it") end
	local detail = { string.format("A merchant pays %s each; Auctionator's last scan saw it at %s.", coins(r.vendor), coins(r.ah)) }
	if r.unitsSeen and r.unitsSeen > 0 then table.insert(detail, string.format("The Blizzard API saw about %d listed under the floor.", r.unitsSeen)) end
	table.insert(detail, "About " .. coins(flipTotal(r)) .. " in all. You buy and sell by hand; Goblin Ledger only points.")
	local text = name(r.item, r.name)
	if r.unconfirmed or r.stale then text = W.Color(W.GRAY, W.Plain(text)) end
	return { item = r.item, text = text, right = W.Color(W.GREEN, "+" .. W.Plain(coins(r.gain))) .. " each", sub = sub,
		search = r.name, actions = { { label = "Search", search = r.name } }, detail = detail, flip = r }
end

-- One-off cheap listings the toolkit saw (plan.bargains): worth grabbing only if they're still up when you're there.
function QL.BargainRow(b)
	local now = WG.AuctionatorPrice(b.i)
	local listed = now and b.b and now <= b.b
	local seen = ""
	if b.at and b.at > 0 then
		local h = (time() - b.at) / 3600
		seen = h < 1.5 and " · seen within the hour" or (h < 48 and string.format(" · seen %dh ago", math.floor(h))
			or string.format(" · seen %dd ago", math.floor(h / 24)))
	end
	local sub = string.format("buy under %s (usually %s) · ~%s for %d", W.Plain(coins(b.b)), W.Plain(coins(b.us)),
		W.Plain(coins(b.p)), b.u or 1) .. seen
	if now then
		sub = sub .. " · " .. (listed and W.Color(W.GREEN, "listed now at " .. W.Plain(coins(now))) or W.Color(W.GRAY, "not under it in the last scan"))
	end
	return { item = b.i, text = name(b.i, b.n) .. " x" .. (b.u or 1), right = W.Color(W.GREEN, "+" .. W.Plain(coins(b.pe))) .. " each",
		sub = sub, search = b.n, actions = { { label = "Search", search = b.n } }, bargain = b, listed = listed,
		detail = { "A one-off cheap listing: buy it and post it again near the usual price. Gone fast, so only if it's still listed.",
			string.format("About %s in all after the 5%% cut.", coins(b.p)) } }
end

local function flipRows()
	local bargains = (WG.Data().plan or {}).bg or {}
	if not WG.Auctionator() then
		local rows = {}
		if #bargains > 0 and header(rows, "f_bargain", "Bargains: grab now if listed", #bargains) then
			for _, b in ipairs(bargains) do table.insert(rows, QL.BargainRow(b)) end
		end
		table.insert(rows, empty("Auctionator isn't loaded, so there are no scan prices to compare with the merchant floor."))
		return rows, { strip = "Merchant floor" }
	end
	local list = {}
	for _, r in ipairs(WG.Merchant.Find()) do table.insert(list, r) end   -- a copy: Find's answer is shared
	local rows = {}
	if #bargains > 0 and header(rows, "f_bargain", "Bargains: grab now if listed", #bargains) then
		for _, b in ipairs(bargains) do table.insert(rows, QL.BargainRow(b)) end
	end
	if #list > 0 then header(rows, "f_flip", "Under the merchant floor", #list) end
	if #list == 0 then
		table.insert(rows, empty("Nothing under the merchant floor in Auctionator's last scan. A fresh Full Scan may find some."))
		return rows, { strip = "Merchant floor: nothing to flip" }
	end
	local key = sortKey("flips")
	if key == "total" then
		table.sort(list, function(a, b)
			if a.unconfirmed ~= b.unconfirmed then return not a.unconfirmed end
			return flipTotal(a) > flipTotal(b)
		end)
	end
	local confirmed = 0
	local open = sectionOpen("f_flip")
	for _, r in ipairs(list) do
		if not r.unconfirmed then confirmed = confirmed + 1 end
		if open then table.insert(rows, QL.FlipRow(r)) end
	end
	local strip = string.format("Merchant floor: %d flip%s (%d confirmed in game) · a merchant always pays the vendor price",
		#list, #list == 1 and "" or "s", confirmed)
	return rows, { strip = strip }
end

-------------------------------------------------------------------------------- Bags
-- Everything your characters hold, from the addon's own scans (bags always, the bank and mail when you last opened them).
function QL.Holdings()
	local by, chars = {}, {}
	for key, ch in pairs((WowGoldDB and WowGoldDB.chars) or {}) do
		local cname = type(ch.name) == "string" and ch.name or tostring(key)
		for _, place in ipairs({ "bags", "bank", "mail" }) do
			local snap = ch[place]
			if type(snap) == "table" and type(snap.items) == "table" then
				for id, n in pairs(snap.items) do
					id = tonumber(id)
					if id and type(n) == "number" and n > 0 then
						local e = by[id]
						if not e then e = { id = id, n = 0, where = {} }; by[id] = e end
						e.n = e.n + n
						table.insert(e.where, string.format("%s %s %d", cname, place, n))
						chars[cname] = true
					end
				end
			end
		end
	end
	return by, chars
end

local function bagRows()
	local d = WG.Data()
	local p = d.plan or {}
	local by, chars = QL.Holdings()
	local sell, hold = {}, {}
	for _, s in ipairs(p.sell or {}) do if s.i then sell[s.i] = s end end
	for _, h in ipairs(p.hold or {}) do if h.i then hold[h.i] = h end end
	local list, worth, vend = {}, 0, 0
	for id, e in pairs(by) do
		local pr = d.prices and d.prices[id]
		local each = pr and pr.m
		-- what posting it today would fetch: the lowest listing when it's under the typical price, like the
		-- dashboard's Bags page (80 Small Eggs read 2s 64c each here while they would post at 1s 50c)
		if pr and type(pr.n) == "number" and pr.n > 0 and (not each or pr.n < each) then each = pr.n end
		if not each then each = WG.AuctionatorPrice(id) end
		local v = WG.Merchant and WG.Merchant.VendorPrice(id)
		e.each, e.vendor = each, v
		e.value = each and each * e.n or nil
		e.name = W.ItemName(id)
		worth = worth + (e.value or 0)
		vend = vend + (v or 0) * e.n
		table.insert(list, e)
	end
	local key = sortKey("bags")
	table.sort(list, function(a, b)
		if key == "name" then return (a.name or "") < (b.name or "") end
		if key == "count" and a.n ~= b.n then return a.n > b.n end
		local x, y = a.value or -1, b.value or -1
		if x ~= y then return x > y end
		return (a.name or "") < (b.name or "")
	end)
	local rows = {}
	if #list == 0 then
		table.insert(rows, empty("No bag scans yet. Open your bags (and the bank, and the mailbox) once and they show up here."))
		return rows, { strip = "Bags" }
	end
	local cols = { { "Count", 44 }, { "Each", 76 }, { "Total", 84 } }
	for _, e in ipairs(list) do
		local tag = ""
		local under = WG.Merchant and e.each and e.vendor and e.vendor > 0 and e.each < e.vendor
		if sell[e.id] then tag = W.Color(W.GREEN, "  sell")
		elseif under then tag = W.Color(W.ORANGE, "  vendor it")
		elseif hold[e.id] then tag = W.Color(W.YELLOW, "  hold") end
		local detail = { "Where: " .. table.concat(e.where, ", ") }
		if e.each then table.insert(detail, "Market " .. coins(e.each) .. " each.") end
		if e.vendor and e.vendor > 0 then table.insert(detail, "A merchant pays " .. coins(e.vendor) .. " each.") end
		if sell[e.id] and sell[e.id].w then table.insert(detail, "Sell: " .. sell[e.id].w) end
		if hold[e.id] and hold[e.id].w then table.insert(detail, "Hold: " .. hold[e.id].w) end
		table.insert(rows, { item = e.id, text = name(e.id) .. tag,
			cols = { { tostring(e.n), 44 }, { e.each and coins(e.each) or "-", 76 }, { e.value and coins(e.value) or "-", 84 } },
			detail = detail, search = e.name })
	end
	local names = {}
	for c in pairs(chars) do table.insert(names, c) end
	table.sort(names)
	local strip = string.format("%d kinds on %s · ~%s at market · %s at a merchant", #list, table.concat(names, ", "),
		W.Plain(coins(worth)), W.Plain(coins(vend)))
	return rows, { strip = strip, cols = cols }
end

-------------------------------------------------------------------------------- Arena
local function arenaRows()
	local a = WG.Data().arena or {}
	local rows = {}
	local glad = a.glad or {}
	if #glad > 0 and header(rows, "a_glad", "Gladiators waiting to be hired", #glad) then
		for _, g in ipairs(glad) do
			local acts, state
			if g.id then
				acts, state = decision("research", g.id, { { "Hire", "accept" }, { "Pass", "ignore" } }, HIRE_WORD)
			else
				state = W.Color(W.GRAY, "next scout report")
			end
			table.insert(rows, { icon = W.COIN_ICON, text = W.Color(W.ORANGE, "Gladiator: ") .. (g.n or "?"), sub = g.d,
				actions = acts, state = state,
				detail = { g.d or "", "Hiring gives it a stake of your War Chest, sized by its arena record.",
					g.id and "" or "The next scout report asks you about it." } })
		end
	end
	local top = a.top or {}
	if #top > 0 and header(rows, "a_top", "Top challengers", #top) then
		for i, c in ipairs(top) do
			local fit = c.f and string.format("%+.2f", c.f) or "?"
			local beats = c.f and a.murloc and c.f > a.murloc
			local ret = c.r and string.format("%+.1f%%", c.r * 100) or ""
			table.insert(rows, { text = string.format("%d. %s", i, c.n or "?"), sub = c.d,
				right = W.Color(beats and W.GREEN or W.GRAY, "edge " .. fit) .. "  " .. ret,
				detail = { c.d or "", "Edge: its picks against three twins that trade the same days and sizes on random look-alike items.",
					beats and "Beats the murloc line: better than 95% of pure chance so far." or "Under the murloc line: could be luck." } })
		end
	end
	if #rows == 0 then
		table.insert(rows, empty(a.why and ("The Gurubashi Arena is closed for now: " .. a.why)
			or "The Gurubashi Arena hasn't reported yet. Its challengers bet imaginary gold; check back after the next sync."))
	end
	local strip = "Gurubashi Arena"
	if a.season then
		strip = string.format("Season %s", tostring(a.season))
		if a.murloc then strip = strip .. string.format(" · the murloc line %.2f: beat it or it's luck", a.murloc) end
	end
	return rows, { strip = strip }
end

-------------------------------------------------------------------------------- Scout
local function scoutRows()
	local list = WG.Data().scout or {}
	local rows = {}
	local todo = 0
	for _, f in ipairs(list) do
		local acts, state = decision("research", f.id, { { "Accept", "accept" }, { "Ignore", "ignore" } })
		if acts and not acts[1].undo then todo = todo + 1 end
		local detail = { f.s or "" }
		if f.c and #f.c > 0 then
			table.insert(detail, W.Color(W.GRAY, "Changes:"))
			for _, line in ipairs(f.c) do table.insert(detail, "  " .. line) end
		end
		table.insert(detail, W.Color(W.LIGHT.GRAY, f.id))
		table.insert(rows, { text = W.Color(W.YELLOW, f.t or f.id), sub = f.s, actions = acts, state = state,
			detail = detail })
	end
	if #rows == 0 then table.insert(rows, empty("No scout report findings waiting for you.")) end
	local strip = #list > 0 and string.format("%d finding%s waiting · accepting one changes the toolkit's assumptions", todo,
		todo == 1 and "" or "s") or "Scout reports"
	return rows, { strip = strip }
end

local BUILDERS = { quests = questRows, wagers = wagerRows, flips = flipRows, bags = bagRows, arena = arenaRows, scout = scoutRows }

-- How many things on a page need you (the tab's badge).
function QL.Badge(tab)
	local d = WG.Data()
	local n = 0
	if tab == "wagers" then
		if not WG.ChestPaused() then
			for _, w in ipairs(d.wagers or {}) do if (w.q or 0) > 0 and undecided(w.id, w.dc) then n = n + 1 end end
		end
	elseif tab == "scout" then
		for _, f in ipairs(d.scout or {}) do if undecided(f.id) then n = n + 1 end end
	elseif tab == "arena" then
		for _, g in ipairs((d.arena or {}).glad or {}) do if g.id and undecided(g.id) then n = n + 1 end end
	elseif tab == "flips" and WG.Auctionator() and WG.Merchant then
		for _, r in ipairs(WG.Merchant.Find()) do if not r.unconfirmed then n = n + 1 end end
	elseif tab == "quests" then
		n = #((d.plan or {}).alerts or {})
	end
	return n
end

-------------------------------------------------------------------------------- the window
local function setStatus(msg, rgb)
	if not (win and win.status) then return end
	win.status:SetText(msg or "")
	rgb = rgb or { 0.25, 0.85, 0.25 }
	win.status:SetTextColor(rgb[1], rgb[2], rgb[3])
end
QL.SetStatus = setStatus

local function onAction(a, d)
	if not a then return end
	if a.searchAll then
		if WG.SearchAll(a.searchAll) then setStatus(string.format("Searching %d items in Auctionator.", #a.searchAll))
		else setStatus("Open the auction house (with Auctionator) to search these.", { 1, 0.82, 0 }) end
		return
	end
	if a.search then
		if WG.SearchAH(a.search) then setStatus("Searching for " .. a.search .. " in Auctionator.")
		else setStatus("Open the auction house to search for " .. a.search .. ".", { 1, 0.82, 0 }) end
		return
	end
	if a.undo then
		if WG:Undo(a.target) then setStatus("Undone. Nothing was sent.") end
	else
		-- a placed wager keeps the numbers its card showed at the click
		local w = (a.kind == "wager" and a.action == "place" and type(d) == "table") and d.wager or nil
		local e = WG:Decide(a.kind, a.target, a.action, w and { e = w.e, t = w.t, by = w.by, ph = w.ph, q = w.q } or nil)
		if e then setStatus(SAVED_MSG); W.Sound("IG_QUEST_LIST_SELECT") end
	end
	-- a skip takes it off Auctionator's list right away (a place puts it back)
	if a.kind == "wager" or a.undo then pcall(WG.SyncShoppingList, WG, true) end
	QL:Render(true)
	if WG.AHPanel and WG.AHPanel.Refresh then WG.AHPanel:Refresh() end
end
QL.OnAction = onAction

local function onSearch(d)
	if not d.search then return end
	if WG.SearchAH(d.search) then setStatus("Searching for " .. d.search .. " in Auctionator.")
	else setStatus("Open the auction house to search for " .. d.search .. ".", { 1, 0.82, 0 }) end
end

local function saveFrame()
	if win then W.SavePosition(win, "ledger") end
end

local function makeTabs(f)
	f.tabButtons = {}
	local native = W.HasTemplate("PanelTabButtonTemplate") and PanelTemplates_SetNumTabs and PanelTemplates_SetTab
	for i, key in ipairs(TABS) do
		local t
		if native then
			t = W.Frame("Button", NAME .. "Tab" .. i, f, "PanelTabButtonTemplate")
			f.Tabs = f.Tabs or {}
			local found = false
			for _, x in ipairs(f.Tabs) do if x == t then found = true end end
			if not found then table.insert(f.Tabs, t) end
		else
			t = W.Button(f, LABEL[key], 80, 22)
		end
		t:SetID(i)
		t.tabKey = key
		t:SetScript("OnClick", function(self)
			W.Sound("IG_CHARACTER_INFO_TAB")
			QL:Open(self.tabKey)
		end)
		t:SetScript("OnEnter", function(self)
			if not GameTooltip then return end
			local badge = QL.Badge(self.tabKey)
			GameTooltip:SetOwner(self, "ANCHOR_TOP")
			GameTooltip:SetText(LABEL[self.tabKey])
			local tips = { quests = "Today: your next 10 minutes, what to sell, farming, wagers to place, holds, crafting and alerts.",
				wagers = "Each wager's odds and gold at stake. Place or Skip.",
				flips = "Bargains to grab, and items listed under what a merchant pays.",
				bags = "What all your characters hold, and what it's worth.",
				arena = "The Gurubashi Arena's best strategies, and Gladiators to hire.",
				scout = "Scout report findings waiting for your decision." }
			GameTooltip:AddLine(tips[self.tabKey], 1, 1, 1, true)
			if badge > 0 then GameTooltip:AddLine(badge .. " waiting for you.", 1, 0.82, 0) end
			GameTooltip:Show()
		end)
		t:SetScript("OnLeave", function() if GameTooltip then GameTooltip:Hide() end end)
		t:ClearAllPoints()
		if i == 1 then
			t:SetPoint("TOPLEFT", f, "BOTTOMLEFT", 11, 2)
		else
			t:SetPoint("TOPLEFT", f.tabButtons[i - 1], "TOPRIGHT", native and 3 or 4, 0)
		end
		f.tabButtons[i] = t
	end
	f.nativeTabs = native and true or false
	if native then
		f.minTabWidth, f.maxTabWidth = 62, 120
		pcall(PanelTemplates_SetNumTabs, f, #TABS)
	end
end

local function build()
	local f, tpl = W.Frame("Frame", NAME, UIParent, "ButtonFrameTemplate", "BackdropTemplate")
	win = f
	QL.frame = f
	f.template = tpl
	f:Hide()
	f:SetFrameStrata("HIGH")
	if f.SetToplevel then f:SetToplevel(true) end
	f:SetClampedToScreen(true)
	f:EnableMouse(true)
	f:SetMovable(true)
	f:SetResizable(true)
	W.SetResizeBounds(f, W_MIN, H_MIN, W_MAX, H_MAX)
	f:RegisterForDrag("LeftButton")
	f:SetScript("OnDragStart", function(self) self:StartMoving() end)
	f:SetScript("OnDragStop", function(self) self:StopMovingOrSizing(); saveFrame() end)
	W.Decorate(f, tpl, "Goblin Ledger")
	if f.SetPortraitToAsset then
		pcall(f.SetPortraitToAsset, f, W.COIN_ICON)
	else
		local icon = f:CreateTexture(nil, "ARTWORK")
		icon:SetSize(36, 36)
		icon:SetPoint("TOPLEFT", f, "TOPLEFT", 10, -8)
		icon:SetTexture(W.COIN_ICON)
		f.portraitIcon = icon
	end
	W.CloseOnEscape(NAME)
	-- header: the reserve goal's bar (or, with no goal, your level against 60), War Chest, data age, today's headline
	local left = tpl == "ButtonFrameTemplate" and 64 or 54
	f.goal = W.Bar(f, 230, 14)
	f.goal:SetPoint("TOPLEFT", f, "TOPLEFT", left, -29)
	f.goal:EnableMouse(true)
	f.goal:SetScript("OnEnter", function(self)
		if not GameTooltip then return end
		local g = WG.GoalInfo()
		if g then
			GameTooltip:SetOwner(self, "ANCHOR_BOTTOM")
			GameTooltip:SetText(g.name or "Reserve goal")
			GameTooltip:AddLine(string.format("%s of %s across your characters: %s to go.", coins(g.have), coins(g.need), coins(g.togo)), 1, 1, 1, true)
			GameTooltip:AddLine("Goal first: wagers never touch this gold.", 0.6, 0.9, 1, true)
			GameTooltip:Show()
			return
		end
		local lv = QL.Leveling()
		if not lv then return end
		GameTooltip:SetOwner(self, "ANCHOR_BOTTOM")
		GameTooltip:SetText(string.format("Level %d of %d", lv.level, lv.target))
		local sub = QL.LevelingSub(lv)
		if sub then GameTooltip:AddLine(sub:gsub("^%l", string.upper) .. ".", 1, 1, 1, true) end
		for i, line in ipairs(QL.LevelingDetail(lv)) do
			if i > 1 then GameTooltip:AddLine(line, 0.6, 0.9, 1, true) end
		end
		GameTooltip:Show()
	end)
	f.goal:SetScript("OnLeave", function() if GameTooltip then GameTooltip:Hide() end end)
	f.chest = W.Text(f, "GameFontHighlightSmall", "LEFT")
	f.chest:SetPoint("LEFT", f.goal, "RIGHT", 12, 0)
	f.age = W.Text(f, "GameFontDisableSmall", "RIGHT")
	f.age:SetPoint("TOPRIGHT", f, "TOPRIGHT", -36, -31)
	f.gear = CreateFrame("Button", nil, f)
	f.gear:SetSize(18, 18)
	f.gear:SetPoint("TOPRIGHT", f, "TOPRIGHT", -12, -28)
	f.gear:SetNormalTexture("Interface\\Buttons\\UI-OptionsButton")
	f.gear:SetHighlightTexture("Interface\\Buttons\\UI-Common-MouseHilight", "ADD")
	f.gear:SetScript("OnClick", function() if WG.Options then WG.Options:Open() end end)
	f.gear:SetScript("OnEnter", function(self)
		if not GameTooltip then return end
		GameTooltip:SetOwner(self, "ANCHOR_LEFT")
		GameTooltip:SetText("Goblin Ledger settings")
		GameTooltip:AddLine("Auction house panel, toast, login summary, tooltips, minimap button, scale.", 1, 1, 1, true)
		GameTooltip:Show()
	end)
	f.gear:SetScript("OnLeave", function() if GameTooltip then GameTooltip:Hide() end end)
	f.headline = W.Text(f, "GameFontHighlightSmall", "LEFT")
	f.headline:SetPoint("TOPLEFT", f, "TOPLEFT", left, -46)
	f.headHit = CreateFrame("Frame", nil, f)
	f.headHit:SetPoint("TOPLEFT", f.headline, "TOPLEFT", 0, 2)
	f.headHit:SetPoint("BOTTOMRIGHT", f.headline, "BOTTOMRIGHT", 0, -2)
	f.headHit:EnableMouse(true)
	f.headHit:SetScript("OnEnter", function(self)
		if not (GameTooltip and f.headFull) then return end
		GameTooltip:SetOwner(self, "ANCHOR_BOTTOM")
		GameTooltip:SetText("Today", 1, 0.82, 0)
		GameTooltip:AddLine(f.headFull, 1, 1, 1, true)
		GameTooltip:Show()
	end)
	f.headHit:SetScript("OnLeave", function() if GameTooltip then GameTooltip:Hide() end end)
	-- the page: a strip (summary + sort), column titles, the list
	f.inset = f.Inset
	if not f.inset then
		f.inset = CreateFrame("Frame", nil, f)
		f.inset:SetPoint("TOPLEFT", f, "TOPLEFT", 8, -60)
		f.inset:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", -8, 26)
		local bg = f.inset:CreateTexture(nil, "BACKGROUND")
		bg:SetAllPoints()
		bg:SetColorTexture(0, 0, 0, 0.35)
	end
	W.Parchment(f.inset, 3)
	f.strip = W.Text(f.inset, "GameFontNormal", "LEFT")
	f.strip:SetTextColor(W.INK_GOLD[1], W.INK_GOLD[2], W.INK_GOLD[3])
	f.strip:SetPoint("TOPLEFT", f.inset, "TOPLEFT", 8, -7)
	f.sort = W.Button(f.inset, "Sort", 140, 20)
	f.sort:SetPoint("TOPRIGHT", f.inset, "TOPRIGHT", -5, -2)
	f.sort:SetScript("OnClick", function() QL:NextSort() end)
	f.cols = W.NewRow(f.inset, nil)
	f.cols:EnableMouse(false)
	f.cols:SetPoint("TOPLEFT", f.inset, "TOPLEFT", 3, -STRIP_H)
	f.list = W.List(f.inset, NAME .. "List")
	f.list.onAction = onAction
	f.list.onSearch = onSearch
	QL.list = f.list
	-- footer: status line, "send now", resize grip
	f.status = W.Text(f, "GameFontHighlightSmall", "LEFT")
	f.status:SetPoint("BOTTOMLEFT", f, "BOTTOMLEFT", 12, 8)
	f.send = W.Button(f, "Send now", 86, 20)
	f.send:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", -24, 4)
	f.send:SetScript("OnClick", function()
		local reload = (C_UI and C_UI.Reload) or ReloadUI
		if reload then reload() end
	end)
	f.send:SetScript("OnEnter", function(self)
		if not GameTooltip then return end
		GameTooltip:SetOwner(self, "ANCHOR_TOP")
		GameTooltip:SetText("Send your decisions now")
		GameTooltip:AddLine("Reloads your interface: the game saves your clicks and the Mac sync uploads them within a minute or two.", 1, 1, 1, true)
		GameTooltip:Show()
	end)
	f.send:SetScript("OnLeave", function() if GameTooltip then GameTooltip:Hide() end end)
	f.send:Hide()
	f.grip = CreateFrame("Button", nil, f)
	f.grip:SetSize(16, 16)
	f.grip:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", -4, 4)
	f.grip:SetNormalTexture("Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Up")
	f.grip:SetHighlightTexture("Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Highlight")
	f.grip:SetPushedTexture("Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Down")
	f.grip:SetScript("OnMouseDown", function() f:StartSizing("BOTTOMRIGHT") end)
	f.grip:SetScript("OnMouseUp", function() f:StopMovingOrSizing(); saveFrame(); QL:Layout() end)
	makeTabs(f)
	f:SetScript("OnSizeChanged", function() QL:Layout() end)
	f:SetScript("OnShow", function() W.Sound("IG_SPELLBOOK_OPEN") end)
	f:SetScript("OnHide", function() W.Sound("IG_SPELLBOOK_CLOSE"); if GameTooltip then GameTooltip:Hide() end end)
	W.RestorePosition(f, "ledger", DEFAULT_POINT, W_DEF, H_DEF)
	QL:ApplyScale()
	QL:Layout()   -- widths before the first text goes in (the game sends OnSizeChanged a frame later)
end

function QL:ApplyScale()
	if win then win:SetScale(WG.UI().scale or 1) end
end

-- Sizes from the window's size, so it lays out right the first time and while you drag the corner.
function QL:Layout()
	if not win then return end
	local w, h = win:GetWidth(), win:GetHeight()
	if not w or w <= 0 then w, h = W_DEF, H_DEF end
	local left = win.template == "ButtonFrameTemplate" and 64 or 54
	win.headline:SetWidth(w - left - 16)
	win.chest:SetWidth(math.max(60, w - left - 230 - 12 - 120))
	local iw, ih = w - 10 - 6, h - 60 - 26
	win.status:SetWidth(math.max(60, w - 12 - 86 - 24 - 20))   -- never under "Send now" or the grip
	local colsH = self.cols and COLS_H or 0
	local stripW = math.max(60, iw - 160)
	win.strip:SetWidth(stripW)
	local two = W.Measure(win.strip:GetText() or "", "GameFontNormal") > stripW
	if win.strip.SetWordWrap then win.strip:SetWordWrap(two) end
	if win.strip.SetMaxLines then win.strip:SetMaxLines(two and 2 or 1) end
	win.strip.wrapLines = two and 2 or 1
	local stripH = two and STRIP2_H or STRIP_H
	win.cols:ClearAllPoints()
	win.cols:SetPoint("TOPLEFT", win.inset, "TOPLEFT", 3, -stripH)
	win.list.frame:ClearAllPoints()
	win.list.frame:SetPoint("TOPLEFT", win.inset, "TOPLEFT", 3, -(stripH + colsH))
	win.list:SetSize(iw - 6, ih - stripH - colsH - 4)
	win.list:Layout()
	if self.cols then
		local cw = win.list.rowWidth or (iw - 6)
		win.cols:SetWidth(cw)
		W.DrawRow(win.cols, { kind = "header", text = "Item", cols = self.cols, height = COLS_H }, cw)
		win.cols:Show()
	else
		win.cols:Hide()
	end
end

local function renderHeader()
	local d = WG.Data()
	local p = d.plan or {}
	local g = WG.GoalInfo()
	local lv = not g and QL.Leveling()
	if g then
		W.SetBar(win.goal, g.pr, { 0.85, 0.68, 0.1 }, string.format("%s %s / %s", g.short or "Goal",
			W.Plain(coins(g.have)), W.Plain(coins(g.need))))
		win.goal:Show()
	elseif lv then
		-- no reserve goal (riding bought, Dec 12): the bar is your level against the target, blue like the XP bar
		local label = string.format("Level %d / %d", lv.level, lv.target)
		if lv.byLabel then label = label .. " · raid " .. lv.byLabel end
		W.SetBar(win.goal, lv.level / lv.target, { 0.35, 0.45, 0.95 }, label)
		win.goal:Show()
	else
		win.goal:Hide()
	end
	local c = WG.ChestInfo()
	if c and c.paused then
		win.chest:SetText(W.Color(W.LIGHT.YELLOW, "War Chest opens after " .. ((c.paused.s and c.paused.s ~= "") and c.paused.s or "your goal")))
	elseif c then
		local txt = "War Chest (play money) " .. WG.ChestFree(c)
		if c.spent and c.spent > 0 then
			txt = "War Chest " .. WG.ChestFree(c) .. W.Color(W.LIGHT.GRAY, " (" .. W.Plain(coins(c.spent)) .. " spent)")
		end
		win.chest:SetText(txt)
	else
		win.chest:SetText("")
	end
	local age = "data " .. WG.AgeText(d.dataAsOf)
	win.age:SetText(WG.DataStale() and W.Color("ff9a40", age) or age)
	local head = WG.Headline()
	if head == "" then head = "No quests yet: the sync hasn't downloaded data." end
	if p.minutes and p.minutes > 0 then head = head .. string.format(" (~%d min)", p.minutes) end
	win.headFull = head
	-- one line, never under the controls: shortened to fit, the whole text in the tooltip
	local room = win.headline:GetWidth() or 0
	if room > 0 and W.Measure(head, "GameFontHighlightSmall") > room then
		local cut = head
		while #cut > 8 and W.Measure(cut .. "...", "GameFontHighlightSmall") > room do cut = cut:sub(1, #cut - 4) end
		head = cut:gsub("%s+%S*$", "") .. "..."
	end
	win.headline:SetText(head)
end

-- Tabs that only show when they hold something for you (owner, Dec 26: "Clean up the in game addon ui"): the Arena
-- when Gladiators wait to be hired, the Scout when findings wait. /gl arena and /gl scout still open them.
local QUIET = { arena = true, scout = true }
function QL.TabShown(key)
	return not QUIET[key] or key == QL.tab or QL.Badge(key) > 0
end

local function renderTabs()
	local prev
	for i, key in ipairs(TABS) do
		local t = win.tabButtons[i]
		if QL.TabShown(key) then
			t:Show()
			if prev then
				t:ClearAllPoints()
				t:SetPoint("TOPLEFT", prev, "TOPRIGHT", win.nativeTabs and 3 or 4, 0)
			end
			prev = t
		else
			t:Hide()
		end
		local n = QL.Badge(key)
		local label = LABEL[key]
		if n > 0 and key ~= "quests" then label = label .. " (" .. n .. ")" end
		t:SetText(label)
		if win.nativeTabs and PanelTemplates_TabResize then pcall(PanelTemplates_TabResize, t, 0, nil, 62, 120) end
		if not win.nativeTabs then
			if key == QL.tab then t:LockHighlight() else t:UnlockHighlight() end
		end
	end
	if win.nativeTabs then
		for i, key in ipairs(TABS) do
			if key == QL.tab then pcall(PanelTemplates_SetTab, win, i) end
		end
	end
end

local function renderNow(keep)
	renderHeader()
	renderTabs()
	local rows, meta = BUILDERS[QL.tab]()
	meta = meta or {}
	QL.rows, QL.meta = rows, meta
	win.strip:SetText(meta.strip or "")
	local key, label = sortKey(QL.tab)
	if key then
		win.sort:SetText("Sort: " .. label)
		win.sort:Show()
	else
		win.sort:Hide()
	end
	QL.cols = meta.cols
	win.list.rows = rows
	if not keep then win.list.first = 1 end
	QL:Layout()
	local mine = WG.SessionDecisions and WG:SessionDecisions() or 0
	if mine > 0 then win.send:Show() else win.send:Hide() end
end

function QL:Render(keep)
	if not win then return end
	local ok, err = pcall(renderNow, keep)
	if not ok then
		WG:ReportError("ledger:" .. tostring(self.tab), err)
		setStatus("Something went wrong drawing this page: /gl debug writes a report.", { 1, 0.3, 0.3 })
	end
end

function QL:NextSort()
	local s = QL.SORTS[self.tab]
	if not s then return end
	local ui = WG.UI()
	local cur = sortKey(self.tab)
	local nextKey = s[1][1]
	for i, e in ipairs(s) do
		if e[1] == cur then nextKey = s[i % #s + 1][1] end
	end
	ui.sort[self.tab] = nextKey
	W.Sound("U_CHAT_SCROLL_BUTTON")
	self:Render()
end

function QL:Open(tab)
	if not win then build() end
	pcall(WG.RecordDataItems, WG)
	local ui = WG.UI()
	if not tab and ui.tab and BUILDERS[ui.tab] and not self.opened then tab = ui.tab end
	self.opened = true
	if tab and BUILDERS[tab] then
		local changed = tab ~= self.tab
		self.tab = tab
		ui.tab = tab
		if changed then setStatus("") end
	end
	win:Show()
	self:Render()
end

function QL:Close()
	if win then win:Hide() end
end

function QL:IsShown()
	return win and win:IsShown() or false
end

function QL:Toggle(tab)
	if win and win:IsShown() and (not tab or tab == self.tab) then
		win:Hide()
	else
		self:Open(tab)
	end
end

-- The rows of a page as tables (tests and /gl debug use this; nothing is drawn).
function QL:Lines(tab)
	local rows = BUILDERS[tab or self.tab]()
	return rows
end

function QL:Meta(tab)
	local _, meta = BUILDERS[tab or self.tab]()
	return meta or {}
end

function QL:ResetPosition()
	local ui = WG.UI()
	ui.frames.ledger = nil
	if win then W.RestorePosition(win, "ledger", DEFAULT_POINT, W_DEF, H_DEF); self:Layout() end
end
