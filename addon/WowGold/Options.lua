-- Goblin Ledger: settings (Options > AddOns > Goblin Ledger, /gl options, or right-click the minimap coin) and the
-- /gl debug report. Settings live in WowGoldDB.ui (a handful of values); the report in WowGoldDB.uiReport, so the
-- next sync carries it to the toolkit and the screens can be checked without seeing the game.

local ADDON, ns = ...
local WG = ns.WG
local W = WG.W

local DEFAULTS = {
	ahPanel = true,        -- the panel beside the auction house
	ledgerAtAH = false,    -- also open the whole ledger at the auction house
	login = true,          -- the one- or two-line summary in chat when you log in
	tooltip = true,        -- Goblin Ledger's line on item tooltips
	lootHint = true,       -- disenchant, auction or vendor on gear tooltips, and at a merchant (Loot.lua)
	rewardHint = true,     -- which quest reward is worth the most gold, and which may be an upgrade (Rewards.lua)
	kitCheck = true,       -- the kit check window: consumables running and due, by spec (KitCheck.lua)
	nudges = true,         -- the town check on arriving in a rest area and the level-up lines (Town.lua, Pace.lua)
	scale = 1,
}
local fallbackUI = nil

-- The settings, with defaults filled in (older SavedVariables just lack the keys).
function WG.UI()
	local db = WowGoldDB
	if type(db) ~= "table" then
		fallbackUI = fallbackUI or { minimap = { angle = 205 }, sort = {}, collapsed = {}, frames = {} }
		for k, v in pairs(DEFAULTS) do if fallbackUI[k] == nil then fallbackUI[k] = v end end
		return fallbackUI
	end
	local ui = db.ui
	if type(ui) ~= "table" then ui = {}; db.ui = ui end
	if ui.filled ~= WG.version then
		for k, v in pairs(DEFAULTS) do if ui[k] == nil then ui[k] = v end end
		if db.showPlanAtAH == true then ui.ledgerAtAH = true end
		db.showPlanAtAH = nil
		ui.filled = WG.version
	end
	if type(ui.minimap) ~= "table" then ui.minimap = { angle = 205 } end
	if type(ui.sort) ~= "table" then ui.sort = {} end
	if type(ui.collapsed) ~= "table" then ui.collapsed = {} end
	if type(ui.frames) ~= "table" then ui.frames = {} end
	if type(ui.scale) ~= "number" then ui.scale = 1 end
	return ui
end

local O = {}
WG.Options = O

local CHECKS = {
	{ "ahPanel", "Panel beside the auction house", "Today's buys and sells, with Search buttons and the War Chest left." },
	{ "ledgerAtAH", "Also open the ledger at the auction house", "The whole Quest Log window, on top of the panel." },
	{ "login", "Summary in chat when you log in", "Gold to your goal and what to do today, in two lines." },
	{ "tooltip", "Goblin Ledger line on item tooltips", "The market price we track and, when it matters, a wager or the merchant floor." },
	{ "lootHint", "Disenchant, auction or vendor on gear", "Green+ gear: which pays most and what each is worth; at a merchant, what to disenchant." },
	{ "rewardHint", "Quest reward pick", "At a quest with a choice of rewards: which is worth the most gold and which may be an upgrade." },
	{ "kitCheck", "Kit check window", "For your spec (Holy or Shadow): which consumables are running, which to take, and the shared potion cooldown. /gl buffs." },
	{ "nudges", "Town check and level-up lines", "Arriving in town: what to restock, train, repair or disenchant. On a level up: what is left to 60." },
	{ "minimap", "Coin button by the minimap", "Click: the ledger. Right-click: these settings. Drag it round the edge." },
}

local function apply(key)
	if key == "minimap" and WG.MinimapButton then WG.MinimapButton:Update() end
	if key == "ahPanel" and WG.AHPanel and WG.atAH then
		if WG.UI().ahPanel then WG.AHPanel:Show() else WG.AHPanel:Hide() end
	end
	if (key == "kitCheck" or key == "scale") and WG.KitCheck then WG.KitCheck.Apply() end
	if key == "scale" then
		if WG.QuestLog then WG.QuestLog:ApplyScale() end
		if WG.AHPanel then WG.AHPanel:ApplyScale() end
	end
end
O.Apply = apply

function O.Get(key)
	local ui = WG.UI()
	if key == "minimap" then return not ui.minimap.hide end
	return ui[key] and true or false
end

function O.Set(key, value)
	local ui = WG.UI()
	if key == "minimap" then ui.minimap.hide = not value else ui[key] = value and true or false end
	apply(key)
end

function O.SetScale(s)
	local ui = WG.UI()
	s = math.max(0.6, math.min(1.5, tonumber(s) or 1))
	ui.scale = math.floor(s * 20 + 0.5) / 20
	apply("scale")
	if O.panel and O.panel.scaleText then O.panel.scaleText:SetText(string.format("Window scale: %d%%", ui.scale * 100)) end
	return ui.scale
