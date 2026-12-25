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
--   sheetApi {gear = "...", talents = "...", currency = "..."}: which client call answered, or "missing"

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

local function tooltipHealing(slot)
	if not (C_TooltipInfo and C_TooltipInfo.GetInventoryItem) then return nil, false end
	local data = call(C_TooltipInfo.GetInventoryItem, "player", slot)
	if type(data) ~= "table" or type(data.lines) ~= "table" then return nil, true end
	local total
	for _, line in ipairs(data.lines) do
		local h = type(line) == "table" and S.HealingIn(line.leftText)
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

function S.ScanAll()
	WG.Try("sheet:gear", S.ScanGear)
	WG.Try("sheet:talents", S.ScanTalents)
	WG.Try("sheet:currency", S.ScanCurrency)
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
