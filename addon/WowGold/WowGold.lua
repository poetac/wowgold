-- Goblin Ledger (addon folder WowGold): records what your characters hold and what you do on the auction house,
-- for the wowgold toolkit (github.com/poetac/wowgold). It never posts, buys or cancels anything: it only reads and
-- logs, including the decisions you click in the Quest Log (they travel to the toolkit with the next sync).
--
-- Saved data (WowGoldDB, account-wide) is uploaded by the Mac sync after every logout or /reload and merged
-- server-side, so it still works if the client fails to read SavedVariables back at login (a Forever beta bug).

local ADDON, ns = ...
local WG = {}
ns.WG = WG
_G.WowGold = WG

WG.version = "0.13.0"
WG.brand = "Goblin Ledger"
local LOG_CAP = 6000
local MAIL_SEEN_CAP = 3000
local DECISION_CAP = 500
local VENDOR_CAP = 10000   -- every item on the market (about 7,500 on Dec 7) has its merchant price checked
local ITEMS_CAP = 3000      -- item names the client gave (the toolkit keeps every one it was sent; the oldest go)
WG.ITEMS_CAP = ITEMS_CAP
WG.DATA_SCHEMA = 1          -- the data file's schema this version reads (a newer toolkit's file says so at login)
-- what you earn, kept apart from the auction log so a day of grinding can't push purchases and sales out of it
local LOOT_CAP = 2500       -- loot windows (one row each, every item in it)
local MONEY_CAP = 2500      -- gold changes, with a best guess at why
local QUEST_CAP = 1000      -- quests turned in
local PROGRESS_CAP = 1500   -- level / XP samples and reputation changes
local RUNS_CAP = 150        -- dungeon runs copied from Dungeon Journal's run log (its own cap is 150 a character)
local AH_MAIL_DAYS = 30

local unpack = unpack or table.unpack
local DB, CHAR

-------------------------------------------------------------------------------- helpers
local function now() return time() end

local function safe(fn, ...)
	local ok, a, b, c, d, e = pcall(fn, ...)
	if ok then return a, b, c, d, e end
	return nil
end

local function itemIDFromLink(link)
	if type(link) ~= "string" then return nil end
	return tonumber(link:match("item:(%-?%d+)"))
end

WG.nameToID = {}
local function remember(itemID, link)
	if not itemID then return end
	local name = link and link:match("%[(.-)%]")
	if not name and C_Item and C_Item.GetItemNameByID then name = safe(C_Item.GetItemNameByID, itemID) end
	if name then WG.nameToID[name] = itemID end
end

-- A purchase under the merchant price is a flip (Flips.lua keeps the lot for "Sell flips"): mark its log row.
function WG.FlipTag(row)
	if WG.Flips and row and row.item then
		local ok, isFlip, vendor = pcall(WG.Flips.Tag, row.item, row.qty, row.unit)
		if ok and isFlip then row.flip, row.vendor = true, vendor end
	end
	return row
end

function WG:Log(e, fields)
	if not DB then return end
	local row = fields or {}
	row.t = now()
	row.c = CHAR and CHAR.name or (UnitName("player") or "?")
	row.e = e
	table.insert(DB.log, row)
	if #DB.log > LOG_CAP then
		local drop = #DB.log - LOG_CAP
		for _ = 1, drop do table.remove(DB.log, 1) end
	end
	-- a buy of a wager card's item: the panel's wager search places it (WagerBuy.lua)
	if e == "buy" and WG.WagerBuy then
		local ok, err = pcall(WG.WagerBuy.OnBuy, row)
		if not ok then WG:ReportError("wagerbuy", err) end
	end
end

function WG:Print(msg)
	if DEFAULT_CHAT_FRAME then DEFAULT_CHAT_FRAME:AddMessage("|cffc9a227Goblin Ledger|r " .. tostring(msg)) end
end

function WG:Debug(msg)
	if WG.debug then WG:Print("|cff888888" .. tostring(msg) .. "|r") end
end

-- UI errors are caught (a broken page must never break the game) and kept: the last few go into WowGoldDB.uiErrors,
-- so the next sync shows them to the toolkit, and into /gl debug's report.
WG.errors = {}
local ERROR_CAP = 12
-- The first error of a session is said once in chat (never a Lua error dialog, never hidden); `quiet` when the
-- caller says it in its own words.
local errorSaid = false
function WG:ReportError(where, err, quiet)
	local e = { t = time(), where = tostring(where), err = tostring(err):sub(1, 300) }
	table.insert(WG.errors, e)
	while #WG.errors > ERROR_CAP do table.remove(WG.errors, 1) end
	if DB then
		if type(DB.uiErrors) ~= "table" then DB.uiErrors = {} end
		table.insert(DB.uiErrors, e)
		while #DB.uiErrors > ERROR_CAP do table.remove(DB.uiErrors, 1) end
	end
	if WG.debug then
		WG:Print("|cffff5050" .. e.where .. ": " .. e.err .. "|r")
	elseif not quiet and not errorSaid then
		errorSaid = true
		WG:Print("caught an error (" .. e.where .. ") and kept recording. /gl bug <what you were doing> sends it to the toolkit.")
	end
end

-- Run fn(...) and return what it returns; an error is recorded (above) instead of reaching the game. Everything the
-- game calls later, outside an event handler (hooks, timers, clicks, keys, slash commands), goes through this.
function WG.Try(where, fn, ...)
	local ok, a, b, c, d = pcall(fn, ...)
	if ok then return a, b, c, d end
	WG:ReportError(where, a)
	return nil
end

function WG.Guard(where, fn)
	return function(...) return WG.Try(where, fn, ...) end
end

-- C_Timer.After with the callback guarded: it runs on a later frame, where nothing else would catch its error.
function WG.After(delay, where, fn)
	local g = WG.Guard("timer:" .. where, fn)
	if C_Timer and C_Timer.After then C_Timer.After(delay, g) else g() end
end

-------------------------------------------------------------------------------- database
-- One character under two keys: Forever's GetRealmName() answers "" at times, so a character saved as "Ada" in one
-- session became "Ada-Normal" in another, and its gold counted twice toward the mount. The realm-less entry is folded
-- into the only entry with that name and a realm (container by container, the newer read wins), as the toolkit does
-- (ledger.fold_realmless); a name with entries on two realms is left alone.
local CONTAINERS = { "bags", "bank", "mail", "auctions" }
local MERGED = { bags = true, bank = true, mail = true, auctions = true, money = true, moneyAt = true }
local function stamp(t) return type(t) == "table" and tonumber(t.at) or 0 end

local function newest(c)
	local n = tonumber(c.moneyAt) or 0
	for _, k in ipairs(CONTAINERS) do
		if stamp(c[k]) > n then n = stamp(c[k]) end
	end
	return n
end

local function mergeChar(into, from)
	-- the other fields (cooldowns, recipes, professions) come from whichever entry was read last
	local fromNewer = newest(from) > newest(into)
	for _, k in ipairs(CONTAINERS) do
		if type(from[k]) == "table" and stamp(from[k]) > stamp(into[k]) then into[k] = from[k] end
	end
	if from.money ~= nil and (tonumber(from.moneyAt) or 0) > (tonumber(into.moneyAt) or 0) then
		into.money, into.moneyAt = from.money, from.moneyAt
	end
	for k, v in pairs(from) do
		if into[k] == nil or (fromNewer and not MERGED[k]) then
			into[k] = v
		end
	end
end

