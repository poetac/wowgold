-- Goblin Ledger: merchant flips you take yourself, built for a phone over remote desktop.
-- The watch list (WowGoldData.fw: the items the hourly snapshots most often find listed under what a merchant pays)
-- goes to Auctionator in one search, each item with the most worth paying, so only flips show; you buy them in
-- Auctionator's window. A purchase under the merchant price is remembered as a flip lot, and at a merchant one click
-- on "Sell flips" sells those lots and nothing else: your own stock of the same item stays, and a stack bigger than
-- what you bought is left alone.
-- Rule 3: every game action is one click of yours. Searching and buying happen in Auctionator's windows; the one
-- action this file takes is selling flip lots, inside the click on "Sell flips" (like a junk seller).

local ADDON, ns = ...
local WG = ns.WG
local W = WG.W
local coins = W.Coins
local CALLER = "WowGold"

local F = {}
WG.Flips = F
F.BAGS = { 0, 1, 2, 3, 4, 5 }   -- the backpack, four bags and the reagent bag (where there is one)

local button

local function lots()
	if not WowGoldDB then return {} end
	WowGoldDB.flipLots = WowGoldDB.flipLots or {}
	return WowGoldDB.flipLots
end
F.Lots = lots

function F.Config()
	local c = WG.Data().fwc or {}
	return { minProfit = c.mp or 100, margin = c.m or 0.05 }
end

local function hint(itemID)
	for _, w in ipairs(WG.Data().fw or {}) do
		if w.i == itemID then return w.v end
	end
	for _, f in ipairs(WG.Data().flips or {}) do
		if f.i == itemID then return f.v end
	end
	return nil
end

-- The watch list with what to pay at most: the merchant price the game client reports when it knows it (Forever
-- changed some), the toolkit's otherwise, less the margin. Items a merchant won't buy are dropped.
function F.Watch()
	local out = {}
	local m = F.Config().margin
	for _, w in ipairs(WG.Data().fw or {}) do
		local vendor, src = WG.Merchant.VendorPrice(w.i, w.v)
		if vendor and vendor > 0 then
			local most = math.floor(vendor * (1 - m))
			local name = W.ItemName(w.i, w.n)
			if most >= 1 and name and not name:find('[;%^"]') then
				table.insert(out, { item = w.i, name = name, vendor = vendor, max = most, rate = w.r or 0,
					gain = w.g or 0, seen = w.k or 0, confirmed = src == "client" })
			end
		end
	end
	return out
end

