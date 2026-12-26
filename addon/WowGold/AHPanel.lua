-- Goblin Ledger at the auction house: a slim panel docked beside the auction house window, in two tabs (owner,
-- Dec 26: "Remove flips from ah page or move to their own tab").
--   Buy & sell: what to buy today (the staked wagers you haven't skipped), the consumables you're short of and what
--     to sell, each with a Search button that looks the item up in Auctionator, and how much of the War Chest is left.
--   Flips: the bargains and the merchant flips, and "Search flips" (big enough for a phone over remote desktop), which
--     looks up the whole flip watch list in Auctionator at once.
-- A toast pops up for a big merchant flip or bargain; a click opens the Flips tab.
-- It never acts on its own: every search is your click, and you buy in Auctionator's window (rule 3).

local ADDON, ns = ...
local WG = ns.WG
local W = WG.W
local coins = W.Coins

local P = {}
WG.AHPanel = P

local NAME, TOAST = "GoblinLedgerAHPanel", "GoblinLedgerToast"
local WIDTH, HEIGHT = 272, 538
local FOOT = 48          -- below the list: the status line and the two small buttons
local FLIPS_H = 38       -- the Search flips button above them, on the Flips tab
local TABS_H = 24        -- the two tab buttons above the list
local RESTOCK_H = 40     -- the Restock button above them, when a consumables kit has something to buy
P.TOAST_MIN = 5000      -- a flip worth at least 50s in all...
P.TOAST_EACH = 2000     -- ...or 20s a unit gets a toast
P.TOAST_SECONDS = 12

local panel, toast, toastTimer

-------------------------------------------------------------------------------- what the panel lists
local status   -- the line under the list (below)
local function itemName(id, fallback) return (W.ItemText(id, fallback)) end

-- The panel's tab: "buy" (Buy & sell) or "flips", remembered between visits.
function P.Tab()
	local t = WG.UI().ahTab
	return (t == "flips") and "flips" or "buy"
end

function P:SetTab(tab)
	WG.UI().ahTab = (tab == "flips") and "flips" or "buy"
	status("")
	self:Refresh(false)
end

local function staleNote(rows, d)
	if WG.DataStale() then
		table.insert(rows, { kind = "note", text = W.Color(W.ORANGE, "Prices are " .. WG.AgeText(d.dataAsOf) .. ": check Auctionator's before you buy."),
			detail = "The plan comes with the Mac sync; it hasn't brought a new one lately." })
	end
end

-- The merchant flips Auctionator's last scan confirms (the client's own merchant price).
function P.MerchantFlips()
	local flips = {}
	if WG.Auctionator() and WG.Merchant then
		for _, r in ipairs(WG.Merchant.Find()) do
			if not r.unconfirmed then table.insert(flips, r) end
		end
	end
	return flips
end

-- How many flips and bargains wait: the Flips tab's count.
function P.FlipCount()
	return #((WG.Data().plan or {}).bg or {}) + #P.MerchantFlips()
end

