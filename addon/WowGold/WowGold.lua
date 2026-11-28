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

WG.version = "0.2.0"
WG.brand = "Goblin Ledger"
local LOG_CAP = 6000
local MAIL_SEEN_CAP = 3000
local DECISION_CAP = 500
local VENDOR_CAP = 5000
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

local function charKey()
	local name = UnitName("player") or "?"
	local realm = (GetRealmName and GetRealmName()) or ""
	return realm ~= "" and (name .. "-" .. realm) or name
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
end

function WG:Print(msg)
	if DEFAULT_CHAT_FRAME then DEFAULT_CHAT_FRAME:AddMessage("|cffc9a227Goblin Ledger|r " .. tostring(msg)) end
end

function WG:Debug(msg)
	if WG.debug then WG:Print("|cff888888" .. tostring(msg) .. "|r") end
end

-------------------------------------------------------------------------------- database
local function initDB()
	WowGoldDB = WowGoldDB or {}
	DB = WowGoldDB
	DB.schema = 1
	DB.addonVersion = WG.version
	DB.chars = DB.chars or {}
	DB.log = DB.log or {}
	DB.mailSeen = DB.mailSeen or {}
	DB.decisions = DB.decisions or {}
	DB.sessionStart = now()
	local key = charKey()
	DB.chars[key] = DB.chars[key] or {}
	CHAR = DB.chars[key]
	CHAR.name = UnitName("player")
	CHAR.realm = GetRealmName and GetRealmName() or nil
	CHAR.faction = UnitFactionGroup and UnitFactionGroup("player") or nil
	local _, classFile = UnitClass("player")
	CHAR.class = classFile
	local _, raceFile = UnitRace("player")
	CHAR.race = raceFile
	CHAR.level = UnitLevel("player")
end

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

local function containerItem(bag, slot)
	if C_Container and C_Container.GetContainerItemInfo then
		local info = C_Container.GetContainerItemInfo(bag, slot)
		if info then return info.itemID or itemIDFromLink(info.hyperlink), info.stackCount or 1, info.hyperlink end
		return nil
	end
	if GetContainerItemInfo then
		local _, count, _, _, _, _, link = GetContainerItemInfo(bag, slot)
		if link then return itemIDFromLink(link), count or 1, link end
	end
	return nil
end

local function scanBags(bags)
	local items = {}
	for _, bag in ipairs(bags) do
		local n = containerSlots(bag)
		for slot = 1, n do
			local id, count, link = containerItem(bag, slot)
			if id then
				items[id] = (items[id] or 0) + (count or 1)
				remember(id, link)
				if WG.RecordVendor then WG.RecordVendor(id) end
			end
		end
	end
	return items
end

local function inventoryBags()
	local bags = { 0, 1, 2, 3, 4 }
	local reagent = (Enum and Enum.BagIndex and Enum.BagIndex.ReagentBag) or 5
	table.insert(bags, reagent)
	return bags
end

function WG:ScanBags()
	if not CHAR then return end
	local items = scanBags(inventoryBags())
	-- An empty scan of a character whose bags held items means the client isn't ready (or is tearing down):
	-- every character carries at least a hearthstone, so keep the last good scan.
	if next(items) == nil and CHAR.bags and CHAR.bags.items and next(CHAR.bags.items) ~= nil then return end
	CHAR.bags = { at = now(), items = items }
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
	CHAR.bank = { at = now(), items = scanBags(bags) }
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

local function mailKey(subject, money, daysLeft)
	local arrived = now() - math.floor((AH_MAIL_DAYS - (daysLeft or AH_MAIL_DAYS)) * 86400)
	return string.format("%s|%d|%d", subject or "", math.floor(money or 0), math.floor(arrived / 1800))
end

