-- Goblin Ledger: the character sheet. What you wear, your talents and your currencies (Merchant's Favor), written
-- into your character's record so the coach can read them after the next sync instead of asking you. Professions,
-- level, XP and reputations are read in WowGold.lua; this file adds the rest.
--
-- Read only: every call here asks the client a question (what is in this slot, how many points in this talent, how
-- much of this currency). Nothing is equipped, learned, spent or clicked. A call the client doesn't have is skipped
-- and named in CHAR.sheetApi, so the first sync says what this client allows.
--
-- Saved on the character (docs/ADDON.md "Character sheet"):
--   gear     {[slot] = {i = item id, n = name, e = enchant id, h = healing, il = item level, q = quality,
--             d = durability, dm = max durability}}, gearAt
--   talents  {tabs = {{n = tree name, p = points spent, r = {[talent name] = rank}}}, free = unspent points},
--            talentsAt
--   currency {[currency id] = {n = name, q = quantity, m = max (0 = no cap)}}, currencyAt
--   legacy   {e = Legacy points earned (account), max = points that exist, q = unspent on this character,
--             s = spent on this character, t = {[tree id] = spent in that tree}}, legacyAt
--   ach      {cats = {[category id] = {n = name, p = parent id}},
--             a = {[achievement id] = {n = name, c = category id, d = 1 done on the account, me = 1 earned by this
--             character, lp = Legacy points it gives, on = "y-m-d" earned, k = {criteria done, criteria},
--             m = {{n = a criterion still open, q = progress, r = needed}}}}}, achAt
--   explored {[zone map id] = {n = zone name, o = areas uncovered on its map}}, exploredAt
--   sheetApi {gear = "...", talents = "...", currency = "...", legacy = "...", ach = "...", explored = "..."}:
--            which client call answered, or "missing"

local ADDON, ns = ...
local WG = ns.WG

local S = {}
WG.Sheet = S
-- the slots worth reading (4 shirt and 19 tabard carry nothing)
S.SLOTS = { 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18 }
S.MERCHANTS_FAVOR = 3402      -- Forever's currency for the supply-crate factions (warcraft.wiki.gg, Wowhead)
S.CURRENCY_IDS = { 3402 }     -- always asked by id, even when its header is folded in the currency window
S.GEAR_DELAY = 2              -- seconds after a change before the slots are read again (a swap fires several events)

local function now() return time() end
local function call(fn, ...)
	if type(fn) ~= "function" then return nil end
	local ok, a, b, c, d, e, f = pcall(fn, ...)
	if ok then return a, b, c, d, e, f end
	return nil
end
local function api(kind, how)
	local c = WG.Char and WG.Char()
	if not c then return end
	c.sheetApi = type(c.sheetApi) == "table" and c.sheetApi or {}
	c.sheetApi[kind] = how
end
local function num(v) return type(v) == "number" and v or nil end

-------------------------------------------------------------------------------- gear
-- "Increases healing done by spells and effects by up to 44." (Classic) and "Increases healing done by up to 44 and
-- damage done by up to 15 for all magical spells and effects." (later wording): the first number after "healing".
function S.HealingIn(text)
	if type(text) ~= "string" then return nil end
	local t = text:lower()
	local h = t:match("healing[^%d]-up to (%d+)") or t:match("increases healing[^%d]-(%d+)")
		or t:match("^%+(%d+) healing")
	return h and tonumber(h) or nil
end

function S.IsSetLine(text)
	if type(text) ~= "string" then return false end
	local t = text:lower()
	return (t:match("^%s*%(%d+%)%s*set") or t:match("^%s*set%s*:")) and true or false
end

local function tooltipHealing(slot)
	if not (C_TooltipInfo and C_TooltipInfo.GetInventoryItem) then return nil, false end
	local data = call(C_TooltipInfo.GetInventoryItem, "player", slot)
	if type(data) ~= "table" or type(data.lines) ~= "table" then return nil, true end
	local total
	for _, line in ipairs(data.lines) do
		-- A set bonus is not the item's own healing: "(3) Set: Increases healing ..." was added to each Devout piece
		-- he wore (29 read, 11 true; Dec 25, 2026). Lit or grey, the line is skipped.
		local h = type(line) == "table" and not S.IsSetLine(line.leftText) and S.HealingIn(line.leftText)
		if h then total = (total or 0) + h end
	end
	return total, true
end

local function statsHealing(link)
	local get = (C_Item and C_Item.GetItemStats) or rawget(_G, "GetItemStats")
	local st = link and call(get, link)
	if type(st) ~= "table" then return nil end
	local h
	for k, v in pairs(st) do
		if type(k) == "string" and type(v) == "number" and k:find("HEAL") then h = (h or 0) + v end
	end
	return h
end

local function linkParts(link)
	if type(link) ~= "string" then return nil end
	local id, ench = link:match("|Hitem:(%d+):(%d*)")
	return tonumber(id), tonumber(ench), link:match("|h%[(.-)%]|h")
end

function S.ScanGear()
	local c = WG.Char and WG.Char()
	if not c then return end
	if not GetInventoryItemLink and not GetInventoryItemID then api("gear", "missing"); return end
	local gear, how = {}, "GetInventoryItemLink"
	for _, slot in ipairs(S.SLOTS) do
		local link = call(GetInventoryItemLink, "player", slot)
		local id, ench, name = linkParts(link)
		id = id or num(call(GetInventoryItemID, "player", slot))
		if id then
			local g = { i = id, n = name, e = (ench and ench > 0) and ench or nil }
			local h, tip = tooltipHealing(slot)
			if tip then how = "GetInventoryItemLink+C_TooltipInfo" end
			g.h = h or statsHealing(link)
			g.q = num(call(GetInventoryItemQuality, "player", slot))
			local cur, max = call(GetInventoryItemDurability, slot)
			g.d, g.dm = num(cur), num(max)
			if C_Item and C_Item.GetDetailedItemLevelInfo and link then
				g.il = num(call(C_Item.GetDetailedItemLevelInfo, link))
			end
			gear[slot] = g
		end
	end
	-- nothing at all in seventeen slots is a character the client hasn't finished loading: keep the last reading
	if next(gear) == nil then return end
	c.gear, c.gearAt = gear, now()
	api("gear", how)
end

-------------------------------------------------------------------------------- talents
-- Classic trees: GetNumTalentTabs / GetTalentTabInfo / GetNumTalents / GetTalentInfo(tab, i). A client with only
-- the trait trees (Forever's) is read by Traits.lua.
function S.ScanTalents()
	local c = WG.Char and WG.Char()
	if not c then return end
	if not (GetNumTalentTabs and GetNumTalents and GetTalentInfo) then
		-- Forever: the trait trees (Traits.lua reads both talent groups from them)
		if WG.Traits then return WG.Traits.ScanTalents() end
		api("talents", (C_ClassTalents and "C_ClassTalents only") or "missing")
		return
	end
	local tabs, spent = {}, 0
	local nTabs = num(call(GetNumTalentTabs)) or 0
	for tab = 1, math.min(nTabs, 5) do
		local a, b, cc, d = call(GetTalentTabInfo, tab)
		-- the tree's name, and its points: the third return in Classic (name, icon, points, file), the fifth in later
		-- clients (id, name, description, icon, points); summed from the talents when neither is a number
		local name = type(a) == "string" and a or (type(b) == "string" and b) or ("tree " .. tab)
		local ranks, sum = {}, 0
		for i = 1, math.min(num(call(GetNumTalents, tab)) or 0, 40) do
			local tname, _, _, _, rank = call(GetTalentInfo, tab, i)
			if type(tname) == "string" and type(rank) == "number" and rank > 0 then
				ranks[tname] = rank
				sum = sum + rank
			end
		end
		local _ = cc, d
		tabs[tab] = { n = name, p = sum, r = ranks }
		spent = spent + sum
	end
	if nTabs == 0 then api("talents", "no trees"); return end
	local free
	if UnitCharacterPoints then free = num(call(UnitCharacterPoints, "player")) end
	if free == nil and GetUnspentTalentPoints then free = num(call(GetUnspentTalentPoints)) end
	c.talents = { tabs = tabs, free = free, spent = spent }
	c.talentsAt = now()
	api("talents", "GetTalentInfo")
end

-------------------------------------------------------------------------------- currencies
local function currencyByID(id)
	if C_CurrencyInfo and C_CurrencyInfo.GetCurrencyInfo then
		local info = call(C_CurrencyInfo.GetCurrencyInfo, id)
		if type(info) == "table" and type(info.quantity) == "number" then
			return { n = info.name, q = info.quantity, m = num(info.maxQuantity) }
		end
		return nil
	end
	if GetCurrencyInfo then
		local name, q, _, _, _, max = call(GetCurrencyInfo, id)
		if type(q) == "number" then return { n = name, q = q, m = num(max) } end
	end
end

function S.ScanCurrency()
	local c = WG.Char and WG.Char()
	if not c then return end
	local cur, how = {}, nil
	local CI = C_CurrencyInfo
	if CI and CI.GetCurrencyListSize and CI.GetCurrencyListInfo then
		how = "C_CurrencyInfo"
		for i = 1, math.min(num(call(CI.GetCurrencyListSize)) or 0, 200) do
			local info = call(CI.GetCurrencyListInfo, i)
			if type(info) == "table" and not info.isHeader and type(info.quantity) == "number" then
				local link = CI.GetCurrencyListLink and call(CI.GetCurrencyListLink, i)
				local id = num(info.currencyID) or (type(link) == "string" and tonumber(link:match("currency:(%d+)")))
				if id then cur[id] = { n = info.name, q = info.quantity, m = num(info.maxQuantity) } end
			end
		end
	elseif GetCurrencyListSize and GetCurrencyListInfo then
		how = "GetCurrencyListInfo"
		for i = 1, math.min(num(call(GetCurrencyListSize)) or 0, 200) do
			local name, isHeader, _, _, _, q, _, max = call(GetCurrencyListInfo, i)
			local link = GetCurrencyListLink and call(GetCurrencyListLink, i)
			local id = type(link) == "string" and tonumber(link:match("currency:(%d+)"))
			if id and not isHeader and type(q) == "number" then cur[id] = { n = name, q = q, m = num(max) } end
		end
	end
	for _, id in ipairs(S.CURRENCY_IDS) do
		if not cur[id] then
			local r = currencyByID(id)
			if r then cur[id] = r; how = how or "GetCurrencyInfo" end
		end
	end
	if not how then api("currency", "missing"); return end
	c.currency, c.currencyAt = cur, now()
	api("currency", how)
end

-------------------------------------------------------------------------------- Legacy points
-- Forever's Legacy system (Blizzard_LegacySystem): the points earned are the renown level of the Legacy reward
-- track, the points that exist are C_Traits.GetMaxAvailableTraitCurrency, and what this character has spent is the
-- trait currency of the three Legacy trees. The ids are the client's own Constants.LegacyConsts (build 71542),
-- read from the client when it has them.
S.LEGACY = { faction = 2802, currency = 4225, trees = { 1187, 1188, 1189 } }
local function legacyConst(name, fallback)
	local k = rawget(_G, "Constants") and Constants.LegacyConsts
	return (type(k) == "table" and num(k[name])) or fallback
end

function S.ScanLegacy()
	local c = WG.Char and WG.Char()
	if not c then return end
	local L, how = {}, {}
	local MF, T = rawget(_G, "C_MajorFactions"), rawget(_G, "C_Traits")
	if MF and MF.GetCurrentRenownLevel then
		L.e = num(call(MF.GetCurrentRenownLevel, legacyConst("LEGACY_REWARD_TRACK_FACTION_ID", S.LEGACY.faction)))
		if L.e then table.insert(how, "renown") end
	end
	if T and T.GetMaxAvailableTraitCurrency then
		L.max = num(call(T.GetMaxAvailableTraitCurrency, legacyConst("LEGACY_POINTS_TRAIT_CURRENCY_ID", S.LEGACY.currency), false))
	end
	if T and T.GetConfigIDByTreeID and T.GetTreeCurrencyInfo then
		local names = { "LEGACY_TREE_PROFESSIONS_ID", "LEGACY_TREE_ADVENTURE_ID", "LEGACY_TREE_PROGRESSION_ID" }
		for i, fallback in ipairs(S.LEGACY.trees) do
			local tree = legacyConst(names[i], fallback)
			local config = num(call(T.GetConfigIDByTreeID, tree))
			local info = config and call(T.GetTreeCurrencyInfo, config, tree, false)
			local ci = type(info) == "table" and info[1]
			if type(ci) == "table" then
				-- the three trees spend one currency: unspent and spent are the same in each, spentInTree is its own
				L.q, L.s = L.q or num(ci.quantity), L.s or num(ci.spent)
				L.t = L.t or {}
				L.t[tree] = num(ci.spentInTree) or 0
			end
		end
		if L.t then table.insert(how, "C_Traits") end
	end
	if #how == 0 then api("legacy", (MF or T) and "no answer" or "missing"); return end
	c.legacy, c.legacyAt = L, now()
	api("legacy", table.concat(how, "+"))
end

-------------------------------------------------------------------------------- achievements (Legacy challenges)
-- Every achievement the client lists, by category: done on the account, earned by this character, the Legacy
-- points it gives, and for one this character hasn't earned, the criteria still open (for "Explore <zone>": the
-- areas not yet found). The calls are the ones Blizzard_LegacySystem makes; nothing is tracked, searched or shown.
S.ACH_CAP, S.CAT_CAP, S.CRIT_CAP, S.MISS_CAP = 2500, 400, 120, 60
S.ACH_DELAY = 5                -- seconds after an achievement or criterion before the list is read again

local function pack(fn, ...)
	if type(fn) ~= "function" then return nil end
	local r = { pcall(fn, ...) }
	if r[1] then return r end
	return nil
end
local function text(v, cap) return type(v) == "string" and v ~= "" and v:sub(1, cap or 80) or nil end

local function readCriteria(id, row)
	local total = math.min(num(call(GetAchievementNumCriteria, id)) or 0, S.CRIT_CAP)
	if total == 0 then return end
	local done, miss = 0, {}
	for j = 1, total do
		-- name, type, completed, quantity, needed
		local r = pack(GetAchievementCriteriaInfo, id, j)
		if r then
			if r[4] then
				done = done + 1
			elseif #miss < S.MISS_CAP then
				local m = { n = text(r[2]) or ("criterion " .. j) }
				if num(r[6]) and r[6] > 1 then m.q, m.r = num(r[5]) or 0, r[6] end
				table.insert(miss, m)
			end
		end
	end
	row.k = { done, total }
	if #miss > 0 then row.m = miss end
end

local function readAchievement(cat, index, legacyCurrency)
	-- id, name, points, completed, month, day, year, description, flags, icon, reward, isGuild, wasEarnedByMe
	local r = pack(GetAchievementInfo, cat, index)
	local id = r and num(r[2])
	if not id then return nil end
	local row = { n = text(r[3]), c = cat, d = r[5] and 1 or nil, me = r[14] and 1 or nil }
	if r[5] and num(r[8]) and num(r[6]) and num(r[7]) then row.on = r[8] .. "-" .. r[6] .. "-" .. r[7] end
	local T = rawget(_G, "C_Traits")
	if T and T.GetTraitCurrencyForAchievement then
		local lp = num(call(T.GetTraitCurrencyForAchievement, legacyCurrency, id))
		if lp and lp > 0 then row.lp = lp end
	end
	if not (row.d and row.me) and GetAchievementNumCriteria and GetAchievementCriteriaInfo then readCriteria(id, row) end
	return id, row
end

function S.ScanAchievements()
	local c = WG.Char and WG.Char()
	if not c then return end
	if not (GetCategoryList and GetCategoryNumAchievements and GetAchievementInfo) then api("ach", "missing"); return end
	local list = call(GetCategoryList)
	if type(list) ~= "table" then api("ach", "no categories"); return end
	local legacyCurrency = legacyConst("LEGACY_POINTS_TRAIT_CURRENCY_ID", S.LEGACY.currency)
	local cats, a, n = {}, {}, 0
	for ci, cat in ipairs(list) do
		if ci > S.CAT_CAP or n >= S.ACH_CAP then break end
		if num(cat) then
			local name, parent = call(GetCategoryInfo, cat)
			cats[cat] = { n = text(name, 60), p = num(parent) }
			-- true: the ones a later achievement replaces are listed too
			local total = num(call(GetCategoryNumAchievements, cat, true)) or 0
			for i = 1, total do
				if n >= S.ACH_CAP then break end
				local ok, id, row = pcall(readAchievement, cat, i, legacyCurrency)
				if ok and id and not a[id] then a[id] = row; n = n + 1 end
			end
		end
	end
	-- no achievement at all is a client that hasn't loaded them yet: keep the last reading
	if n == 0 then api("ach", "empty"); return end
	c.ach, c.achAt = { cats = cats, a = a }, now()
	api("ach", "GetAchievementInfo " .. n)
end

-------------------------------------------------------------------------------- explored zones
-- How much of each zone's map is uncovered: the number of explored overlays C_MapExplorationInfo answers for it
-- (0: he has not set foot there). The client does not say how many a zone has in all, so the areas still missing
-- come from the "Explore <zone>" achievements above; this is the reading that works without them.
S.WORLD_MAPS = { { 947 }, { 1414, 1415 } }      -- Azeroth; else Kalimdor and the Eastern Kingdoms
S.ZONE_CAP = 150
S.EXPLORE_DELAY = 5

function S.ScanExplored()
	local c = WG.Char and WG.Char()
	if not c then return end
	local M, E = rawget(_G, "C_Map"), rawget(_G, "C_MapExplorationInfo")
	if not (M and M.GetMapChildrenInfo and E and E.GetExploredMapTextures) then api("explored", "missing"); return end
	local zoneType = (rawget(_G, "Enum") and Enum.UIMapType and Enum.UIMapType.Zone) or 3
	local zones, n = {}, 0
	for _, roots in ipairs(S.WORLD_MAPS) do
		for _, root in ipairs(roots) do
			local kids = call(M.GetMapChildrenInfo, root, zoneType, true)
			for _, z in ipairs(type(kids) == "table" and kids or {}) do
				local id = type(z) == "table" and num(z.mapID)
				if id and not zones[id] and n < S.ZONE_CAP then
					local tex = call(E.GetExploredMapTextures, id)
					zones[id] = { n = text(z.name, 60), o = type(tex) == "table" and #tex or 0 }
					n = n + 1
				end
			end
		end
		if n > 0 then break end
	end
	if n == 0 then api("explored", "no zones"); return end
	c.explored, c.exploredAt = zones, now()
	api("explored", "C_MapExplorationInfo " .. n)
end

function S.ScanProgress()
	WG.Try("sheet:legacy", S.ScanLegacy)
	WG.Try("sheet:ach", S.ScanAchievements)
end

function S.ScanAll()
	WG.Try("sheet:gear", S.ScanGear)
	WG.Try("sheet:talents", S.ScanTalents)
	WG.Try("sheet:currency", S.ScanCurrency)
	S.ScanProgress()
	WG.Try("sheet:explored", S.ScanExplored)
end

-------------------------------------------------------------------------------- events
local frame = CreateFrame("Frame")
local handlers = {}
function handlers.PLAYER_LOGIN()
	S.ScanAll()
	-- gear and talents can arrive a moment after login (as bags do): read them again
	WG.After(6, "sheet", S.ScanAll)
end
function handlers.PLAYER_EQUIPMENT_CHANGED()
	if S.gearPending then return end
	S.gearPending = true
	WG.After(S.GEAR_DELAY, "sheet:gear", function() S.gearPending = nil; S.ScanGear() end)
end
function handlers.UPDATE_INVENTORY_DURABILITY() if not S.gearPending then WG.Try("sheet:gear", S.ScanGear) end end
function handlers.CHARACTER_POINTS_CHANGED() WG.Try("sheet:talents", S.ScanTalents) end
handlers.PLAYER_TALENT_UPDATE = handlers.CHARACTER_POINTS_CHANGED
function handlers.PLAYER_LEVEL_UP() WG.After(1, "sheet:talents", S.ScanTalents) end
function handlers.CURRENCY_DISPLAY_UPDATE() WG.Try("sheet:currency", S.ScanCurrency) end
-- an achievement or one of its criteria earned: read the list again once, a few seconds later (a zone found fires
-- a criterion, and finishing a zone fires several at once)
function handlers.ACHIEVEMENT_EARNED()
	if S.achPending then return end
	S.achPending = true
	WG.After(S.ACH_DELAY, "sheet:ach", function() S.achPending = nil; S.ScanProgress() end)
end
handlers.CRITERIA_EARNED = handlers.ACHIEVEMENT_EARNED
function handlers.MAJOR_FACTION_RENOWN_LEVEL_CHANGED() WG.Try("sheet:legacy", S.ScanLegacy) end
handlers.TRAIT_TREE_CURRENCY_INFO_UPDATED = handlers.MAJOR_FACTION_RENOWN_LEVEL_CHANGED
function handlers.MAP_EXPLORATION_UPDATED()
	if S.explorePending then return end
	S.explorePending = true
	WG.After(S.EXPLORE_DELAY, "sheet:explored", function() S.explorePending = nil; S.ScanExplored() end)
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
