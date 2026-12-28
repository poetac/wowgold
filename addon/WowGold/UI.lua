-- Goblin Ledger UI glue: the Auctionator bridge, the item tooltip line, what the panels share (today's buys, the War
-- Chest, the mount fund, the login summary), the auction house and login hooks, and the slash commands. The windows
-- are in QuestLog.lua (the ledger), AHPanel.lua (beside the auction house), Minimap.lua and Options.lua.
-- Auctionator does the auction house work: prices from its scans, searches and shopping lists go through its public
-- API (Auctionator.API.v1). Goblin Ledger adds what Auctionator doesn't know: forecasts, wagers and the plan.

local ADDON, ns = ...
local WG = ns.WG
local W = WG.W
local fmt = WG.FormatMoney
local coins = W.Coins
local CALLER = "WowGold"
local BUY_LIST = "Goblin Ledger buys"
local OLD_BUY_LIST = "WowGold buys"   -- the list's name before the rebrand; removed once if Auctionator allows it
WG.BUY_LIST = BUY_LIST

-------------------------------------------------------------------------------- Auctionator bridge
-- Auctionator's public API (v1), or nil when it isn't loaded or isn't shaped as this addon knows it. Every call into
-- it is a pcall and checks what came back: another Auctionator version must never break a screen.
local function auc()
	local a = rawget(_G, "Auctionator")
	local api = type(a) == "table" and type(a.API) == "table" and a.API.v1
	return type(api) == "table" and api or nil
end
WG.Auctionator = auc

-- Auctionator's latest scanned minimum for an item, and how many days old that scan is (nil when unknown)
function WG.AuctionatorPrice(itemID)
	local api = auc()
	if not (api and itemID and type(api.GetAuctionPriceByItemID) == "function") then return nil end
	local ok, price = pcall(api.GetAuctionPriceByItemID, CALLER, itemID)
	if not ok or type(price) ~= "number" or price ~= price then return nil end
	local age
	if type(api.GetAuctionAgeByItemID) == "function" then
		local ok2, a = pcall(api.GetAuctionAgeByItemID, CALLER, itemID)
		if ok2 and type(a) == "number" then age = a end
	end
	return price, age
end

