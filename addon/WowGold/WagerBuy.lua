-- Goblin Ledger's wager buying: today's staked wager cards, one button, top down (the Restock button's twin for the
-- War Chest). The button names the next card ("Wager: Peacebloom x20, 2g 40s"); a click searches it in Auctionator
-- capped at the card's "buy at X or less", so a listing over the limit doesn't show. You buy there, in Auctionator's
-- window (rule 3), and the buy places the wager: a purchase of a card searched from the panel writes the same Place
-- the Wagers page's button writes, with the card's terms, so no wager is left uncounted for want of a click (Dec 14:
-- 13 of 15 real trades were bought without Place, and 5 paid 3g 14s over their cards' limits).
--
-- Only a buy of a card you searched from the panel places it: a buy of the same item from anywhere else (Mageweave for
-- tailoring) stays a plain purchase unless you say: the card's row then offers Place.
-- Right-click skips a card until the auction house closes; it is not a Skip of the card.

local ADDON, ns = ...
local WG = ns.WG
local W = WG.W
local coins = W.Coins

local B = {}
WG.WagerBuy = B

local CALLER = "WowGold"
B.skipped = {}      -- card id: passed over until the auction house closes (right-click)
B.armed = {}        -- item id: the card searched from the panel this visit, so its buy places it
B.asked = {}        -- card id: its item was bought without the panel's search, so its row asks Place or Skip

-- A card's name, limit and size, whatever the data file holds.
local function nm(b) return type(b.n) == "string" and b.n or ("item " .. tostring(b.i)) end
local function lim(b) return tonumber(b.p) or 0 end
local function size(b) return tonumber(b.q) or 0 end

local function cardFor(id)
	for _, w in ipairs(WG.Data().wagers or {}) do
		if w.id == id then return w end
	end
	return nil
end

-- What this character's log says was bought of an item since the data file was made: { qty, cost }.
function B.Bought(itemID)
	local since = WG.Data().generated or WG.Data().dataAsOf or 0
	local qty, cost = 0, 0
	local log = WowGoldDB and WowGoldDB.log or {}
	for i = #log, 1, -1 do
		local r = log[i]
		if (r.t or 0) < since then break end
		if r.e == "buy" and r.item == itemID then
			local q = tonumber(r.qty) or 1
			qty = qty + q
			cost = cost + (tonumber(r.total) or ((tonumber(r.unit) or 0) * q))
		end
	end
	return qty, cost
end

-- Today's buys with what is left of each: { b = WG.BuyList entry, left, bought, stake = left * limit }.
function B.Queue()
	local out = {}
	for _, b in ipairs(WG.BuyList()) do
		local bought = B.Bought(b.i)
		local left = math.max(0, size(b) - bought)
		table.insert(out, { b = b, left = left, bought = bought, stake = left * lim(b) })
	end
	return out
end

function B.Next(queue)
	for _, e in ipairs(queue or B.Queue()) do
		if e.left > 0 and not B.skipped[e.b.id or e.b.i] then return e end
	end
	return nil
end

local function find(itemID)
	for _, e in ipairs(B.Queue()) do
		if e.b.i == itemID then return e end
	end
	return nil
end

-- Search one card in Auctionator, capped at its limit, and arm it: the next buy of its item places it.
function B.Search(b)
	local api = WG.Auctionator()
	if not (b and api) then return false, "Auctionator isn't loaded: search it at the auction house." end
	local left = math.max(0, size(b) - B.Bought(b.i))
	if left == 0 then left = size(b) end
	local capped = false
	if api.MultiSearchAdvanced then
		capped = pcall(api.MultiSearchAdvanced, CALLER, { { searchString = nm(b), isExact = true,
			maxPrice = (lim(b) > 0) and lim(b) or nil, quantity = left } }) and true or false
	end
	if not capped and not WG.SearchAH(nm(b)) then
		return false, "Auctionator didn't take the search (is the auction house open?)."
	end
	B.armed[b.i] = b.id or true
	local msg = string.format("Buy %d %s at up to %s each (%s). ", left, nm(b), W.Plain(coins(lim(b))),
		W.Plain(coins(left * lim(b))))
	if not capped then msg = msg .. "This Auctionator can't cap the search: pay no more than the limit. " end
	return true, msg .. (b.placed and "You placed this wager." or "Buying it places the wager.")
end

-- The button: search the next card.
function B.SearchNext()
	local e = B.Next()
	if not e then return false, "Wagers: nothing left to buy today." end
	return B.Search(e.b)
end

function B.Skip()
	local e = B.Next()
	if not e then return false, "Nothing to skip." end
	B.skipped[e.b.id or e.b.i] = true
	local nxt = B.Next()
	return true, "Passed over " .. nm(e.b) .. " for this visit" .. (nxt and (". Next: " .. nm(nxt.b) .. ".") or ".")
end

-- Write the Place for a card, with the terms it showed (the Wagers page's Place does the same).
function B.Place(b, via)
	local w = cardFor(b.id) or {}
	local terms = { e = b.p, t = b.t, by = b.by, ph = w.ph, q = b.q }
	local entry = WG:Decide("wager", b.id, "place", terms, via)
	B.asked[b.id] = nil
	pcall(WG.SyncShoppingList, WG, true)
	return entry
end

local function refresh()
	if WG.AHPanel and WG.AHPanel.Refresh then WG.AHPanel:Refresh(true) end
	if WG.QuestLog and WG.QuestLog.Render and WG.QuestLog.IsShown and WG.QuestLog:IsShown() then WG.QuestLog:Render(true) end
end

-- A buy was logged (WG:Log): a card's item bought after the panel searched it places that card.
function B.OnBuy(row)
	if type(row) ~= "table" or not row.item then return end
	local e = find(row.item)
	if not e then return end
	local b = e.b
	local q = tonumber(row.qty) or 1
	local unit = tonumber(row.unit) or ((tonumber(row.total) or 0) / math.max(q, 1))
	local over = (lim(b) > 0 and unit > lim(b)) and (" Paid " .. W.Plain(coins(math.floor(unit + 0.5))) .. " each, over the card's "
		.. W.Plain(coins(lim(b))) .. ".") or ""
	local msg
	if b.placed then
		msg = string.format("Bought %d %s for your wager.", q, nm(b))
	elseif b.id and B.armed[b.i] then
		B.Place(b, "buy")
		msg = string.format("Placed: %s, bought %d.", nm(b), q)
	elseif b.id then
		B.asked[b.id] = true
		msg = string.format("Bought %d %s, a wager card's item: Place it on its row if it is a wager.", q, nm(b))
	end
	if not msg then return end
	local left = math.max(0, size(b) - e.bought)
	if left > 0 then msg = msg .. " " .. left .. " more to the card's " .. size(b) .. "." end
	msg = msg .. over
	if left == 0 and B.armed[b.i] then
		local nxt = B.Next()
		if nxt then msg = msg .. " Next: " .. nm(nxt.b) .. "." end
	end
	if WG.AHPanel and WG.AHPanel.Status then WG.AHPanel.Status(msg) end
	refresh()
end

function B.OnAuctionHouse(open)
	if not open then B.skipped, B.armed, B.asked = {}, {}, {} end
end

-- What the button says, whether it can be clicked, and whether to show it at all.
function B.ButtonText()
	local q = B.Queue()
	if #q == 0 then return nil end
	local e = B.Next(q)
	if e then
		return string.format("Wager: %s x%d, %s", nm(e.b), e.left, W.Plain(coins(e.stake))), true
	end
	for _, x in ipairs(q) do
		if x.left > 0 then return "Wagers: the rest passed over", false end
	end
	return "Wagers: all bought today", false
end

function B.ButtonTip(tip)
	tip:AddLine("Searches the next wager card in Auctionator, capped at the card's limit. Buy it there: the buy places "
		.. "the wager. Right-click passes over one for this visit.", 1, 1, 1, true)
	local total = 0
	for _, e in ipairs(B.Queue()) do
		local skipped = B.skipped[e.b.id or e.b.i]
		local r, g, bl = 1, 0.82, 0
		if skipped or e.left == 0 then r, g, bl = 0.6, 0.6, 0.6 end
		local right = e.left == 0 and "bought" or (e.left .. " at " .. W.Plain(coins(lim(e.b))))
		tip:AddDoubleLine(nm(e.b) .. (e.b.placed and " (placed)" or "") .. (skipped and " (passed)" or ""), right, r, g, bl, r, g, bl)
		if not skipped then total = total + e.stake end
	end
	tip:AddLine(W.Plain(coins(total)) .. " of the War Chest for what is left.", 0.6, 0.9, 1)
end

-- The "Buy today" row of a card: how many are bought, and Place / Skip when it was bought without the panel's search.
function B.Decorate(row, b)
	local bought = B.Bought(b.i)
	if bought > 0 and size(b) > 0 then   -- "Peacebloom 8/20": bought of the card's size (the panel is narrow)
		row.text = row.text:gsub(" x" .. size(b), " " .. math.min(bought, size(b)) .. "/" .. size(b), 1)
	end
	if b.id and not b.placed and (B.asked[b.id] or (bought > 0 and not B.armed[b.i])) then
		-- one button: the panel is narrow. Leaving it is a plain purchase; Skip is on the Wagers page.
		row.sub = W.Color(W.ORANGE, "bought, not placed") .. " · " .. (row.sub or "")
		row.actions = { { label = "Place", run = function()
				B.Place(b, "ask")
				if WG.AHPanel then WG.AHPanel.Status("Placed: " .. nm(b) .. ".") end
				refresh()
			end } }
		if type(row.detail) ~= "table" then row.detail = { row.detail } end
		table.insert(row.detail, 1, "You bought this card's item without the panel's search. Place: it is a wager on "
			.. "this card. Leave it: a plain purchase (Skip the card on the Wagers page to drop it from today's buys).")
	else
		row.actions = { { label = "Search", search = nm(b), wager = b } }
	end
	return row
end