local function charKey()
	local name = safe(UnitName, "player") or "?"
	local realm = safe(GetRealmName) or ""
	local key = realm ~= "" and (name .. "-" .. realm) or name
	local list, prefix = {}, name .. "-"
	for k, c in pairs(DB.chars) do
		if type(k) == "string" and k:sub(1, #prefix) == prefix and type(c) == "table" then table.insert(list, k) end
	end
	local target = key
	if realm == "" then target = (#list == 1) and list[1] or nil
	elseif #list > 1 or (#list == 1 and list[1] ~= key) then target = nil end
	if not target then return key end
	local bare = DB.chars[name]
	if type(bare) == "table" then
		if type(DB.chars[target]) == "table" then mergeChar(DB.chars[target], bare) else DB.chars[target] = bare end
		DB.chars[name] = nil
	end
	return target
end

-- Who is playing: filled again at login, since some of it can be missing while the addon loads.
local function identify()
	if not CHAR then return end
	CHAR.name = safe(UnitName, "player") or CHAR.name
	local realm = safe(GetRealmName)
	if realm and realm ~= "" then CHAR.realm = realm end
	CHAR.faction = safe(UnitFactionGroup, "player") or CHAR.faction
	local _, classFile = safe(UnitClass, "player")
	CHAR.class = classFile or CHAR.class
	local _, raceFile = safe(UnitRace, "player")
	CHAR.race = raceFile or CHAR.race
	CHAR.level = safe(UnitLevel, "player") or CHAR.level
end

-- Item names the client gave, the newest kept (the toolkit has the older ones from earlier syncs).
local function pruneItems()
	local list = {}
	for id, e in pairs(DB.items) do
		if type(e) ~= "table" then DB.items[id] = nil else table.insert(list, { id = id, t = tonumber(e.at) or 0 }) end
	end
	if #list <= ITEMS_CAP then return end
	table.sort(list, function(a, b) return a.t > b.t end)
	for i = ITEMS_CAP + 1, #list do DB.items[list[i].id] = nil end
end

local function initDB()
	if type(WowGoldDB) ~= "table" then WowGoldDB = {} end
	DB = WowGoldDB
	DB.schema = 1
	DB.addonVersion = WG.version
	-- tables only: a damaged or hand-edited SavedVariables file starts that part afresh instead of breaking a screen
	-- (the income logs loot/money/quests/progress included)
	for _, k in ipairs({ "chars", "log", "mailSeen", "decisions", "items", "vendor", "flipLots", "scanNudge", "uiErrors",
		"loot", "money", "quests", "progress", "runs" }) do
		if type(DB[k]) ~= "table" then DB[k] = {} end
	end
	DB.sessionStart = now()
	for k, c in pairs(DB.chars) do
		if type(c) ~= "table" then DB.chars[k] = nil end
	end
	local key = charKey()
	if type(DB.chars[key]) ~= "table" then DB.chars[key] = {} end
	CHAR = DB.chars[key]
	identify()
	pruneItems()
end
WG.InitDB = initDB

function WG.Char() return CHAR end

local function snapshotMoney()
	if not CHAR or not GetMoney then return end
	CHAR.money = GetMoney()
	CHAR.moneyAt = now()
end

-------------------------------------------------------------------------------- bags & bank
local function containerSlots(bag)
	if C_Container and C_Container.GetContainerNumSlots then return C_Container.GetContainerNumSlots(bag) or 0 end
	if GetContainerNumSlots then return GetContainerNumSlots(bag) or 0 end
	return 0
end

WG.ContainerSlots = containerSlots

local function containerItem(bag, slot)
	if C_Container and C_Container.GetContainerItemInfo then
		local info = C_Container.GetContainerItemInfo(bag, slot)
		-- a slot holding something without an item id (a battle pet cage) is false: taken, but no item
		-- isBound: soulbound (worn once, or bound on pickup): it can't be sold, so the plan and alerts leave it out
		if info then return info.itemID or itemIDFromLink(info.hyperlink) or false, info.stackCount or 1, info.hyperlink, info.isBound and true or false end
		return nil
	end
	if GetContainerItemInfo then
		local _, count, _, _, _, _, link = GetContainerItemInfo(bag, slot)
		if link then return itemIDFromLink(link) or false, count or 1, link end
	end
	return nil
end
WG.ContainerItem = containerItem

-- items by id, plus the number of slots and how many are empty (the plan warns when the bags are nearly full), and
-- how many of each are soulbound (bound[id]; only where the client says, C_Container)
local function scanBags(bags)
	local items, slots, free, bound = {}, 0, 0, {}
	for _, bag in ipairs(bags) do
		local n = containerSlots(bag)
		slots = slots + n
		for slot = 1, n do
			local id, count, link, isBound = containerItem(bag, slot)
			if id then
				items[id] = (items[id] or 0) + (count or 1)
				if isBound then bound[id] = (bound[id] or 0) + (count or 1) end
				remember(id, link)
				if WG.RecordVendor then WG.RecordVendor(id) end
			elseif id == nil then
				free = free + 1
			end
		end
	end
	return items, slots, free, bound
end

local function inventoryBags()
	local bags = { 0, 1, 2, 3, 4 }
	local reagent = (Enum and Enum.BagIndex and Enum.BagIndex.ReagentBag) or 5
	table.insert(bags, reagent)
	return bags
end

function WG:ScanBags()
	if not CHAR then return end
	local items, slots, free, bound = scanBags(inventoryBags())
	-- An empty scan of a character whose bags held items means the client isn't ready (or is tearing down):
	-- every character carries at least a hearthstone, so keep the last good scan.
	if next(items) == nil and CHAR.bags and CHAR.bags.items and next(CHAR.bags.items) ~= nil then return end
	-- boundv: this scan knows which items are soulbound (an older addon's scan says nothing either way)
	CHAR.bags = { at = now(), items = items, slots = slots, free = free, bound = bound, boundv = 1 }
end

WG.bankOpen = false
function WG:ScanBank()
	if not CHAR or not self.bankOpen then return end
	local bags = {}
	local skip = {}
	for _, b in ipairs(inventoryBags()) do skip[b] = true end
	for id = -4, 20 do
		if not skip[id] and containerSlots(id) > 0 then table.insert(bags, id) end
	end
	local items, _, _, bound = scanBags(bags)
	CHAR.bank = { at = now(), items = items, bound = bound, boundv = 1 }
end

-------------------------------------------------------------------------------- mail
-- Turn a game format string ("Auction successful: %s") into a Lua pattern that captures the %s part.
local function mailPattern(globalString)
	if type(globalString) ~= "string" then return nil end
	local s = globalString:gsub("%%%d?%$?s", "\001")
	s = s:gsub("%%%d?%$?d", "\002")
	s = s:gsub("([%%%(%)%.%+%-%*%?%[%]%^%$])", "%%%1")
	s = s:gsub("\001", "(.+)")
	s = s:gsub("\002", "(%%d+)")
	return "^" .. s .. "$"
end

-- A mail's identity: its subject, what its invoice says (that stays when you take the money; the mail's own money
-- drops to 0, which used to log every sale twice) and when it arrived, in 30-minute steps (a neighbouring step counts
-- as the same mail, since the arrival time is worked out from the days left and can drift over a boundary).
local function mailArrival(daysLeft)
	return math.floor((now() - math.floor((AH_MAIL_DAYS - (daysLeft or AH_MAIL_DAYS)) * 86400)) / 1800)
end

local function mailKey(subject, extra, bucket)
	return string.format("%s|%s|%d", subject or "", extra or "", bucket)
end

local function mailSeen(subject, extra, bucket)
	local seen = DB.mailSeen
	return seen[mailKey(subject, extra, bucket)] or seen[mailKey(subject, extra, bucket - 1)]
		or seen[mailKey(subject, extra, bucket + 1)]
end

-- "Swiftness Potion (10)" -> "Swiftness Potion", 10
local function splitCount(name)
	if type(name) ~= "string" then return name, nil end
	local base, n = name:match("^(.-)%s*%((%d+)%)$")
	if base and base ~= "" then return base, tonumber(n) end
	return name, nil
end
WG.SplitCount = splitCount

-- GetInboxInvoiceInfo: invoiceType, itemName, playerName, bid, buyout, deposit, consignment, moneyDelay, etaHour,
-- etaMin, count, commerceAuction (warcraft.wiki.gg; count is the 11th). Forever has been seen putting the stack size
-- in a price field, so the sale price comes from the mail's money when it's there (sale + deposit - cut), else the
-- larger of bid and buyout; the quantity from count, else the subject's "(N)", else 1.
local function readInvoice(i, subjectCount, mailMoney)
	if not GetInboxInvoiceInfo then return nil end
	local invoiceType, itemName, _, bid, buyout, deposit, consignment, moneyDelay, _, _, count, commerce = GetInboxInvoiceInfo(i)
	if not invoiceType then return nil end
	local inv = { invoice = invoiceType, deposit = deposit, cut = consignment, bid = bid, buyout = buyout,
		count = count, commodity = commerce and true or nil }
	local qty = (type(count) == "number" and count > 0) and count or subjectCount or 1
	inv.qty = qty
	local high = math.max(tonumber(bid) or 0, tonumber(buyout) or 0)
	if invoiceType == "seller" and type(mailMoney) == "number" and mailMoney > 0 then
		inv.gross = mailMoney - (deposit or 0) + (consignment or 0)
	elseif high > 0 then
		inv.gross = high
	end
	if moneyDelay and moneyDelay > 0 then inv.delay = moneyDelay end
	if itemName then
		local base = splitCount(itemName)
		inv.name = base
	end
	return inv
end

function WG:ScanMail()
	if not CHAR or not GetInboxNumItems then return end
	local n = GetInboxNumItems() or 0
	local items, money, expires = {}, 0, {}
	local maxAttach = ATTACHMENTS_MAX_RECEIVE or 16
	local soldPat = mailPattern(AUCTION_SOLD_MAIL_SUBJECT)
	local wonPat = mailPattern(AUCTION_WON_MAIL_SUBJECT)
	local expPat = mailPattern(AUCTION_EXPIRED_MAIL_SUBJECT)
	local canPat = mailPattern(AUCTION_REMOVED_MAIL_SUBJECT)
	for i = 1, n do
		local _, _, sender, subject, mMoney, _, daysLeft, hasItem = GetInboxHeaderInfo(i)
		money = money + (mMoney or 0)
		-- when this mail runs out: an auction's mail is deleted then, with what is still attached to it
		local dies = (type(daysLeft) == "number" and daysLeft > 0) and math.floor(now() + daysLeft * 86400) or nil
		if hasItem then
			for a = 1, maxAttach do
				local link = GetInboxItemLink and GetInboxItemLink(i, a)
				if link then
					local _, itemID, _, count = GetInboxItem(i, a)
					itemID = itemID or itemIDFromLink(link)
					if itemID then
						items[itemID] = (items[itemID] or 0) + (count or 1)
						if dies and (not expires[itemID] or dies < expires[itemID]) then expires[itemID] = dies end
						remember(itemID, link)
						if WG.RecordVendor then WG.RecordVendor(itemID) end
					end
				end
			end
		end
		local kind, name
		if subject then
			if soldPat and subject:match(soldPat) then kind, name = "sold", subject:match(soldPat)
			elseif wonPat and subject:match(wonPat) then kind, name = "won", subject:match(wonPat)
			elseif expPat and subject:match(expPat) then kind, name = "expired", subject:match(expPat)
			elseif canPat and subject:match(canPat) then kind, name = "cancelled", subject:match(canPat) end
		end
		if kind then
			local base, subjectCount = splitCount(name)
			local inv = readInvoice(i, subjectCount, mMoney)
			local extra = inv and string.format("%s:%s:%s", tostring(inv.deposit or ""), tostring(inv.cut or ""),
				tostring(inv.qty or "")) or ""
			local bucket = mailArrival(daysLeft)
			local key = mailKey(subject, extra, bucket)
			local legacy = string.format("%s|%d|%d", subject, math.floor(mMoney or 0), bucket)
			local legacy0 = string.format("%s|%d|%d", subject, 0, bucket)
			if DB.mailSeen[legacy] or DB.mailSeen[legacy0] then
				DB.mailSeen[key] = DB.mailSeen[key] or now()   -- logged by an older version: don't log it again
			end
			if not mailSeen(subject, extra, bucket) then
				local row = { name = (inv and inv.name) or base, subject = subject }
				row.item = WG.nameToID[row.name] or WG.nameToID[name or ""]
				row.qty = (inv and inv.qty) or subjectCount or 1
				if inv then
					row.invoice, row.gross, row.deposit, row.cut = inv.invoice, inv.gross, inv.deposit, inv.cut
					row.bid, row.buyout, row.count, row.commodity, row.delay = inv.bid, inv.buyout, inv.count, inv.commodity, inv.delay
				end
				if kind == "sold" then row.net = mMoney end
				if kind == "won" then row.total = row.gross end
				WG:Log(kind, row)
				DB.mailSeen[key] = now()
			end
		end
	end
	CHAR.mail = { at = now(), items = items, money = money, expires = expires }
	-- cap the seen-mail memory
	local count = 0
	for _ in pairs(DB.mailSeen) do count = count + 1 end
	if count > MAIL_SEEN_CAP then
		local cutoff = now() - 40 * 86400
		for k, t in pairs(DB.mailSeen) do
			if type(t) ~= "number" or t < cutoff then DB.mailSeen[k] = nil end   -- an older file's odd values go too
		end
	end
end

-------------------------------------------------------------------------------- auction house
local pendingCommodity = nil

function WG:ScanOwnedAuctions()
	if not CHAR or not C_AuctionHouse or not C_AuctionHouse.GetNumOwnedAuctions then return end
	local list = {}
	local n = C_AuctionHouse.GetNumOwnedAuctions() or 0
	for i = 1, n do
		local a = C_AuctionHouse.GetOwnedAuctionInfo(i)
		if a then
			local id = a.itemKey and a.itemKey.itemID or itemIDFromLink(a.itemLink)
			if id then
				remember(id, a.itemLink)
				if WG.RecordVendor then WG.RecordVendor(id) end
				local qty = a.quantity or 1
				table.insert(list, {
					id = a.auctionID, item = id, qty = qty, buyout = a.buyoutAmount,
					unit = a.buyoutAmount and math.floor(a.buyoutAmount / math.max(qty, 1)) or nil,
					status = a.status, left = a.timeLeftSeconds,
				})
			end
		end
	end
	CHAR.auctions = { at = now(), list = list }
end

local function itemIDFromLocation(loc)
	if not loc then return nil end
	if C_Item and C_Item.GetItemID then
		local ok, id = pcall(C_Item.GetItemID, loc)
		if ok and id then return id end
	end
	if C_Item and C_Item.GetItemLink then
		local ok, link = pcall(C_Item.GetItemLink, loc)
		if ok then return itemIDFromLink(link) end
	end
	return nil
end

-- How many of an item stack in one bag slot (1 for gear), or nil while the client doesn't know the item yet.
function WG.MaxStack(itemID)
	if C_Item and C_Item.GetItemMaxStackSizeByID then
		local ok, n = pcall(C_Item.GetItemMaxStackSizeByID, itemID)
		if ok and type(n) == "number" then return n end
	end
	local f = (C_Item and C_Item.GetItemInfo) or GetItemInfo
	if f then
		local ok, n = pcall(function() return select(8, f(itemID)) end)
		if ok and type(n) == "number" then return n end
	end
	return nil
end

local function installHooks()
	if not C_AuctionHouse or not hooksecurefunc then return end
	local function hook(fname, fn)
		-- the hook runs inside the game's own call: its error must never reach the game
		if C_AuctionHouse[fname] then pcall(hooksecurefunc, C_AuctionHouse, fname, WG.Guard(fname, fn)) end
	end
	hook("PostCommodity", function(item, duration, quantity, unitPrice)
		local id = itemIDFromLocation(item)
		WG:Log("post", { item = id, qty = quantity, unit = unitPrice, dur = duration, commodity = true })
	end)
	-- A post of gear (anything not a commodity) with a quantity over 1 makes one auction per piece, each at the full
	-- buyout: Dec 1, 31 writs listed at 31s each made 31 auctions and were logged "unit 100, buyout 3100". Only an
	-- item that stacks makes one auction of the whole stack, priced at the buyout.
	hook("PostItem", function(item, duration, quantity, bid, buyout)
		local id = itemIDFromLocation(item)
		local n = math.max(quantity or 1, 1)
		local stack = id and WG.MaxStack(id)
		local auctions = (n > 1 and (stack == nil or stack <= 1)) and n or 1
		local pieces = n / auctions                                       -- pieces in each auction
		WG:Log("post", { item = id, qty = quantity, auctions = auctions,
			unit = buyout and math.floor(buyout / pieces) or nil, buyout = buyout, dur = duration })
	end)
	hook("StartCommoditiesPurchase", function(itemID, quantity)
		pendingCommodity = { item = itemID, qty = quantity, at = now() }
	end)
	hook("ConfirmCommoditiesPurchase", function(itemID, quantity)
		pendingCommodity = pendingCommodity or {}
		pendingCommodity.item, pendingCommodity.qty, pendingCommodity.confirmed = itemID, quantity, true
	end)
	hook("PlaceBid", function(auctionID, bidAmount)
		local id, qty
		if C_AuctionHouse.GetAuctionInfoByID then
			local info = safe(C_AuctionHouse.GetAuctionInfoByID, auctionID)
			if info then
				id = info.itemKey and info.itemKey.itemID or itemIDFromLink(info.itemLink)
				qty = info.quantity
			end
		end
		WG:Log("buy", WG.FlipTag({ item = id, qty = qty or 1, total = bidAmount, unit = bidAmount and math.floor(bidAmount / math.max(qty or 1, 1)) or nil, id = auctionID }))
		if auctionID then WG.boughtAuctions[auctionID] = now() end
	end)
	hook("CancelAuction", function(auctionID)
		WG:Log("cancel", { id = auctionID })
		if auctionID then WG.cancelAsked[auctionID] = now() end
	end)
end

-------------------------------------------------------------------------------- professions
function WG:ScanProfessions()
	if not CHAR then return end
	local profs = {}
	if GetProfessions and GetProfessionInfo then
		local list = { GetProfessions() }
		for i = 1, select("#", GetProfessions()) do
			local idx = list[i]
			if idx then
				local name, _, rank, max = GetProfessionInfo(idx)
				if name then table.insert(profs, { name = name, rank = rank, max = max }) end
			end
		end
	elseif GetNumSkillLines and GetSkillLineInfo then
		for i = 1, GetNumSkillLines() do
			local name, isHeader, _, rank, _, _, max = GetSkillLineInfo(i)
			if name and not isHeader and max and max > 1 then table.insert(profs, { name = name, rank = rank, max = max }) end
		end
	end
	if #profs > 0 then CHAR.professions = profs; WG:PruneRecipes() end
end

-- Your own profession's name, or nil for every window that isn't yours. A window opened from someone's link in chat,
-- a guild member's list or an NPC crafter lists that other crafter's recipes as "learned": they are not this
-- character's (an alt read 78 Enchanting recipes it never had from such a window, Dec 14). The name must also be one
-- of this character's own professions as the skill list reads them.
local function ownProfession()
	local T = C_TradeSkillUI
	for _, f in ipairs({ "IsTradeSkillLinked", "IsTradeSkillGuild", "IsTradeSkillGuildMember", "IsNPCCrafting" }) do
		if T[f] and safe(T[f]) then return nil end
	end
	if not T.GetBaseProfessionInfo then return nil end
	local info = safe(T.GetBaseProfessionInfo)
	local name = type(info) == "table" and info.professionName or nil
	if type(name) ~= "string" or name == "" then return nil end
	if type(CHAR.professions) == "table" and #CHAR.professions > 0 then
		for _, p in ipairs(CHAR.professions) do
			if type(p) == "table" and p.name == name then return name end
		end
		return nil
	end
	return name
end
WG.OwnProfession = ownProfession

-- Recipes kept under a profession this character no longer has (or never had: see ownProfession) are dropped.
function WG:PruneRecipes()
	if not CHAR or type(CHAR.recipes) ~= "table" or type(CHAR.professions) ~= "table" or #CHAR.professions == 0 then
		return
	end
	local mine = {}
	for _, p in ipairs(CHAR.professions) do if type(p) == "table" and p.name then mine[p.name] = true end end
	for name in pairs(CHAR.recipes) do
		if not mine[name] then CHAR.recipes[name] = nil end
	end
end

function WG:ScanTradeSkill()
	if not CHAR or not C_TradeSkillUI or not C_TradeSkillUI.GetAllRecipeIDs then return end
	local profName = ownProfession()
	if not profName then return end
	local ids = safe(C_TradeSkillUI.GetAllRecipeIDs) or {}
	local learned = {}
	CHAR.cooldowns = CHAR.cooldowns or {}
	for _, rid in ipairs(ids) do
		local r = safe(C_TradeSkillUI.GetRecipeInfo, rid)
		if r and r.learned then
			table.insert(learned, r.name)
			if C_TradeSkillUI.GetRecipeCooldown then
				local cd = safe(C_TradeSkillUI.GetRecipeCooldown, rid)
				if cd and cd > 0 then
					CHAR.cooldowns[r.name] = now() + math.floor(cd)
				elseif CHAR.cooldowns[r.name] and CHAR.cooldowns[r.name] > now() and cd == 0 then
					CHAR.cooldowns[r.name] = now()
				end
			end
		end
	end
	if profName and #learned > 0 then
		CHAR.recipes = CHAR.recipes or {}
		CHAR.recipes[profName] = learned
	end
end

-------------------------------------------------------------------------------- decisions
-- What you click in the Quest Log (place or skip a wager, accept or ignore a scout report finding, hire or pass on
-- a Gladiator). The addon only writes them down: the Mac sync uploads WowGoldDB after a /reload or logout and the
-- toolkit acts on them (see docs/ADDON.md). Nothing here touches the game.
local ACTIONS = { research = { accept = true, ignore = true }, wager = { place = true, skip = true } }
local sessionUids = {}

-- `terms` (a placed wager only): what its card showed at the click, { e = buy max, t = target, by = day, ph = chance,
-- q = size }. Cards are re-issued with new numbers every run, so the click keeps the ones he agreed to. `via` (a
-- placed wager only): "buy" when buying it through the auction house panel's wager search placed it (WagerBuy.lua),
-- "ask" when its row's Place followed a buy; nil for the Wagers page's Place.
function WG:Decide(kind, target, action, terms, via)
	if not DB then return nil end
	if not (ACTIONS[kind] and ACTIONS[kind][action]) or type(target) ~= "string" or target == "" then return nil end
	DB.decisionSeq = (DB.decisionSeq or 0) + 1
	local at = now()
	local by = (CHAR and CHAR.name) or UnitName("player") or "?"
	local entry = { uid = string.format("addon:%s:%d:%d", by, at, DB.decisionSeq), kind = kind, target = target,
		action = action, at = at, by = by }
	if type(terms) == "table" then
		local t = {}
		for _, k in ipairs({ "e", "t", "by", "ph", "q" }) do
			if type(terms[k]) == "number" then t[k] = terms[k] end
		end
		if t.t then entry.terms = t end
	end
	if action == "place" and (via == "buy" or via == "ask") then entry.via = via end
	table.insert(DB.decisions, entry)
	sessionUids[entry.uid] = true
	while #DB.decisions > DECISION_CAP do table.remove(DB.decisions, 1) end
	return entry
end

-- The newest decision written here for a target (any session), and whether this session made it (so it can be undone).
function WG:DecisionFor(target)
	if not (DB and DB.decisions) then return nil end
	for i = #DB.decisions, 1, -1 do
		local e = DB.decisions[i]
		if e.target == target then return e, sessionUids[e.uid] == true end
	end
	return nil
end

-- Undo only works for this session's clicks: older ones have already gone to the toolkit with a sync.
function WG:Undo(target)
	if not (DB and DB.decisions) then return false end
	for i = #DB.decisions, 1, -1 do
		local e = DB.decisions[i]
		if e.target == target then
			if not sessionUids[e.uid] then return false end
			table.remove(DB.decisions, i)
			sessionUids[e.uid] = nil
			return true
		end
	end
	return false
end

-- Clicks made this session (the "Send now" button shows while there are any).
function WG:SessionDecisions()
	local n = 0
	for _ in pairs(sessionUids) do n = n + 1 end
	return n
end

-- Decisions written here that the toolkit hasn't listed as processed yet.
function WG:PendingDecisions()
	if not (DB and DB.decisions) then return 0 end
	local d = WG.Data()
	local uids, done = d.doneUids or {}, d.done or {}
	local n = 0
	for _, e in ipairs(DB.decisions) do
		if not uids[e.uid] and not done[e.target] then n = n + 1 end
	end
	return n
end

-- Forget decisions the toolkit has processed (listed in the data file) once they are a day old.
function WG:PruneDecisions(doneUids)
	if not (DB and DB.decisions) or type(doneUids) ~= "table" then return 0 end
	local keep, dropped, cutoff = {}, 0, now() - 86400
	for _, e in ipairs(DB.decisions) do
		if doneUids[e.uid] and (e.at or 0) < cutoff then dropped = dropped + 1 else table.insert(keep, e) end
	end
	DB.decisions = keep
	return dropped
end

-------------------------------------------------------------------------------- events
local frame = CreateFrame("Frame")
WG.frame = frame
-------------------------------------------------------------------------------- names for Forever's new items
-- Items new in Forever aren't in any public database yet. The toolkit lists the ones it can't name in
-- WowGoldData.want; the game client knows them, so we ask it (GetItemInfo is a read-only query) and save the
-- answers in WowGoldDB.items for the next sync. A few per tick, so login stays smooth.
local resolveQueue, resolveTries, resolveTicker = {}, {}, nil

local function itemInfo(id)
	local f = (C_Item and C_Item.GetItemInfo) or GetItemInfo
	if not f then return nil end
	local ok, name, _, quality, ilvl, minLevel, itype, isub, stack, equipLoc, _, sellPrice, classID, subclassID, bindType = pcall(f, id)
	if not ok or not name then return nil end
	return { n = name, q = quality, il = ilvl, ml = minLevel, ct = itype, st = isub, sk = stack,
		el = (equipLoc and equipLoc ~= "") and equipLoc or nil, sp = sellPrice, c = classID, s = subclassID, b = bindType, at = time() }
end

local function resolveSome()
	DB.items = DB.items or {}
	local done = 0
	while done < 8 and #resolveQueue > 0 do
		local id = table.remove(resolveQueue, 1)
		if not DB.items[id] then
			local info = itemInfo(id)
			if info then
				DB.items[id] = info
			else
				-- not cached yet: the client has asked the server, so try again on a later tick
				resolveTries[id] = (resolveTries[id] or 0) + 1
				if resolveTries[id] < 4 then table.insert(resolveQueue, id) end
			end
		end
		done = done + 1
	end
	if #resolveQueue == 0 and resolveTicker then
		resolveTicker:Cancel()
		resolveTicker = nil
	end
end
WG.ResolveSome = resolveSome
WG.ItemInfo = itemInfo

-------------------------------------------------------------------------------- vendor prices, as the game says
-- Forever changes some vendor prices (a weekly reset made selling Iron Grenades cost gold), so offline datasets go
-- stale. The client is the ground truth: every item the addon sees has its merchant price written down here and
-- synced (WowGoldDB.vendor[itemID] = {p = copper, t = time, c = character}); 0 means a merchant won't buy it.
local function pruneVendor()
	local list = {}
	for id, e in pairs(DB.vendor) do table.insert(list, { id = id, t = (type(e) == "table" and e.t) or 0 }) end
	table.sort(list, function(a, b) return a.t > b.t end)
	for i = VENDOR_CAP + 1, #list do DB.vendor[list[i].id] = nil end
	DB.vendorN = math.min(#list, VENDOR_CAP)
end

-- Ask the client for an item's merchant price and remember it. Returns the price (0 = unsellable), or nil when the
-- client doesn't have the item cached yet (it fetches it, so a later look usually works).
function WG.RecordVendor(id)
	if not (DB and id) then return nil end
	local info = itemInfo(id)
	if not info or info.sp == nil then return nil end
	DB.vendor = DB.vendor or {}
	local e = DB.vendor[id]
	if type(e) ~= "table" then
		e = {}
		DB.vendor[id] = e
		DB.vendorN = (DB.vendorN or 0) + 1
	end
	e.p, e.t = info.sp, now()
	e.c = (CHAR and CHAR.name) or e.c
	if DB.vendorN > VENDOR_CAP + 250 then pruneVendor() end
	return info.sp
end

local function countVendor()
	if type(DB.vendor) ~= "table" then DB.vendor = {} end
	local n = 0
	for _ in pairs(DB.vendor) do n = n + 1 end
	DB.vendorN = n
	if n > VENDOR_CAP then pruneVendor() end
end

-- Items the toolkit put in front of you (wagers, today's quests, flips): remember their merchant prices too.
function WG:RecordDataItems()
	local d = WG.Data()
	local ids = {}
	local function add(e) if type(e) == "table" and e.i then ids[e.i] = true end end
	for _, w in ipairs(d.wagers or {}) do add(w) end
	for _, f in ipairs(d.flips or {}) do add(f) end
	local p = d.plan or {}
	for _, key in ipairs({ "sell", "buy", "hold", "wild", "farm", "craft" }) do
		for _, e in ipairs(p[key] or {}) do add(e) end
	end
	local n = 0
	for id in pairs(ids) do
		if WG.RecordVendor(id) ~= nil then n = n + 1 end
	end
	return n
end

function WG:ResolveWanted()
	local want = WG.Data().want
	if type(want) ~= "table" then return 0 end
	DB.items = DB.items or {}
	for _, id in ipairs(want) do
		if not DB.items[id] then table.insert(resolveQueue, id) end
	end
	if #resolveQueue > 0 and not resolveTicker and C_Timer and C_Timer.NewTicker then
		resolveTicker = C_Timer.NewTicker(0.25, function()
			local ok, err = pcall(resolveSome)
			if not ok then
				WG:ReportError("timer:names", err)
				if resolveTicker then resolveTicker:Cancel(); resolveTicker = nil end   -- once, not four times a second
			end
		end)
	end
	return #resolveQueue
end

-------------------------------------------------------------------------------- merchant prices of every item we track
-- The toolkit's merchant prices come from the game's data files and Blizzard's item API, and a price changed on the
-- server (a hotfix) reaches neither: on Dec 7 five flip alerts were built on 2g 50s a merchant didn't pay. A flip
-- alert now needs this client's price, so after login the addon asks the client for every item in WowGoldData.vc
-- (flips first, then what you hold, then the market) a few per tick, the way it asks for names, and writes each
-- answer down with WG.RecordVendor. One priced within the last 20 hours isn't asked again. GetItemInfo only reads.
local vendorQueue, vendorTries, vendorWaiting, vendorTicker = {}, {}, {}, nil
local VENDOR_FRESH = 20 * 3600

local function vendorSome()
	local done = 0
	while done < 8 and #vendorQueue > 0 do
		local id = table.remove(vendorQueue, 1)
		if WG.RecordVendor(id) == nil then
			-- not cached yet: the client has asked the server; the answer (GET_ITEM_INFO_RECEIVED) or a later tick records it
			vendorWaiting[id] = true
			vendorTries[id] = (vendorTries[id] or 0) + 1
			if vendorTries[id] < 4 then table.insert(vendorQueue, id) end
		else
			vendorWaiting[id] = nil
		end
		done = done + 1
	end
	if #vendorQueue == 0 and vendorTicker then
		vendorTicker:Cancel()
		vendorTicker = nil
	end
end
WG.VendorSome = vendorSome

-- An item the walker asked for arrived from the server: write its price down now.
function WG.VendorArrived(itemID, ok)
	if not (itemID and vendorWaiting[itemID]) or ok == false then return end
	if WG.RecordVendor(itemID) ~= nil then vendorWaiting[itemID] = nil end
end

function WG:CheckVendorPrices()
	local vc = WG.Data().vc
	if type(vc) ~= "table" or not DB then return 0 end
	DB.vendor = DB.vendor or {}
	local cutoff, queued = now() - VENDOR_FRESH, {}
	for _, id in ipairs(vendorQueue) do queued[id] = true end
	for _, id in ipairs(vc) do
		local e = DB.vendor[id]
		if type(id) == "number" and not queued[id] and not (type(e) == "table" and (e.t or 0) >= cutoff) then
			table.insert(vendorQueue, id)
			queued[id] = true
		end
	end
	if #vendorQueue > 0 and not vendorTicker and C_Timer and C_Timer.NewTicker then
		vendorTicker = C_Timer.NewTicker(0.25, function()
			local ok, err = pcall(vendorSome)
			if not ok then
				WG:ReportError("timer:vendor", err)
				if vendorTicker then vendorTicker:Cancel(); vendorTicker = nil end   -- once, not four times a second
			end
		end)
	end
	return #vendorQueue
end

local pendingBags = false

local handlers = {}

local hooked = false
local function hookOnce()
	if hooked then return end
	hooked = true
	WG.Try("load:hooks", installHooks)
end

function handlers.ADDON_LOADED(name)
	if name ~= ADDON then return end
	-- each step on its own: one that fails leaves the others, and PLAYER_LOGIN sets up what's missing
	WG.Try("load:db", initDB)
	WG.Try("load:vendor", countVendor)
	hookOnce()
end

function handlers.PLAYER_LOGIN()
	if not (DB and CHAR) then initDB(); countVendor() end
	hookOnce()
	identify()
	local d = WG.Data()
	if WG.dataError then
		WG:ReportError("data file", WG.dataError, true)
		WG:Print("couldn't read its data file (" .. WG.dataError .. "). The next sync replaces it.")
	end
	if type(d.schema) == "number" and d.schema > WG.DATA_SCHEMA then
		WG:Print(string.format("the data file is newer than this addon (schema %d; this version reads %d): some of it "
			.. "may not show. Update Goblin Ledger (the sync installs the new one).", d.schema, WG.DATA_SCHEMA))
	end
	snapshotMoney()
	if GetMoney and (GetMoney() or 0) > 0 then WG.lastMoney = GetMoney() end
	WG:ScanXP(true)
	WG:ScanReputation()
	WG:ScanBags()
	WG:ScanProfessions()
	WG:PruneDecisions(d.doneUids)
	if WG.OnLogin then WG:OnLogin() end
	-- bag contents and gold can arrive a moment after login: look again
	WG.After(5, "login", function() snapshotMoney(); WG:ScanBags() end)
	WG.After(15, "names", function() WG:ResolveWanted() end)
	WG.After(25, "vendor", function() WG:CheckVendorPrices() end)
end

function handlers.PLAYER_LEVEL_UP(level)
	if CHAR then CHAR.level = level end
	if WG.ScanXP then WG.xpLevel = nil; WG:ScanXP(true, level) end
end

function handlers.PLAYER_MONEY()
	snapshotMoney()
	if WG.LogMoney then WG.LogMoney() end
	if WG.OnMoney then WG:OnMoney() end
end

function handlers.PLAYER_ENTERING_WORLD(isInitialLogin, isReloadingUi)
	-- a loading screen (into or out of a dungeon) gets an XP sample, so dungeon time and questing time split cleanly
	if WG.ScanXP and not (isInitialLogin or isReloadingUi) then WG:ScanXP(true) end
	if WG.CopyRunLog then WG.Try("runs", function() WG:CopyRunLog() end) end
	if WG.CopyLevelLog then WG.Try("levels", function() WG:CopyLevelLog() end) end
	if WG.OnEnteringWorld then WG:OnEnteringWorld(isInitialLogin, isReloadingUi) end
end

function handlers.GET_ITEM_INFO_RECEIVED(itemID, ok)
	WG.VendorArrived(itemID, ok)
	if WG.OnItemInfo then WG:OnItemInfo(itemID, ok) end
end

-- results of a search you made (Auctionator's or the game's): the panels refresh their "now" prices
function handlers.COMMODITY_SEARCH_RESULTS_UPDATED() if WG.OnSearchResults then WG:OnSearchResults() end end
function handlers.ITEM_SEARCH_RESULTS_UPDATED() if WG.OnSearchResults then WG:OnSearchResults() end end

function handlers.BAG_UPDATE_DELAYED()
	if pendingBags then return end
	pendingBags = true
	local function run()
		pendingBags = false
		WG:ScanBags()
		if WG.bankOpen then WG:ScanBank() end
		if WG.OnBags then WG:OnBags() end
	end
	WG.After(0.5, "bags", run)
end

function handlers.BANKFRAME_OPENED() WG.bankOpen = true; WG:ScanBank() end
function handlers.BANKFRAME_CLOSED() WG:ScanBank(); WG.bankOpen = false end
function handlers.PLAYERBANKSLOTS_CHANGED() WG:ScanBank() end

function handlers.MAIL_SHOW() WG.places.mail = true; WG:ScanMail() end
function handlers.MAIL_INBOX_UPDATE() WG:ScanMail() end
function handlers.MAIL_CLOSED() WG.places.mail = nil; WG:ScanMail() end

function handlers.AUCTION_HOUSE_SHOW()
	WG.places.auction = true
	if C_AuctionHouse and C_AuctionHouse.QueryOwnedAuctions then safe(C_AuctionHouse.QueryOwnedAuctions, {}) end
	if WG.OnAuctionHouse then WG:OnAuctionHouse(true) end
end
function handlers.AUCTION_HOUSE_CLOSED()
	WG.places.auction = nil
	WG:ScanOwnedAuctions()
	if WG.OnAuctionHouse then WG:OnAuctionHouse(false) end
end
function handlers.OWNED_AUCTIONS_UPDATED() WG:ScanOwnedAuctions() end
function handlers.AUCTION_HOUSE_AUCTION_CREATED(auctionID)
	WG:Log("posted", { id = auctionID })
end
-- AUCTION_CANCELED fires whenever an auction leaves your list, whatever the reason: a buyer took it (Nov 30: the
-- alt's posts went a minute after posting, and their sale mails came an hour later), part of a commodity auction
-- sold (once per buyer), its time ran out (Dec 2: 31 writs at the minute their 8 hours ended), or you cancelled it.
-- It also fires for an auction you just bought out (Nov 28: six purchases logged six rows a second later): those
-- are left out. The row keeps its old name, "cancelled_now"; `asked` says whether you clicked cancel on that auction
-- in the last ten minutes (the CancelAuction hook), so a row with asked = false is a sale or an expiry, never a cancel.
WG.boughtAuctions = {}
WG.cancelAsked = {}
local CANCEL_ASK_S = 600
function handlers.AUCTION_CANCELED(auctionID)
	if auctionID and WG.boughtAuctions[auctionID] then
		WG.boughtAuctions[auctionID] = nil
		return
	end
	local at = auctionID and WG.cancelAsked[auctionID]
	if at then WG.cancelAsked[auctionID] = nil end
	WG:Log("cancelled_now", { id = auctionID, asked = (at ~= nil and now() - at <= CANCEL_ASK_S) })
end

-- The game's own word on an auction of yours, where the client sends it (the line "A buyer has been found for your
-- auction of ..." comes this way in the modern auction house, not as a system chat line): logged as "ah_notice"
-- with `kind` sold, expired or removed (cancelled), the auction's id when the client gives it, and the text.
local NOTICE_KINDS = { AuctionSold = "sold", AuctionExpired = "expired", AuctionRemoved = "removed" }
local function noticeKind(n)
	local e = Enum and Enum.AuctionHouseNotification
	if type(e) ~= "table" then return nil end
	for name, kind in pairs(NOTICE_KINDS) do if e[name] ~= nil and e[name] == n then return kind end end
	return nil
end
function handlers.AUCTION_HOUSE_SHOW_FORMATTED_NOTIFICATION(notification, text, auctionID)
	local kind = noticeKind(notification)
	if not kind then return end                                       -- only the ends of yours
	WG:Log("ah_notice", { kind = kind, text = type(text) == "string" and text or nil,
		id = type(auctionID) == "number" and auctionID or nil })
end

function handlers.COMMODITY_PRICE_UPDATED(unitPrice, totalPrice)
	if pendingCommodity then pendingCommodity.unit, pendingCommodity.total = unitPrice, totalPrice end
end
function handlers.COMMODITY_PURCHASE_SUCCEEDED()
	local p = pendingCommodity
	if p and p.item then
		WG:Log("buy", WG.FlipTag({ item = p.item, qty = p.qty, unit = p.unit, total = p.total, commodity = true }))
	end
	pendingCommodity = nil
	if WG.OnMoney then WG:OnMoney() end
end
function handlers.COMMODITY_PURCHASE_FAILED() pendingCommodity = nil end

-- The client can hand an addon a "secret" string (Dec 10, 2026: twelve "attempt to index local 'msg' (a secret string
-- value ...)" errors in his uiErrors in one evening): it can't be read, so it is skipped. The sale's mail still logs it.
local function secret(v)
	return issecretvalue ~= nil and issecretvalue(v) and true or false
end
WG.IsSecret = secret

function handlers.CHAT_MSG_SYSTEM(msg)
	if type(msg) ~= "string" or secret(msg) or not ERR_AUCTION_SOLD_S then return end
	local pat = mailPattern(ERR_AUCTION_SOLD_S)
	local name = pat and msg:match(pat)
	if name then WG:Log("sold_notice", { name = name, item = WG.nameToID[name] }) end
end

-- Fishing: what you catch and where, one row per fish (and one per fish that got away). The toolkit works out your
-- catches per 10 minutes and each water's mix from your own log, instead of a table from a guide. Reading only:
-- nothing is cast, looted or clicked here.
local function fishingPlace()
	local zone = (GetRealZoneText and GetRealZoneText()) or (GetZoneText and GetZoneText()) or ""
	local sub = (GetSubZoneText and GetSubZoneText()) or ""
	return zone ~= "" and zone or nil, sub ~= "" and sub or nil
end

local function logCatch()
	if not (IsFishingLoot and IsFishingLoot() and GetNumLootItems and GetLootSlotLink) then return end
	local zone, sub = fishingPlace()
	for slot = 1, GetNumLootItems() or 0 do
		local link = GetLootSlotLink(slot)
		local id = itemIDFromLink(link)
		if id then
			local _, _, qty = GetLootSlotInfo(slot)
			remember(id, link)
			WG:Log("catch", { item = id, qty = (type(qty) == "number" and qty > 0) and qty or 1, zone = zone, sub = sub })
		end
	end
end

-------------------------------------------------------------------------------- income (read only)
-- What you earn and where, so the toolkit can measure your own yields instead of a guide's: every loot window (what
-- was in it, the zone, and where it came from: a fishing catch, a herb, an ore vein, a skinned beast, a creature's
-- corpse, a container), every change of gold with a best guess at why, the quests you turn in, and your level, XP
-- and reputations. Nothing here casts, loots, clicks or opens anything: it reads windows and events you already see.
local function trim(list, cap)
	if #list > cap then
		local drop = #list - cap
		for _ = 1, drop do table.remove(list, 1) end
	end
end

local function clock() return (GetTime and GetTime()) or now() end
local function who() return CHAR and CHAR.name or (UnitName("player") or "?") end

-- the gathering spells (every rank Classic has) and the ones that open chests: matched by id, then by name
local GATHER_SPELLS = {
	[2366] = "herb", [2368] = "herb", [3570] = "herb", [11993] = "herb",
	[2575] = "mining", [2576] = "mining", [3564] = "mining", [10248] = "mining",
	[8613] = "skinning", [8617] = "skinning", [8618] = "skinning", [10768] = "skinning",
	[3365] = "opening", [6247] = "opening", [6477] = "opening", [21248] = "opening", [22810] = "opening",
}
local GATHER_NAMES = { ["Herb Gathering"] = "herb", ["Mining"] = "mining", ["Skinning"] = "skinning",
	["Opening"] = "opening", ["Opening - No Text"] = "opening" }
local function spellName(id)
	if C_Spell and C_Spell.GetSpellName then return safe(C_Spell.GetSpellName, id) end
	if GetSpellInfo then return (safe(GetSpellInfo, id)) end
end
local localNames
local function spellKind(id)
	if not id then return nil end
	if GATHER_SPELLS[id] then return GATHER_SPELLS[id] end
	local name = spellName(id)
	if not name then return nil end
	if GATHER_NAMES[name] then return GATHER_NAMES[name] end
	if not localNames then       -- a client in another language names the same spells in its own words
		localNames = {}
		for sid, kind in pairs(GATHER_SPELLS) do
			local n = spellName(sid)
			if n then localNames[n] = kind end
		end
	end
	return localNames[name]
end
WG.SpellKind = spellKind

local lastCast            -- {kind, at}: the last gathering spell you finished, for the loot window that follows it
local CAST_WINDOW = 3     -- seconds between the end of that cast and its loot window

local function guidKind(guid)
	if type(guid) ~= "string" then return nil end
	return guid:match("^(%a+)%-")
end

-- Where a loot window's goods came from: fishing says so itself; then the spell you just finished (a herb, an ore
-- vein, a skin, a chest's lock); then what the game says the loot belongs to (a creature, a game object, an item you
-- opened from your bags).
function WG.LootSource()
	if IsFishingLoot and IsFishingLoot() then return "fishing" end
	local cast = lastCast
	if cast and clock() - cast.at <= CAST_WINDOW then
		lastCast = nil
		return cast.kind == "opening" and "container" or cast.kind
	end
	local gtype
	if GetLootSourceInfo and GetNumLootItems then
		for slot = 1, GetNumLootItems() or 0 do
			gtype = guidKind((safe(GetLootSourceInfo, slot)))
			if gtype then break end
		end
	end
	if gtype == "Creature" or gtype == "Vehicle" then return "creature" end
	if gtype == "Item" then return "container" end
	if gtype == "GameObject" then return "object" end
	return "other"
end

-- Which creature a corpse's loot belongs to: the NPC id inside its GUID (Creature-0-server-map-shard-NPC-spawn).
-- A dungeon boss's drop chance needs every kill, the ones that left no blueprint too: each looted boss is a row with
-- its npc, so kills and drops are counted from the same log (research/studies/dungeon_farm.py).
function WG.LootNpc()
	if not (GetLootSourceInfo and GetNumLootItems) then return nil end
	for slot = 1, GetNumLootItems() or 0 do
		local guid = safe(GetLootSourceInfo, slot)
		if type(guid) == "string" then
			local kind, npc = guid:match("^(%a+)%-%d+%-%d+%-%d+%-%d+%-(%d+)%-")
			if kind == "Creature" or kind == "Vehicle" then return tonumber(npc) end
		end
	end
end

WG.lootRow = nil
local function logLoot()
	if not (DB and GetNumLootItems and GetLootSlotLink) then return end
	local items = {}
	for slot = 1, GetNumLootItems() or 0 do
		local link = GetLootSlotLink(slot)
		local id = itemIDFromLink(link)
		if id then
			local _, _, qty = GetLootSlotInfo(slot)
			remember(id, link)
			table.insert(items, { i = id, q = (type(qty) == "number" and qty > 0) and qty or 1 })
		end
	end
	local zone, sub = fishingPlace()
	local row = { t = now(), c = who(), src = WG.LootSource(), zone = zone, sub = sub, items = items,
		lvl = UnitLevel and UnitLevel("player") or nil }
	if row.src == "creature" or row.src == "skinning" then row.npc = WG.LootNpc() end
	table.insert(DB.loot, row)
	trim(DB.loot, LOOT_CAP)
	WG.lootRow = row          -- the coin in this window is added to it when the gold arrives
end

function handlers.LOOT_OPENED()
	logCatch()                -- the fishing catch log, as before
	WG.lootOpen = true
	logLoot()
end
function handlers.LOOT_CLOSED()
	WG.lootOpen = false
	WG.lootClosedAt = clock()
end

function handlers.UNIT_SPELLCAST_SUCCEEDED(unit, _, spellID)
	if unit ~= "player" then return end
	local kind = spellKind(spellID)
	if kind then lastCast = { kind = kind, at = clock() } end
end

-- Where gold came from or went: the window that was open when it changed, or the quest turned in just before.
-- A best guess in one word: quest, loot, merchant, mail, auction, trainer, flight, trade, other.
WG.places = {}
local function moneyWhy()
	local t = clock()
	if WG.questAt and t - WG.questAt <= 3 then return "quest" end
	if WG.lootOpen or (WG.lootClosedAt and t - WG.lootClosedAt <= 1) then return "loot" end
	for _, k in ipairs({ "merchant", "mail", "auction", "trainer", "flight", "trade" }) do
		if WG.places[k] then return k end
	end
	return "other"
end
WG.MoneyWhy = moneyWhy

local MONEY_JOIN = 10     -- seconds: changes for the same reason this close together are one row (selling a bag)
WG.lastMoney, WG.moneyRow = nil, nil
function WG.LogMoney()
	if not (DB and GetMoney) then return end
	local m = GetMoney()
	if type(m) ~= "number" then return end
	local before = WG.lastMoney
	WG.lastMoney = m
	-- the first reading of a session only sets the baseline
	if before == nil then return end
	local d = m - before
	if d == 0 then return end
	local why = moneyWhy()
	-- gold reading 0 for no reason is the client tearing the character down (logout), not a spend: start over
	if m == 0 and why == "other" then WG.lastMoney = nil; return end
	if why == "loot" and WG.lootRow then WG.lootRow.coin = (WG.lootRow.coin or 0) + d end
	local last, t = WG.moneyRow, now()
	if last and last.why == why and why ~= "quest" and t - last.t2 <= MONEY_JOIN then
		last.d, last.m, last.t2, last.n = last.d + d, m, t, (last.n or 1) + 1
		return
	end
	local row = { t = t, t2 = t, c = who(), d = d, m = m, why = why }
	table.insert(DB.money, row)
	trim(DB.money, MONEY_CAP)
	WG.moneyRow = row
end

function handlers.MERCHANT_SHOW() WG.places.merchant = true end
function handlers.MERCHANT_CLOSED() WG.places.merchant = nil end
function handlers.TRAINER_SHOW() WG.places.trainer = true end
function handlers.TRAINER_CLOSED() WG.places.trainer = nil end
function handlers.TAXIMAP_OPENED() WG.places.flight = true end
function handlers.TAXIMAP_CLOSED() WG.places.flight = nil end
function handlers.TRADE_SHOW() WG.places.trade = true end
function handlers.TRADE_CLOSED() WG.places.trade = nil end

function handlers.QUEST_TURNED_IN(questID, xp, money)
	if not DB then return end
	WG.questAt = clock()
	local title = questID and C_QuestLog and C_QuestLog.GetTitleForQuestID and safe(C_QuestLog.GetTitleForQuestID, questID)
	table.insert(DB.quests, { t = now(), c = who(), q = questID, title = type(title) == "string" and title or nil,
		xp = tonumber(xp) or 0, money = tonumber(money) or 0, lvl = UnitLevel and UnitLevel("player") or nil })
	trim(DB.quests, QUEST_CAP)
end

-- Dungeon runs: a copy of Dungeon Journal's run log (the ForeverDungeonJournal addon, if you have it), so the toolkit
-- can set dungeon runs against questing (XP and gold an hour). The journal already times each run and counts its kill
-- XP, coin and the merchant value of what you looted; this copies only those numbers. Party members, loot rolls and
-- every other player's name stay in the journal: they are never copied. Read only: nothing in the journal changes.
local function runNumber(v) return (type(v) == "number" and v == v) and v or nil end
local function runList(v)
	if type(v) ~= "table" then return {} end
	if #v > 0 then return v end
	local out = {}
	for _, x in pairs(v) do table.insert(out, x) end
	return out
end
function WG:CopyRunLog()
	if not DB then return end
	local jdb = _G.ForeverDungeonJournalCharacterDB
	local log = type(jdb) == "table" and type(jdb.runLog) == "table" and jdb.runLog or nil
	if not log then return end
	local me = who()
	local keep = {}
	for _, r in ipairs(DB.runs) do
		if type(r) == "table" and r.c ~= me then table.insert(keep, r) end
	end
	local mine = {}
	for _, run in ipairs(runList(log.runs)) do
		local t0 = type(run) == "table" and runNumber(run.created) or nil
		if t0 and type(run.dungeon) == "string" then
			local kills, kxp = 0, 0
			for _, k in ipairs(runList(run.kills)) do
				if type(k) == "table" then
					if type(k.m) == "string" then kills = kills + 1 end
					kxp = kxp + (runNumber(k.x) or 0)
				end
			end
			local away = 0
			for _, e in ipairs(runList(run.exits)) do
				if type(e) == "table" and runNumber(e.t) and runNumber(e.back) and e.back > e.t then away = away + e.back - e.t end
			end
			table.insert(mine, { c = me, id = runNumber(run.id), dg = run.dungeon:sub(1, 60), t = t0,
				t1 = runNumber(run.endedAt) or runNumber(run.lastSeen), done = run.completed and true or nil,
				open = (not run.closed) and true or nil, kills = kills, kxp = kxp, oxp = runNumber(run.otherXP) or 0,
				coin = runNumber(run.money) or 0, iv = runNumber(run.itemValue) or 0, away = away,
				deaths = runNumber(run.deaths) or 0 })
		end
	end
	table.sort(mine, function(a, b) return a.t < b.t end)
	while #mine > RUNS_CAP do table.remove(mine, 1) end
	for _, r in ipairs(mine) do table.insert(keep, r) end
	DB.runs = keep
	-- the dungeon quests the journal knows you have done: a quest turned in with one of these ids is a dungeon's quest
	local done = {}
	for id in pairs(type(jdb.rpgQuests) == "table" and jdb.rpgQuests or {}) do
		if type(id) == "number" then table.insert(done, id) end
	end
	table.sort(done)
	if CHAR then CHAR.dungeonQuests = done end
end

-- Questing history: RestedXP Guides (RXPGuides) keeps, per level, the /played seconds when it started and finished and
-- the XP from mobs and quests by zone. This copies those numbers (zone names and XP only; never its comms or guid
-- data) as CHAR.levelLog, so the toolkit has his own questing pace for the levels before Goblin Ledger sampled XP.
function WG:CopyLevelLog()
	if not CHAR then return end
	local td = _G.RXPCTrackingData
	local profiles = type(td) == "table" and type(td.profiles) == "table" and td.profiles or nil
	if not profiles then return end
	local me, prof = CHAR.name or who(), nil
	for key, p in pairs(profiles) do
		if type(key) == "string" and type(p) == "table" and (key == me or key:sub(1, #me + 1) == me .. " ") then prof = p end
	end
	local levels = prof and type(prof.levels) == "table" and prof.levels or nil
	if not levels then return end
	-- RestedXP's dates are the realm's clock, not this computer's: how far the realm runs ahead (to the half hour;
	-- his realm is an hour ahead of Phoenix), taken off each stamp so it lines up with the XP samples and the runs
	local ahead = 0
	local cal = _G.C_DateAndTime and _G.C_DateAndTime.GetCurrentCalendarTime
	local okc, c = pcall(function() return cal and cal() end)
	if okc and type(c) == "table" and runNumber(c.year) and runNumber(c.month) and runNumber(c.monthDay) then
		local okt, t = pcall(time, { year = c.year, month = c.month, day = c.monthDay, hour = c.hour or 0, min = c.minute or 0 })
		local d = okt and runNumber(t) and (t - time()) or 0
		if math.abs(d) < 15 * 3600 then ahead = math.floor(d / 1800 + 0.5) * 1800 end
	end
	local out = {}
	for lvl = 1, 60 do
		local v = levels[lvl]
		local ts = type(v) == "table" and type(v.timestamp) == "table" and v.timestamp or nil
		if ts then
			-- the level's wall-clock start and end (RestedXP keeps them as local date tables), so a level that held a
			-- dungeon run can be told apart from a questing-only one
			local function epoch(d)
				if type(d) ~= "table" or not runNumber(d.year) or not runNumber(d.month) or not runNumber(d.monthDay) then return nil end
				local ok, t = pcall(time, { year = d.year, month = d.month, day = d.monthDay, hour = d.hour or 0, min = d.minute or 0 })
				return ok and runNumber(t) and t - ahead or nil
			end
			local row = { s = runNumber(ts.started), f = runNumber(ts.finished), ws = epoch(ts.dateStarted),
				wf = epoch(ts.dateFinished), mob = {}, quest = {} }
			for zone, m in pairs(type(v.mobs) == "table" and v.mobs or {}) do
				if type(zone) == "string" and type(m) == "table" and runNumber(m.xp) then row.mob[zone:sub(1, 60)] = m.xp end
			end
			for zone, q in pairs(type(v.quests) == "table" and v.quests or {}) do
				if type(zone) == "string" and type(q) == "table" then
					local sum = 0
					for _, x in pairs(q) do sum = sum + (runNumber(x) or 0) end
					row.quest[zone:sub(1, 60)] = sum
				end
			end
			out[lvl] = row
		end
	end
	CHAR.levelLog, CHAR.levelLogAt = out, now()
end

-- Level, XP and reputations. The character record holds the latest (riding needs level 40, and costs less at
-- Honored with your home city); WowGoldDB.progress keeps samples over time, so the toolkit can work out a pace.
local XP_EVERY = 15 * 60  -- seconds between two XP samples while you play (a login and a level up always get one)
local REP_EVERY = 30 * 60 -- the same for a reputation that moved inside its standing (a new standing always does)
-- the cities of both factions, read by id even when their header is folded in the reputation window
local CITY_FACTIONS = { 68, 76, 81, 530, 72, 47, 54, 69 }

local function progressRow(row)
	row.t, row.c = now(), who()
	table.insert(DB.progress, row)
	trim(DB.progress, PROGRESS_CAP)
end

function WG:ScanXP(force, level)
	if not (CHAR and DB and UnitXP) then return end
	local xp = UnitXP("player")
	if type(xp) ~= "number" then return end
	local max = UnitXPMax and UnitXPMax("player") or nil
	local lvl = level or UnitLevel("player")
	local rested = GetXPExhaustion and GetXPExhaustion() or nil
	local t = now()
	CHAR.level, CHAR.xp, CHAR.xpMax, CHAR.xpRested, CHAR.xpAt = lvl, xp, max, rested, t
	if force or not WG.xpSampled or t - WG.xpSampled >= XP_EVERY or WG.xpLevel ~= lvl then
		progressRow({ k = "xp", lvl = lvl, xp = xp, max = max, rest = rested })
		WG.xpSampled, WG.xpLevel = t, lvl
	end
end

local function factionByIndex(i)
	if C_Reputation and C_Reputation.GetFactionDataByIndex then
		local f = safe(C_Reputation.GetFactionDataByIndex, i)
		if type(f) == "table" then
			return f.factionID, f.name, f.reaction, f.currentReactionThreshold, f.nextReactionThreshold,
				f.currentStanding, f.isHeader and not f.isHeaderWithRep
		end
		return nil
	end
	if GetFactionInfo then
		-- pcall, not safe(): safe() passes on five values and the faction id is the fourteenth
		local ok, name, _, standing, lo, hi, value, _, _, isHeader, _, hasRep, _, _, id = pcall(GetFactionInfo, i)
		if not ok then return nil end
		return id, name, standing, lo, hi, value, isHeader and not hasRep
	end
end
local function factionByID(id)
	if C_Reputation and C_Reputation.GetFactionDataByID then
		local f = safe(C_Reputation.GetFactionDataByID, id)
		if type(f) == "table" then
			return f.factionID or id, f.name, f.reaction, f.currentReactionThreshold, f.nextReactionThreshold,
				f.currentStanding
		end
		return nil
	end
	if GetFactionInfoByID then
		local ok, name, _, standing, lo, hi, value = pcall(GetFactionInfoByID, id)
		if not ok then return nil end
		return id, name, standing, lo, hi, value
	end
end

-- standing: 1 Hated ... 4 Neutral, 5 Friendly, 6 Honored, 7 Revered, 8 Exalted; v is the reputation value, lo and hi
-- the bounds of the current standing
function WG:ScanReputation()
	if not (CHAR and DB) then return end
	local reps, found = {}, false
	local function add(id, name, standing, lo, hi, value, header)
		if header or type(id) ~= "number" or id <= 0 or type(standing) ~= "number" or type(value) ~= "number" then return end
		reps[id] = { n = name, s = standing, v = value, lo = lo, hi = hi }
		found = true
	end
	local n = 0
	if C_Reputation and C_Reputation.GetNumFactions then n = safe(C_Reputation.GetNumFactions) or 0
	elseif GetNumFactions then n = safe(GetNumFactions) or 0 end
	for i = 1, math.min(n, 300) do add(factionByIndex(i)) end
	for _, id in ipairs(CITY_FACTIONS) do
		if not reps[id] then add(factionByID(id)) end
	end
	if not found then return end
	local old = type(CHAR.reps) == "table" and CHAR.reps or {}
	local t = now()
	WG.repSampled = WG.repSampled or {}
	local city = {}
	for _, id in ipairs(CITY_FACTIONS) do city[id] = true end
	for id, r in pairs(reps) do
		local o = old[id]
		-- a faction seen for the first time gets a sample only if it is a city (the rest start at their first change)
		local first = not o and city[id]
		if first or (o and o.s ~= r.s) or (o and o.v ~= r.v and t - (WG.repSampled[id] or 0) >= REP_EVERY) then
			progressRow({ k = "rep", f = id, n = r.n, s = r.s, v = r.v })
			WG.repSampled[id] = t
		end
	end
	CHAR.reps, CHAR.repsAt = reps, t
end

function handlers.PLAYER_XP_UPDATE(unit)
	if unit == nil or unit == "player" then WG:ScanXP() end
end
function handlers.UPDATE_FACTION() WG:ScanReputation() end

function handlers.UI_ERROR_MESSAGE(_, msg)
	if WG.IsSecret(msg) then return end
	if ERR_FISH_ESCAPED and msg == ERR_FISH_ESCAPED then
		local zone, sub = fishingPlace()
		WG:Log("fish_away", { zone = zone, sub = sub })
	end
end

function handlers.TRADE_SKILL_SHOW() WG:ScanTradeSkill(); WG:ScanProfessions() end
function handlers.TRADE_SKILL_LIST_UPDATE() WG:ScanTradeSkill() end
function handlers.SKILL_LINES_CHANGED() WG:ScanProfessions() end

-- No gold or bag snapshot here: when switching characters the client has already emptied them (gold reads 0,
-- bags read empty), which would overwrite good data. PLAYER_MONEY and BAG_UPDATE_DELAYED keep both current.
function handlers.PLAYER_LOGOUT()
	if DB then DB.writtenAt = now() end
	if WG.CopyRunLog then WG.Try("runs", function() WG:CopyRunLog() end) end
	if WG.CopyLevelLog then WG.Try("levels", function() WG:CopyLevelLog() end) end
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

-------------------------------------------------------------------------------- shared formatting
-- Money the way the dashboard and Discord write it, game style: 12g 34s, 5s 20c, 7c (the two biggest parts, zero
-- parts dropped). Zero is "—" and never signed; unknown is "-".
WG.ZERO = "\226\128\148"   -- an em dash
function WG.FormatMoney(c)
	if not c then return "-" end
	c = math.floor(c + 0.5)
	if c == 0 then return WG.ZERO end
	local sign = ""
	if c < 0 then sign, c = "-", -c end
	local g = math.floor(c / 10000)
	local s = math.floor((c % 10000) / 100)
	local cc = c % 100
	if g > 0 then return sign .. (s > 0 and string.format("%dg %ds", g, s) or string.format("%dg", g)) end
	if s > 0 then return sign .. (cc > 0 and string.format("%ds %dc", s, cc) or string.format("%ds", s)) end
	return sign .. string.format("%dc", cc)
end

-- Signed for gains: "+1g 92s", "-35s"; zero is "—".
function WG.FormatGold(c)
	if not c then return "-" end
	local r = math.floor(c + 0.5)
	if r == 0 then return WG.ZERO end
	return (r > 0 and "+" or "") .. WG.FormatMoney(r)
end

-------------------------------------------------------------------------------- the data file: inert JSON
-- WowGold_Data.lua is one string, WowGoldDataRaw, of JSON (the toolkit writes it; the Mac sync installs it). This
-- small reader turns it into tables and never runs anything from the file. Object keys that are whole numbers (item
-- ids) become numbers. An older data file (a Lua table in WowGoldData) still works.
local Json = {}
WG.Json = Json
do
	local byte, sub, find, char, concat = string.byte, string.sub, string.find, string.char, table.concat
	local floor = math.floor
	local ESC = { [34] = '"', [92] = "\\", [47] = "/", [98] = "\b", [102] = "\f", [110] = "\n", [114] = "\r", [116] = "\t" }
	local value

	local function utf8(cp)
		if cp < 0x80 then return char(cp) end
		if cp < 0x800 then return char(0xC0 + floor(cp / 0x40), 0x80 + cp % 0x40) end
		if cp < 0x10000 then return char(0xE0 + floor(cp / 0x1000), 0x80 + floor(cp / 0x40) % 0x40, 0x80 + cp % 0x40) end
		return char(0xF0 + floor(cp / 0x40000), 0x80 + floor(cp / 0x1000) % 0x40, 0x80 + floor(cp / 0x40) % 0x40, 0x80 + cp % 0x40)
	end

	local function skip(s, i)
		local _, e = find(s, "^[ \n\r\t]*", i)
		return e + 1
	end

	local function str(s, i)
		local parts, n, j = nil, 0, i + 1
		while true do
			local q = find(s, '["\\]', j)
			if not q then error("unterminated string at " .. i, 0) end
			if byte(s, q) == 34 then
				if not parts then return sub(s, j, q - 1), q + 1 end
				n = n + 1; parts[n] = sub(s, j, q - 1)
				return concat(parts), q + 1
			end
			parts = parts or {}
			n = n + 1; parts[n] = sub(s, j, q - 1)
			local c = byte(s, q + 1)
			if c == 117 then
				local cp = tonumber(sub(s, q + 2, q + 5), 16)
				if not cp then error("bad \\u escape at " .. q, 0) end
				j = q + 6
				if cp >= 0xD800 and cp <= 0xDBFF and sub(s, j, j + 1) == "\\u" then
					local lo = tonumber(sub(s, j + 2, j + 5), 16)
					if lo and lo >= 0xDC00 and lo <= 0xDFFF then
						cp = 0x10000 + (cp - 0xD800) * 0x400 + (lo - 0xDC00)
						j = j + 6
					end
				end
				n = n + 1; parts[n] = utf8(cp)
			else
				local e = c and ESC[c]
				if not e then error("bad escape at " .. q, 0) end
				n = n + 1; parts[n] = e
				j = q + 2
			end
		end
	end

	local function num(s, i)
		local a, b = find(s, "^%-?%d+%.?%d*[eE]?[%-+]?%d*", i)
		local v = a and tonumber(sub(s, a, b))
		if v == nil then error("bad number at " .. i, 0) end
		return v, b + 1
	end

	local function arr(s, i, depth)
		local t, n = {}, 0
		i = skip(s, i + 1)
		if byte(s, i) == 93 then return t, i + 1 end
		while true do
			local v
			v, i = value(s, i, depth)
			n = n + 1
			t[n] = v
			i = skip(s, i)
			local c = byte(s, i)
			if c == 93 then return t, i + 1 end
			if c ~= 44 then error("expected , or ] at " .. i, 0) end
			i = skip(s, i + 1)
		end
	end

	local function obj(s, i, depth)
		local t = {}
		i = skip(s, i + 1)
		if byte(s, i) == 125 then return t, i + 1 end
		while true do
			if byte(s, i) ~= 34 then error("expected a key at " .. i, 0) end
			local k, v
			k, i = str(s, i)
			i = skip(s, i)
			if byte(s, i) ~= 58 then error("expected : at " .. i, 0) end
			v, i = value(s, i + 1, depth)
			if #k < 16 and find(k, "^%-?%d+$") then k = tonumber(k) end
			t[k] = v
			i = skip(s, i)
			local c = byte(s, i)
			if c == 125 then return t, i + 1 end
			if c ~= 44 then error("expected , or } at " .. i, 0) end
			i = skip(s, i + 1)
		end
	end

	function value(s, i, depth)
		depth = depth + 1
		if depth > 32 then error("nested too deep at " .. i, 0) end
		i = skip(s, i)
		local c = byte(s, i)
		if c == 123 then return obj(s, i, depth) end
		if c == 91 then return arr(s, i, depth) end
		if c == 34 then return str(s, i) end
		if c == 116 and sub(s, i, i + 3) == "true" then return true, i + 4 end
		if c == 102 and sub(s, i, i + 4) == "false" then return false, i + 5 end
		if c == 110 and sub(s, i, i + 3) == "null" then return nil, i + 4 end
		if c == 45 or (c and c >= 48 and c <= 57) then return num(s, i) end
		error("unexpected character at " .. i, 0)
	end

	-- The table, or nil and why.
	function Json.Decode(s)
		if type(s) ~= "string" then return nil, "not a string" end
		local ok, v, i = pcall(value, s, 1, 0)
		if not ok then return nil, v end
		if skip(s, i) <= #s then return nil, "unexpected text after the data" end
		return v
	end
end

-- The shape every screen expects (docs/ADDON.md "Keys"). A field of the wrong kind (a string where a number goes, a
-- number where a list goes) is dropped once, when the file is first read, so that an older, newer or broken data
-- file can never throw on a screen: every screen already copes with a missing field. Fields not listed are kept as
-- they are. What was dropped goes into the debug report.
local DataShape
do
	local N, S, B = "number", "string", "boolean"
	local function rec(f) return { rec = f } end
	local function rows(f) return { list = { rec = f } } end
	local function list(kind) return { list = kind } end
	local function map(f) return { map = f } end
	local PLANROW = { i = N, n = S, q = N, p = N, t = N, w = S, h = N }
	local ITEMS = rows({ i = N, n = S, q = N, p = N })
	DataShape = rec({
		schema = N, generated = N, dataAsOf = N, src = S, want = list(N),
		prices = map(rec({ m = N, n = N, q = N, s = N, lo = N, md = N, hi = N, c = N })),
		forecasts = map(rec({ b = N, d = N })),
		targets = map(rec({ t = N, d = N, k = S, id = S })),
		inventory = map(rec({ total = N, where = S })),
		plan = rec({
			headline = S, minutes = N,
			sell = rows(PLANROW), buy = rows(PLANROW), hold = rows(PLANROW), wild = rows(PLANROW),
			alerts = list(S),
			farm = rows({ g = S, i = N, n = S, a = S, p = N, nd = S }),
			craft = rows({ i = N, n = S, pn = S, r = N, c = N, pr = S }),
			wc = rec({ b = N, x = N, a = N, s = N, p = rec({ u = S, n = S, g = N, s = S }) }),
			goal = rec({ n = S, s = S, g = N, pr = N }),
			oc = rec({ v = S, g = N, n = N, s = N, h = N, w = N, wn = N }),
			bg = rows({ i = N, n = S, u = N, b = N, us = N, pe = N, p = N, at = N }),
			n10 = rec({ m = N, riding = rec({ g = N, h = N, e = N, p = N, e10 = N, e50 = N, e90 = N, lv = N }),
				lv = rec({ l = N, t = N, b = S, p = N, n = N, e = N, d = N, o = N }), gd = rec({ h = N, w = N, p = N, s = S }),
				steps = rows({ k = S, t = S, d = S, m = N, g = N, items = ITEMS }) }),
		}),
		wagers = rows({ id = S, k = S, i = N, n = S, q = N, e = N, c = N, t = N, by = N, f = N, st = N, ph = N, pp = N,
			pd = N, pv = N, pf = N, pg = N, up = N, dn = N, db = N, ev = N, r = S, tr = N, an = N, sm = B, pu = B, ut = N,
			evs = list(S), dc = S, w = S, src = S, hq = N, hc = N }),
		mine = rows({ i = N, n = S, q = N, qb = N, c = N, o = N, tm = S, now = N, g = N, be = N, t = N, ph = N, by = N,
			mb = N, im = N, sq = N, sn = N, rz = N, un = N }),
		scout = rows({ id = S, t = S, s = S, c = list(S) }),
		arena = rec({ season = N, murloc = N, why = S, top = rows({ n = S, d = S, f = N, r = N }),
			glad = rows({ id = S, n = S, d = S }) }),
		flips = rows({ i = N, n = S, v = N, b = N, u = N, p = N, c = N, l = N, at = N }),
		fw = rows({ i = N, n = S, v = N, r = N, g = N, k = N, c = N }),
		fwc = rec({ mp = N, m = N }),
		fwr = rec({ b = N, s = N, p = N, d = S }),
		clock = rec({ t = N, asof = S, k = rows({ k = S, n = S, side = S, g = N, s = list(N) }), u = list(S) }),
		done = map({ any = { S, B } }),
		doneUids = map(B),
	})
end

-- Checks v against spec; returns the value to keep (nil to drop it). `dropped` collects the paths of what went.
local function conform(v, spec, path, dropped)
	local function drop(why)
		if #dropped < 20 then table.insert(dropped, path .. " (" .. why .. ")") end
		return nil
	end
	if type(spec) == "string" then
		if type(v) == spec then return v end
		return drop(type(v))
	end
	if spec.any then
		for _, kind in ipairs(spec.any) do if type(v) == kind then return v end end
		return drop(type(v))
	end
	if type(v) ~= "table" then return drop(type(v)) end
	if spec.rec then
		for k, sub in pairs(spec.rec) do
			if v[k] ~= nil then v[k] = conform(v[k], sub, path .. "." .. k, dropped) end
		end
	elseif spec.map then
		for k, x in pairs(v) do v[k] = conform(x, spec.map, path .. "." .. tostring(k), dropped) end
	elseif spec.list then
		-- a JSON array: keep the good entries, in order, with no holes (a null in the file leaves one)
		local idx = {}
		for k in pairs(v) do
			if type(k) ~= "number" or k < 1 or k % 1 ~= 0 then return drop("not a list") end
			idx[#idx + 1] = k
		end
		table.sort(idx)
		local keep = {}
		for _, i in ipairs(idx) do
			local y = conform(v[i], spec.list, path .. "[" .. i .. "]", dropped)
			if y ~= nil then keep[#keep + 1] = y end
			v[i] = nil
		end
		for i, y in ipairs(keep) do v[i] = y end
	end
	return v
end

-- The data as every screen sees it: checked against the shape once per table (a test or an old file may swap it).
local EMPTY = { prices = {}, forecasts = {}, targets = {}, inventory = {}, plan = {} }
local checked
function WG.CheckData(t)
	local dropped = {}
	conform(t, DataShape, "data", dropped)
	for _, k in ipairs({ "prices", "forecasts", "targets", "inventory", "plan" }) do
		if t[k] == nil then t[k] = {} end
	end
	WG.dataDropped = dropped
	return t
end

function WG.Data()
	local raw = rawget(_G, "WowGoldDataRaw")
	if type(raw) == "string" then
		_G.WowGoldDataRaw = nil   -- read once; the text isn't needed after
		local t, err = Json.Decode(raw)
		if type(t) == "table" then
			_G.WowGoldData = t
		else
			WG.dataError = tostring(err)
		end
	end
	local d = rawget(_G, "WowGoldData")
	if type(d) ~= "table" then return EMPTY end
	if d ~= checked then
		checked = d
		local ok, err = pcall(WG.CheckData, d)
		if not ok then WG.dataError = tostring(err) end
	end
	return d
end
-- WowGold_Data.lua was loaded just before this file (TOC order): read it now, during the loading screen.
WG.Data()