-- Rebuild Auctionator's "Goblin Ledger buys" shopping list from today's buys (WG.BuyList: the staked wagers you haven't
-- skipped, with the card's quantity and max price): exact names. The list is managed by Goblin Ledger and replaced on
-- every auction house visit and after every Place or Skip, so don't add your own items to it.
function WG:SyncShoppingList(quiet)
	local api = auc()
	if not (api and api.CreateShoppingList and api.ConvertToSearchString) then
		if not quiet then WG:Print("Auctionator isn't loaded, so there's no shopping list to update.") end
		return false
	end
	if api.DeleteShoppingList and WowGoldDB and not WowGoldDB.oldListRemoved then
		pcall(api.DeleteShoppingList, CALLER, OLD_BUY_LIST)
		WowGoldDB.oldListRemoved = true
	end
	local terms, seen = {}, {}
	for _, e in ipairs(WG.BuyList()) do
		if e.n and not seen[e.n] and (e.q or 0) > 0 then
			local ok, str = pcall(api.ConvertToSearchString, CALLER, {
				searchString = e.n, isExact = true, maxPrice = (e.p and e.p > 0) and e.p or nil, quantity = e.q,
			})
			if ok and str then
				seen[e.n] = true
				table.insert(terms, str)
			end
		end
	end
	if #terms == 0 then
		-- nothing to buy: an empty list (when Auctionator allows it), so yesterday's buys don't linger
		if api.DeleteShoppingList then pcall(api.DeleteShoppingList, CALLER, BUY_LIST) end
		if not quiet then WG:Print("Nothing to buy in today's quests.") end
		return false
	end
	local ok, err = pcall(api.CreateShoppingList, CALLER, BUY_LIST, terms)
	if not ok then
		WG:Debug("CreateShoppingList failed: " .. tostring(err))
		return false
	end
	if not quiet then WG:Print(string.format('Auctionator list "%s" now has %d items with your max prices.', BUY_LIST, #terms)) end
	return true
end

-------------------------------------------------------------------------------- searching (your click, Auctionator's search)
function WG.SearchAH(name)
	if not name then return false end
	local api = auc()
	if api and api.MultiSearchExact then
		-- results show up in Auctionator's Shopping tab, with its buy buttons
		local ok = pcall(api.MultiSearchExact, CALLER, { name })
		if ok then return true end
	end
	local f = _G.AuctionHouseFrame
	if f and f:IsShown() and f.SearchBar and f.SearchBar.SearchBox then
		local ok = pcall(function()
			f.SearchBar.SearchBox:SetText(name)
			if f.SearchBar.StartSearch then f.SearchBar:StartSearch() end
		end)
		return ok
	end
	return false
end

function WG.SearchAll(names)
	local api = auc()
	if not (api and api.MultiSearchExact and names and #names > 0) then return false end
	return pcall(api.MultiSearchExact, CALLER, names) and true or false
end

function WG.SearchHint()
	if WG.atAH then return auc() and "Click: search it in Auctionator." or "Click: search it at the auction house." end
	return "Click it with the auction house open to search it."
end

-------------------------------------------------------------------------------- the item tooltip: one line, two at most
local function ageText(epoch)
	if not epoch or epoch == 0 then return "no data" end
	local h = (time() - epoch) / 3600
	if h < 1.5 then return "fresh" end
	if h < 48 then return string.format("%dh old", math.floor(h)) end
	return string.format("%dd old", math.floor(h / 24))
end
WG.AgeText = ageText

-- Today's headline without its empty counts: "6 to sell, 0 to buy, 0 cooldowns, 0 alerts" reads "6 to sell".
function WG.Headline()
	local p = WG.Data().plan or {}
	local h = type(p.headline) == "string" and p.headline or ""
	local keep = {}
	for part in h:gmatch("[^,]+") do
		part = part:gsub("^%s+", ""):gsub("%s+$", "")
		if part ~= "" and not part:match("^0 ") then table.insert(keep, part) end
	end
	if #keep == 0 and h ~= "" then return "Nothing to do on the market today" end
	return table.concat(keep, ", ")
end

-- The War Chest's free gold in words: "4g free", "all in use" when nothing is left.
function WG.ChestFree(c)
	if not c then return "" end
	if (c.left or 0) <= 0 then return "all in use" end
	return W.Coins(c.left) .. " free"
end

-- Data older than this many hours is stale: the login line, the ledger's header and page, and the auction house panel
-- say so (the Mac sync uploads and downloads about every 15 minutes while the Mac is awake).
WG.STALE_HOURS = 36
function WG.DataStale()
	local d = WG.Data()
	if not d.dataAsOf or d.dataAsOf <= 0 then return false end
	return (time() - d.dataAsOf) / 3600 > WG.STALE_HOURS
end

local function wagerFor(itemID)
	for _, w in ipairs(WG.Data().wagers or {}) do
		if w.i == itemID and (w.q or 0) > 0 then return w end
	end
	return nil
end

-- The lines Goblin Ledger adds to an item's tooltip: {left, right, r, g, b} (nil when it has nothing to say).
function WG.TooltipLines(itemID)
	if not itemID then return nil end
	local d = WG.Data()
	local p = d.prices and d.prices[itemID]
	local out = {}
	local under, vendor = false, nil
	if WG.Merchant and WG.AuctionatorPrice(itemID) then
		local r = WG.Merchant.Check(itemID)
		if r and not r.unconfirmed then under, vendor = true, r.vendor end
	end
	if p and p.m then
		local chg = p.c and string.format(" (%+.0f%% 24h)", p.c / 10) or ""
		table.insert(out, { "|cffc9a227Goblin Ledger|r market", fmt(p.m) .. chg, 1, 1, 1 })
	end
	-- the one thing worth a second line, most urgent first
	local t = d.targets and d.targets[itemID]
	local w = wagerFor(itemID)
	local f = d.forecasts and d.forecasts[itemID]
	if under then
		table.insert(out, { "  Merchant floor " .. fmt(vendor), "AH under it: vendor, don't post", 1, 0.5, 0.25 })
	elseif w then
		table.insert(out, { "  Wager", "buy max " .. fmt(w.e) .. ", sell " .. fmt(w.t) .. ((w.by and w.by > 0) and (" by " .. W.When(w.by)) or ""), 1, 0.82, 0.2 })
	elseif t and t.t then
		table.insert(out, { "  Your target", fmt(t.t) .. ((t.d and t.d > 0) and (" by " .. W.When(t.d)) or ""), 1, 0.82, 0.2 })
	elseif f and f.b and p then
		table.insert(out, { "  Forecast", fmt(f.b) .. " by " .. W.When(f.d), 0.6, 0.9, 1 })
	end
	local kit = WG.Consumables and WG.Consumables.TooltipLine(itemID)
	if kit then table.insert(out, kit) end
	if #out == 0 then return nil end
	return out
end

local function addItemLines(tooltip, itemID, link, data)
	if not (itemID and tooltip and tooltip.AddDoubleLine) then return end
	local ui = WG.UI()
	local lines = ui.tooltip and WG.TooltipLines(itemID) or nil
	-- gear: disenchant, auction or vendor (Loot.lua)
	local loot = ui.lootHint and WG.Loot and WG.Loot.TooltipLine(itemID, link, WG.Loot.BoundIn(data, tooltip))
	if loot then lines = lines or {}; table.insert(lines, loot) end
	if not lines then return end
	for _, l in ipairs(lines) do tooltip:AddDoubleLine(l[1], l[2], l[3], l[4], l[5], l[3], l[4], l[5]) end
end

local function onItemTooltip(tooltip, data)
	local itemID = data and (data.id or data.itemID)
	local link = data and type(data.hyperlink) == "string" and data.hyperlink or nil
	if not link and tooltip and tooltip.GetItem then
		local ok, _, l = pcall(tooltip.GetItem, tooltip)
		if ok and type(l) == "string" then link = l end
	end
	if not itemID and link then itemID = tonumber(link:match("item:(%d+)")) end
	local ok, err = pcall(addItemLines, tooltip, itemID, link, data)
	if not ok and WG.ReportError then WG:ReportError("tooltip", err) end
end

if TooltipDataProcessor and TooltipDataProcessor.AddTooltipPostCall and Enum and Enum.TooltipDataType then
	TooltipDataProcessor.AddTooltipPostCall(Enum.TooltipDataType.Item, onItemTooltip)
	WG.tooltipHook = "TooltipDataProcessor"
elseif GameTooltip and GameTooltip.HookScript then
	GameTooltip:HookScript("OnTooltipSetItem", function(self) onItemTooltip(self, nil) end)
	if ItemRefTooltip then ItemRefTooltip:HookScript("OnTooltipSetItem", function(self) onItemTooltip(self, nil) end) end
	WG.tooltipHook = "OnTooltipSetItem"
end

-------------------------------------------------------------------------------- what the panels share
-- All your characters' gold (this one live, the others as last seen).
function WG.TotalGold()
	local total, me = 0, WG.Char and WG.Char()
	for _, ch in pairs((WowGoldDB and WowGoldDB.chars) or {}) do
		local m = ch.money
		if ch == me and GetMoney then m = GetMoney() end
		if type(m) == "number" then total = total + m end
	end
	return total
end

-- Gold that counts toward the reserve goal: all of it except the War Chest's free part (play money, set aside on
-- purpose). The dashboard and Nixxle count the same way (plan.riding_fund), so every screen shows one fund. While
-- the War Chest waits for a goal it holds nothing and all your gold counts.
function WG.GoalGold()
	local total = WG.TotalGold()
	local c = WG.ChestInfo and WG.ChestInfo()
	if c and not c.paused then total = math.max(0, total - (c.left or 0)) end
	return total
end

-- The reserve goal (the mount): how far your gold is, live.
function WG.GoalInfo()
	local g = (WG.Data().plan or {}).goal
	if type(g) ~= "table" or not g.g or g.g <= 0 then return nil end
	local have = WG.GoalGold()
	local short = g.s
	if not short or short == "" then short = (g.n or "Goal"):gsub("%s*%(.*%)%s*$", "") end
	return { name = g.n, short = short, need = g.g, have = have, pr = math.min(1, have / g.g), togo = math.max(0, g.g - have) }
end

-- Today's buys: one list for the Quests page, the auction house panel and Auctionator's shopping list. The staked wager
-- cards (qty > 0) you haven't skipped (here, in Discord, or carried on the card), with the card's quantity and max
-- price. Only when the data file has no staked cards (an older one) do the plan's buys and long shots stand in.
function WG.BuyList()
	local d = WG.Data()
	local p = d.plan or {}
	local out, seen = {}, {}
	if WG.ChestPaused() then return out end   -- the War Chest waits for a goal: nothing to buy with it
	local function decided(id, card)
		if not id then return card end
		local mine = WG:DecisionFor(id)
		if mine then return mine.action end
		local remote = d.done and d.done[id]
		if type(remote) == "string" then return remote end
		return card
	end
	local function add(e, long, src)
		if type(e) ~= "table" or not e.i or seen[e.i] or (e.q or 0) <= 0 then return end
		if (e.hq or 0) > 0 then seen[e.i] = true; return end   -- a wager on it is already yours: nothing more to buy
		local action = decided(e.id, e.dc)
		seen[e.i] = true
		if action == "skip" then return end
		table.insert(out, { i = e.i, n = e.n, q = e.q, p = e.e or e.p, t = e.t, by = e.by, w = e.w, id = e.id,
			placed = action == "place", long = long, src = src })
	end
	for _, w in ipairs(d.wagers or {}) do add(w, w.k == "wild-cap", "wager") end
	if #out == 0 and next(seen) == nil then
		for _, b in ipairs(p.buy or {}) do add(b, false, "plan") end
		for _, w in ipairs(p.wild or {}) do add(w, true, "plan") end
	end
	local order = {}
	for i, e in ipairs(out) do order[e] = i end
	table.sort(out, function(a, b)
		if a.placed ~= b.placed then return a.placed end
		if a.long ~= b.long then return not a.long end
		return order[a] < order[b]
	end)
	return out
end

-- The War Chest can wait for a goal (the owner's choice): {u = goal id, n = name, g = gold, s = "riding"} or nil.
function WG.ChestPaused()
	local wc = (WG.Data().plan or {}).wc
	local p = type(wc) == "table" and wc.p
	return type(p) == "table" and p or nil
end

function WG.PausedText()
	local p = WG.ChestPaused()
	if not p then return nil end
	return "War Chest opens after " .. ((p.s and p.s ~= "") and p.s or "your goal") .. "; the training dummy keeps learning"
end

-- The War Chest: free per the last sync, less what you've bought of today's buys since (the log says).
function WG.ChestInfo()
	local d = WG.Data()
	local wc = (d.plan or {}).wc
	if type(wc) ~= "table" or wc.a == nil then return nil end
	local items = {}
	for _, b in ipairs(WG.BuyList()) do items[b.i] = true end
	local spent, since = 0, d.generated or 0
	local log = WowGoldDB and WowGoldDB.log or {}
	for i = #log, 1, -1 do
		local e = log[i]
		if (e.t or 0) < since then break end
		if e.e == "buy" and e.item and items[e.item] then
			spent = spent + (e.total or ((e.unit or 0) * (e.qty or 1)))
		end
	end
	-- np: buys on a card's tip without Place (capital.link placed_only): not wagers, so not in the chest
	local np = type(wc.np) == "table" and (wc.np.n or 0) > 0 and wc.np or nil
	return { budget = wc.b, free = wc.a, staked = wc.s, spent = spent, left = math.max(0, wc.a - spent), paused = WG.ChestPaused(),
		unplaced = np }
end

-- What needs you today (badges, tooltips, the login line).
function WG.TodoCounts()
	local d = WG.Data()
	local QL = WG.QuestLog
	local t = { wagers = 0, scout = 0, sell = #((d.plan or {}).sell or {}), buy = #WG.BuyList(),
		alerts = #((d.plan or {}).alerts or {}) }
	if QL then
		t.wagers = QL.Badge("wagers")
		t.scout = QL.Badge("scout") + QL.Badge("arena")
	end
	return t
end

-- From "Your next 10 minutes": "riding 14g / 100g (~12 days) · today: post 6 items (~29s), skin Thick Leather", or
-- with no riding goal "level 44 of 60 by ~Jan 9 · +12g this week · today: ...".
local function next10Lines(n10)
	local QL = WG.QuestLog
	local parts = {}
	local r = QL and QL.Riding and QL.Riding()
	if r then
		local eta = (r.eta and r.eta > 0) and string.format(" (~%d day%s)", math.ceil(r.eta), math.ceil(r.eta) == 1 and "" or "s")
			or (r.eta == 0 and " (you have the gold)" or "")
		table.insert(parts, "riding " .. fmt(r.have) .. " / " .. fmt(r.goal) .. eta)
	end
	-- no riding goal (bought Dec 12): the level goal and the week's gold lead the line instead
	local lv = not r and QL and QL.Leveling and QL.Leveling()
	if lv then
		local s = string.format("level %d of %d", lv.level, lv.target)
		if lv.togo == 0 then
			s = s .. " reached"
		elseif lv.eta and lv.pace and lv.etaLabel then
			s = s .. " by ~" .. lv.etaLabel
		elseif lv.byLabel then
			s = s .. " by " .. lv.byLabel
		end
		table.insert(parts, s)
		local gd = QL.Gold and QL.Gold()
		if gd and gd.week then
			table.insert(parts, (gd.week > 0 and "+" or "") .. fmt(gd.week) .. " this week")
		end
	end
	local liveLv = QL and QL.Leveling and QL.Leveling()
	local liveGd = QL and QL.Gold and QL.Gold()
	local steps = {}
	for _, st in ipairs(n10.steps or {}) do
		if #steps >= 2 then break end
		-- the riding step is the line's own first part (live gold): not said twice ("riding 10g / 90g ... riding: 10g of 90g")
		-- the leveling and gold steps are said by the live rows (and, with no riding goal, by the line's lead)
		if st.k ~= "riding" and not (st.k == "leveling" and liveLv) and not (st.k == "gold" and liveGd) then
			local t = (st.t or ""):gsub("^%u", string.lower)
			if st.g and st.g ~= 0 then t = t .. " (~" .. fmt(st.g) .. ")" end
			table.insert(steps, t)
		end
	end
	if #steps > 0 then table.insert(parts, "today: " .. table.concat(steps, ", ")) end
	if #parts == 0 then return nil end
	local lines = { table.concat(parts, " · ") }
	local t = WG.TodoCounts()
	local also = {}
	if t.wagers > 0 then table.insert(also, t.wagers .. " wager" .. (t.wagers == 1 and "" or "s") .. " to decide") end
	if t.scout > 0 then table.insert(also, t.scout .. " scout finding" .. (t.scout == 1 and "" or "s")) end
	local d = WG.Data()
	local age = d.dataAsOf and d.dataAsOf > 0 and (time() - d.dataAsOf) / 3600 or nil
	local tail = ""
	if not age or age > WG.STALE_HOURS then tail = " Data is " .. ageText(d.dataAsOf) .. ": is the Mac sync running?" end
	if #also > 0 then
		table.insert(lines, "Also: " .. table.concat(also, ", ") .. "." .. tail .. " /gl")
	else
		lines[1] = lines[1] .. "." .. tail .. " /gl"
	end
	return lines
end

-- The login summary, two lines at most: "Your next 10 minutes" when the data file has it, else gold to the goal and
-- what's waiting today.
function WG.SummaryLines()
	local d = WG.Data()
	local p = d.plan or {}
	if type(p.n10) == "table" then
		local ok, lines = pcall(next10Lines, p.n10)
		if ok and lines then return lines end
	end
	local lines = {}
	local g = WG.GoalInfo()
	if g then
		if g.togo > 0 then
			table.insert(lines, string.format("%s: %s of %s (%s), %s to go.", g.short, coins(g.have), coins(g.need), W.Pct(g.pr), coins(g.togo)))
		else
			table.insert(lines, string.format("%s: %s saved. You can afford it!", g.short, coins(g.have)))
		end
	end
	local t = WG.TodoCounts()
	local parts = {}
	if t.sell > 0 then table.insert(parts, "sell " .. t.sell) end
	if t.buy > 0 then table.insert(parts, "buy " .. t.buy) end
	if t.wagers > 0 then table.insert(parts, "decide " .. t.wagers .. " wager" .. (t.wagers == 1 and "" or "s")) end
	if t.scout > 0 then table.insert(parts, t.scout .. " scout finding" .. (t.scout == 1 and "" or "s")) end
	if t.alerts > 0 then table.insert(parts, t.alerts .. " alert" .. (t.alerts == 1 and "" or "s")) end
	local minutes = (p.minutes and p.minutes > 0) and string.format(" (~%d min)", p.minutes) or ""
	local today
	if #parts > 0 then today = "Today" .. minutes .. ": " .. table.concat(parts, ", ") .. "."
	else today = "Nothing to do today." end
	local age = d.dataAsOf and d.dataAsOf > 0 and (time() - d.dataAsOf) / 3600 or nil
	if not age then today = today .. " No data yet: is the Mac sync running?"
	elseif age > WG.STALE_HOURS then today = today .. string.format(" Data is %s: is the Mac sync running?", ageText(d.dataAsOf)) end
	table.insert(lines, today .. " /gl")
	return lines
end

-------------------------------------------------------------------------------- auction house visits
-- Until the Blizzard API collector runs, the toolkit's prices come from Auctionator scans: nudge for a fresh one
-- (once a day, only when the data is old). Scanning is Auctionator's own button; Goblin Ledger never scans or clicks.
local function nudgeScan()
	local d = WG.Data()
	if d.src ~= "auctionator" or not d.dataAsOf or d.dataAsOf == 0 then return end
	local hours = (time() - d.dataAsOf) / 3600
	if hours < 20 then return end
	local today = date("%Y-%m-%d")
	WowGoldDB.scanNudge = WowGoldDB.scanNudge or {}
	if WowGoldDB.scanNudge.day == today then return end
	WowGoldDB.scanNudge.day = today
	if auc() then
		WG:Print(string.format("Prices are from a scan %d hours old. While you're here, Auctionator's Full Scan button keeps them fresh until the Blizzard API is set up.", math.floor(hours)))
	else
		WG:Print(string.format("Prices are %d hours old. Auctionator isn't loaded, so nothing is scanning the auction house.", math.floor(hours)))
	end
end
WG.NudgeScan = nudgeScan

function WG:OnAuctionHouse(open)
	local ui = WG.UI()
	WG.atAH = open and true or false
	if open then
		pcall(WG.SyncShoppingList, WG, true)
		if WG.Consumables then pcall(WG.Consumables.SyncList, true) end
		pcall(nudgeScan)
		if not ui.ahPanel and WG.Merchant then
			-- no panel: what in your bags a merchant pays more for goes to chat instead
			local ok, msg = pcall(WG.Merchant.ChatSummary)
			if ok and msg then WG:Print(msg) end
		end
	end
	if WG.Consumables then pcall(WG.Consumables.OnAuctionHouse, open) end
	if WG.WagerBuy then pcall(WG.WagerBuy.OnAuctionHouse, open) end
	if WG.AHPanel then
		local ok, err = pcall(WG.AHPanel.OnAuctionHouse, WG.AHPanel, open)
		if not ok then WG:ReportError("ahpanel", err) end
	end
	if WG.QuestLog then
		if open and ui.ledgerAtAH then
			WG.QuestLog:Open("quests")
			WG.ledgerOpenedAtAH = true
		elseif not open and WG.ledgerOpenedAtAH then
			WG.QuestLog:Close()
			WG.ledgerOpenedAtAH = false
		elseif WG.QuestLog:IsShown() then
			WG.QuestLog:Render(true)   -- click-to-search hints change with the auction house
		end
	end
end

-------------------------------------------------------------------------------- login and live updates
function WG:OnLogin()
	if WG.MinimapButton then pcall(WG.MinimapButton.Create, WG.MinimapButton) end
	if WG.Options then
		local ok, err = pcall(WG.Options.Build, WG.Options)
		if not ok then WG:ReportError("options", err) end
	end
	WG.loginPending = true
end

-- First login of the session: the summary. A /reload: only a word about decisions on their way. Zoning: nothing.
function WG:OnEnteringWorld(isInitialLogin, isReloadingUi)
	if not WG.loginPending then return end
	WG.loginPending = false
	local function say()
		if isReloadingUi then
			local n = WG:PendingDecisions()
			if n > 0 then WG:Print(string.format("%d decision%s saved for the toolkit: the Mac sync uploads %s within a minute or two.", n, n == 1 and "" or "s", n == 1 and "it" or "them")) end
			return
		end
		if not WG.UI().login then return end
		for _, l in ipairs(WG.SummaryLines()) do WG:Print(l) end
	end
	-- after the login chatter, so it isn't buried
	WG.After(isReloadingUi and 1 or 4, "summary", say)
end

local refreshQueued = false
local function refreshVisible()
	refreshQueued = false
	if WG.QuestLog and WG.QuestLog:IsShown() then WG.QuestLog:Render(true) end
	if WG.AHPanel and WG.AHPanel:IsShown() then WG.AHPanel:Refresh(true) end
end

-- Coalesce bursts of events (item names arriving, bag updates, search results) into one redraw.
function WG:QueueRefresh(delay)
	if refreshQueued then return end
	if not ((WG.QuestLog and WG.QuestLog:IsShown()) or (WG.AHPanel and WG.AHPanel:IsShown())) then return end
	refreshQueued = true
	WG.After(delay or 0.3, "refresh", refreshVisible)
end

-- An item's name or icon arrived from the server: redraw only if it's on screen (the name resolver asks for
-- hundreds; a failed lookup never redraws, so an unknown id can't loop).
function WG:OnItemInfo(itemID, ok)
	if ok == false or not itemID then return end
	local QL, P = WG.QuestLog, WG.AHPanel
	local onScreen = (QL and QL.list and QL.list.shownItems and QL.list.shownItems[itemID])
		or (P and P.list and P.list.shownItems and P.list.shownItems[itemID])
	if onScreen then WG:QueueRefresh(0.4) end
end
function WG:OnBags() WG:QueueRefresh(0.5) end
function WG:OnMoney() WG:QueueRefresh(0.2) end
function WG:OnSearchResults() WG:QueueRefresh(0.5) end

-- Kept for older keybinds and macros: opens the Quest Log on today's quests.
function WG:TogglePlan()
	if WG.QuestLog then WG.QuestLog:Toggle("quests") end
end

-------------------------------------------------------------------------------- slash commands
local TAB_WORDS = { quests = "quests", quest = "quests", plan = "quests", today = "quests", wagers = "wagers",
	wager = "wagers", bets = "wagers", bags = "bags", bag = "bags",
	bank = "bags", scout = "scout", report = "scout", arena = "arena", lab = "arena" }

local HELP = {
	"/gl opens or closes the ledger (also a key: Keybindings > AddOns, or the coin by the minimap).",
	"/gl quests | wagers | bags | arena | scout opens a page.",
	"/gl panel shows or hides the auction house panel; /gl options opens the settings; /gl list rebuilds the Auctionator list.",
	"/gl kit lists the consumables under their min for your level, best value first; /gl kit budget 5 spends up to 5g (0: no limit).",
	"/gl kit set 8 25 Lobster Stew: keep at least 8 on hand, and under that buy back up to 25; /gl kit reset [item] undoes it.",
	"/gl buffs shows or hides the kit check: per spec, which consumables are running, what to take and the potion cooldown; /gl buffs holy, shadow or auto picks the lists; /gl buffs full shows every row, compact only what needs you; /gl buffs list prints them.",
	"/gl loot sorts the gear in your bags into disenchant, auction, vendor and keep, with what each is worth.",
	"/gl clock says whether now is a buy time, a sell time or neutral, kind by kind, and when the next good hour comes.",
	"/gl xp says this session's XP an hour, when the next level comes and the hours left to 60; /gl train lists what your class trainer costs level by level (from the last time you opened the window); /gl town says what is worth doing before you leave town; /gl pvp counts your PvP kills.",
	"/gl debug writes a report of every screen for the toolkit (/reload sends it); /gl dump [page] prints a page in chat.",
	"/gl scale 1.1 sizes the windows; /gl reset puts them back; /gl minimap shows or hides the coin.",
	"/gl bug reports a problem (it becomes a GitHub issue after the next sync); /gl bug <what happened> saves it at once.",
}

local function slash(msg)
	msg = tostring(msg or ""):gsub("^%s+", ""):gsub("%s+$", "")
	local cmd, rest = msg:match("^(%S+)%s*(.-)$")
	cmd = (cmd or ""):lower()
	if cmd == "debug" then
		WG.debug = not WG.debug
		local ok, lines = pcall(WG.WriteReport, WG)
		if ok then
			WG:Print(string.format("debug %s. Wrote a %d-line report of every screen; /reload sends it with the next sync.",
				WG.debug and "on" or "off", #lines))
		else
			WG:Print("debug " .. (WG.debug and "on" or "off") .. "; the report failed: " .. tostring(lines))
		end
	elseif cmd == "dump" then
		WG:Dump(TAB_WORDS[(rest or ""):lower()] or nil)
	elseif cmd == "panel" or cmd == "ahpanel" then
		if WG.atAH then
			WG.AHPanel:Toggle()
		else
			WG.Options.Set("ahPanel", not WG.UI().ahPanel)
			WG:Print("auction house panel: " .. (WG.UI().ahPanel and "on" or "off"))
		end
	elseif cmd == "ah" then
		WG.Options.Set("ledgerAtAH", not WG.UI().ledgerAtAH)
		WG:Print("open the ledger at the auction house too: " .. tostring(WG.UI().ledgerAtAH))
	elseif cmd == "options" or cmd == "settings" or cmd == "config" then
		WG.Options:Open()
	elseif cmd == "minimap" then
		WG.Options.Set("minimap", WG.UI().minimap.hide)
		WG:Print("minimap button: " .. (WG.UI().minimap.hide and "hidden" or "shown"))
	elseif cmd == "scale" then
		local s = WG.Options.SetScale(tonumber(rest) or 1)
		WG:Print(string.format("window scale %d%%", s * 100))
	elseif cmd == "reset" then
		WG.Options.SetScale(1)
		WG.QuestLog:ResetPosition()
		if WG.KitCheck then WG.KitCheck.ResetPosition() end
		WG:Print("windows back in their default places")
	elseif cmd == "scan" then
		WG:ScanBags(); WG:ScanProfessions()
		WG:Print("scanned bags and professions; /reload to save now")
	elseif cmd == "list" then
		WG:SyncShoppingList(false)
	elseif cmd == "loot" or cmd == "de" or cmd == "disenchant" then
		for _, l in ipairs(WG.Loot.ChatLines()) do WG:Print(l) end
	elseif cmd == "train" or cmd == "trainer" or cmd == "training" then
		for _, l in ipairs(WG.Trainer.ChatLines()) do WG:Print(l) end
	elseif cmd == "xp" or cmd == "pace" then
		for _, l in ipairs(WG.Pace.ChatLines()) do WG:Print(l) end
	elseif cmd == "clock" or cmd == "time" then
		for _, l in ipairs(WG.Clock.ChatLines()) do WG:Print(l) end
	elseif cmd == "town" then
		for _, l in ipairs(WG.Town.ChatLines()) do WG:Print(l) end
	elseif cmd == "pvp" or cmd == "kills" or cmd == "honor" then
		WG.Pvp.Scan()
		for _, l in ipairs(WG.Pvp.ChatLines()) do WG:Print(l) end
	elseif cmd == "kit" or cmd == "consumables" then
		local m, q, what = (rest or ""):match("^set%s+(%d+)%s+(%d+)%s+(.+)$")
		if (rest or ""):match("^set") then
			WG:Print(WG.Consumables.Set(m, q, what))
			return
		end
		local undo = (rest or ""):match("^reset%s*(.*)$")
		if undo then
			WG:Print(WG.Consumables.Reset(undo))
			return
		end
		local word, n = (rest or ""):match("^(%a+)%s*([%d.]*)$")
		if word == "budget" then
			local g = tonumber(n) or 0
			WG.Consumables.SetBudget(math.floor(g * 10000))
			WG:Print(g > 0 and ("restock budget: " .. W.Plain(coins(math.floor(g * 10000)))) or "restock budget: no limit")
			return
		end
		for _, l in ipairs(WG.Consumables.ChatLines()) do WG:Print(l) end
		if WG.atAH then WG.Consumables.SyncList(false) end
	elseif cmd == "buffs" or cmd == "buff" or cmd == "kitcheck" or cmd == "consumes" then
		WG.KitCheck.Command(rest)
	elseif cmd == "bug" or cmd == "bugs" then
		if WG.Bug then WG.Bug.Command(rest) end
	elseif cmd == "help" or cmd == "?" then
		for _, l in ipairs(HELP) do WG:Print(l) end
	elseif TAB_WORDS[cmd] then
		if WG.QuestLog then WG.QuestLog:Open(TAB_WORDS[cmd]) end
	elseif cmd == "" then
		if WG.QuestLog then WG.QuestLog:Toggle() end
	else
		WG:Print("unknown command \"" .. cmd .. "\". /gl help lists them.")
	end
end
slash = WG.Guard("slash", slash)
WG.Slash = slash

SLASH_GOBLINLEDGER1 = "/gl"
SLASH_GOBLINLEDGER2 = "/goblinledger"
SlashCmdList["GOBLINLEDGER"] = slash
SLASH_WOWGOLD1 = "/wg"
SLASH_WOWGOLD2 = "/wowgold"
SlashCmdList["WOWGOLD"] = slash
