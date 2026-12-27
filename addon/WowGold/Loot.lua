-- Goblin Ledger: disenchant, auction or vendor. For every green, blue or purple piece of gear, the item tooltip says
-- which of the three pays most and what each is worth (disenchanting only once the character has Enchanting).
-- /gl loot sums up your bags the same way, and a merchant visit names the pieces worth more disenchanted than sold
-- (once a visit), so a quick sell-everything doesn't throw them away. It reads and prints only (rule 3).
--
-- Where the numbers come from (docs/ADDON.md "Disenchant, auction or vendor"):
--   disenchant  the Classic disenchant table below (by quality and item level), except greens of item level 46
--               and up, which use Forever's observed odds. Forever's outcomes for 31 items (Wowhead's Forever
--               counts, research/tailoring-2026-12-14/data/forever_disenchant_observed.json) match Classic within
--               a few points at 26-45; at 46-50 they show more dust and fewer essences, and from 51 up fewer
--               shards (3%, not 5%) and a little more essence (Wowhead Forever disenchant lists, Dec 25-26, 2026,
--               n = 1,561 / 404 / 806: research/gaps-2026-12-25/enchanting.md). Weapons (more essence,
--               less dust), blues and epics are Classic only, not seen on Forever. No skill gate on
--               Forever, say guides (wow-professions and two more, Dec 15): UNCHECKED, no primary source (it
--               matters above item level 60, where Classic needs 250; owner's yes to the label, Dec 27, 2026). Each output is priced at the synced market price (the data file's
--               `prices`, the lower of the typical and the lowest listing, like the Bags page) or, when the sync
--               has none, at Auctionator's last scan; less the auction house's 5% cut.
--   auction     Auctionator's last scan of this exact item (its link, so the suffix counts), less the 5% cut.
--               Greens sit on the auction house for days and cost a deposit, so auction is called only when it
--               beats the next best by a quarter and 10s.
--   vendor      what a merchant pays (the client's price, Merchant.VendorPrice).
-- An upgrade is never sent to be destroyed: a piece your class wears in that slot, at most 3 levels above you, with a
-- higher item level than what you wear there (the character sheet's last reading) says "Keep" instead. Item level
-- is a rough guide (it doesn't know a healer from a tank), so the line says "may be".

local ADDON, ns = ...
local WG = ns.WG
local W = WG.W

local L = {}
WG.Loot = L

L.AH_CUT = 0.95
L.AH_EDGE = 1.25           -- auction is called only when it beats the next best by this much ...
L.AH_MIN_GAIN = 1000       -- ... and by at least this (10s)
L.UPGRADE_LEVELS = 3       -- a piece you can wear within this many levels can still be an upgrade
L.ENCHANTING = "Enchanting"

-- Disenchant outputs (item ids)
local STRANGE, LMAGIC, GMAGIC, SGLIM = 10940, 10938, 10939, 10978
local SOUL, LASTRAL, GASTRAL, LGLIM = 11083, 10998, 11082, 11084
local VISION, LMYSTIC, GMYSTIC, SGLOW, LGLOW = 11137, 11134, 11135, 11138, 11139
local DREAM, LNETHER, GNETHER, SRAD, LRAD = 11176, 11174, 11175, 11177, 11178
local ILLUSION, LETERNAL, GETERNAL, SBRIL, LBRIL, NEXUS = 16204, 16202, 16203, 14343, 14344, 20725

-- Uncommon (green) armor, Classic: {highest item level, skill needed, {item, chance, average count}, ...}.
-- Weapons swap the dust and essence chances (L.Outcomes).
L.GREEN = {
	{ 15, 1, { STRANGE, 0.80, 1.5 }, { LMAGIC, 0.20, 1.5 } },
	{ 20, 1, { STRANGE, 0.75, 2.5 }, { GMAGIC, 0.20, 1.5 }, { SGLIM, 0.05, 1 } },
	{ 25, 25, { STRANGE, 0.75, 5 }, { LASTRAL, 0.15, 1.5 }, { SGLIM, 0.10, 1 } },
	{ 30, 50, { SOUL, 0.75, 1.5 }, { GASTRAL, 0.20, 1.5 }, { LGLIM, 0.05, 1 } },
	{ 35, 75, { SOUL, 0.75, 3.5 }, { LMYSTIC, 0.20, 1.5 }, { SGLOW, 0.05, 1 } },
	{ 40, 100, { VISION, 0.75, 1.5 }, { GMYSTIC, 0.20, 1.5 }, { LGLOW, 0.05, 1 } },
	{ 45, 125, { VISION, 0.75, 3.5 }, { LNETHER, 0.20, 1.5 }, { SRAD, 0.05, 1 } },
	-- 46-50, the tier he loots most now: Forever's observed odds (3 items, 219 disenchants: more dust, fewer
	-- essences and shards than Classic's 75/20/5, about 17% less value)
	{ 50, 150, { DREAM, 0.84, 1.55 }, { GNETHER, 0.14, 1.5 }, { LRAD, 0.02, 1 } },
	-- 51 and up: Forever's observed odds (Wowhead Forever disenchant lists, Dec 25-26, 2026: n = 1,561 at 51-55,
	-- 404 at 56-60, 806 at 61-65; research/gaps-2026-12-25/enchanting.md 2c). About 3% shards where Classic has 5%,
	-- a little more essence. At 61-65 the lists give counts per roll as ranges only, so Classic's 3.5 and 2.5 stay.
	{ 55, 175, { DREAM, 0.73, 3.6 }, { LETERNAL, 0.24, 1.65 }, { SBRIL, 0.03, 1 } },
	{ 60, 200, { ILLUSION, 0.74, 1.55 }, { GETERNAL, 0.23, 1.6 }, { LBRIL, 0.03, 1 } },
	{ 65, 225, { ILLUSION, 0.74, 3.5 }, { GETERNAL, 0.22, 2.5 }, { LBRIL, 0.03, 1 } },
}
-- Rare (blue), Classic: one shard (a Nexus Crystal now and then at 56+).
L.BLUE = {
	{ 25, 25, { SGLIM, 1, 1 } },
	{ 30, 50, { LGLIM, 1, 1 } },
	{ 35, 75, { SGLOW, 1, 1 } },
	{ 40, 100, { LGLOW, 1, 1 } },
	{ 45, 125, { SRAD, 1, 1 } },
	{ 50, 150, { LRAD, 1, 1 } },
	{ 55, 175, { SBRIL, 1, 1 } },
	{ 65, 200, { LBRIL, 0.995, 1 }, { NEXUS, 0.005, 1 } },
}

-- What each class wears in earnest: the armor type (by level: mail and plate come at 40) and its weapon subclasses.
-- Armor subclasses 1 cloth, 2 leather, 3 mail, 4 plate, 6 shield; weapons 0 1h axe, 1 2h axe, 2 bow, 3 gun, 4 1h mace,
-- 5 2h mace, 6 polearm, 7 1h sword, 8 2h sword, 10 staff, 13 fist, 15 dagger, 16 thrown, 18 crossbow, 19 wand.
local function set(...) local t = {}; for _, v in ipairs({ ... }) do t[v] = true end; return t end
L.CLASS = {
	PRIEST = { armor = 1, weapons = set(4, 10, 15, 19) },
	MAGE = { armor = 1, weapons = set(7, 10, 15, 19) },
	WARLOCK = { armor = 1, weapons = set(7, 10, 15, 19) },
	ROGUE = { armor = 2, weapons = set(2, 3, 4, 7, 13, 15, 16, 18) },
	DRUID = { armor = 2, weapons = set(4, 5, 10, 13, 15) },
	HUNTER = { armor = 3, early = 2, weapons = set(0, 1, 2, 3, 6, 7, 8, 10, 13, 15, 16, 18) },
	SHAMAN = { armor = 3, early = 2, shield = true, weapons = set(0, 1, 4, 5, 10, 13, 15) },
	WARRIOR = { armor = 4, early = 3, shield = true, weapons = set(0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 13, 15, 16, 18) },
	PALADIN = { armor = 4, early = 3, shield = true, weapons = set(0, 1, 4, 5, 6, 7, 8) },
}

-- classes that fill the off hand with a second one-hander
local DUAL = { ROGUE = true, WARRIOR = true, HUNTER = true }

-- equip location -> the character sheet's slots it would go in
L.SLOTS = {
	INVTYPE_HEAD = { 1 }, INVTYPE_NECK = { 2 }, INVTYPE_SHOULDER = { 3 }, INVTYPE_CHEST = { 5 }, INVTYPE_ROBE = { 5 },
	INVTYPE_WAIST = { 6 }, INVTYPE_LEGS = { 7 }, INVTYPE_FEET = { 8 }, INVTYPE_WRIST = { 9 }, INVTYPE_HAND = { 10 },
	INVTYPE_FINGER = { 11, 12 }, INVTYPE_TRINKET = { 13, 14 }, INVTYPE_CLOAK = { 15 },
	INVTYPE_WEAPON = { 16, 17 }, INVTYPE_2HWEAPON = { 16 }, INVTYPE_WEAPONMAINHAND = { 16 },
	INVTYPE_WEAPONOFFHAND = { 17 }, INVTYPE_HOLDABLE = { 17 }, INVTYPE_SHIELD = { 17 },
	INVTYPE_RANGED = { 18 }, INVTYPE_RANGEDRIGHT = { 18 }, INVTYPE_THROWN = { 18 }, INVTYPE_RELIC = { 18 },
}
-- never disenchantable
local NO_DE = { INVTYPE_BODY = true, INVTYPE_TABARD = true, INVTYPE_BAG = true, INVTYPE_QUIVER = true, INVTYPE_AMMO = true }

local function pass(ok, ...) if ok then return ... end return nil end
local function call(fn, ...)
	if type(fn) ~= "function" then return nil end
	return pass(pcall(fn, ...))
end
local function num(v) return type(v) == "number" and v == v and v or nil end

-- GetItemInfo (C_Item's when the client has it): the fields this file reads, or nil while the item isn't cached.
function L.Info(item)
	local gii = (C_Item and C_Item.GetItemInfo) or GetItemInfo
	if not gii or not item then return nil end
	local name, link, q, il, minLevel, _, _, _, equip, _, sell, classID, subclassID, bind = call(gii, item)
	if not name then return nil end
	return { name = name, link = link, q = num(q), il = num(il), req = num(minLevel) or 0, equip = equip or "",
		sell = num(sell), class = num(classID), sub = num(subclassID), bind = num(bind) }
end

-- The skill your Enchanting is at (0 without it), from the last profession scan.
function L.Skill()
	local c = WG.Char and WG.Char()
	for _, p in ipairs((c and type(c.professions) == "table" and c.professions) or {}) do
		if type(p) == "table" and p.name == L.ENCHANTING then return num(p.rank) or 0 end
	end
	return 0
end

-- The tier of the table for an item: its row, or nil (an epic, or no row for its level).
function L.Tier(q, il)
	local tbl = (q == 2 and L.GREEN) or (q == 3 and L.BLUE) or nil
	if not (tbl and il) then return nil end
	for _, row in ipairs(tbl) do
		if il <= row[1] then return row end
	end
	return nil
end

-- What one disenchant gives: { {item, chance, count}, ... } and the skill it needs, or nil.
function L.Outcomes(info)
	if not info or not (info.class == 2 or info.class == 4) or NO_DE[info.equip] or info.equip == "" then return nil end
	local row = L.Tier(info.q, info.il)
	if not row then return nil end
	local out = {}
	for i = 3, #row do
		local o = row[i]
		table.insert(out, { o[1], o[2], o[3] })
	end
	if info.class == 2 and info.q == 2 and #out >= 2 then
		out[1][2], out[2][2] = out[2][2], out[1][2]   -- weapons: essence 75%, dust 20% (Classic)
	end
	return out, row[2]
end

-- What one unit of a material sells for, after the cut, or nil when nothing prices it.
function L.MatPrice(id)
	local pr = WG.Data().prices and WG.Data().prices[id]
	local each = pr and num(pr.m)
	if pr and num(pr.n) and pr.n > 0 and (not each or pr.n < each) then each = pr.n end
	if not each and WG.AuctionatorPrice then each = WG.AuctionatorPrice(id) end
	return each and each * L.AH_CUT or nil
end

-- The expected value of disenchanting, or nil when an output has no price.
function L.DisenchantValue(info)
	local outs, need = L.Outcomes(info)
	if not outs then return nil end
	local v = 0
	for _, o in ipairs(outs) do
		local p = L.MatPrice(o[1])
		if not p then
			if o[2] >= 0.1 then return nil, need end   -- a missing price for a rare shard is a rounding error
		else
			v = v + o[2] * o[3] * p
		end
	end
	return math.floor(v + 0.5), need
end

-- Auctionator's price for this exact item (the link, so the suffix counts), less the cut.
function L.AuctionValue(info, link)
	local api = WG.Auctionator and WG.Auctionator()
	local p
	if api and link and type(api.GetAuctionPriceByItemLink) == "function" then
		local ok, v = pcall(api.GetAuctionPriceByItemLink, "WowGold", link)
		if ok then p = num(v) end
	end
	if not p and WG.AuctionatorPrice and info and info.id then p = WG.AuctionatorPrice(info.id) end
	return p and math.floor(p * L.AH_CUT + 0.5) or nil
end

-- Whether a piece may be an upgrade: your class wears it in earnest, you can wear it soon, and its item level is
-- above what you wear in that slot (the lower of two rings, trinkets or one-handers). nil when the sheet isn't read.
function L.Upgrade(info)
	local c = WG.Char and WG.Char()
	if not info or not (info.class == 2 or info.class == 4) then return false end
	local slots = L.SLOTS[info.equip]
	if not slots then return false end
	local _, cls = call(UnitClass, "player")
	local lvl = num(call(UnitLevel, "player")) or 0
	local spec = L.CLASS[cls or ""]
	if info.req > lvl + L.UPGRADE_LEVELS then return false end
	if spec then
		if info.class == 2 and not spec.weapons[info.sub or -1] then return false end
		if info.class == 4 then
			local sub = info.sub or -1
			if sub == 6 then
				if not spec.shield then return false end
			elseif sub >= 1 and sub <= 4 and info.equip ~= "INVTYPE_CLOAK" then
				local best = (lvl < 40 and spec.early) or spec.armor
				if sub ~= best then return false end
			elseif sub > 6 then
				return false   -- librams, idols, totems
			end
		end
	end
	local gear = c and type(c.gear) == "table" and c.gear
	if not gear or next(gear) == nil then return nil end
	local function wornIL(s)
		local g = gear[s]
		if type(g) ~= "table" then return nil end
		return num(g.il) or (L.Info(g.i) or {}).il or 0
	end
	-- a staff or other two-hander fills the off hand too
	local main = gear[16]
	local twoHand = type(main) == "table" and ((L.Info(main.i) or {}).equip == "INVTYPE_2HWEAPON")
	local check = slots
	if info.equip == "INVTYPE_WEAPON" and not DUAL[cls or ""] then check = { 16 } end
	local worst
	for _, s in ipairs(check) do
		local il = wornIL(s)
		if s == 17 and not il and twoHand then il = wornIL(16) end
		il = il or 0
		if not worst or il < worst then worst = il end
	end
	if (info.il or 0) > (worst or 0) then return true, worst end
	return false, worst
end

local function boundIn(data, tooltip)
	local mark = rawget(_G, "ITEM_SOULBOUND") or "Soulbound"
	if type(data) == "table" and type(data.lines) == "table" then
		for _, l in ipairs(data.lines) do
			if type(l) == "table" and l.leftText == mark then return true end
		end
	end
	local name = tooltip and tooltip.GetName and call(tooltip.GetName, tooltip)
	if name then
		for i = 2, 6 do
			local fs = rawget(_G, name .. "TextLeft" .. i)
			local t = fs and fs.GetText and call(fs.GetText, fs)
			if t == mark then return true end
		end
	end
	return false
end
L.BoundIn = boundIn

-- The call for one piece: { call = "de" | "ah" | "vendor" | "keep" | "epic", de, ah, vendor, need, skill, upgrade,
-- worn }, or nil for anything that isn't gear of green quality or better.
-- `bound` is true when this copy is soulbound (it can't go to the auction house).
function L.Verdict(item, link, bound)
	local info = L.Info(link or item)
	if not info then return nil end
	info.id = tonumber(item) or (type(link) == "string" and tonumber(link:match("item:(%d+)"))) or nil
	if not (info.class == 2 or info.class == 4) or not info.q or info.q < 2 or info.q > 4 then return nil end
	if NO_DE[info.equip] or info.equip == "" then return nil end
	-- what you wear isn't loot (hovering the character sheet must not say "Disenchant")
	local worn = (C_Item and C_Item.IsEquippedItem) or rawget(_G, "IsEquippedItem")
	if info.id and worn and call(worn, info.id) then return nil end
	if info.bind == 1 then bound = true end
	local r = { info = info, skill = L.Skill() }
	r.vendor = (WG.Merchant and WG.Merchant.VendorPrice(info.id)) or info.sell
	if r.vendor and r.vendor <= 0 then r.vendor = nil end
	if not bound then r.ah = L.AuctionValue(info, link) end
	if info.q <= 3 then r.de, r.need = L.DisenchantValue(info) end
	r.upgrade, r.worn = L.Upgrade(info)
	if r.upgrade then r.call = "keep"; return r end
	if info.q == 4 then r.call = "epic"; return r end
	-- No skill gate on Forever, say guides (wow-professions.com's Forever disenchanting guide, Mobalytics, Wowhead's
	-- Forever leveling guide): unchecked, no primary source (his check: one green of required level 56+ at skill 225).
	-- The table's skill column is Classic's, unused
	local canDE = r.de and r.skill > 0
	local best, bestV, second = nil, -1, 0
	local function try(kind, v)
		if not v then return end
		if v > bestV then second = math.max(second, bestV); best, bestV = kind, v
		else second = math.max(second, v) end
	end
	try("vendor", r.vendor or 0)
	if canDE then try("de", r.de) end
	local other = bestV
	if r.ah and r.ah >= other * L.AH_EDGE and r.ah - other >= L.AH_MIN_GAIN then best = "ah" end
	r.call = best
	return r
end

-------------------------------------------------------------------------------- what it says
local fmt = WG.FormatMoney
local WORD = { de = "Disenchant", ah = "Auction", vendor = "Vendor", keep = "Keep", epic = "Epic" }
local COLOR = { de = { 0.75, 0.55, 1 }, ah = { 1, 0.82, 0.2 }, vendor = { 1, 0.6, 0.25 }, keep = { 0.25, 0.85, 0.25 },
	epic = { 0.75, 0.55, 1 } }

local function valueOf(r, kind)
	if kind == "de" then return r.de elseif kind == "ah" then return r.ah elseif kind == "vendor" then return r.vendor end
end

-- The tooltip line: {left, right, r, g, b}. "Disenchant ~87s" | "vendor 31s · AH 40s".
function L.TooltipLine(item, link, bound)
	local r = L.Verdict(item, link, bound)
	if not r or not r.call then return nil end
	local c = COLOR[r.call]
	local rest = {}
	local left
	if r.call == "keep" then
		left = "Keep: may be an upgrade"
		table.insert(rest, string.format("ilvl %d vs your %d", r.info.il or 0, r.worn or 0))
	elseif r.call == "epic" then
		left = "Epic: your call"
	else
		local v = valueOf(r, r.call)
		left = WORD[r.call] .. (v and (" ~" .. fmt(v)) or "")
	end
	for _, k in ipairs({ "de", "ah", "vendor" }) do
		if k ~= r.call or r.call == "keep" or r.call == "epic" then
			local v = valueOf(r, k)
			if k == "de" and r.de and r.skill <= 0 then
				table.insert(rest, "DE needs Enchanting")
			elseif v then
				table.insert(rest, (k == "de" and "DE " or k == "ah" and "AH " or "vendor ") .. fmt(v))
			end
		end
	end
	return { "|cffc9a227GL|r " .. left, table.concat(rest, " · "), c[1], c[2], c[3] }
end

-- Every piece of gear in your bags with its call: { {bag, slot, link, name, r}, ... }.
function L.ScanBags()
	local out = {}
	local Cn = C_Container
	if not (Cn and Cn.GetContainerNumSlots and Cn.GetContainerItemInfo) then return out end
	for bag = 0, 4 do
		for slot = 1, (num(call(Cn.GetContainerNumSlots, bag)) or 0) do
			local it = call(Cn.GetContainerItemInfo, bag, slot)
			if type(it) == "table" and it.itemID then
				local r = L.Verdict(it.itemID, it.hyperlink, it.isBound)
				if r and r.call then
					table.insert(out, { bag = bag, slot = slot, link = it.hyperlink, name = r.info.name, r = r })
				end
			end
		end
	end
	return out
end

-- The bag summary, grouped by call: { [call] = { n, value, names = {...} } }.
function L.Summary()
	local by = {}
	for _, e in ipairs(L.ScanBags()) do
		local g = by[e.r.call]
		if not g then g = { n = 0, value = 0, names = {} }; by[e.r.call] = g end
		g.n = g.n + 1
		g.value = g.value + (valueOf(e.r, e.r.call) or 0)
		table.insert(g.names, e.name)
	end
	return by
end

-- What /gl loot prints.
function L.ChatLines()
	local by = L.Summary()
	local parts = {}
	for _, k in ipairs({ "de", "ah", "vendor", "keep", "epic" }) do
		local g = by[k]
		if g then
			local s = string.format("%s %d", WORD[k]:lower(), g.n)
			if k ~= "keep" and k ~= "epic" and g.value > 0 then s = s .. " (~" .. fmt(g.value) .. ")" end
			table.insert(parts, s)
		end
	end
	if #parts == 0 then return { "Loot: no green or better gear in your bags." } end
	local out = { "Loot in your bags: " .. table.concat(parts, ", ") .. "." }
	for _, k in ipairs({ "de", "ah", "keep", "epic" }) do
		local g = by[k]
		if g then
			local label = (k == "keep" and "Keep (may be upgrades)") or (k == "epic" and "Epics, your call") or WORD[k]
			table.insert(out, "  " .. label .. ": " .. table.concat(g.names, ", "))
		end
	end
	local skill = L.Skill()
	table.insert(out, skill > 0 and string.format("  Enchanting %d. Disenchant values: Classic table at synced prices, less the 5%% cut.", skill)
		or "  No Enchanting on this character: disenchanting isn't offered.")
	return out
end

-- At a merchant, once a visit: the pieces worth more disenchanted than sold, so a quick sell doesn't lose them.
function L.MerchantLine()
	local g = L.Summary().de
	if not g then return nil end
	local vend = 0
	for _, e in ipairs(L.ScanBags()) do
		if e.r.call == "de" then vend = vend + (e.r.vendor or 0) end
	end
	return string.format("Before you sell: disenchant %s (~%s, a merchant pays %s).", table.concat(g.names, ", "),
		fmt(g.value), fmt(vend))
end

local events = CreateFrame("Frame")
events:SetScript("OnEvent", function(_, event)
	local ok, err = pcall(function()
		if event == "MERCHANT_SHOW" then
			if not (WG.UI and WG.UI().lootHint) then return end
			local line = L.MerchantLine()
			if line then WG:Print(line) end
		end
	end)
	if not ok and WG.ReportError then WG:ReportError("loot", err) end
end)
pcall(events.RegisterEvent, events, "MERCHANT_SHOW")
