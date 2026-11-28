-- Goblin Ledger: the merchant floor.
-- A merchant always pays an item's vendor price, so nobody should sell it on the auction house for less. When
-- Auctionator's last scan saw it listed under that price, buying it there and selling it to a merchant is free gold;
-- when something in your bags sells for less on the AH than at a merchant, vendor it instead of posting it.
-- Read-only: this only compares prices and tells you. You do the buying and selling yourself.

local ADDON, ns = ...
local WG = ns.WG
local fmt = WG.FormatMoney

local M = {}
WG.Merchant = M
M.margin = 0.10   -- the AH price must be at least 10% under the merchant price...
M.minGain = 2     -- ...and at least 2c a unit under it, so rounding and tiny items don't count
M.staleDays = 1   -- an Auctionator price older than this is shown greyed: the listing may be gone

-- An item's merchant price (copper) and where it came from. The game client is the ground truth (Forever changes
-- some vendor prices): a live GetItemInfo answer first, then prices the client gave earlier (WowGoldDB.vendor). The
-- toolkit's price (`hint`, from the data file) only counts when the client has never answered, and is marked
-- unconfirmed. A client price of 0 means a merchant won't buy it: no floor, and the hint is ignored.
function M.VendorPrice(itemID, hint)
	if not itemID then return nil end
	local live = WG.RecordVendor and WG.RecordVendor(itemID)
	if live ~= nil then
		if live > 0 then return live, "client" end
		return nil, "client"
	end
	local seen = WowGoldDB and WowGoldDB.vendor and WowGoldDB.vendor[itemID]
	if type(seen) == "table" and seen.p ~= nil then
		if seen.p > 0 then return seen.p, "client" end
		return nil, "client"
	end
	local saved = WowGoldDB and WowGoldDB.items and WowGoldDB.items[itemID]
	if saved and saved.sp ~= nil then
		if saved.sp > 0 then return saved.sp, "client" end
		return nil, "client"
	end
	if hint and hint > 0 then return hint, "toolkit" end
	return nil
end

-- Compare one item: nil unless the AH (Auctionator's scan) is under the merchant floor by the margin.
function M.Check(itemID, hint)
	local vendor, source = M.VendorPrice(itemID, hint)
	if not vendor then return nil end
	local ah, age = WG.AuctionatorPrice(itemID)
	if not ah or ah <= 0 then return nil end
	local gain = vendor - ah
	if ah > vendor * (1 - M.margin) or gain < M.minGain then return nil end
	return { item = itemID, vendor = vendor, ah = ah, gain = gain, age = age,
		stale = age ~= nil and age > M.staleDays, unconfirmed = source ~= "client" }
end

local function bagCounts()
	local key = UnitName and UnitName("player")
	local db = WowGoldDB and WowGoldDB.chars
	if not (db and key) then return {} end
	for k, ch in pairs(db) do
		if ch.name == key and ch.bags and ch.bags.items then return ch.bags.items end
	end
	return {}
end

local function itemName(id, fallback)
	local info = WG.ItemInfo and WG.ItemInfo(id)
	if info and info.n then return info.n end
	local saved = WowGoldDB and WowGoldDB.items and WowGoldDB.items[id]
	return (saved and saved.n) or fallback or ("item " .. tostring(id))
end

-- Every flip right now: the toolkit's candidates (items the Blizzard API saw listed under the floor) plus
-- everything in your bags. Sorted by gold per unit, biggest first. One redraw asks several times (the page, its tab
-- badge, the panel), so the answer is kept for half a second.
local cache, cacheAt = nil, nil
function M.Find()
	local nowT = GetTime and GetTime()
	if cache and nowT and cacheAt and nowT - cacheAt < 0.5 then return cache end
	local out = M.FindNow()
	cache, cacheAt = out, nowT
	return out
end

function M.FindNow()
	local out, seen = {}, {}
	local held = bagCounts()
	local function add(id, hint, name, units)
		if not id or seen[id] then return end
		seen[id] = true
		local r = M.Check(id, hint)
		if r then
			r.name = itemName(id, name)
			r.held = held[id] or 0
			r.unitsSeen = units
			table.insert(out, r)
		end
	end
	for _, f in ipairs(WG.Data().flips or {}) do add(f.i, f.v, f.n, f.u) end
	for id in pairs(held) do add(id, nil, nil, nil) end
	table.sort(out, function(a, b)
		if a.unconfirmed ~= b.unconfirmed then return not a.unconfirmed end
		if a.stale ~= b.stale then return not a.stale end
		return a.gain > b.gain
	end)
	return out
end

-- One line per flip for the Quest Log and chat.
function M.Describe(r)
	local age = r.stale and string.format(" |cff888888(scan %dd old)|r", math.floor(r.age or 0)) or ""
	if r.unconfirmed then age = age .. " |cff888888(merchant price not confirmed in game yet: hover the item)|r" end
	if r.held and r.held > 0 then
		return string.format("%s: vendor your %d, don't post them (merchant %s, AH %s)%s",
			r.name, r.held, fmt(r.vendor), fmt(r.ah), age)
	end
	return string.format("%s: buy on the AH, sell to a merchant: +%s each (AH %s, merchant %s)%s",
		r.name, fmt(r.gain), fmt(r.ah), fmt(r.vendor), age)
end

-- Said once each time the auction house opens. Only prices the game confirmed count.
function M.ChatSummary()
	local list = {}
	for _, r in ipairs(M.Find()) do
		if not r.unconfirmed then table.insert(list, r) end
	end
	if #list == 0 then return nil end
	local fresh, held = 0, 0
	for _, r in ipairs(list) do
		if not r.stale then fresh = fresh + 1 end
		if r.held > 0 then held = held + 1 end
	end
	local best = list[1]
	local msg = string.format("Merchant floor: %d item%s on the AH under what a merchant pays (best: %s, +%s each).",
		#list, #list == 1 and "" or "s", best.name, fmt(best.gain))
	if held > 0 then
		msg = msg .. string.format(" %d of them are in your bags: vendor those.", held)
	end
	if fresh < #list then msg = msg .. " Some scans are old; a fresh Auctionator scan confirms them." end
	return msg .. " /gl flips"
end

-- The tooltip line: "Merchant floor: 12s 50c" (+ a warning when the AH is under it).
function M.TooltipLine(itemID)
	local vendor = M.VendorPrice(itemID)
	if not vendor then return nil end
	local ah = WG.AuctionatorPrice(itemID)
	if not ah then return nil end
	local under = M.Check(itemID) ~= nil
	return "Merchant floor", fmt(vendor) .. (under and "  |cffff4040AH under the floor!|r" or ""), under
end
