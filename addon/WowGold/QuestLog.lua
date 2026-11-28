-- Goblin Ledger: the Quest Log. One window, five pages:
--   Quests        today's plan (sell, buy, hold, gather, craft); click a line at the AH to search it in Auctionator
--   Wagers        each wager's odds and gold at stake, with Place / Skip
--   Merchant      the merchant floor: AH listings under what a merchant pays, and bag items to vendor
--   Scout report  findings waiting for your decision, with Accept / Ignore
--   Arena         the Gurubashi Arena's best challengers, and Gladiators waiting to be hired (Hire / Pass)
-- Buttons only write your decision into WowGoldDB.decisions; the toolkit acts on it after the next sync.

local ADDON, ns = ...
local WG = ns.WG
local fmt = WG.FormatMoney
local gold = WG.FormatGold

local QL = { tab = "quests", page = 1 }
WG.QuestLog = QL

local WIDTH, ROW_H, ROWS = 560, 17, 24
local INK = { 0.20, 0.12, 0.05 }        -- quest text brown
local TABS = { "quests", "wagers", "flips", "scout", "arena" }
local TAB_LABEL = { quests = "Quests", wagers = "Wagers", flips = "Merchant", scout = "Scout report", arena = "Arena" }
local READY = "|TInterface\\RaidFrame\\ReadyCheck-Ready:14|t"
local NOT_READY = "|TInterface\\RaidFrame\\ReadyCheck-NotReady:14|t"
local SAVED_MSG = "Saved. /reload sends it now (or it goes when you log out)."
local DONE_WORD = { place = "Placed", skip = "Skipped", accept = "Accepted", ignore = "Ignored" }

local win, rows, tabs = nil, {}, {}

local function when(epoch)
	if not epoch or epoch == 0 then return "" end
	return date("%b %d", epoch)
end

local function riskColor(r)
	if r == "low" then return "1f7a1f" end
	if r == "high" then return "b22222" end
	return "a0620a"
end

-------------------------------------------------------------------------------- decisions shown on a line
-- local: the newest decision written in this client; remote: what the toolkit says it already processed.
local function decisionState(target)
	local d = WG.Data()
	local remote = d.done and d.done[target]
	local mine, undoable = WG:DecisionFor(target)
	return mine, undoable, remote
end

local function actionsFor(kind, target, labels)
	-- labels: { {"Place", "place"}, {"Skip", "skip"} }
	local mine, undoable, remote = decisionState(target)
	if remote then
		local word = type(remote) == "string" and (DONE_WORD[remote] or remote) or "Decided"
		return nil, "|cff6b6b6b" .. word .. "|r"
	end
	if mine then
		local icon = (mine.action == "place" or mine.action == "accept") and READY or NOT_READY
		local word = DONE_WORD[mine.action] or mine.action
		if undoable then
			return { { label = "Undo", undo = true, target = target } }, icon .. " " .. word
		end
		return nil, icon .. " " .. word .. " |cff6b6b6b(sent)|r"
	end
	local acts = {}
	for _, l in ipairs(labels) do table.insert(acts, { label = l[1], kind = kind, target = target, action = l[2] }) end
	return acts, nil
end

-------------------------------------------------------------------------------- page contents
-- A line: { text, search (AH lookup name), detail (tooltip), actions = { {label, kind, target, action} | {label, undo, target} }, state }
local function questLines()
	local out = {}
	for _, l in ipairs(WG.PlanLines()) do table.insert(out, { text = l.text, search = l.search, detail = l.detail }) end
	return out
end

local function wagerLines()
	local d = WG.Data()
	local out = {}
	local list = d.wagers or {}
	if #list == 0 then
		table.insert(out, { text = "No wagers today. The bookkeeper only offers one when the odds are worth it." })
		return out
	end
	table.insert(out, { text = "|cff6b6b6bEvery wager is also tracked on the training dummy, placed or not.|r" })
	for _, w in ipairs(list) do
		local acts, state = actionsFor("wager", w.id, { { "Place", "place" }, { "Skip", "skip" } })
		local by = w.by and w.by > 0 and (" by " .. when(w.by)) or ""
		local title = string.format("|cff7a4a12%s|r x%d: buy at %s or less, sell at %s%s", w.n or "?", w.q or 0, fmt(w.e), fmt(w.t), by)
		local detail = w.w or ""
		if w.f and w.f > 0 then detail = detail .. "\nMerchant floor: " .. fmt(w.f) .. " each (the most you can lose per unit is down to that)." end
		if w.st and w.st > 0 then detail = detail .. "\nStop: sell if it falls to " .. fmt(w.st) .. "." end
		if w.src and w.src ~= "" then detail = detail .. "\nFrom: " .. w.src end
		table.insert(out, { text = title, search = w.n, detail = detail, actions = acts, state = state })
		local chance = w.ph and string.format("%d%% chance", math.floor(w.ph * 100 + 0.5)) or "chance ?"
		local risk = w.r and string.format(" · |cff%s%s risk|r", riskColor(w.r), w.r) or ""
		local trust = w.tr and string.format(" · trust %d/100", w.tr) or ""
		table.insert(out, { text = string.format("    %s · %s if it hits · %s in a bad case · expected %s%s%s",
			chance, gold(w.up), gold(w.dn), gold(w.ev), risk, trust), detail = detail, sub = true })
		if w.pp or w.pd or w.pv then
			local pctOf = function(x) return x and string.format("%d%%", math.floor(x * 100 + 0.5)) or "?" end
			table.insert(out, { text = string.format("    %s any profit · %s doubles · %s halves",
				pctOf(w.pp), pctOf(w.pd), pctOf(w.pv)), detail = detail, sub = true })
		end
	end
	return out