-- The Buy & sell tab: today's wager buys, the consumables kits and what to sell.
function P.BuyRows()
	local d = WG.Data()
	local p = d.plan or {}
	local QL = WG.QuestLog
	local rows = {}
	local function after() P:Refresh() end
	staleNote(rows, d)
	local nothing
	local buys = WG.BuyList()
	if WG.ChestPaused() then
		table.insert(rows, { kind = "note", text = W.Color(W.YELLOW, WG.PausedText() .. "."),
			detail = "Nothing to buy with the War Chest until then; the Flips tab's bargains and merchant flips are still free gold." })
	elseif #buys == 0 then
		nothing = { kind = "note", text = W.Color(W.GRAY, "Nothing to buy with the War Chest today.") }
		table.insert(rows, nothing)
	elseif QL.Header(rows, "ah_buy", "Buy today", #buys, after) then
		for _, b in ipairs(buys) do
			local state = b.placed and ("|TInterface\\RaidFrame\\ReadyCheck-Ready:0|t") or nil
			local by = (b.by and b.by > 0) and (" by " .. W.When(b.by)) or ""
			local row = { item = b.i, text = itemName(b.i, b.n) .. " x" .. (b.q or 0)
					.. (b.long and W.Color(W.GRAY, "  long shot") or ""), right = state,
				sub = "max " .. W.Plain(coins(b.p)) .. ", sell " .. W.Plain(coins(b.t)) .. by .. QL.NowText(b.i, b.p),
				search = b.n, actions = { { label = "Search", search = b.n } },
				detail = { b.w or "", b.placed and "You placed this wager." or "",
					string.format("Buy up to %d at %s or less; the target is %s.", b.q or 0, coins(b.p), coins(b.t)) } }
			-- Search is capped at the card's limit and places the wager on the buy (WagerBuy.lua)
			if WG.WagerBuy then WG.WagerBuy.Decorate(row, b) end
			table.insert(rows, row)
		end
	end
	-- the consumables kits for your level, against what you carry (Consumables.lua)
	local kits = WG.Consumables and WG.Consumables.Rows(rows, after) or 0
	local sells = p.sell or {}
	if #sells > 0 and QL.Header(rows, "ah_sell", "Sell today", #sells, after) then
		for _, s in ipairs(sells) do
			-- the panel is narrow: the reason is in the tooltip
			local row = { item = s.i, text = itemName(s.i, s.n) .. " x" .. (s.q or 0), right = coins(s.p),
				search = s.n, actions = { { label = "Search", search = s.n } }, detail = s.w }
			local v = QL.MerchantBeats(s)
			if v then   -- don't post what a merchant pays as much for
				row.sub = W.Color(W.ORANGE, "a merchant pays " .. W.Plain(coins(v)) .. ": vendor them")
				row.detail = { "A merchant pays " .. coins(v) .. " each, as much as this price after the auction house's 5% cut.", s.w or "" }
			end
			table.insert(rows, row)
		end
	end
	if #buys == 0 and #sells == 0 and kits == 0 then
		local empty = { kind = "empty", height = 80,
			text = "Nothing to buy or sell today. The Flips tab has bargains and merchant flips; the ledger (/gl) your holds and wagers." }
		local keep = {}   -- the stale and paused notes stay; the empty line says the rest
		for _, r in ipairs(rows) do if r.kind == "note" and r ~= nothing then table.insert(keep, r) end end
		table.insert(keep, empty)
		rows = keep
	end
	return rows
end

-- The Flips tab: the flip trial, the bargains and the merchant flips.
function P.FlipRows()
	local d = WG.Data()
	local p = d.plan or {}
	local QL = WG.QuestLog
	local rows = {}
	local function after() P:Refresh() end
	staleNote(rows, d)
	local trial = WG.Flips and WG.Flips.TrialText()
	if trial then table.insert(rows, { kind = "note", text = W.Color(W.GREEN, trial) }) end
	local bargains = (p.bg or {})
	if #bargains > 0 and QL.Header(rows, "ah_bargain", "Bargains: grab now if listed", #bargains, after) then
		for _, b in ipairs(bargains) do
			local row = QL.BargainRow(b)
			row.sub = string.format("under %s (usually %s)", W.Plain(coins(b.b)), W.Plain(coins(b.us)))
				.. (row.listed and (" · " .. W.Color(W.GREEN, "listed now")) or "")
			row.right = W.Color(W.GREEN, "+" .. W.Plain(coins(b.pe)))
			table.insert(rows, row)
		end
	end
	local flips = P.MerchantFlips()
	if #flips > 0 and QL.Header(rows, "ah_flip", "Merchant flips", #flips, after) then
		for _, r in ipairs(flips) do
			local row = QL.FlipRow(r)
			if r.held and r.held > 0 then
				row.sub = string.format("vendor your %d (AH %s, merchant %s)", r.held, W.Plain(coins(r.ah)), W.Plain(coins(r.vendor)))
			else
				row.sub = "AH " .. W.Plain(coins(r.ah)) .. " -> merchant " .. W.Plain(coins(r.vendor))
			end
			row.right = W.Color(W.GREEN, "+" .. W.Plain(coins(r.gain)))
			table.insert(rows, row)
		end
	end
	if #bargains == 0 and #flips == 0 then
		table.insert(rows, { kind = "empty", height = 80,
			text = "No bargains or merchant flips today. Search flips looks up the watch list: whatever shows is under what a merchant pays." })
	end
	return rows
end

-- The rows of the tab that is open (or of the one named).
function P.Rows(tab)
	if (tab or P.Tab()) == "flips" then return P.FlipRows() end
	return P.BuyRows()
end

-- The names "Search all" sends to Auctionator, for the tab that is open: today's buys and the consumables you're
-- short of (Buy & sell), or the bargains and the merchant flips (Flips).
function P.SearchTerms(tab)
	local terms, seen = {}, {}
	local function add(n) if n and n ~= "" and not seen[n] then seen[n] = true; table.insert(terms, n) end end
	if (tab or P.Tab()) == "flips" then
		for _, b in ipairs((WG.Data().plan or {}).bg or {}) do add(b.n) end
		for _, r in ipairs(P.MerchantFlips()) do add(r.name) end
	else
		for _, b in ipairs(WG.BuyList()) do add(b.n) end
		for _, m in ipairs(WG.Consumables and WG.Consumables.Plan().lines or {}) do if m.fits then add(m.n) end end
	end
	return terms
end

-------------------------------------------------------------------------------- the frame
function status(msg)
	if panel and panel.status then panel.status:SetText(msg or "") end
end
P.Status = status

local function onAction(a)
	if a and a.wager and WG.WagerBuy then
		local _, msg = WG.WagerBuy.Search(a.wager)
		status(msg)
		P:Refresh(true)
	elseif a and a.run then
		local ok, err = pcall(a.run)
		if not ok then WG:ReportError("ahpanel", err) end
	elseif a and a.search then
		if WG.SearchAH(a.search) then status("Searching: " .. a.search)
		else status("Auctionator didn't take the search.") end
	end
end

local function build()
	local f, tpl = W.Frame("Frame", NAME, UIParent, "DefaultPanelTemplate", "BackdropTemplate")
	panel = f
	P.frame = f
	f.template = tpl
	f:Hide()
	f:SetSize(WIDTH, HEIGHT)
	f:SetFrameStrata("MEDIUM")
	f:SetClampedToScreen(true)
	f:EnableMouse(true)
	W.Decorate(f, tpl, "Goblin Ledger")
	f.close:SetScript("OnClick", function() P:Dismiss() end)
	f.icon = f:CreateTexture(nil, "OVERLAY")
	f.icon:SetSize(16, 16)
	f.icon:SetTexture(W.COIN_ICON)
	f.icon:SetPoint("TOPLEFT", f, "TOPLEFT", 8, -3)
	f.chest = W.Text(f, "GameFontHighlightSmall", "LEFT")
	f.chest:SetPoint("TOPLEFT", f, "TOPLEFT", 12, -31)
	f.chest:SetWidth(WIDTH - 24)
	f.goal = W.Bar(f, WIDTH - 24, 12)
	f.goal:SetPoint("TOPLEFT", f, "TOPLEFT", 12, -47)
	-- two tabs above the list: Buy & sell, and Flips (the open one is greyed: you are on it)
	f.tabBuy = W.Button(f, "Buy & sell", (WIDTH - 28) / 2, 22)
	f.tabBuy:SetScript("OnClick", function() P:SetTab("buy") end)
	f.tabFlips = W.Button(f, "Flips", (WIDTH - 28) / 2, 22)
	f.tabFlips:SetScript("OnClick", function() P:SetTab("flips") end)
	f.inset = W.Frame("Frame", nil, f, "InsetFrameTemplate")
	f.inset:SetPoint("TOPLEFT", f, "TOPLEFT", 6, -64 - TABS_H)
	f.inset:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", -6, FOOT)
	W.Parchment(f.inset, 3)
	f.list = W.List(f.inset, NAME .. "List")
	f.list.frame:SetPoint("TOPLEFT", f.inset, "TOPLEFT", 3, -3)
	f.list.onAction = onAction
	f.list.onSearch = function(d) onAction({ search = d.search }) end
	P.list = f.list
	f.status = W.Text(f, "GameFontDisableSmall", "LEFT")
	f.status:SetPoint("BOTTOMLEFT", f, "BOTTOMLEFT", 12, 33)
	f.status:SetWidth(WIDTH - 24)
	-- today's wager cards, top down: each click searches the next card capped at its limit; its buy places it
	-- (WagerBuy.lua); right-click passes over one for this visit
	f.wagers = W.Button(f, "Wager", WIDTH - 16, 36)
	f.wagers:SetPoint("BOTTOMLEFT", f, "BOTTOMLEFT", 8, FOOT + 2)
	if f.wagers.RegisterForClicks then f.wagers:RegisterForClicks("LeftButtonUp", "RightButtonUp") end
	f.wagers:SetScript("OnClick", function(_, button)
		local B = WG.WagerBuy
		local _, msg
		if button == "RightButton" then _, msg = B.Skip() else _, msg = B.SearchNext() end
		status(msg)
		P:Refresh(true)
	end)
	f.wagers:SetScript("OnEnter", function(self)
		if not GameTooltip then return end
		GameTooltip:SetOwner(self, "ANCHOR_TOP")
		GameTooltip:SetText("Buy wagers")
		WG.WagerBuy.ButtonTip(GameTooltip)
		GameTooltip:Show()
	end)
	f.wagers:SetScript("OnLeave", function() if GameTooltip then GameTooltip:Hide() end end)
	-- consumables, top down: each click searches the next line (Consumables.lua); right-click skips it
	f.restock = W.Button(f, "Restock", WIDTH - 16, 36)
	f.restock:SetPoint("BOTTOMLEFT", f, "BOTTOMLEFT", 8, FOOT + 2)
	if f.restock.RegisterForClicks then f.restock:RegisterForClicks("LeftButtonUp", "RightButtonUp") end
	f.restock:SetScript("OnClick", function(_, button)
		local C = WG.Consumables
		local _, msg
		if button == "RightButton" then _, msg = C.Skip() else _, msg = C.SearchNext() end
		status(msg)
		P:Refresh(true)
	end)
	f.restock:SetScript("OnEnter", function(self)
		if not GameTooltip then return end
		GameTooltip:SetOwner(self, "ANCHOR_TOP")
		GameTooltip:SetText("Restock")
		WG.Consumables.ButtonTip(GameTooltip)
		GameTooltip:Show()
	end)
	f.restock:SetScript("OnLeave", function() if GameTooltip then GameTooltip:Hide() end end)
	-- the flip watch list in one Auctionator search, each item capped at its most worth paying: tall for a thumb
	f.flips = W.Button(f, "Search flips", WIDTH - 16, 36)
	f.flips:SetPoint("BOTTOMLEFT", f, "BOTTOMLEFT", 8, FOOT + 2)
	f.flips:SetScript("OnClick", function()
		local _, msg = WG.Flips.Search()
		status(msg)
	end)
	f.flips:SetScript("OnEnter", function(self)
		if not GameTooltip then return end
		GameTooltip:SetOwner(self, "ANCHOR_TOP")
		GameTooltip:SetText("Search flips")
		GameTooltip:AddLine("The items most often listed under what a merchant pays, in one Auctionator search capped at "
			.. "the most worth paying: whatever shows is a flip. Buy it there, then Sell flips at a merchant.", 1, 1, 1, true)
		local list = WG.Flips.Watch()
		for i = 1, math.min(#list, 8) do
			local w = list[i]
			GameTooltip:AddDoubleLine(w.name, "at most " .. W.Plain(coins(w.max)), 1, 0.82, 0, 1, 1, 1)
		end
		GameTooltip:Show()
	end)
	f.flips:SetScript("OnLeave", function() if GameTooltip then GameTooltip:Hide() end end)
	f.all = W.Button(f, "Search all", 120, 22)
	f.all:SetPoint("BOTTOMLEFT", f, "BOTTOMLEFT", 8, 7)
	f.all:SetScript("OnClick", function()
		local terms = P.SearchTerms()
		if #terms == 0 then status("Nothing to search for today.") return end
		if WG.SearchAll(terms) then status(string.format("Searching %d items in Auctionator.", #terms))
		else status("Auctionator isn't loaded: search one at a time.") end
	end)
	f.all:SetScript("OnEnter", function(self)
		if not GameTooltip then return end
		GameTooltip:SetOwner(self, "ANCHOR_TOP")
		GameTooltip:SetText("Search all")
		if P.Tab() == "flips" then
			GameTooltip:AddLine("Today's bargains and merchant flips in one Auctionator search, with its buy buttons.", 1, 1, 1, true)
		else
			GameTooltip:AddLine("Today's buys and the consumables you're short of in one Auctionator search, with its buy buttons.", 1, 1, 1, true)
		end
		GameTooltip:Show()
	end)
	f.all:SetScript("OnLeave", function() if GameTooltip then GameTooltip:Hide() end end)
	f.open = W.Button(f, "Open ledger", 120, 22)
	f.open:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", -8, 7)
	f.open:SetScript("OnClick", function() if WG.QuestLog then WG.QuestLog:Toggle() end end)
	P:ApplyScale()
end

function P:ApplyScale()
	if panel then panel:SetScale(WG.UI().scale or 1) end
end

-- The auction house window: Blizzard's (retail-style), or the classic one.
function P.AuctionFrame()
	for _, n in ipairs({ "AuctionHouseFrame", "AuctionFrame" }) do
		local f = _G[n]
		if f and f.IsShown and f:IsShown() then return f, n end
	end
	return nil
end

-- Dock beside the auction house: to its right, or to its left when the screen has no room on the right.
function P:Anchor()
	if not panel then return end
	local ah = P.AuctionFrame()
	panel:ClearAllPoints()
	if not ah then
		panel:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 830, -104)
		panel.side = "free"
		return
	end
	local myScale = panel:GetEffectiveScale() or 1
	local ahScale = (ah.GetEffectiveScale and ah:GetEffectiveScale()) or 1
	local ratio = ahScale / myScale
	local right = ah.GetRight and ah:GetRight()
	local screen = UIParent.GetRight and UIParent:GetRight()
	if right and screen and (right * ahScale + WIDTH * myScale) > screen * (UIParent:GetEffectiveScale() or 1) then
		panel:SetPoint("TOPRIGHT", ah, "TOPLEFT", -2, 0)
		panel.side = "left"
	else
		panel:SetPoint("TOPLEFT", ah, "TOPRIGHT", 2, 0)
		panel.side = "right"
	end
	local h = ah.GetHeight and ah:GetHeight()
	if h and h > 200 then panel:SetHeight(h * ratio) end
end

local buyButtons   -- below renderNow
local function renderNow(keep)
	local c = WG.ChestInfo()
	if c and c.paused then
		panel.chest:SetText(W.Color(W.LIGHT.YELLOW, "War Chest opens after " .. ((c.paused.s and c.paused.s ~= "") and c.paused.s or "your goal")))
	elseif c then
		local txt = "War Chest (play money): " .. ((c.left or 0) > 0 and (coins(c.left) .. " left") or "all in use")
		if c.spent and c.spent > 0 then
			txt = "War Chest: " .. ((c.left or 0) > 0 and (coins(c.left) .. " left") or "all in use") .. W.Color(W.LIGHT.GRAY, ", " .. W.Plain(coins(c.spent)) .. " spent")
		end
		panel.chest:SetText(txt)
	else
		panel.chest:SetText("War Chest (play money): " .. W.Color(W.LIGHT.GRAY, "waiting for the first sync"))
	end
	local g = WG.GoalInfo()
	if g then
		W.SetBar(panel.goal, g.pr, { 0.85, 0.68, 0.1 }, string.format("%s %s / %s (%s)", g.short or "Goal",
			W.Plain(coins(g.have)), W.Plain(coins(g.need)), W.Pct(g.pr)))
		panel.goal:Show()
	else
		panel.goal:Hide()
	end
	local h = panel:GetHeight()
	if not h or h <= 0 then h = HEIGHT end
	-- the tabs sit under the goal bar, or where it would be when there is no goal
	local top = g and 64 or 48
	local tab = P.Tab()
	local nFlips = P.FlipCount()
	panel.tabBuy:ClearAllPoints()
	panel.tabBuy:SetPoint("TOPLEFT", panel, "TOPLEFT", 10, -top)
	panel.tabFlips:ClearAllPoints()
	panel.tabFlips:SetPoint("TOPRIGHT", panel, "TOPRIGHT", -10, -top)
	panel.tabFlips:SetText(nFlips > 0 and string.format("Flips (%d)", nFlips) or "Flips")
	if tab == "flips" then panel.tabFlips:Disable(); panel.tabBuy:Enable() else panel.tabBuy:Disable(); panel.tabFlips:Enable() end
	top = top + TABS_H
	local foot = FOOT
	if tab == "flips" then
		panel.restock:Hide()
		panel.wagers:Hide()
		panel.flips:Show()
		foot = FOOT + FLIPS_H
		local n = #WG.Flips.Watch()
		panel.flips:SetText(n > 0 and string.format("Search flips: %d items", n) or "Search flips: none to watch yet")
		if WG.Auctionator() and n > 0 then panel.flips:Enable() else panel.flips:Disable() end
	else
		panel.flips:Hide()
		foot = buyButtons(foot)
	end
	panel.inset:ClearAllPoints()
	panel.inset:SetPoint("TOPLEFT", panel, "TOPLEFT", 6, -top)
	panel.inset:SetPoint("BOTTOMRIGHT", panel, "BOTTOMRIGHT", -6, foot)
	panel.list:SetSize(WIDTH - 18, h - top - foot - 6)
	panel.list:SetRows(P.Rows(tab), keep)
	if WG.Auctionator() then panel.all:Enable() else panel.all:Disable() end
end

-- The Buy & sell tab's tall buttons: Restock, and Wager above it; returns the height the footer takes.
function buyButtons(foot)
	local C = WG.Consumables
	local text, can = "Restock", false
	if C and #C.Kits() > 0 then text, can = C.ButtonText() end
	if C and #C.Kits() > 0 then
		foot = FOOT + RESTOCK_H
		panel.restock:SetText(text)
		if can and WG.Auctionator() then panel.restock:Enable() else panel.restock:Disable() end
		panel.restock:Show()
	else
		panel.restock:Hide()
	end
	-- the wager button sits above Restock, when there are cards to buy today
	local B = WG.WagerBuy
	local wtext, wcan
	if B then wtext, wcan = B.ButtonText() end
	if wtext then
		panel.wagers:ClearAllPoints()
		panel.wagers:SetPoint("BOTTOMLEFT", panel, "BOTTOMLEFT", 8, foot + 2)
		foot = foot + RESTOCK_H
		panel.wagers:SetText(wtext)
		if wcan and WG.Auctionator() then panel.wagers:Enable() else panel.wagers:Disable() end
		panel.wagers:Show()
	else
		panel.wagers:Hide()
	end
	return foot
end

function P:Refresh(keep)
	if not (panel and panel:IsShown()) then return end
	local ok, err = pcall(renderNow, keep ~= false)
	if not ok then WG:ReportError("ahpanel", err) end
end

function P:Show()
	if not panel then build() end
	pcall(WG.RecordDataItems, WG)
	self:Anchor()
	panel:Show()
	local ok, err = pcall(renderNow, false)
	if not ok then WG:ReportError("ahpanel", err) end
end

function P:Hide()
	if panel then panel:Hide() end
	self:HideToast()
end

-- The close button: hidden until the next visit (/gl panel brings it back now).
function P:Dismiss()
	self.dismissed = true
	if panel then panel:Hide() end
end

function P:IsShown()
	return panel and panel:IsShown() or false
end

function P:Toggle()
	if self:IsShown() then self:Dismiss() else self.dismissed = false; self:Show() end
end

-------------------------------------------------------------------------------- the toast
local function buildToast()
	local t = W.Frame("Button", TOAST, UIParent, "BackdropTemplate")
	toast = t
	t:Hide()
	t:SetSize(300, 58)
	t:SetFrameStrata("DIALOG")
	t:SetClampedToScreen(true)
	W.Backdrop(t, 0.92)
	t.icon = t:CreateTexture(nil, "ARTWORK")
	t.icon:SetSize(36, 36)
	t.icon:SetPoint("LEFT", t, "LEFT", 10, 0)
	t.title = W.Text(t, "GameFontNormal", "LEFT")
	t.title:SetPoint("TOPLEFT", t, "TOPLEFT", 54, -10)
	t.title:SetWidth(236)
	t.line = W.Text(t, "GameFontHighlightSmall", "LEFT")
	t.line:SetPoint("TOPLEFT", t, "TOPLEFT", 54, -30)
	t.line:SetWidth(236)
	if t.RegisterForClicks then t:RegisterForClicks("LeftButtonUp", "RightButtonUp") end
	t:SetScript("OnClick", function(self, button)
		self:Hide()
		if button == "RightButton" then return end
		if WG.atAH then   -- the panel's Flips tab, shown again if you closed it
			P.dismissed = false
			WG.UI().ahTab = "flips"
			if P:IsShown() then P:Refresh(false) else P:Show() end
		elseif WG.QuestLog then
			WG.QuestLog:Open("flips")
		end
	end)
	t:SetScript("OnEnter", function(self)
		if not (GameTooltip and self.flip) then return end
		GameTooltip:SetOwner(self, "ANCHOR_BOTTOM")
		if self.flip.item and GameTooltip.SetItemByID then pcall(GameTooltip.SetItemByID, GameTooltip, self.flip.item) end
		GameTooltip:AddLine(" ")
		GameTooltip:AddLine("Click: the panel's Flips tab. Right-click: dismiss.", 0.45, 0.78, 1, true)
		GameTooltip:Show()
	end)
	t:SetScript("OnLeave", function() if GameTooltip then GameTooltip:Hide() end end)
	return t
end

-- The best confirmed, fresh flip worth a toast, or nil. A bargain Auctionator sees listed under its price counts too.
function P.BigFlip()
	if not (WG.Auctionator() and WG.Merchant) then return nil end
	local best, bestTotal
	for _, r in ipairs(WG.Merchant.Find()) do
		if not r.unconfirmed and not r.stale then
			local total = WG.QuestLog.FlipTotal(r)
			if (total >= P.TOAST_MIN or r.gain >= P.TOAST_EACH) and (not bestTotal or total > bestTotal) then
				best, bestTotal = r, total
			end
		end
	end
	if best then return best, bestTotal end
	for _, b in ipairs((WG.Data().plan or {}).bg or {}) do
		local now, age = WG.AuctionatorPrice(b.i)
		if now and b.b and now <= b.b and (not age or age <= 1) and (b.p or 0) >= P.TOAST_MIN and (not bestTotal or b.p > bestTotal) then
			best, bestTotal = { item = b.i, name = b.n, bargain = true, ah = now, usual = b.us, gain = b.pe, units = b.u }, b.p
		end
	end
	return best, bestTotal
end

function P:Toast(r, total)
	if not r then return end
	local t = toast or buildToast()
	t.flip = r
	t.icon:SetTexture(W.ItemIcon(r.item) or W.COIN_ICON)
	t.title:SetText((r.bargain and "Bargain: " or "Merchant floor: ") .. (r.name or "?"))
	if r.bargain then
		t.line:SetText(string.format("Listed at %s, usually %s: +%s each", W.Plain(coins(r.ah)), W.Plain(coins(r.usual)),
			W.Plain(coins(r.gain))))
	elseif r.held and r.held > 0 then
		t.line:SetText(string.format("Vendor your %d instead of posting: +%s each", r.held, W.Plain(coins(r.gain))))
	else
		t.line:SetText(string.format("AH %s, a merchant pays %s: +%s each", W.Plain(coins(r.ah)), W.Plain(coins(r.vendor)),
			W.Plain(coins(r.gain))))
	end
	t:ClearAllPoints()
	if panel and panel:IsShown() then
		t:SetPoint("TOP", panel, "BOTTOM", 0, -6)
	else
		local ah = P.AuctionFrame()
		if ah then t:SetPoint("TOP", ah, "BOTTOM", 0, -6) else t:SetPoint("TOP", UIParent, "TOP", 0, -160) end
	end
	t:Show()
	W.Sound("LOOT_WINDOW_COIN_SOUND")
	if toastTimer and toastTimer.Cancel then toastTimer:Cancel() end
	toastTimer = nil
	if C_Timer and C_Timer.NewTimer then
		toastTimer = C_Timer.NewTimer(P.TOAST_SECONDS, WG.Guard("timer:toast", function() if toast then toast:Hide() end end))
	end
	self.toasted = true
end

function P:HideToast()
	if toast then toast:Hide() end
	if toastTimer and toastTimer.Cancel then toastTimer:Cancel() end
	toastTimer = nil
end

function P:ToastFrame() return toast end

-------------------------------------------------------------------------------- auction house visits
function P:OnAuctionHouse(open)
	local ui = WG.UI()
	if open then
		self.dismissed = false
		self.toasted = false
		local function show()
			if ui.ahPanel and not self.dismissed then self:Show() end
			if ui.toast and not self.toasted then
				local r, total = P.BigFlip()
				if r then self:Toast(r, total) end
			end
		end
		-- the auction house window lays itself out in the same frame: dock on the next one
		WG.After(0, "ahpanel", show)
	else
		self:Hide()
	end
end
