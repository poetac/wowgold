-- Goblin Ledger at the auction house: a slim panel docked beside the auction house window: what to buy today (the
-- staked wagers you haven't skipped), the consumables you're short of and what to sell, each with a Search button that
-- looks the item up in Auctionator, and how much of the War Chest is left. Merchant flips, bargains, their tab and
-- their toast are gone (owner, Dec 27, "Remove flips entirely": they were sold before he could get to them).
-- It never acts on its own: every search is your click, and you buy in Auctionator's window (rule 3).

local ADDON, ns = ...
local WG = ns.WG
local W = WG.W
local coins = W.Coins

local P = {}
WG.AHPanel = P

local NAME = "GoblinLedgerAHPanel"
local WIDTH, HEIGHT = 272, 538
local FOOT = 48          -- below the list: the status line and the two small buttons
local RESTOCK_H = 40     -- the Restock button above them, when a consumables kit has something to buy

local panel

-------------------------------------------------------------------------------- what the panel lists
local status   -- the line under the list (below)
local function itemName(id, fallback) return (W.ItemText(id, fallback)) end

local function staleNote(rows, d)
	if WG.DataStale() then
		table.insert(rows, { kind = "note", text = W.Color(W.ORANGE, "Prices are " .. WG.AgeText(d.dataAsOf) .. ": check Auctionator's before you buy."),
			detail = "The plan comes with the Mac sync; it hasn't brought a new one lately." })
	end
end

-- The panel's rows: today's wager buys, the consumables kits and what to sell.
function P.BuyRows()
	local d = WG.Data()
	local p = d.plan or {}
	local QL = WG.QuestLog
	local rows = {}
	local function after() P:Refresh() end
	staleNote(rows, d)
	if WG.Clock then WG.Clock.Rows(rows) end   -- buy, sell or neutral time (Clock.lua)
	local nothing
	local buys = WG.BuyList()
	if WG.ChestPaused() then
		-- nothing: the line above the tabs already says the War Chest is waiting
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
			text = "Nothing to buy or sell today. The ledger (/gl) has your holds and wagers." }
		local keep = {}   -- the stale and paused notes stay; the empty line says the rest
		for _, r in ipairs(rows) do if r.kind == "note" and r ~= nothing then table.insert(keep, r) end end
		table.insert(keep, empty)
		rows = keep
	end
	return rows
end

-- The panel's rows.
function P.Rows()
	return P.BuyRows()
end

-- The names "Search all" sends to Auctionator: today's buys and the consumables you're short of.
function P.SearchTerms()
	local terms, seen = {}, {}
	local function add(n) if n and n ~= "" and not seen[n] then seen[n] = true; table.insert(terms, n) end end
	for _, b in ipairs(WG.BuyList()) do add(b.n) end
	for _, m in ipairs(WG.Consumables and WG.Consumables.Plan().lines or {}) do if m.fits then add(m.n) end end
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
	f.inset = W.Frame("Frame", nil, f, "InsetFrameTemplate")
	f.inset:SetPoint("TOPLEFT", f, "TOPLEFT", 6, -64)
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
		GameTooltip:AddLine("Today's buys and the consumables you're short of in one Auctionator search, with its buy buttons.", 1, 1, 1, true)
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
	-- the list starts under the goal bar, or where it would be when there is no goal
	local top = g and 64 or 48
	local foot = buyButtons(FOOT)
	panel.inset:ClearAllPoints()
	panel.inset:SetPoint("TOPLEFT", panel, "TOPLEFT", 6, -top)
	panel.inset:SetPoint("BOTTOMRIGHT", panel, "BOTTOMRIGHT", -6, foot)
	panel.list:SetSize(WIDTH - 18, h - top - foot - 6)
	panel.list:SetRows(P.Rows(), keep)
	if WG.Auctionator() then panel.all:Enable() else panel.all:Disable() end
end

-- The tall buttons: Restock, and Wager above it; returns the height the footer takes.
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

-------------------------------------------------------------------------------- auction house visits
function P:OnAuctionHouse(open)
	local ui = WG.UI()
	if open then
		self.dismissed = false
		local function show()
			if ui.ahPanel and not self.dismissed then self:Show() end
		end
		-- the auction house window lays itself out in the same frame: dock on the next one
		WG.After(0, "ahpanel", show)
	else
		self:Hide()
	end
end