end

function O:Build()
	if self.panel then return self.panel end
	local p = CreateFrame("Frame", "GoblinLedgerOptions", UIParent)
	self.panel = p
	p.name = "Goblin Ledger"
	p:Hide()
	local title = W.Text(p, "GameFontNormalLarge", "LEFT")
	title:SetPoint("TOPLEFT", p, "TOPLEFT", 16, -16)
	title:SetText("Goblin Ledger " .. W.Color(W.LIGHT.GRAY, WG.version))
	local about = W.Text(p, "GameFontHighlightSmall", "LEFT")
	about:SetPoint("TOPLEFT", title, "BOTTOMLEFT", 0, -6)
	about:SetWidth(560)
	if about.SetWordWrap then about:SetWordWrap(true) end
	about:SetText("Your goblin bookkeeper. It never acts on its own: every purchase and sale is a click of yours.")
	p.checks = {}
	local y = -60   -- nine rows of 38 end where the seven rows of 44 did before 0.10.0
	for _, c in ipairs(CHECKS) do
		local cb, tpl = W.Frame("CheckButton", nil, p, "UICheckButtonTemplate", "InterfaceOptionsCheckButtonTemplate")
		if not tpl then   -- a plain check box still needs its art
			cb:SetNormalTexture("Interface\\Buttons\\UI-CheckBox-Up")
			cb:SetPushedTexture("Interface\\Buttons\\UI-CheckBox-Down")
			cb:SetHighlightTexture("Interface\\Buttons\\UI-CheckBox-Highlight", "ADD")
			cb:SetCheckedTexture("Interface\\Buttons\\UI-CheckBox-Check")
		end
		cb:SetSize(26, 26)
		cb:SetPoint("TOPLEFT", p, "TOPLEFT", 16, y)
		cb.key = c[1]
		local label = W.Text(p, "GameFontHighlight", "LEFT")
		label:SetPoint("LEFT", cb, "RIGHT", 4, 1)
		label:SetText(c[2])
		local hint = W.Text(p, "GameFontDisableSmall", "LEFT")
		hint:SetPoint("TOPLEFT", label, "BOTTOMLEFT", 0, -2)
		hint:SetWidth(520)
		hint:SetText(c[3])
		cb:SetScript("OnClick", WG.Guard("settings", function(self)
			O.Set(self.key, self:GetChecked())
			W.Sound(self:GetChecked() and "IG_MAINMENU_OPTION_CHECKBOX_ON" or "IG_MAINMENU_OPTION_CHECKBOX_OFF")
		end))
		cb:SetScript("OnShow", function(self) self:SetChecked(O.Get(self.key)) end)
		cb:SetChecked(O.Get(c[1]))
		p.checks[c[1]] = cb
		y = y - 38
	end
	p.scaleText = W.Text(p, "GameFontHighlight", "LEFT")
	p.scaleText:SetPoint("TOPLEFT", p, "TOPLEFT", 20, y - 6)
	p.scaleText:SetText(string.format("Window scale: %d%%", (WG.UI().scale or 1) * 100))
	local minus = W.Button(p, "-", 26, 22)
	minus:SetPoint("LEFT", p.scaleText, "LEFT", 150, 0)
	minus:SetScript("OnClick", function() O.SetScale((WG.UI().scale or 1) - 0.05) end)
	local plus = W.Button(p, "+", 26, 22)
	plus:SetPoint("LEFT", minus, "RIGHT", 4, 0)
	plus:SetScript("OnClick", function() O.SetScale((WG.UI().scale or 1) + 0.05) end)
	p.minus, p.plus = minus, plus
	local reset = W.Button(p, "Reset window positions", 180, 22)
	reset:SetPoint("TOPLEFT", p, "TOPLEFT", 16, y - 38)
	reset:SetScript("OnClick", function()
		O.SetScale(1)
		if WG.QuestLog then WG.QuestLog:ResetPosition() end
		WG:Print("Windows back in their default places.")
	end)
	p.reset = reset
	local track = W.Button(p, "Kit check: what to track...", 190, 22)
	track:SetPoint("TOPLEFT", reset, "BOTTOMLEFT", 0, -6)
	track:SetScript("OnClick", function() if WG.KitCheck then WG.KitCheck.Picker() end end)
	p.track = track
	local bug = W.Button(p, "Report a bug...", 140, 22)
	bug:SetPoint("LEFT", reset, "RIGHT", 10, 0)
	bug:SetScript("OnClick", function() if WG.Bug then WG.Bug.Open() end end)
	p.bug = bug
	local keys = W.Text(p, "GameFontHighlightSmall", "LEFT")
	keys:SetPoint("TOPLEFT", track, "BOTTOMLEFT", 0, -14)
	keys:SetWidth(560)
	if keys.SetWordWrap then keys:SetWordWrap(true) end
	keys:SetText("Keys: Options > Keybindings > AddOns > Goblin Ledger. Chat: /gl (the ledger), /gl wagers, "
		.. "/gl panel (the auction house panel), /gl debug (a report for the toolkit), /gl bug (report a problem), /gl help.")
	self:Register()
	return p