end

local function flipLines()
	local out = {}
	if not WG.Auctionator() then
		table.insert(out, { text = "Auctionator isn't loaded, so there are no scan prices to compare with the merchant floor." })
		return out
	end
	local list = WG.Merchant.Find()
	if #list == 0 then
		table.insert(out, { text = "Nothing under the merchant floor in Auctionator's last scan. A fresh Full Scan may find some." })
		return out
	end
	table.insert(out, { text = "|cff6b6b6bA merchant always pays the vendor price: anything cheaper on the AH is free gold.|r" })
	for _, r in ipairs(list) do
		local detail = string.format("Merchant pays %s each; Auctionator's last scan saw %s.", fmt(r.vendor), fmt(r.ah))
		if r.unitsSeen and r.unitsSeen > 0 then detail = detail .. string.format("\nThe Blizzard API saw about %d listed under the floor.", r.unitsSeen) end
		detail = detail .. "\nYou buy and sell by hand; Goblin Ledger only points."
		table.insert(out, { text = WG.Merchant.Describe(r), search = r.name, detail = detail })
	end
	return out
end

local function scoutLines()
	local d = WG.Data()
	local out = {}
	local list = d.scout or {}
	if #list == 0 then
		table.insert(out, { text = "No scout report findings waiting for you." })
		return out
	end
	for _, f in ipairs(list) do
		local acts, state = actionsFor("research", f.id, { { "Accept", "accept" }, { "Ignore", "ignore" } })
		table.insert(out, { text = "|cff7a4a12" .. (f.t or f.id) .. "|r", detail = (f.s or "") .. "\n" .. f.id, actions = acts, state = state })
		if f.s and f.s ~= "" then
			local s = f.s
			if #s > 95 then s = s:sub(1, 92) .. "..." end
			table.insert(out, { text = "    |cff4a3a2a" .. s .. "|r", detail = f.s, sub = true })
		end
	end
	return out
end

local function arenaLines()
	local d = WG.Data()
	local a = d.arena or {}
	local out = {}
	if a.season then
		table.insert(out, { text = string.format("|cff6b6b6bSeason %s%s|r", tostring(a.season),
			a.murloc and string.format(" · the murlocs' best 5%% score %.2f: beat that or it's luck", a.murloc) or "") })
	end
	for _, g in ipairs(a.glad or {}) do
		local acts, state
		if g.id then
			acts, state = actionsFor("research", g.id, { { "Hire", "accept" }, { "Pass", "ignore" } })
		else
			state = "|cff6b6b6b(the next scout report asks you)|r"
		end
		table.insert(out, { text = "|cffa0620aGladiator:|r " .. (g.n or "?"), detail = (g.d or "") .. "\nHiring gives it a stake of your War Chest.", actions = acts, state = state })
		if g.d then table.insert(out, { text = "    |cff4a3a2a" .. g.d .. "|r", detail = g.d, sub = true }) end
	end
	if a.top and #a.top > 0 then
		table.insert(out, { text = "|cff7a4a12Top challengers|r", header = true })
		for i, c in ipairs(a.top) do
			local ret = c.r and string.format("%+.0f%%", c.r * 100) or "?"
			local fit = c.f and string.format("%.2f", c.f) or "?"
			table.insert(out, { text = string.format("%d. %s  (score %s, %s)", i, c.n or "?", fit, ret), detail = c.d })
		end
	end
	if #out == 0 then
		table.insert(out, { text = "The Gurubashi Arena hasn't reported yet. Its challengers bet with imaginary gold; check back after the next sync." })
	end
	return out