-- One Auctionator search for the whole list, each item capped at its most worth paying (your click on the button).
function F.Search()
	local api = WG.Auctionator()
	local list = F.Watch()
	if #list == 0 then return false, "The watch list is empty: it fills as the hourly snapshots find flips." end
	if not api then return false, "Auctionator isn't loaded." end
	if api.MultiSearchAdvanced then
		local terms = {}
		for _, w in ipairs(list) do
			table.insert(terms, { searchString = w.name, isExact = true, maxPrice = w.max })
		end
		if pcall(api.MultiSearchAdvanced, CALLER, terms) then
			F.searched = list
			return true, string.format("Searching %d watch items in Auctionator: only listings under the merchant price show. "
				.. "Buy them there, then Sell flips at a merchant.", #list)
		end
	end
	if api.MultiSearchExact then
		local names = {}
		for _, w in ipairs(list) do table.insert(names, w.name) end
		if pcall(api.MultiSearchExact, CALLER, names) then
			F.searched = list
			return true, string.format("Searching %d watch items (this Auctionator can't cap prices: buy only under the "
				.. "price in the tooltip).", #list)
		end
	end
	return false, "Auctionator didn't take the search (is the auction house open?)."
end

-- Units listed right now at or under an item's most worth paying, from the auction house's own search results
-- (read only). nil when the game hasn't sent results for it.
function F.UnderMax(itemID)
	local w
	for _, x in ipairs(F.searched or F.Watch()) do
		if x.item == itemID then w = x break end
	end
	if not (w and C_AuctionHouse and C_AuctionHouse.GetNumCommoditySearchResults) then return nil end
	local n = C_AuctionHouse.GetNumCommoditySearchResults(itemID) or 0
	if n == 0 then return nil end
	local units = 0
	for i = 1, n do
		local r = C_AuctionHouse.GetCommoditySearchResultInfo(itemID, i)
		if r and r.unitPrice and r.unitPrice <= w.max then units = units + (r.quantity or 0) end
	end
	return units, w
end

-- A purchase: a flip lot when it was under the merchant price of an item a merchant buys. Returns true and the
-- merchant price; the buy hooks in WowGold.lua mark the logged purchase as a flip.
function F.Tag(itemID, qty, unit)
	if not (itemID and qty and qty > 0 and unit and unit > 0 and WG.Merchant) then return false end
	local vendor = WG.Merchant.VendorPrice(itemID, hint(itemID))
	if not vendor or vendor <= 0 or unit >= vendor then return false end
	local all = lots()
	local l = all[itemID] or { q = 0, c = 0 }
	l.q, l.c, l.t = l.q + qty, l.c + unit * qty, time()
	all[itemID] = l
	return true, vendor
end

local function atMerchant()
	return MerchantFrame and MerchantFrame.IsShown and MerchantFrame:IsShown() and true or false
end
F.AtMerchant = atMerchant

-- The stacks Sell flips would sell: flip-lot items in the bags, a whole stack at a time, never more than the lot.
function F.SellPlan()
	local left = {}
	for id, l in pairs(lots()) do
		if (l.q or 0) > 0 then left[id] = l.q end
	end
	local plan, gain = {}, 0
	if not next(left) then return plan, 0 end
	for _, bag in ipairs(F.BAGS) do
		for slot = 1, WG.ContainerSlots(bag) do
			local id, count = WG.ContainerItem(bag, slot)
			if id and left[id] and count and count <= left[id] then
				local vendor = WG.Merchant.VendorPrice(id, hint(id)) or 0
				if vendor > 0 then
					table.insert(plan, { bag = bag, slot = slot, item = id, count = count, vendor = vendor })
					left[id] = left[id] - count
					local l = lots()[id]
					gain = gain + vendor * count - math.floor((l.c or 0) * count / math.max(l.q or 1, 1))
				end
			end
		end
	end
	return plan, gain
end

-- Your click on "Sell flips": sell the planned stacks to the open merchant, each one checked again first, and log
-- them ("flip_sold": units, merchant price, what they cost) for the experiment's score.
function F.Sell()
	if not atMerchant() then return 0, 0 end
	-- the game blocks an addon's selling in combat (a "blocked action" warning): wait for it to end
	if InCombatLockdown and InCombatLockdown() then return 0, 0, "combat" end
	local plan = F.SellPlan()
	local sold, gain = 0, 0
	for _, p in ipairs(plan) do
		local id, count = WG.ContainerItem(p.bag, p.slot)
		local l = lots()[p.item]
		if id == p.item and count == p.count and l and (l.q or 0) >= count and C_Container and C_Container.UseContainerItem then
			local cost = math.floor((l.c or 0) * count / math.max(l.q, 1))
			C_Container.UseContainerItem(p.bag, p.slot)
			l.q, l.c = l.q - count, math.max(0, (l.c or 0) - cost)
			if l.q <= 0 then lots()[p.item] = nil end
			WG:Log("flip_sold", { item = p.item, qty = count, vendor = p.vendor, cost = cost })
			sold, gain = sold + count, gain + p.vendor * count - cost
		end
	end
	F:Refresh()
	return sold, gain
end

-- The trial so far: what the toolkit has counted (synced) plus what's still waiting in your bags.
function F.TrialText()
	local r = WG.Data().fwr or {}
	local waiting = 0
	for _, l in pairs(lots()) do waiting = waiting + (l.q or 0) end
	local parts = {}
	if (r.s or 0) > 0 then
		table.insert(parts, string.format("Flip trial: %s from %d sold.", W.Plain(W.Gain(r.p or 0)), r.s))
	elseif (r.b or 0) > 0 then
		table.insert(parts, string.format("Flip trial: %d bought, none sold yet.", r.b))
	end
	if waiting > 0 then
		table.insert(parts, string.format("%d %s in your bags for any merchant (Sell flips).", waiting, waiting == 1 and "waits" or "wait"))
	end
	if #parts == 0 then return nil end
	return table.concat(parts, " ")
end

-------------------------------------------------------------------------------- the merchant's Sell flips button
local function buildButton()
	button = W.Button(UIParent, "Sell flips", 220, 40)
	button:SetFrameStrata("HIGH")
	button:Hide()
	button:SetScript("OnClick", WG.Guard("sell flips", function()
		local n, gain, why = F.Sell()
		if why == "combat" then WG:Print("Not in combat: click Sell flips again once the fight is over.") return end
		if n > 0 then WG:Print(string.format("Sold %d flip%s to the merchant: about +%s.", n, n == 1 and "" or "s", W.Plain(coins(gain)))) end
	end))
	button:SetScript("OnEnter", function(self)
		if not GameTooltip then return end
		GameTooltip:SetOwner(self, "ANCHOR_TOP")
		GameTooltip:SetText("Sell flips")
		GameTooltip:AddLine("Sells only what you bought as merchant flips; your own stock of the same item stays.", 1, 1, 1, true)
		GameTooltip:Show()
	end)
	button:SetScript("OnLeave", function() if GameTooltip then GameTooltip:Hide() end end)
	return button
end

function F:Refresh()
	if not atMerchant() then
		if button then button:Hide() end
		return
	end
	local plan, gain = F.SellPlan()
	if #plan == 0 then
		if button then button:Hide() end
		return
	end
	local b = button or buildButton()
	local units = 0
	for _, p in ipairs(plan) do units = units + p.count end
	b:SetText(string.format("Sell flips: %d for +%s", units, W.Plain(coins(gain))))
	b:ClearAllPoints()
	b:SetPoint("TOPLEFT", MerchantFrame, "TOPRIGHT", 6, -40)
	b:Show()
end

function F.ButtonFrame() return button end

local events = CreateFrame("Frame")
events:SetScript("OnEvent", function(_, event, itemID)
	local ok, err = pcall(function()
		if event == "MERCHANT_CLOSED" then
			if button then button:Hide() end
		elseif event == "MERCHANT_SHOW" or event == "BAG_UPDATE_DELAYED" then
			F:Refresh()
		elseif event == "COMMODITY_SEARCH_RESULTS_UPDATED" and itemID then
			local units, w = F.UnderMax(itemID)
			if units and units > 0 and w then
				F.live = F.live or {}
				F.live[itemID] = units
				if WG.AHPanel and WG.AHPanel.Status then
					WG.AHPanel.Status(string.format("%s: %d under %s. Buy %d.", w.name, units, W.Plain(coins(w.max)), units))
				end
			end
		end
	end)
	if not ok then WG:ReportError("flips", err) end
end)
for _, e in ipairs({ "MERCHANT_SHOW", "MERCHANT_CLOSED", "BAG_UPDATE_DELAYED", "COMMODITY_SEARCH_RESULTS_UPDATED" }) do
	pcall(events.RegisterEvent, events, e)
end