end

-- Into the game's settings: the Settings API (current clients), else the old Interface Options.
function O:Register()
	local p = self.panel
	if self.registered or not p then return end
	if Settings and Settings.RegisterCanvasLayoutCategory and Settings.RegisterAddOnCategory then
		local ok, cat = pcall(Settings.RegisterCanvasLayoutCategory, p, p.name)
		if ok and cat then
			pcall(Settings.RegisterAddOnCategory, cat)
			self.category = cat
			self.registered = "Settings"
		end
	end
	if not self.registered and InterfaceOptions_AddCategory then
		if pcall(InterfaceOptions_AddCategory, p) then self.registered = "InterfaceOptions" end
	end
	if not self.registered then
		-- no settings window in this client: the page becomes a small window of its own
		W.Backdrop(p)
		p:SetSize(600, 420)
		p:SetPoint("CENTER")
		p:SetFrameStrata("DIALOG")
		p:EnableMouse(true)
		p:SetMovable(true)
		p:RegisterForDrag("LeftButton")
		p:SetScript("OnDragStart", p.StartMoving)
		p:SetScript("OnDragStop", p.StopMovingOrSizing)
		local close = W.Frame("Button", nil, p, "UIPanelCloseButton")
		close:SetPoint("TOPRIGHT", p, "TOPRIGHT", -2, -2)
		close:SetScript("OnClick", function() p:Hide() end)
		W.CloseOnEscape("GoblinLedgerOptions")
		self.registered = "window"
	end
end

function O:Open()
	local p = self:Build()
	if self.registered == "Settings" and Settings.OpenToCategory and self.category then
		local id = self.category.GetID and self.category:GetID() or self.category.ID
		if pcall(Settings.OpenToCategory, id) then return end
	end
	if self.registered == "InterfaceOptions" and InterfaceOptionsFrame_OpenToCategory then
		pcall(InterfaceOptionsFrame_OpenToCategory, p)
		pcall(InterfaceOptionsFrame_OpenToCategory, p)  -- the old frame needs two calls the first time
		return
	end
	p:Show()
end

-------------------------------------------------------------------------------- /gl debug
local REPORT_CAP, LINE_CAP, PAGE_CAP = 420, 220, 45