end

local BUILDERS = { quests = questLines, wagers = wagerLines, flips = flipLines, scout = scoutLines, arena = arenaLines }

-------------------------------------------------------------------------------- the frame
local function setStatus(msg)
	if win and win.status then win.status:SetText(msg or "") end
end

local function onAction(btn)
	local a = btn.act
	if not a then return end
	if a.undo then
		if WG:Undo(a.target) then setStatus("Undone. Nothing was sent.") end
	else
		local e = WG:Decide(a.kind, a.target, a.action)
		if e then setStatus(SAVED_MSG) end
	end
	QL:Render()
end

local function makeButton(parent, w)
	local b = CreateFrame("Button", nil, parent, "UIPanelButtonTemplate")
	b:SetSize(w or 56, ROW_H)
	b:SetScript("OnClick", onAction)
	b:Hide()
	return b
end

local function build()
	win = CreateFrame("Frame", "GoblinLedgerQuestLog", UIParent, BackdropTemplateMixin and "BackdropTemplate" or nil)
	win:SetSize(WIDTH, 112 + ROW_H * ROWS)
	win:SetPoint("CENTER", UIParent, "CENTER", 240, 30)
	win:SetMovable(true)
	win:EnableMouse(true)
	win:RegisterForDrag("LeftButton")
	win:SetScript("OnDragStart", win.StartMoving)
	win:SetScript("OnDragStop", win.StopMovingOrSizing)
	win:SetFrameStrata("DIALOG")
	if win.SetBackdrop then
		win:SetBackdrop({ bgFile = "Interface\\DialogFrame\\UI-DialogBox-Background", edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border",
			tile = true, tileSize = 32, edgeSize = 26, insets = { left = 8, right = 8, top = 8, bottom = 8 } })
	end
	-- parchment: a warm page over the dialog background
	local page = win:CreateTexture(nil, "BACKGROUND", nil, 1)
	if page then
		page:SetPoint("TOPLEFT", 9, -9)
		page:SetPoint("BOTTOMRIGHT", -9, 9)
		if page.SetColorTexture then page:SetColorTexture(0.93, 0.85, 0.66, 0.97) end
	end
	win.icon = win:CreateTexture(nil, "ARTWORK")
	if win.icon then
		win.icon:SetSize(28, 28)
		win.icon:SetPoint("TOPLEFT", 16, -14)
		win.icon:SetTexture("Interface\\Icons\\INV_Misc_Coin_01")
	end
	win.title = win:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
	win.title:SetPoint("TOPLEFT", 50, -16)
	win.title:SetText("Goblin Ledger: Quest Log")
	if win.title.SetTextColor then win.title:SetTextColor(0.36, 0.16, 0.02) end
	if UISpecialFrames then table.insert(UISpecialFrames, "GoblinLedgerQuestLog") end  -- Escape closes it
	win.sub = win:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
	win.sub:SetPoint("TOPLEFT", 50, -36)
	win.sub:SetWidth(WIDTH - 80)
	win.sub:SetJustifyH("LEFT")
	if win.sub.SetTextColor then win.sub:SetTextColor(INK[1], INK[2], INK[3]) end
	local close = CreateFrame("Button", nil, win, "UIPanelCloseButton")
	close:SetPoint("TOPRIGHT", -6, -6)
	local x = 16
	for _, key in ipairs(TABS) do
		local t = CreateFrame("Button", nil, win, "UIPanelButtonTemplate")
		local w = key == "scout" and 100 or 82
		t:SetSize(w, 20)
		t:SetPoint("TOPLEFT", x, -54)
		t:SetText(TAB_LABEL[key])
		t.tabKey = key
		t:SetScript("OnClick", function(self) QL:Open(self.tabKey) end)
		tabs[key] = t
		x = x + w + 4
	end
	for i = 1, ROWS do
		local r = CreateFrame("Button", nil, win)
		r:SetSize(WIDTH - 32, ROW_H)
		r:SetPoint("TOPLEFT", 16, -80 - (i - 1) * ROW_H)
		r.text = r:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
		r.text:SetPoint("LEFT", 0, 0)
		r.text:SetWidth(WIDTH - 172)
		r.text:SetJustifyH("LEFT")
		if r.text.SetWordWrap then r.text:SetWordWrap(false) end  -- one line per row; the tooltip has the rest
		if r.text.SetTextColor then r.text:SetTextColor(INK[1], INK[2], INK[3]) end
		r.b1 = makeButton(r, 56)
		r.b1:SetPoint("RIGHT", -62, 0)
		r.b2 = makeButton(r, 56)
		r.b2:SetPoint("RIGHT", -2, 0)
		r:SetHighlightTexture("Interface\\QuestFrame\\UI-QuestTitleHighlight", "ADD")
		r:SetScript("OnClick", function(self)
			if self.searchName and not WG.SearchAH(self.searchName) and self.detail then WG:Print(self.detail) end
		end)
		r:SetScript("OnEnter", function(self)
			if self.detail and GameTooltip then
				GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
				GameTooltip:AddLine(self.detail, 1, 1, 1, true)
				if self.searchName then
					GameTooltip:AddLine(WG.Auctionator() and "Click with the auction house open to search it in Auctionator." or "Click with the auction house open to search it.", 0.6, 0.9, 1, true)
				end
				GameTooltip:Show()
			end
		end)
		r:SetScript("OnLeave", function() if GameTooltip then GameTooltip:Hide() end end)
		rows[i] = r
	end
	win.prev = CreateFrame("Button", nil, win, "UIPanelButtonTemplate")
	win.prev:SetSize(56, 20)
	win.prev:SetPoint("BOTTOMRIGHT", -78, 14)
	win.prev:SetText("< Prev")
	win.prev:SetScript("OnClick", function() QL.page = math.max(1, QL.page - 1); QL:Render() end)
	win.next = CreateFrame("Button", nil, win, "UIPanelButtonTemplate")
	win.next:SetSize(56, 20)
	win.next:SetPoint("BOTTOMRIGHT", -16, 14)
	win.next:SetText("Next >")
	win.next:SetScript("OnClick", function() QL.page = QL.page + 1; QL:Render() end)
	win.status = win:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
	win.status:SetPoint("BOTTOMLEFT", 16, 18)
	win.status:SetWidth(WIDTH - 180)
	win.status:SetJustifyH("LEFT")
	if win.status.SetTextColor then win.status:SetTextColor(0.12, 0.42, 0.12) end
	win:Hide()