function WG:ScanMail()
	if not CHAR or not GetInboxNumItems then return end
	local n = GetInboxNumItems() or 0
	local items, money = {}, 0
	local maxAttach = ATTACHMENTS_MAX_RECEIVE or 16
	local soldPat = mailPattern(AUCTION_SOLD_MAIL_SUBJECT)
	local wonPat = mailPattern(AUCTION_WON_MAIL_SUBJECT)
	local expPat = mailPattern(AUCTION_EXPIRED_MAIL_SUBJECT)
	local canPat = mailPattern(AUCTION_REMOVED_MAIL_SUBJECT)
	for i = 1, n do
		local _, _, sender, subject, mMoney, _, daysLeft, hasItem = GetInboxHeaderInfo(i)
		money = money + (mMoney or 0)
		if hasItem then
			for a = 1, maxAttach do
				local link = GetInboxItemLink and GetInboxItemLink(i, a)
				if link then
					local _, itemID, _, count = GetInboxItem(i, a)
					itemID = itemID or itemIDFromLink(link)
					if itemID then
						items[itemID] = (items[itemID] or 0) + (count or 1)
						remember(itemID, link)
						if WG.RecordVendor then WG.RecordVendor(itemID) end
					end
				end
			end
		end
		local key = mailKey(subject, mMoney, daysLeft)
		if subject and not DB.mailSeen[key] then
			local kind, name
			if soldPat and subject:match(soldPat) then kind, name = "sold", subject:match(soldPat)
			elseif wonPat and subject:match(wonPat) then kind, name = "won", subject:match(wonPat)
			elseif expPat and subject:match(expPat) then kind, name = "expired", subject:match(expPat)
			elseif canPat and subject:match(canPat) then kind, name = "cancelled", subject:match(canPat) end
			if kind then
				local row = { name = name, subject = subject, item = name and WG.nameToID[name] or nil }
				if GetInboxInvoiceInfo then
					local invoiceType, itemName, _, bid, buyout, deposit, consignment, _, _, count = GetInboxInvoiceInfo(i)
					if invoiceType then
						row.invoice = invoiceType
						row.gross = buyout or bid
						row.deposit = deposit
						row.cut = consignment
						row.qty = count
						if itemName then row.name = itemName; row.item = row.item or WG.nameToID[itemName] end
					end
				end
				if kind == "sold" then row.net = mMoney end
				if kind == "won" then row.total = row.gross; row.qty = row.qty or 1 end
				WG:Log(kind, row)
				DB.mailSeen[key] = now()
			end
		end
	end
	CHAR.mail = { at = now(), items = items, money = money }
	-- cap the seen-mail memory
	local count = 0
	for _ in pairs(DB.mailSeen) do count = count + 1 end
	if count > MAIL_SEEN_CAP then
		local cutoff = now() - 40 * 86400
		for k, t in pairs(DB.mailSeen) do if t < cutoff then DB.mailSeen[k] = nil end end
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

