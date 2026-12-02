-- Goblin Scout: remembers the auction house prices you see, with the time you saw them.
--
-- The Blizzard API gives the toolkit one snapshot of each auction house an hour. A friend at the auction house sees
-- prices between those snapshots: whatever they browse or search, and the whole house when Auctionator's Full Scan
-- runs. This addon writes what the game already showed them into WowGoldScoutDB (its own SavedVariables file, so it
-- carries nothing else: no characters, bags or gold), and an uploader sends that file to the toolkit.
--
-- It only listens. It never searches, scans, buys, posts or clicks (rule 3): every price in it is one the game sent
-- because the player (or Auctionator, at the player's click) asked for it. Seller names are never read.
--
-- WowGoldScoutDB = {
--   v = 1, id = "s-1a2b3c4d" (random per install, never a name), addon = "0.1.0", paused = false,
--   obs = { { t = epoch, k = "full" | "browse" | "commodity" | "item", r = realm, f = faction, z = zone, s = subzone,
--             d = "item:minUnitBuyout:quantity:listings;..." }, ... },   -- oldest first, capped
--   bugs = { { u = uid, t = epoch, text = "...", v = version, build = "70399", z = zone }, ... },
-- }

local VERSION = "0.1.0"
local S = {}
GoblinScout = S
S.version = VERSION

S.MAX_OBS = 400            -- snapshots kept (oldest dropped first)
S.MAX_FULL = 12            -- of which Full Scans: about 60 KB each
S.KEEP_DAYS = 7            -- older snapshots are dropped (the uploader sends them long before that)
S.BUCKET_SECONDS = 120     -- browsing and searches within two minutes go into one snapshot
S.FULL_GAP = 300           -- a second Full Scan event within five minutes is the same scan
S.CHUNK = 2000             -- auctions read per frame during a Full Scan (keeps the game smooth)
S.MAX_BUGS = 20

local DB
local open = {}            -- kind -> { t = first seen, rows = { [item] = { min, qty, n } } }, not yet written
local lastFull = 0

local function now() return time() end
local function say(msg) if DEFAULT_CHAT_FRAME then DEFAULT_CHAT_FRAME:AddMessage("|cffc9a227Goblin Scout|r: " .. msg) end end
S.Print = say

local function randomId()
	local t = {}
	for i = 1, 8 do t[i] = string.format("%x", math.random(0, 15)) end
	return "s-" .. table.concat(t)
end

function S.InitDB()
	WowGoldScoutDB = type(WowGoldScoutDB) == "table" and WowGoldScoutDB or {}
	DB = WowGoldScoutDB
	DB.v = 1
	DB.addon = VERSION
	if type(DB.id) ~= "string" or not DB.id:match("^s%-%x+$") then DB.id = randomId() end
	if type(DB.obs) ~= "table" then DB.obs = {} end
	if type(DB.bugs) ~= "table" then DB.bugs = {} end
	return DB
end

local function where()
	local realm = GetRealmName and GetRealmName() or nil
	local faction = UnitFactionGroup and UnitFactionGroup("player") or nil
	local zone = GetRealZoneText and GetRealZoneText() or nil
	local sub = GetSubZoneText and GetSubZoneText() or nil
	return realm, faction, zone, sub
end

-------------------------------------------------------------------------------- collecting
-- One row per item: the lowest unit buyout seen, the units listed and the number of listings (0 when unknown).
local function note(kind, item, unit, qty, n)
	if DB == nil or DB.paused then return end
	item, unit, qty, n = tonumber(item), tonumber(unit), tonumber(qty) or 0, tonumber(n) or 0
	if not item or item <= 0 or not unit or unit <= 0 then return end
	local b = open[kind]
	if b and now() - b.t > S.BUCKET_SECONDS then S.Flush(kind); b = nil end
	if not b then b = { t = now(), rows = {} }; open[kind] = b end
	local r = b.rows[item]
	if not r then
		b.rows[item] = { math.floor(unit), math.floor(qty), math.floor(n) }
	else
		-- the same item seen twice in one bucket: the newest look wins for quantity, the lowest price stays
		r[1] = math.min(r[1], math.floor(unit))
		r[2] = math.floor(qty)
		r[3] = math.floor(n)
	end
end
S.Note = note

local function encode(rows)
	local ids = {}
	for id in pairs(rows) do ids[#ids + 1] = id end
	table.sort(ids)
	local parts = {}
	for i, id in ipairs(ids) do
		local r = rows[id]
		parts[i] = id .. ":" .. r[1] .. ":" .. r[2] .. ":" .. r[3]
	end
	return table.concat(parts, ";"), #ids
end

local function prune()
	local cutoff = now() - S.KEEP_DAYS * 86400
	local kept, fulls = {}, 0
	for i = #DB.obs, 1, -1 do         -- newest first, so the caps drop the oldest
		local o = DB.obs[i]
		if type(o) == "table" and (tonumber(o.t) or 0) >= cutoff and #kept < S.MAX_OBS then
			if o.k ~= "full" or fulls < S.MAX_FULL then
				if o.k == "full" then fulls = fulls + 1 end
				table.insert(kept, 1, o)
			end
		end
	end
	DB.obs = kept
end

-- Write an open bucket into the saved snapshots (all of them without a kind).
function S.Flush(kind)
	if DB == nil then return end
	local kinds = {}
	if kind then kinds[1] = kind else for k in pairs(open) do kinds[#kinds + 1] = k end end
	for _, k in ipairs(kinds) do
		local b = open[k]
		open[k] = nil
		if b then
			local d, n = encode(b.rows)
			if n > 0 then
				local realm, faction, zone, sub = where()
				table.insert(DB.obs, { t = b.t, k = k, r = realm, f = faction, z = zone, s = sub, d = d, n = n })
			end
		end
	end
	prune()
end

-- Browsing (the auction house's own list, and Auctionator's Buy tab): one line per item with its lowest price.
function S.OnBrowse()
	if not (C_AuctionHouse and C_AuctionHouse.GetBrowseResults) then return end
	for _, r in ipairs(C_AuctionHouse.GetBrowseResults() or {}) do
		local key = r.itemKey
		-- only the plain item: a piece of gear with a suffix or a battle pet is not the same good
		if key and (key.itemSuffix or 0) == 0 and (key.battlePetSpeciesID or 0) == 0 then
			note("browse", key.itemID, r.minPrice, r.totalQuantity, 0)
		end
	end
end

-- A commodity's search results (herbs, cloth, ore...): every price level with its quantity.
function S.OnCommodity(itemID)
	if not (itemID and C_AuctionHouse and C_AuctionHouse.GetNumCommoditySearchResults) then return end
	local n = C_AuctionHouse.GetNumCommoditySearchResults(itemID) or 0
	local low, qty, listings = nil, 0, 0
	for i = 1, n do
		local r = C_AuctionHouse.GetCommoditySearchResultInfo(itemID, i)
		if r and r.unitPrice and r.unitPrice > 0 then
			low = low and math.min(low, r.unitPrice) or r.unitPrice
			qty = qty + (r.quantity or 0)
			listings = listings + 1
		end
	end
	if low then note("commodity", itemID, low, qty, listings) end
end

-- An item's search results (gear and other non-stacking goods): the buyouts of the plain item.
function S.OnItem(itemKey)
	if not (itemKey and C_AuctionHouse and C_AuctionHouse.GetNumItemSearchResults) then return end
	if (itemKey.itemSuffix or 0) ~= 0 or (itemKey.battlePetSpeciesID or 0) ~= 0 then return end
	local n = C_AuctionHouse.GetNumItemSearchResults(itemKey) or 0
	local low, qty, listings = nil, 0, 0
	for i = 1, n do
		local r = C_AuctionHouse.GetItemSearchResultInfo(itemKey, i)
		local q = r and r.quantity or 1
		if r and r.buyoutAmount and r.buyoutAmount > 0 and q > 0 then
			local unit = r.buyoutAmount / q
			low = low and math.min(low, unit) or unit
			qty = qty + q
			listings = listings + 1
		end
	end
	if low then note("item", itemKey.itemID, low, qty, listings) end
end

-- Auctionator's Full Scan (the game's "replicate" list): every auction in the house, read a chunk per frame. Only
-- the item, the count and the buyout are read; never the seller.
function S.OnFullScan()
	if not (C_AuctionHouse and C_AuctionHouse.GetNumReplicateItems and C_AuctionHouse.GetReplicateItemInfo) then return end
	if DB == nil or DB.paused or S.reading then return end
	if now() - lastFull < S.FULL_GAP then return end
	local total = C_AuctionHouse.GetNumReplicateItems() or 0
	if total <= 0 then return end
	lastFull = now()
	S.reading = true
	S.Flush("full")
	local rows, i = {}, 0
	local started = now()
	local function step()
		local stop = math.min(total, i + S.CHUNK)
		while i < stop do
			-- name, texture, count, quality, usable, level, levelType, minBid, minIncrement, buyout, bid, highBidder,
			-- bidderName, owner, ownerName, saleStatus, itemID, hasAllInfo
			local _, _, count, _, _, _, _, _, _, buyout, _, _, _, _, _, _, itemID = C_AuctionHouse.GetReplicateItemInfo(i)
			i = i + 1
			count = tonumber(count) or 0
			if itemID and buyout and buyout > 0 and count > 0 then
				local unit = buyout / count
				local r = rows[itemID]
				if r then
					r[1] = math.min(r[1], unit); r[2] = r[2] + count; r[3] = r[3] + 1
				else
					rows[itemID] = { unit, count, 1 }
				end
			end
		end
		if i < total then
			C_Timer.After(0, step)
			return
		end
		for _, r in pairs(rows) do r[1] = math.floor(r[1]) end
		local d, n = encode(rows)
		if n > 0 then
			local realm, faction, zone, sub = where()
			table.insert(DB.obs, { t = started, k = "full", r = realm, f = faction, z = zone, s = sub, d = d, n = n, a = total })
			prune()
		end
		S.reading = false
	end
	step()
end

-------------------------------------------------------------------------------- bug reports
-- A bug report stays in this file until the uploader sends it; the toolkit turns it into a GitHub issue. The line
-- it prints can also be pasted into the Discord channel after `bug`.
function S.Bug(text)
	text = tostring(text or ""):gsub("^%s+", ""):gsub("%s+$", "")
	if text == "" then return nil, "Say what went wrong: /scout bug the prices stopped saving after a reload" end
	if DB == nil then S.InitDB() end
	local build = GetBuildInfo and select(2, GetBuildInfo()) or nil
	local zone = GetRealZoneText and GetRealZoneText() or nil
	local r = { u = string.format("%d-%04x", now(), math.random(0, 65535)), t = now(), text = text:sub(1, 1000),
		v = VERSION, build = build and tostring(build) or nil, z = zone, addon = "scout" }
	table.insert(DB.bugs, r)
	while #DB.bugs > S.MAX_BUGS do table.remove(DB.bugs, 1) end
	return r
end

-------------------------------------------------------------------------------- status and commands
function S.Status()
	local n, full, last = 0, 0, nil
	for _, o in ipairs(DB and DB.obs or {}) do
		n = n + 1
		if o.k == "full" then full = full + 1 end
		last = o.t
	end
	local lines = { string.format("%d snapshots kept (%d Full Scans)%s.", n, full,
		last and string.format(", the last %d min ago", math.floor((now() - last) / 60)) or "") }
	if DB and DB.paused then table.insert(lines, "Paused: /scout on to record again.") end
	table.insert(lines, "The uploader sends them after you log out or /reload. /scout off pauses, /scout bug <what happened> reports a problem.")
	return lines
end

local function slash(msg)
	msg = (msg or ""):gsub("^%s+", ""):gsub("%s+$", "")
	local cmd, rest = msg:match("^(%S+)%s*(.-)$")
	cmd = (cmd or ""):lower()
	if DB == nil then S.InitDB() end
	if cmd == "bug" then
		local r, err = S.Bug(rest)
		if not r then say(err) return end
		say("Saved your report. It is filed after your next logout or /reload (the uploader sends it). "
			.. "No uploader? Paste this in the Discord channel: bug " .. r.text .. " (scout " .. VERSION .. ")")
	elseif cmd == "off" or cmd == "pause" then
		DB.paused = true; S.Flush(); say("paused: nothing new is recorded until /scout on.")
	elseif cmd == "on" or cmd == "resume" then
		DB.paused = false; say("recording again.")
	else
		for _, l in ipairs(S.Status()) do say(l) end
	end
end
S.Slash = slash
SLASH_GOBLINSCOUT1 = "/scout"
SLASH_GOBLINSCOUT2 = "/goblinscout"
SlashCmdList = SlashCmdList or {}
SlashCmdList["GOBLINSCOUT"] = slash

-------------------------------------------------------------------------------- events
local handlers = {}
function handlers.ADDON_LOADED(name) if name == "WowGoldScout" then S.InitDB() end end
function handlers.AUCTION_HOUSE_BROWSE_RESULTS_UPDATED() S.OnBrowse() end
handlers.AUCTION_HOUSE_BROWSE_RESULTS_ADDED = handlers.AUCTION_HOUSE_BROWSE_RESULTS_UPDATED
function handlers.COMMODITY_SEARCH_RESULTS_UPDATED(itemID) S.OnCommodity(itemID) end
function handlers.ITEM_SEARCH_RESULTS_UPDATED(itemKey) S.OnItem(itemKey) end
function handlers.REPLICATE_ITEM_LIST_UPDATE() S.OnFullScan() end
function handlers.AUCTION_HOUSE_CLOSED() S.Flush() end
function handlers.PLAYER_LOGOUT() S.Flush() end

local frame = CreateFrame("Frame")
for e in pairs(handlers) do pcall(frame.RegisterEvent, frame, e) end
frame:SetScript("OnEvent", function(_, event, ...)
	local ok, err = pcall(handlers[event], ...)
	if not ok and S.debug then say("|cffff5050" .. event .. ": " .. tostring(err) .. "|r") end
end)
S.frame = frame