end

local function header()
	local d = WG.Data()
	local p = d.plan or {}
	local parts = {}
	if p.headline and p.headline ~= "" then
		table.insert(parts, string.format("%s (~%d min)", p.headline, p.minutes or 0))
	end
	if p.wc and p.wc.b then
		table.insert(parts, string.format("War Chest %s free of %s", fmt(p.wc.a or 0), fmt(p.wc.b)))
	end
	if p.goal and p.goal.n then
		table.insert(parts, string.format("%s %d%%", p.goal.n, math.floor((p.goal.pr or 0) * 100)))
	end
	table.insert(parts, "data " .. WG.AgeText(d.dataAsOf))
	return table.concat(parts, "  -  ")
end

function QL:Render()
	if not win then return end
	win.sub:SetText(header())
	local lines = BUILDERS[self.tab]()
	local pages = math.max(1, math.ceil(#lines / ROWS))
	if self.page > pages then self.page = pages end
	local first = (self.page - 1) * ROWS
	for i, r in ipairs(rows) do
		local l = lines[first + i]
		r.b1:Hide(); r.b2:Hide(); r.b1.act, r.b2.act = nil, nil
		if l then
			r.text:SetText(l.state and (l.text .. "   " .. l.state) or l.text)
			r.searchName, r.detail = l.search, l.detail
			local acts = l.actions or {}
			local btns = { r.b2, r.b1 }   -- rightmost first: one action sits at the right edge
			if #acts == 2 then btns = { r.b1, r.b2 } end
			for k, a in ipairs(acts) do
				local b = btns[k]
				if b then
					b.act = a
					b:SetText(a.label)
					b:Show()
				end
			end
			r:Show()
		else
			r.text:SetText("")
			r.searchName, r.detail = nil, nil
			r:Hide()
		end
	end
	if pages > 1 then
		win.prev:Show(); win.next:Show()
		if self.page >= pages then win.next:Hide() end
		if self.page <= 1 then win.prev:Hide() end
	else
		win.prev:Hide(); win.next:Hide()
	end
	for key, t in pairs(tabs) do
		if t.LockHighlight then
			if key == self.tab then t:LockHighlight() else t:UnlockHighlight() end
		end
	end
end

function QL:Open(tab)
	if not win then build() end
	pcall(WG.RecordDataItems, WG)
	if tab and BUILDERS[tab] then
		if tab ~= self.tab then self.page = 1 end
		self.tab = tab
	end
	self:Render()
	win:Show()
end

function QL:Close()
	if win then win:Hide() end
end

function QL:Toggle(tab)
	if win and win:IsShown() and (not tab or tab == self.tab) then
		win:Hide()
	else
		self:Open(tab)
	end
end

function QL:Lines(tab)
	return BUILDERS[tab or self.tab]()
end