local function installHooks()
	if not C_AuctionHouse or not hooksecurefunc then return end
	local function hook(fname, fn)
		if C_AuctionHouse[fname] then pcall(hooksecurefunc, C_AuctionHouse, fname, fn) end
	end
	hook("PostCommodity", function(item, duration, quantity, unitPrice)
		local id = itemIDFromLocation(item)
		WG:Log("post", { item = id, qty = quantity, unit = unitPrice, dur = duration, commodity = true })
	end)
	hook("PostItem", function(item, duration, quantity, bid, buyout)
		local id = itemIDFromLocation(item)
		WG:Log("post", { item = id, qty = quantity, unit = buyout and math.floor(buyout / math.max(quantity or 1, 1)) or nil, buyout = buyout, dur = duration })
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
		WG:Log("buy", { item = id, qty = qty or 1, total = bidAmount, unit = bidAmount and math.floor(bidAmount / math.max(qty or 1, 1)) or nil, id = auctionID })
	end)
	hook("CancelAuction", function(auctionID)
		WG:Log("cancel", { id = auctionID })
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
	if #profs > 0 then CHAR.professions = profs end
end

function WG:ScanTradeSkill()
	if not CHAR or not C_TradeSkillUI or not C_TradeSkillUI.GetAllRecipeIDs then return end
	local profName
	if C_TradeSkillUI.GetBaseProfessionInfo then
		local info = safe(C_TradeSkillUI.GetBaseProfessionInfo)
		profName = info and info.professionName
	end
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

function WG:Decide(kind, target, action)
	if not DB then return nil end
	if not (ACTIONS[kind] and ACTIONS[kind][action]) or type(target) ~= "string" or target == "" then return nil end
	DB.decisionSeq = (DB.decisionSeq or 0) + 1
	local at = now()
	local by = (CHAR and CHAR.name) or UnitName("player") or "?"
	local entry = { uid = string.format("addon:%s:%d:%d", by, at, DB.decisionSeq), kind = kind, target = target,
		action = action, at = at, by = by }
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
		resolveTicker = C_Timer.NewTicker(0.25, resolveSome)
	end
	return #resolveQueue
end

local pendingBags = false

local handlers = {}

function handlers.ADDON_LOADED(name)
	if name ~= ADDON then return end
	initDB()
	countVendor()
	installHooks()
end

function handlers.PLAYER_LOGIN()
	if not DB then initDB(); countVendor() end
	CHAR.level = UnitLevel("player")
	if (not CHAR.realm or CHAR.realm == "") and GetRealmName then CHAR.realm = GetRealmName() end
	snapshotMoney()
	WG:ScanBags()
	WG:ScanProfessions()
	WG:PruneDecisions(WG.Data().doneUids)
	if WG.OnLogin then WG:OnLogin() end
	if C_Timer and C_Timer.After then
		-- bag contents and gold can arrive a moment after login: look again
		C_Timer.After(5, function() snapshotMoney(); WG:ScanBags() end)
		C_Timer.After(15, function() WG:ResolveWanted() end)
	end
end

function handlers.PLAYER_LEVEL_UP(level)
	if CHAR then CHAR.level = level end
end

function handlers.PLAYER_MONEY() snapshotMoney() end

function handlers.BAG_UPDATE_DELAYED()
	if pendingBags then return end
	pendingBags = true
	local function run()
		pendingBags = false
		WG:ScanBags()
		if WG.bankOpen then WG:ScanBank() end
	end
	if C_Timer and C_Timer.After then C_Timer.After(0.5, run) else run() end
end

function handlers.BANKFRAME_OPENED() WG.bankOpen = true; WG:ScanBank() end
function handlers.BANKFRAME_CLOSED() WG:ScanBank(); WG.bankOpen = false end
function handlers.PLAYERBANKSLOTS_CHANGED() WG:ScanBank() end

function handlers.MAIL_SHOW() WG:ScanMail() end
function handlers.MAIL_INBOX_UPDATE() WG:ScanMail() end
function handlers.MAIL_CLOSED() WG:ScanMail() end

function handlers.AUCTION_HOUSE_SHOW()
	if C_AuctionHouse and C_AuctionHouse.QueryOwnedAuctions then safe(C_AuctionHouse.QueryOwnedAuctions, {}) end
	if WG.OnAuctionHouse then WG:OnAuctionHouse(true) end
end
function handlers.AUCTION_HOUSE_CLOSED()
	WG:ScanOwnedAuctions()
	if WG.OnAuctionHouse then WG:OnAuctionHouse(false) end
end
function handlers.OWNED_AUCTIONS_UPDATED() WG:ScanOwnedAuctions() end
function handlers.AUCTION_HOUSE_AUCTION_CREATED(auctionID)
	WG:Log("posted", { id = auctionID })
end
function handlers.AUCTION_CANCELED(auctionID) WG:Log("cancelled_now", { id = auctionID }) end

function handlers.COMMODITY_PRICE_UPDATED(unitPrice, totalPrice)
	if pendingCommodity then pendingCommodity.unit, pendingCommodity.total = unitPrice, totalPrice end
end
function handlers.COMMODITY_PURCHASE_SUCCEEDED()
	local p = pendingCommodity
	if p and p.item then
		WG:Log("buy", { item = p.item, qty = p.qty, unit = p.unit, total = p.total, commodity = true })
	end
	pendingCommodity = nil
end
function handlers.COMMODITY_PURCHASE_FAILED() pendingCommodity = nil end

function handlers.CHAT_MSG_SYSTEM(msg)
	if type(msg) ~= "string" or not ERR_AUCTION_SOLD_S then return end
	local pat = mailPattern(ERR_AUCTION_SOLD_S)
	local name = pat and msg:match(pat)
	if name then WG:Log("sold_notice", { name = name, item = WG.nameToID[name] }) end
end

function handlers.TRADE_SKILL_SHOW() WG:ScanTradeSkill(); WG:ScanProfessions() end
function handlers.TRADE_SKILL_LIST_UPDATE() WG:ScanTradeSkill() end
function handlers.SKILL_LINES_CHANGED() WG:ScanProfessions() end

-- No gold or bag snapshot here: when switching characters the client has already emptied them (gold reads 0,
-- bags read empty), which would overwrite good data. PLAYER_MONEY and BAG_UPDATE_DELAYED keep both current.
function handlers.PLAYER_LOGOUT()
	if DB then DB.writtenAt = now() end
end

frame:SetScript("OnEvent", function(_, event, ...)
	local h = handlers[event]
	if h then
		local ok, err = pcall(h, ...)
		if not ok and WG.debug then WG:Print(event .. ": " .. tostring(err)) end
	end
end)
for event in pairs(handlers) do
	pcall(frame.RegisterEvent, frame, event)
end

-------------------------------------------------------------------------------- shared formatting
function WG.FormatMoney(c)
	if not c then return "-" end
	c = math.floor(c + 0.5)
	local g = math.floor(c / 10000)
	local s = math.floor((c % 10000) / 100)
	local cc = c % 100
	if g > 0 then return string.format("%dg %ds", g, s) end
	if s > 0 then return string.format("%ds %dc", s, cc) end
	return string.format("%dc", cc)
end

-- Signed gold for wager numbers: "+1.20g", "-35s", "+8c".
function WG.FormatGold(c)
	if not c then return "-" end
	local sign = c < 0 and "-" or "+"
	local a = math.abs(c)
	if a >= 10000 then return string.format("%s%.2fg", sign, a / 10000) end
	if a >= 100 then return string.format("%s%ds", sign, math.floor(a / 100 + 0.5)) end
	return string.format("%s%dc", sign, math.floor(a + 0.5))
end

function WG.Data()
	return _G.WowGoldData or { prices = {}, forecasts = {}, targets = {}, inventory = {}, plan = {} }
end
