-- Goblin Scout: remembers the auction house prices you see, with the time you saw them.
--
-- The Blizzard API gives the toolkit one snapshot of each auction house an hour. A friend at the auction house sees
-- prices between those snapshots: whatever they browse or search, and the whole house when Auctionator's Full Scan
-- runs. This addon writes what the game already showed them into WowGoldScoutDB (its own SavedVariables file, so it
-- carries nothing else: no characters, bags or gold), and an uploader sends that file to the toolkit.
--
-- What it gives back to the friend: a line on item tooltips ("Scout: lowest seen 4s 49c (2 h ago)", and the usual
-- price once the item was seen on a few days) and /scout price, read from this install's own sightings and nothing
-- else: no toolkit data, nothing sent anywhere.
--
-- It only listens. It never searches, scans, buys, posts or clicks (rule 3): every price in it is one the game sent
-- because the player (or Auctionator, at the player's click) asked for it. Seller names are never read.
--
-- WowGoldScoutDB = {
--   v = 1, id = "s-1a2b3c4d" (random per install, never a name), addon = "0.3.2", paused = false,
--   tips = true (price lines on item tooltips: /scout tips off|on; files from 0.1 and 0.2 have none and start on),
--   obs = { { t = epoch, k = "full" | "browse" | "commodity" | "item", r = realm, f = faction, z = zone, s = subzone,
--             d = "item:minUnitBuyout:quantity:listings;..." }, ... },   -- oldest first, capped
--   bugs = { { u = uid, t = epoch, text = "...", v = version, build = "70399", z = zone, errors = { "where: error" } }, ... },
--   errs = { { t = epoch, where = "AUCTION_HOUSE_CLOSED", err = "..." }, ... },   -- errors it caught, the newest MAX_ERRS
-- }
--
-- The file stays small: at most MAX_OBS snapshots, MAX_FULL of them Full Scans, nothing older than KEEP_DAYS, and
-- about MAX_BYTES on disk in all (oldest dropped first), so it always fits one Discord upload (10 MB).
--
-- GoblinScoutUpload (Upload.lua, which the uploader on the friend's computer rewrites; the game reads it at login):
--   { t = epoch of the last try, ok = true | false, bytes = size sent, note = "sent" | "offline" | "link_off" | ... }

local VERSION = "0.3.2"
local S = {}
GoblinScout = S
S.version = VERSION

S.MAX_OBS = 400            -- snapshots kept (oldest dropped first)
S.MAX_FULL = 12            -- of which Full Scans: about 60 KB each
S.KEEP_DAYS = 7            -- older snapshots are dropped (the uploader sends them long before that)
S.BUCKET_SECONDS = 120     -- browsing and searches within two minutes go into one snapshot
S.FULL_GAP = 300           -- a second Full Scan event within five minutes is the same scan
S.CHUNK = 500              -- at most this many auctions (or browse rows) read per frame...
S.FRAME_MS = 3             -- ...and never more than about this many milliseconds of a frame (see below)
S.BROWSE_DELAY = 0.5       -- browse results are read once, half a second after the list stops changing
S.MAX_BUGS = 20
S.MAX_ERRS = 10            -- errors caught and kept (they go along with a bug report)
S.MAX_BYTES = 3000000      -- about 3 MB on disk in all: a friend's file never grows past one upload
S.WARN_SHARE = 0.6         -- /scout mentions the file's size once it is past 60% of that

local DB
local open = {}            -- kind -> { t = first seen, rows = { [item] = { min, qty, n } } }, not yet written
local lastFull = 0
local session = { snaps = 0, prices = 0 }   -- what this session added (since login or the last /reload)
S.session = session

local function now() return time() end

-- The game measures every addon's time per frame (its AddOn Profiler) and warns about an addon that takes too long;
-- a player who gets that warning often disables it (Dec 20, 2026: the owner's Scout was off on both characters).
-- Nothing heavy runs in one go: Full Scans, browse lists and the price index are read a slice at a time, each slice
-- stopping after FRAME_MS (or CHUNK rows) and going on next frame.
local function clock() return rawget(_G, "debugprofilestop") end   -- milliseconds, nil outside the game
local function sliceStart() local c = clock(); return c and c() or 0 end
local function sliceOver(started, done)
	if done >= S.CHUNK then return true end
	local c = clock()
	return c ~= nil and done % 25 == 0 and c() - started >= S.FRAME_MS
end
local function nextFrame(fn)
	if C_Timer and C_Timer.After then C_Timer.After(0, fn) else fn() end
end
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
	if type(DB.errs) ~= "table" then DB.errs = {} end
	while #DB.errs > S.MAX_ERRS do table.remove(DB.errs, 1) end
	if type(DB.tips) ~= "boolean" then DB.tips = true end
	S.ResetIndex()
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

-- An error in a handler, a timer or a command never reaches the game (a Lua error dialog mid-play): it is kept in
-- WowGoldScoutDB.errs, said once a session in chat, counted in /scout, and sent along with the next bug report.
local errorSaid = false
function S.ReportError(where, err)
	local e = { t = now(), where = tostring(where), err = tostring(err):sub(1, 300) }
	if DB then
		table.insert(DB.errs, e)
		while #DB.errs > S.MAX_ERRS do table.remove(DB.errs, 1) end
	end
	S.sessionErrors = (S.sessionErrors or 0) + 1
	if S.debug then
		say("|cffff5050" .. e.where .. ": " .. e.err .. "|r")
	elseif not errorSaid then
		errorSaid = true
		say("caught an error (" .. e.where .. ") and kept recording. /scout bug <what you were doing> tells the owner.")
	end
end

function S.Guard(where, fn)
	return function(...)
		local ok, a, b, c = pcall(fn, ...)
		if ok then return a, b, c end
		S.ReportError(where, a)
	end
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
				local o = { t = b.t, k = k, r = realm, f = faction, z = zone, s = sub, d = d, n = n }
				table.insert(DB.obs, o)
				S.IndexAdd(o)
				session.snaps, session.prices = session.snaps + 1, session.prices + n
			end
		end
	end
	prune()
end

-- Browsing (the auction house's own list, and Auctionator's Buy tab): one line per item with its lowest price.
-- The list arrives in pieces (an "added" event per page, thousands of rows in all): reading the whole list at each
-- piece made the work grow with the square of the list (0.3.0). Now every event only asks for one read, half a
-- second after the last one, and that read goes a slice per frame.
local browse = { queued = false, reading = false, again = false }
local function readBrowse()
	if not (C_AuctionHouse and C_AuctionHouse.GetBrowseResults) then return end
	local rows = C_AuctionHouse.GetBrowseResults() or {}
	local i, n = 0, #rows
	browse.reading = true
	local step
	local function slice()
		local started, done = sliceStart(), 0
		while i < n do
			i = i + 1
			local r = rows[i]
			local key = r and r.itemKey
			-- only the plain item: a piece of gear with a suffix or a battle pet is not the same good
			if key and (key.itemSuffix or 0) == 0 and (key.battlePetSpeciesID or 0) == 0 then
				note("browse", key.itemID, r.minPrice, r.totalQuantity, 0)
			end
			done = done + 1
			if i < n and sliceOver(started, done) then nextFrame(step); return end
		end
		browse.reading = false
		if browse.again then browse.again = false; S.OnBrowse() end
	end
	step = function()
		local ok, err = pcall(slice)
		if not ok then browse.reading = false; S.ReportError("browse", err) end
	end
	step()
end

function S.OnBrowse()
	if browse.reading then browse.again = true return end
	if browse.queued then return end
	browse.queued = true
	local function go()
		browse.queued = false
		local ok, err = pcall(readBrowse)
		if not ok then browse.reading = false; S.ReportError("browse", err) end
	end
	if C_Timer and C_Timer.After then C_Timer.After(S.BROWSE_DELAY, go) else go() end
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
		local sliceAt, done = sliceStart(), 0
		while i < total and not (done > 0 and sliceOver(sliceAt, done)) do
			done = done + 1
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
			nextFrame(step)   -- step is its own pcall
			return
		end
		S.reading = false
		for _, r in pairs(rows) do r[1] = math.floor(r[1]) end
		local d, n = encode(rows)
		if n > 0 then
			local realm, faction, zone, sub = where()
			local o = { t = started, k = "full", r = realm, f = faction, z = zone, s = sub, d = d, n = n, a = total }
			table.insert(DB.obs, o)
			S.IndexAdd(o)
			session.snaps, session.prices = session.snaps + 1, session.prices + n
			prune()
		end
	end
	-- an error halfway (the list changed under us, the auction house closed) must not leave the scan stuck "reading"
	step = function()
		local ok, err = pcall(read)
		if not ok then
			S.reading = false
			S.ReportError("full scan", err)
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
	local errs = {}
	for i = math.max(1, #DB.errs - 2), #DB.errs do
		local e = DB.errs[i]
		if type(e) == "table" then errs[#errs + 1] = tostring(e.where) .. ": " .. tostring(e.err) end
	end
	if #errs > 0 then r.errors = errs end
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

-------------------------------------------------------------------------------- what you saw: tooltips and /scout price
-- Read from this install's own sightings only. The index (item -> its newest sighting and the lowest price of each
-- day) is built a slice per frame, starting a little after login or on the first hover, whichever comes first, and
-- then grows with each sighting stored, so a hover costs a table lookup, never a pass over the saved file (in 0.3.0
-- the first hover read the whole file, up to 3 MB, in one frame). A hover while it is still being built shows what
-- it has so far. Sightings the caps drop mid-session stay in it until the next /reload: they were still seen.
S.USUAL_DAYS = 3           -- the usual price shows once an item was seen on this many days (of the last KEEP_DAYS)
local index                -- item -> { t = newest sighting, p = its lowest price, days = { [day] = that day's lowest } }

-- A day starts at 10:00 UTC, like the toolkit's market day.
local function marketDay(t) return math.floor((t - 36000) / 86400) end

-- Index one snapshot's rows from position pos of its text, at most `limit` of them (all when nil). Returns the
-- position to go on from, or nil once the snapshot is done. Indexing a row twice changes nothing.
local ROW = "(%d+):(%d+)[^;]*()"
local function indexObs(o, pos, limit)
	if type(o) ~= "table" or type(o.d) ~= "string" then return nil end
	local t = tonumber(o.t)
	if not t then return nil end
	local day = marketDay(t)
	local d, n = o.d, 0
	pos = pos or 1
	while true do
		local _, _, id, p, after = d:find(ROW, pos)
		if not id then return nil end
		pos = after
		id, p = tonumber(id), tonumber(p)
		if id and p and p > 0 then
			local e = index[id]
			if not e then
				e = { t = t, p = p, days = {} }
				index[id] = e
			elseif t > e.t then
				e.t, e.p = t, p
			elseif t == e.t and p < e.p then
				e.p = p
			end
			local low = e.days[day]
			if not low or p < low then e.days[day] = p end
		end
		n = n + 1
		if limit and n >= limit then return pos end
	end
end

local building = 0         -- the build in progress (0: none); a reset starts a new number, so an old one stops
function S.ResetIndex() index = nil; building = 0; S.indexReady = false end
function S.IndexAdd(o) if index then indexObs(o) end end
S.INDEX_ROWS = 200         -- rows indexed between two looks at the clock

-- Start building the index (nothing when it is built or being built): a slice per frame until every stored
-- snapshot is in.
function S.BuildIndex()
	if index or DB == nil then return end
	index = {}
	S.indexBuilds = (S.indexBuilds or 0) + 1
	building = S.indexBuilds
	local mine, k, pos = building, 1, nil
	local step
	local function slice()
		if building ~= mine then return end   -- a /reload-like reset started over
		local started = sliceStart()
		while DB and k <= #DB.obs do
			pos = indexObs(DB.obs[k], pos, S.INDEX_ROWS)
			if not pos then k = k + 1 end
			local c = clock()
			if c ~= nil and c() - started >= S.FRAME_MS then break end
		end
		if DB and k <= #DB.obs then nextFrame(step) return end
		building = 0
		S.indexReady = true
	end
	step = function()
		local ok, err = pcall(slice)
		if not ok then building = 0; S.ReportError("price index", err) end
	end
	step()
end

-- What this install saw of an item: { t, p, usual, days } (usual only once it was seen on USUAL_DAYS days), or nil.
function S.Seen(itemID)
	itemID = tonumber(itemID)
	if not itemID or DB == nil then return nil end
	if not index then S.BuildIndex() end
	local e = index and index[itemID]
	local t, p = e and e.t, e and e.p
	local lows = {}
	local first = marketDay(now()) - S.KEEP_DAYS + 1
	if e then for day, low in pairs(e.days) do if day >= first then lows[day] = low end end end
	-- just seen at the auction house and not stored yet (stored when it closes)
	for _, b in pairs(open) do
		local r = b.rows[itemID]
		if r then
			if not t or b.t >= t then t, p = b.t, (b.t == t and math.min(p, r[1]) or r[1]) end
			local day = marketDay(b.t)
			if not lows[day] or r[1] < lows[day] then lows[day] = r[1] end
		end
	end
	if not t then return nil end
	local list = {}
	for _, low in pairs(lows) do list[#list + 1] = low end
	local usual
	if #list >= S.USUAL_DAYS then   -- the middle of the daily lows: one odd day doesn't move it
		table.sort(list)
		local m = math.floor(#list / 2)
		usual = (#list % 2 == 1) and list[m + 1] or math.floor((list[m] + list[m + 1]) / 2)
	end
	return { t = t, p = p, usual = usual, days = #list }
end

-- Copper as the game writes it, the two biggest parts with coin-colored letters (4s 49c, 12g 5s); zero is a dash.
local COIN_COLOR = { g = "ffe0b443", s = "ffc3cad6", c = "ffcf8a55" }
local function coin(n, k) return n .. "|c" .. COIN_COLOR[k] .. k .. "|r" end
function S.Money(c)
	c = math.floor((tonumber(c) or 0) + 0.5)
	if c <= 0 then return "\226\128\148" end   -- an em dash
	local g, s, cc = math.floor(c / 10000), math.floor((c % 10000) / 100), c % 100
	if g > 0 then return coin(g, "g") .. (s > 0 and (" " .. coin(s, "s")) or "") end
	if s > 0 then return coin(s, "s") .. (cc > 0 and (" " .. coin(cc, "c")) or "") end
	return coin(cc, "c")
end

-- "lowest seen 4s 49c (2 h ago)" and "usual 4s 80c over 5 days" (nil when there's no usual yet); nil when never seen.
function S.PriceText(itemID)
	local s = S.Seen(itemID)
	if not s then return nil end
	local low = string.format("lowest seen %s (%s)", S.Money(s.p), ago(s.t))
	local usual = s.usual and string.format("usual %s over %d days", S.Money(s.usual), s.days) or nil
	return low, usual
end

local NAME = "|cffc9a227Scout|r"
function S.TooltipLines(itemID)
	local low, usual = S.PriceText(itemID)
	if not low then return nil end
	local out = { NAME .. ": " .. low }
	if usual then out[2] = "  " .. usual end
	return out
end

-- Tooltip hooks: the game may report one item to one tooltip more than once (and both hooks below can fire), so a
-- tooltip carries the item it already has the line for until it is cleared.
local tipped = setmetatable({}, { __mode = "k" })   -- tooltip -> item id it already shows
local clearHooked = setmetatable({}, { __mode = "k" })
local function watchClear(tooltip)
	if clearHooked[tooltip] or not tooltip.HookScript then return end
	clearHooked[tooltip] = true
	pcall(tooltip.HookScript, tooltip, "OnTooltipCleared", function(self) tipped[self] = nil end)
end

local function addTooltip(tooltip, itemID)
	if DB == nil or DB.tips == false then return end
	itemID = tonumber(itemID)
	if not (itemID and tooltip and tooltip.AddLine) then return end
	if tipped[tooltip] == itemID then return end
	local lines = S.TooltipLines(itemID)
	if not lines then return end
	watchClear(tooltip)
	tipped[tooltip] = itemID
	for _, l in ipairs(lines) do tooltip:AddLine(l, 0.85, 0.85, 0.85) end
end

local function onTooltip(tooltip, data)
	local itemID = type(data) == "table" and (data.id or data.itemID) or nil
	if not itemID and tooltip and tooltip.GetItem then
		local ok, _, link = pcall(tooltip.GetItem, tooltip)
		itemID = ok and type(link) == "string" and tonumber(link:match("item:(%d+)")) or nil
	end
	local ok, err = pcall(addTooltip, tooltip, itemID)
	if not ok then S.ReportError("tooltip", err) end
end
S.OnTooltip = onTooltip

-- Both ways in, whichever the client has; the guard above keeps it to one line set per tooltip.
S.tooltipHooks = {}
if TooltipDataProcessor and TooltipDataProcessor.AddTooltipPostCall and Enum and Enum.TooltipDataType then
	if pcall(TooltipDataProcessor.AddTooltipPostCall, Enum.TooltipDataType.Item, onTooltip) then
		table.insert(S.tooltipHooks, "TooltipDataProcessor")
	end
end
for _, tip in ipairs({ rawget(_G, "GameTooltip") or false, rawget(_G, "ItemRefTooltip") or false }) do
	if tip and tip.HookScript and pcall(tip.HookScript, tip, "OnTooltipSetItem", function(self) onTooltip(self, nil) end) then
		table.insert(S.tooltipHooks, "OnTooltipSetItem")
	end
end

-- An item from what was typed after /scout price: a shift-clicked link, an item id, or a name the game knows.
local function itemInfo(x)
	local f = (C_Item and C_Item.GetItemInfo) or rawget(_G, "GetItemInfo")
	if not f then return nil end
	local ok, name, link = pcall(f, x)
	if ok then return name, link end
	return nil
end

function S.FindItem(text)
	text = tostring(text or ""):gsub("^%s+", ""):gsub("%s+$", "")
	if text == "" then return nil end
	local id = tonumber(text:match("item:(%d+)")) or tonumber(text:match("^#?(%d+)$"))
	local name = text:match("|h%[(.-)%]|h")
	if not id then
		local n, link = itemInfo(text)
		id = type(link) == "string" and tonumber(link:match("item:(%d+)")) or nil
		name = n
	end
	if id and not name then name = itemInfo(id) end
	return id, name
end

function S.PriceLine(text)
	local id, name = S.FindItem(text)
	if not id then
		if tostring(text or ""):match("%S") then
			return string.format("I can't find \"%s\". Shift-click the item into the line, or hover it once and try again.",
				tostring(text):sub(1, 60))
		end
		return "Which item? /scout price, then shift-click an item (or type its name)."
	end
	local label = name or ("item " .. id)
	local low, usual = S.PriceText(id)
	if not low then
		return string.format("%s: not seen at the auction house in the last %d days.", label, S.KEEP_DAYS)
	end
	return string.format("%s: %s%s.", label, low, usual and ("; " .. usual) or "")
end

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
	local nerr = #(DB and DB.errs or {})
	if nerr > 0 then
		local last = DB.errs[nerr]
		table.insert(lines, string.format("%s caught (the last %s, in %s); /scout bug <what you were doing> tells the owner.",
			plural(nerr, "error"), ago(last.t), tostring(last.where)))
	end
	local bytes = S.Bytes()
	if bytes > S.MAX_BYTES * S.WARN_SHARE then
		table.insert(lines, string.format("The saved file is about %s of its %s cap; the oldest sightings are dropped first.",
			kb(bytes), kb(S.MAX_BYTES)))
	end
	local meter = S.MeterLine()
	if meter then table.insert(lines, meter) end
	table.insert(lines, uploadLine())
	table.insert(lines, "/scout help lists the commands.")
	return lines
end

-- What the game's own addon meter (its AddOn Profiler) says of this addon, when the client has one: the time it
-- takes a frame on average lately and at its worst. nil when the client can't tell.
function S.MeterLine()
	local P, M = rawget(_G, "C_AddOnProfiler"), Enum and Enum.AddOnProfilerMetric
	if not (P and P.GetAddOnMetric and M and M.RecentAverageTime and M.PeakTime) then return nil end
	local ok, recent = pcall(P.GetAddOnMetric, "WowGoldScout", M.RecentAverageTime)
	local ok2, peak = pcall(P.GetAddOnMetric, "WowGoldScout", M.PeakTime)
	if not (ok and ok2 and tonumber(recent) and tonumber(peak)) then return nil end
	return string.format("The game's addon meter: %.2f ms a frame lately, %.0f ms at its worst this session.",
		recent, peak)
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
	"/scout price <item>: the lowest price you saw for it and its usual price. Shift-click the item or type its name.",
	"/scout tips off: no price lines on item tooltips. /scout tips on: show them again.",
	"/scout bug <what happened>: report a problem to the owner.",
	"It only reads what the auction house already shows you. It never searches, buys, posts or clicks, and never reads sellers' names.",
}

local function slash(msg)
	msg = tostring(msg or ""):gsub("^%s+", ""):gsub("%s+$", "")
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
	elseif cmd == "price" or cmd == "p" then
		say(S.PriceLine(rest))
	elseif cmd == "tips" or cmd == "tooltip" or cmd == "tooltips" then
		local arg = (rest or ""):lower()
		if arg == "off" then
			DB.tips = false; say("tooltips off: items show no Scout line. /scout tips on shows them again.")
		elseif arg == "on" then
			DB.tips = true; say("tooltips on: items you've seen at the auction house show the lowest price you saw.")
		else
			say(DB.tips == false and "tooltips are off. /scout tips on shows the lowest price you saw on items."
				or "tooltips are on. /scout tips off hides the Scout line.")
		end
	elseif cmd == "help" or cmd == "?" then
		for _, l in ipairs(S.HELP) do say(l) end
	elseif cmd == "" or cmd == "status" then
		for _, l in ipairs(S.Status()) do say(l) end
	else
		say("I don't know \"" .. cmd .. "\".")
		for _, l in ipairs(S.HELP) do say(l) end
	end
end
slash = S.Guard("slash", slash)
S.Slash = slash
SLASH_GOBLINSCOUT1 = "/scout"
SLASH_GOBLINSCOUT2 = "/goblinscout"
-- Only a key of the game's own SlashCmdList is written, never the variable itself: an addon that assigns a Blizzard
-- global (even to the same table, as 0.3.1 did with "SlashCmdList = SlashCmdList or {}") taints it, and the game's
-- own code that reads it later (a typed /cast, a macro) is blocked and blames this addon (owner, Dec 28, 2026:
-- "WowGoldScout has been blocked from an action only available to the Blizzard UI" in the Hinterlands).
SlashCmdList["GOBLINSCOUT"] = slash

-------------------------------------------------------------------------------- addon compartment
-- The TOC names these for the addon compartment (the game calls them with the addon's name first). A click prints
-- the status; it does nothing in the game.
GoblinScout_OnAddonCompartmentClick = S.Guard("compartment", function()
	if DB == nil then S.InitDB() end
	for _, l in ipairs(S.Status()) do say(l) end
end)

local function compartmentEnter(_, menuButton)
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
GoblinScout_OnAddonCompartmentEnter = S.Guard("compartment", compartmentEnter)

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
	-- the price index, a slice per frame, once the loading screen's rush is over
	if C_Timer and C_Timer.After then C_Timer.After(10, S.Guard("price index", S.BuildIndex)) end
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
	if not ok then S.ReportError(event, err) end
end)
S.frame = frame