function WG:WriteReport()
	local lines = {}
	local function add(s)
		if #lines >= REPORT_CAP then return end
		s = tostring(s or "")
		if #s > LINE_CAP then s = s:sub(1, LINE_CAP - 3) .. "..." end
		table.insert(lines, s)
	end
	local function keys(t)
		local out = {}
		for k in pairs(t or {}) do table.insert(out, tostring(k)) end
		table.sort(out)
		return table.concat(out, ", ")
	end
	local d = WG.Data()
	local v, build, _, toc = nil, nil, nil, nil
	if GetBuildInfo then v, build, _, toc = GetBuildInfo() end
	add(string.format("Goblin Ledger %s on client %s (build %s, interface %s)", WG.version, tostring(v), tostring(build), tostring(toc)))
	add("templates used: " .. keys(W.used))
	add("templates missing: " .. keys(W.missing))
	add("settings: " .. tostring(O.registered or "not built"))
	local ahName
	if WG.AHPanel then ahName = select(2, WG.AHPanel.AuctionFrame()) end
	add(string.format("auction house frame: %s; AuctionHouseFrame %s, AuctionFrame %s", tostring(ahName or "closed"),
		tostring(_G.AuctionHouseFrame ~= nil), tostring(_G.AuctionFrame ~= nil)))
	add("auctionator API: " .. tostring(WG.Auctionator() ~= nil))
	local sheet = WG.Char and WG.Char() and WG.Char().sheetApi
	if type(sheet) == "table" then
		add(string.format("character sheet: gear %s, talents %s, currency %s", tostring(sheet.gear),
			tostring(sheet.talents), tostring(sheet.currency)))
		add(string.format("legacy %s, achievements %s, explored zones %s", tostring(sheet.legacy), tostring(sheet.ach),
			tostring(sheet.explored)))
	end
	-- what the newer chat lines would say now, so they can be checked without the game
	if WG.Trainer then
		local c = WG.Char and WG.Char()
		local n = 0
		for _ in pairs((c and type(c.trainers) == "table" and c.trainers) or {}) do n = n + 1 end
		add("trainers read: " .. n)
		for _, l in ipairs(WG.Trainer.ChatLines()) do add("  " .. W.Plain(l)) end
	end
	if WG.Pace then for _, l in ipairs(WG.Pace.ChatLines()) do add("xp: " .. W.Plain(l)) end end
	if WG.Town then
		add(string.format("town: resting %s; %s", tostring(WG.Town.resting), W.Plain(WG.Town.ChatLines()[1])))
	end
	if WG.Rewards and WG.Rewards.last then
		add(string.format("last reward pick (%s): %s", date("%H:%M", WG.Rewards.last.at or 0), W.Plain(tostring(WG.Rewards.last.line))))
	end
	add(string.format("tooltip hook: %s; compartment: %s", tostring(WG.tooltipHook), tostring(_G.AddonCompartmentFrame ~= nil)))
	local mb = WG.MinimapButton and WG.MinimapButton.button
	add(string.format("minimap: shape %s, angle %s, button %s", tostring((GetMinimapShape and GetMinimapShape()) or "ROUND"),
		tostring(WG.UI().minimap.angle), tostring(mb and mb:IsShown())))
	if UIParent then
		add(string.format("screen %.0fx%.0f, UI scale %.2f, our scale %.2f", UIParent:GetWidth() or 0, UIParent:GetHeight() or 0,
			UIParent:GetEffectiveScale() or 0, WG.UI().scale or 1))
	end
	add(string.format("data: generated %s, as of %s (%s), source %s", d.generated and d.generated > 0 and date("%Y-%m-%d %H:%M", d.generated) or "never",
		d.dataAsOf and d.dataAsOf > 0 and date("%Y-%m-%d %H:%M", d.dataAsOf) or "never", WG.AgeText(d.dataAsOf), tostring(d.src)))
	if WG.dataError then add("data error: " .. tostring(WG.dataError)) end
	add(string.format("data schema %s (this addon reads %d)", tostring(d.schema), WG.DATA_SCHEMA))
	if WG.dataDropped and #WG.dataDropped > 0 then
		add("data fields dropped (wrong kind): " .. table.concat(WG.dataDropped, ", "))
	end
	local f = WG.QuestLog and WG.QuestLog.frame
	if f then
		local point, _, rel, x, y = f:GetPoint(1)
		add(string.format("ledger: shown %s, tab %s, %dx%d at %s/%s %s,%s", tostring(f:IsShown()), tostring(WG.QuestLog.tab),
			f:GetWidth() or 0, f:GetHeight() or 0, tostring(point), tostring(rel), tostring(x), tostring(y)))
	else
		add("ledger: not opened yet this session")
	end
	local panel = WG.AHPanel and WG.AHPanel.frame
	add(string.format("auction house panel: %s, side %s", panel and tostring(panel:IsShown()) or "not built", tostring(panel and panel.side)))
	add("== login summary")
	for _, l in ipairs(WG.SummaryLines()) do add(W.Plain(l)) end
	for _, tab in ipairs(WG.QuestLog.TABS) do
		local ok, rows = pcall(WG.QuestLog.Lines, WG.QuestLog, tab)
		local meta = {}
		pcall(function() meta = WG.QuestLog:Meta(tab) end)
		add("== " .. tab .. ": " .. W.Plain(meta.strip or ""))
		if ok then
			for i, r in ipairs(rows) do
				if i > PAGE_CAP then add("... " .. (#rows - PAGE_CAP) .. " more"); break end
				add(W.RowPlain(r))
			end
		else
			add("error: " .. tostring(rows))
		end
	end
	add("== auction house panel")
	local ok, rows = pcall(WG.AHPanel.Rows)
	if ok then for i, r in ipairs(rows) do if i <= PAGE_CAP then add(W.RowPlain(r)) end end else add("error: " .. tostring(rows)) end
	add("== errors")
	for _, e in ipairs(WG.errors or {}) do add(date("%H:%M:%S", e.t or 0) .. " " .. tostring(e.where) .. ": " .. tostring(e.err)) end
	WowGoldDB.uiReport = { at = time(), version = WG.version, lines = lines }
	return lines
end

-- Chat: one page, plain (for a quick look; the report has everything).
function WG:Dump(tab)
	local QL = WG.QuestLog
	tab = tab or QL.tab
	local ok, rows = pcall(QL.Lines, QL, tab)
	if not ok then WG:Print("error: " .. tostring(rows)) return end
	WG:Print(string.format("%s (%d lines):", tab, #rows))
	for i, r in ipairs(rows) do
		if i > 25 then WG:Print("... and " .. (#rows - 25) .. " more"); break end
		if DEFAULT_CHAT_FRAME then DEFAULT_CHAT_FRAME:AddMessage("  " .. W.RowPlain(r)) end
	end
end
