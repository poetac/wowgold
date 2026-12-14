-- Goblin Ledger's consumables: the kits you carry (config/consumables.yaml in the repository, synced in the data file
-- as `cons`), for the level you are now, against what this character carries. The auction house panel shows them;
-- an Auctionator shopping list ("Goblin Ledger consumables") holds what is missing, each capped 25% over its usual
-- price; the item tooltip says how many a kit wants. It never buys anything: the list and the searches are your
-- clicks, the buying is Auctionator's window (rule 3).
--
-- A kit's lines carry the levels they are for (a = from, b = to), so the list follows you as you level: the Greater
-- Mana Potion line ends at 54 and the Greater Mageblood line starts at 55. What you carry is the bags, the bank and the
-- mailbox as last seen, plus what you bought at the auction house since the mailbox was last opened (it is in the mail).

local ADDON, ns = ...
local WG = ns.WG
local W = WG.W
local coins = W.Coins

local C = {}
WG.Consumables = C

local CALLER = "WowGold"
C.LIST = "Goblin Ledger consumables"
C.OVER = 1.25          -- the most the Auctionator list pays: 25% over the usual price (the raid list's spike rule)

local function level()
	local l = UnitLevel and tonumber(UnitLevel("player")) or nil
	if not l or l < 1 then
		local ch = WG.Char and WG.Char()
		l = ch and tonumber(ch.level) or nil
	end
	return l
end
C.Level = level

local function class()
	if UnitClass then
		local _, file = UnitClass("player")
		if type(file) == "string" then return file:lower() end
	end
	local ch = WG.Char and WG.Char()
	return ch and type(ch.class) == "string" and ch.class:lower() or nil
end

-- How many of an item this character carries: bags, bank and mail as last scanned, plus auction house buys logged since
-- the mailbox was last read (they wait in the mail).
function C.Have(itemID)
	local ch = WG.Char and WG.Char()
	if not (ch and itemID) then return 0 end
	local n = 0
	for _, place in ipairs({ "bags", "bank", "mail" }) do
		local snap = ch[place]
		local v = type(snap) == "table" and type(snap.items) == "table" and snap.items[itemID]
		if type(v) == "number" and v > 0 then n = n + v end
	end
	local since = type(ch.mail) == "table" and tonumber(ch.mail.at) or 0
	for _, r in ipairs((WowGoldDB and WowGoldDB.log) or {}) do
		if r.e == "buy" and r.item == itemID and (tonumber(r.t) or 0) > since and (r.c == nil or r.c == ch.name) then
			n = n + (tonumber(r.qty) or 1)
		end
	end
	return n
end

-- The kits for this character at its level: { { kit, lines = { { line, have, need } } } }. A kit for another class
-- is left out (the mage alt sees no priest kit); a kit with no line at this level too.
function C.Kits(lvl, cls)
	lvl = lvl or level()
	cls = cls or class()
	local out = {}
	if not lvl then return out end
	for _, kit in ipairs(WG.Data().cons or {}) do
		if type(kit) == "table" and (not kit.c or not cls or kit.c == cls) then
			local lines = {}
			for _, l in ipairs(kit.l or {}) do
				if type(l) == "table" and l.i and (l.a or 1) <= lvl and lvl <= (l.b or 60) then
					local have = C.Have(l.i)
					table.insert(lines, { line = l, have = have, need = l.q and math.max(0, l.q - have) or 0 })
				end
			end
			if #lines > 0 then table.insert(out, { kit = kit, lines = lines }) end
		end
	end
	return out
end

-- What to buy: one entry per item ({ i, n, q, u }), the most any kit is short of it (a healing potion in two kits is
-- the same potions). Optional lines are left out.
function C.Missing(kits)
	local by, order = {}, {}
	for _, k in ipairs(kits or C.Kits()) do
		for _, e in ipairs(k.lines) do
			local l = e.line
			if not l.o and e.need > 0 then
				local m = by[l.i]
				if not m then
					m = { i = l.i, n = l.n, q = 0, u = l.u }
					by[l.i] = m
					table.insert(order, m)
				end
				m.q = math.max(m.q, e.need)
			end
		end
	end
	return order
end

local function price(l)
	local p = WG.Data().prices and WG.Data().prices[l.i]
	return p and p.n or nil
end

-- The auction house panel's rows: one section per kit, each line "Sage's Tea  4/10".
function C.Rows(rows, after)
	local QL = WG.QuestLog
	local kits = C.Kits()
	if #kits == 0 then return 0 end
	for _, k in ipairs(kits) do
		local missing = 0
		for _, e in ipairs(k.lines) do if not e.line.o and e.need > 0 then missing = missing + 1 end end
		local title = k.kit.n .. ((k.kit.p and k.kit.p ~= "") and (", " .. k.kit.p) or "")
		if QL.Header(rows, "cons_" .. tostring(k.kit.k), title, missing > 0 and (missing .. " short") or "stocked", after) then
			for _, e in ipairs(k.lines) do
				local l = e.line
				local now = price(l)
				local right
				if not l.q then right = W.Color(W.GRAY, e.have > 0 and ("have " .. e.have) or "as needed")
				elseif e.need == 0 then right = "|TInterface\\RaidFrame\\ReadyCheck-Ready:0|t " .. e.have .. "/" .. l.q
				elseif l.o then right = W.Color(W.GRAY, e.have .. "/" .. l.q)
				else right = W.Color(W.ORANGE, e.have .. "/" .. l.q) end
				local sub = {}
				if l.o then table.insert(sub, W.Color(W.GRAY, "optional")) end
				if e.need > 0 then table.insert(sub, "buy " .. e.need) end
				if now then
					local spike = l.u and now > C.OVER * l.u
					table.insert(sub, (spike and W.Color(W.ORANGE, W.Plain(coins(now)) .. ", high") or W.Plain(coins(now))) .. " each")
				end
				local detail = { l.w or "" }
				if l.u then table.insert(detail, "Usually " .. coins(l.u) .. "; skip it above " .. coins(math.floor(C.OVER * l.u)) .. ".") end
				if (l.b or 60) < 60 then table.insert(detail, "On the list to level " .. l.b .. ".") end
				table.insert(rows, { item = l.i, text = W.ItemText(l.i, l.n), right = right, sub = table.concat(sub, " · "),
					search = l.n, actions = e.need > 0 and { { label = "Search", search = l.n } } or nil, detail = detail })
			end
		end
	end
	return #kits
end

-- The Auctionator shopping list of what is missing, each with how many and the most worth paying. Rebuilt on every
-- auction house visit; an empty kit removes it.
function C.SyncList(quiet)
	local api = WG.Auctionator()
	if not (api and api.CreateShoppingList and api.ConvertToSearchString) then
		if not quiet then WG:Print("Auctionator isn't loaded, so there's no consumables list to update.") end
		return false
	end
	local terms = {}
	for _, m in ipairs(C.Missing()) do
		local ok, str = pcall(api.ConvertToSearchString, CALLER, {
			searchString = m.n, isExact = true, quantity = m.q, maxPrice = m.u and math.floor(C.OVER * m.u) or nil })
		if ok and str then table.insert(terms, str) end
	end
	if #terms == 0 then
		if api.DeleteShoppingList then pcall(api.DeleteShoppingList, CALLER, C.LIST) end
		if not quiet then WG:Print("Your consumables are stocked for level " .. tostring(level() or "?") .. ".") end
		return false
	end
	local ok = pcall(api.CreateShoppingList, CALLER, C.LIST, terms)
	if ok and not quiet then
		WG:Print(string.format('Auctionator list "%s" has the %d consumables you are short of.', C.LIST, #terms))
	end
	return ok
end

-- What /gl kit prints: what is missing, one line each.
function C.ChatLines()
	local kits = C.Kits()
	if #kits == 0 then
		return { "No consumables kit for this character yet (the sync brings them; they are for your class and level)." }
	end
	local miss = C.Missing(kits)
	if #miss == 0 then return { "Consumables: stocked for level " .. tostring(level()) .. "." } end
	local out = { string.format("Consumables to buy for level %d:", level()) }
	for _, m in ipairs(miss) do
		local p = WG.Data().prices and WG.Data().prices[m.i]
		table.insert(out, string.format("  %s x%d%s", m.n, m.q, (p and p.n) and ("  (" .. W.Plain(coins(p.n)) .. " each)") or ""))
	end
	return out
end

-- The tooltip line: what the kits want of this item at your level.
function C.TooltipLine(itemID)
	local want, have = 0, nil
	for _, k in ipairs(C.Kits()) do
		for _, e in ipairs(k.lines) do
			if e.line.i == itemID and e.line.q then want = math.max(want, e.line.q); have = e.have end
		end
	end
	if want == 0 then return nil end
	return { "  Consumables", string.format("carry %d, you have %d", want, have or 0), 0.6, 0.9, 1 }
end
