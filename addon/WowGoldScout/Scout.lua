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
--
-- The file stays small: at most MAX_OBS snapshots, MAX_FULL of them Full Scans, nothing older than KEEP_DAYS, and
-- about MAX_BYTES on disk in all (oldest dropped first), so it always fits one Discord upload (10 MB).
--
-- GoblinScoutUpload (Upload.lua, which the uploader on the friend's computer rewrites; the game reads it at login):
--   { t = epoch of the last try, ok = true | false, bytes = size sent, note = "sent" | "offline" | "link_off" | ... }

local VERSION = "0.2.0"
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
S.MAX_BYTES = 3000000      -- about 3 MB on disk in all: a friend's file never grows past one upload
S.WARN_SHARE = 0.6         -- /scout mentions the file's size once it is past 60% of that

local DB
local open = {}            -- kind -> { t = first seen, rows = { [item] = { min, qty, n } } }, not yet written
local lastFull = 0
local session = { snaps = 0, prices = 0 }   -- what this session added (since login or the last /reload)
S.session = session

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
	while #DB.bugs > S.MAX_BUGS do table.remove(DB.bugs, 1) end
	S.Prune()   -- an older version's file, or caps that got smaller, are applied at once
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

-- About how many bytes a snapshot takes in the saved file (its rows plus the keys around them).
local function obsBytes(o)
	return #(type(o.d) == "string" and o.d or "") + #tostring(o.z or "") + #tostring(o.s or "") + 90
end

local function prune()
	if DB == nil then return end
	local cutoff = now() - S.KEEP_DAYS * 86400
	local newest, fulls, bytes = {}, 0, 0
	for i = #DB.obs, 1, -1 do         -- newest first, so the caps drop the oldest
		local o = DB.obs[i]
		if type(o) == "table" and (tonumber(o.t) or 0) >= cutoff and #newest < S.MAX_OBS
				and (o.k ~= "full" or fulls < S.MAX_FULL) then
			local size = obsBytes(o)
			if bytes + size > S.MAX_BYTES then break end   -- past the budget: this one and everything older go
			if o.k == "full" then fulls = fulls + 1 end
			bytes = bytes + size
			newest[#newest + 1] = o
		end
	end
	local kept = {}
	for i = #newest, 1, -1 do kept[#kept + 1] = newest[i] end
	DB.obs = kept
end
S.Prune = prune

-- About how big WowGoldScout.lua is on disk.
function S.Bytes()
	local b = 200
	for _, o in ipairs(DB and DB.obs or {}) do b = b + obsBytes(o) end
	for _, r in ipairs(DB and DB.bugs or {}) do b = b + #tostring(r.text or "") + 120 end
	return b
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
				session.snaps, session.prices = session.snaps + 1, session.prices + n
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
	local step
	local function read()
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
		S.reading = false
		for _, r in pairs(rows) do r[1] = math.floor(r[1]) end
		local d, n = encode(rows)
		if n > 0 then
			local realm, faction, zone, sub = where()
			table.insert(DB.obs, { t = started, k = "full", r = realm, f = faction, z = zone, s = sub, d = d, n = n, a = total })
			session.snaps, session.prices = session.snaps + 1, session.prices + n
			prune()
		end
	end
	-- an error halfway (the list changed under us, the auction house closed) must not leave the scan stuck "reading"
	step = function()
		local ok, err = pcall(read)
		if not ok then
			S.reading = false
			if S.debug then say("|cffff5050Full Scan: " .. tostring(err) .. "|r") end
		end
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
local function ago(t)
	local s = now() - (tonumber(t) or 0)
	if s < 90 then return "just now" end
	if s < 5400 then return string.format("%d min ago", math.floor(s / 60 + 0.5)) end
	if s < 2 * 86400 then return string.format("%d h ago", math.floor(s / 3600 + 0.5)) end
	return string.format("%d days ago", math.floor(s / 86400))
end
local function when(t) return date and date("%b %d %H:%M", t) or tostring(t) end
local function kb(b)
	if b >= 1000000 then return string.format("%.1f MB", b / 1000000) end
	return string.format("%d KB", math.max(1, math.floor(b / 1000 + 0.5)))
end
local function plural(n, word) return n .. " " .. word .. (n == 1 and "" or "s") end

-- What the uploader on this computer last reported (Upload.lua, read when the game loaded): nil when it never ran.
local UPLOAD_NOTES = {
	offline = "there was no internet connection; it tries again every 10 minutes",
	link_off = "Discord refused the upload link (switched off or mistyped): ask the owner for a new one and run the installer again",
	too_big = "the file was too big for Discord: tell the owner",
	rate_limited = "Discord asked it to wait; it tries again in 10 minutes",
}
function S.Upload()
	local u = rawget(_G, "GoblinScoutUpload")
	if type(u) ~= "table" or not tonumber(u.t) then return nil end
	local note = type(u.note) == "string" and u.note:match("^[%w_]+$") and u.note:sub(1, 24) or nil
	return { t = tonumber(u.t), ok = u.ok == true, bytes = tonumber(u.bytes), note = note }
end

local function uploadLine()
	local u = S.Upload()
	if not u then
		return "Uploads: none seen on this computer yet. The uploader reports here after its first send (then /reload)."
	end
	if u.ok then
		return string.format("Last upload: %s, sent fine%s.", ago(u.t), u.bytes and (" (" .. kb(u.bytes) .. ")") or "")
	end
	return string.format("Last upload try %s failed: %s.", ago(u.t),
		UPLOAD_NOTES[u.note or ""] or ((u.note or "unknown error") .. "; it tries again every 10 minutes"))
end

local function waiting()
	local n = 0
	for _, b in pairs(open) do for _ in pairs(b.rows) do n = n + 1 end end
	return n
end

function S.Status()
	local n, full, first, last = 0, 0, nil, nil
	for _, o in ipairs(DB and DB.obs or {}) do
		n = n + 1
		if o.k == "full" then full = full + 1 end
		first = first or o.t
		last = o.t
	end
	local lines = {}
	if DB and DB.paused then
		table.insert(lines, "Paused: nothing new is recorded. /scout on records again.")
	else
		table.insert(lines, string.format("Recording. This session: %s (%s).", plural(session.snaps, "sighting"),
			plural(session.prices, "price")))
	end
	if n == 0 then
		table.insert(lines, "Stored: nothing yet. Open the auction house and browse or search as you always do.")
	else
		table.insert(lines, string.format("Stored: %s%s, from %s to %s (the last %s).", plural(n, "sighting"),
			full > 0 and string.format(", %s", plural(full, "Full Scan")) or "", when(first), when(last), ago(last)))
	end
	local w = waiting()
	if w > 0 then
		table.insert(lines, string.format("%s just seen are stored when you close the auction house.", plural(w, "price")))
	end
	local bytes = S.Bytes()
	if bytes > S.MAX_BYTES * S.WARN_SHARE then
		table.insert(lines, string.format("The saved file is about %s of its %s cap; the oldest sightings are dropped first.",
			kb(bytes), kb(S.MAX_BYTES)))
	end
	table.insert(lines, uploadLine())
	table.insert(lines, "/scout help lists the commands.")
	return lines
end

-- The one line shown at login.
function S.LoginLine()
	local n = #(DB and DB.obs or {})
	local line
	if DB and DB.paused then
		line = string.format("installed but paused (version %s, %s stored). /scout on records again.", VERSION,
			plural(n, "sighting"))
	else
		line = string.format("on (version %s). It remembers the auction house prices you see: %s stored. /scout for more.",
			VERSION, plural(n, "sighting"))
	end
	local u = S.Upload()
	if u and not u.ok then line = line .. " The last upload failed: /scout says why." end
	return line
end

S.HELP = {
	"/scout: what it holds, and whether the last upload worked.",
	"/scout off: pause (nothing new is recorded). /scout on: record again.",
	"/scout bug <what happened>: report a problem to the owner.",
	"It only reads what the auction house already shows you. It never searches, buys, posts or clicks, and never reads sellers' names.",
}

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
	elseif cmd == "help" or cmd == "?" then
		for _, l in ipairs(S.HELP) do say(l) end
	elseif cmd == "" or cmd == "status" then
		for _, l in ipairs(S.Status()) do say(l) end
	else
		say("I don't know \"" .. cmd .. "\".")
		for _, l in ipairs(S.HELP) do say(l) end
	end
end
S.Slash = slash
SLASH_GOBLINSCOUT1 = "/scout"
SLASH_GOBLINSCOUT2 = "/goblinscout"
SlashCmdList = SlashCmdList or {}
SlashCmdList["GOBLINSCOUT"] = slash

-------------------------------------------------------------------------------- addon compartment
-- The TOC names these for the addon compartment (the game calls them with the addon's name first). A click prints
-- the status; it does nothing in the game.
function GoblinScout_OnAddonCompartmentClick()
	if DB == nil then S.InitDB() end
	for _, l in ipairs(S.Status()) do say(l) end
end

function GoblinScout_OnAddonCompartmentEnter(_, menuButton)
	if not GameTooltip then return end
	if DB == nil then S.InitDB() end
	GameTooltip:SetOwner(menuButton or UIParent, "ANCHOR_LEFT")
	GameTooltip:AddLine("Goblin Scout " .. VERSION)
	for _, l in ipairs(S.Status()) do
		if l:sub(1, 6) ~= "/scout" then GameTooltip:AddLine(l, 1, 1, 1, true) end
	end
	GameTooltip:AddLine("Click: print this in chat.", 0.6, 0.6, 0.6)
	GameTooltip:Show()
end

function GoblinScout_OnAddonCompartmentLeave()
	if GameTooltip then GameTooltip:Hide() end
end

-------------------------------------------------------------------------------- events
local handlers = {}
local greeted = false
function handlers.ADDON_LOADED(name) if name == "WowGoldScout" then S.InitDB() end end
function handlers.PLAYER_LOGIN()
	if greeted then return end
	greeted = true
	if DB == nil then S.InitDB() end
	say(S.LoginLine())
end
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
