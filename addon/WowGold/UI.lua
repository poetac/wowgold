-- WowGold UI: the /wg plan window and item tooltips (market value, forecast, your bet target, what you hold).

local ADDON, ns = ...
local WG = ns.WG
local fmt = WG.FormatMoney

-------------------------------------------------------------------------------- tooltips
local function ageText(epoch)
	if not epoch or epoch == 0 then return "no data" end
	local h = (time() - epoch) / 3600
	if h < 1.5 then return "fresh" end
	if h < 48 then return string.format("%dh old", math.floor(h)) end
	return string.format("%dd old", math.floor(h / 24))
end

local function addItemLines(tooltip, itemID)
	if not itemID or not tooltip or not tooltip.AddLine then return end
	local d = WG.Data()
	local p = d.prices and d.prices[itemID]
	local f = d.forecasts and d.forecasts[itemID]
	local t = d.targets and d.targets[itemID]
	local inv = d.inventory and d.inventory[itemID]
	if not (p or f or t or inv) then return end
	tooltip:AddLine(" ")
	if p then
		local chg = p.c and string.format(" (%+.0f%% 24h)", p.c / 10) or ""
		tooltip:AddDoubleLine("|cffc9a227WowGold|r market", fmt(p.m) .. chg, 1, 1, 1, 1, 1, 1)
		if p.lo and p.hi then
			tooltip:AddDoubleLine("  7-day range", fmt(p.lo) .. " - " .. fmt(p.hi), 0.8, 0.8, 0.8, 0.8, 0.8, 0.8)
		end
		if p.s then
			tooltip:AddDoubleLine("  sells per day", string.format("~%d", p.s), 0.8, 0.8, 0.8, 0.8, 0.8, 0.8)
		end
	end
	if f and f.b then
		tooltip:AddDoubleLine("  forecast", fmt(f.b) .. " by " .. date("%b %d", f.d), 0.6, 0.9, 1, 0.6, 0.9, 1)
	end
	if t and t.t then
		local when = (t.d and t.d > 0) and (" by " .. date("%b %d", t.d)) or ""
		tooltip:AddDoubleLine("  your target", fmt(t.t) .. when, 1, 0.85, 0.2, 1, 0.85, 0.2)
	end
	if inv and inv.total then
		tooltip:AddDoubleLine("  you hold", tostring(inv.total), 0.7, 1, 0.7, 0.7, 1, 0.7)
	end
	tooltip:AddDoubleLine(" ", "data " .. ageText(d.dataAsOf), 0.5, 0.5, 0.5, 0.5, 0.5, 0.5)
end

local function onItemTooltip(tooltip, data)
	local itemID = data and (data.id or data.itemID)
	if not itemID and tooltip and tooltip.GetItem then
		local _, link = tooltip:GetItem()
		itemID = link and tonumber(link:match("item:(%d+)"))
	end
	pcall(addItemLines, tooltip, itemID)
end

if TooltipDataProcessor and TooltipDataProcessor.AddTooltipPostCall and Enum and Enum.TooltipDataType then
	TooltipDataProcessor.AddTooltipPostCall(Enum.TooltipDataType.Item, onItemTooltip)
elseif GameTooltip and GameTooltip.HookScript then
	GameTooltip:HookScript("OnTooltipSetItem", function(self) onItemTooltip(self, nil) end)
	if ItemRefTooltip then ItemRefTooltip:HookScript("OnTooltipSetItem", function(self) onItemTooltip(self, nil) end) end
end

-------------------------------------------------------------------------------- AH search helper
local function searchAH(name)
	if not name then return false end
	local f = _G.AuctionHouseFrame
	if f and f:IsShown() and f.SearchBar and f.SearchBar.SearchBox then
		local ok = pcall(function()
			f.SearchBar.SearchBox:SetText(name)
			if f.SearchBar.StartSearch then f.SearchBar:StartSearch() end
		end)
		return ok
	end
	return false
end

-------------------------------------------------------------------------------- plan window
local win
local rows = {}
local ROW_H, WIDTH, MAXROWS = 16, 460, 34

local function makeWindow()
	win = CreateFrame("Frame", "WowGoldPlanFrame", UIParent, BackdropTemplateMixin and "BackdropTemplate" or nil)
	win:SetSize(WIDTH, 80 + ROW_H * MAXROWS)
	win:SetPoint("CENTER", UIParent, "CENTER", 260, 40)
	win:SetMovable(true)
	win:EnableMouse(true)
	win:RegisterForDrag("LeftButton")
	win:SetScript("OnDragStart", win.StartMoving)
	win:SetScript("OnDragStop", win.StopMovingOrSizing)
	win:SetFrameStrata("DIALOG")
	if win.SetBackdrop then
		win:SetBackdrop({ bgFile = "Interface\\Tooltips\\UI-Tooltip-Background", edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border",
			tile = true, tileSize = 16, edgeSize = 14, insets = { left = 3, right = 3, top = 3, bottom = 3 } })
		win:SetBackdropColor(0.05, 0.05, 0.07, 0.94)
	end
	win.title = win:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
	win.title:SetPoint("TOPLEFT", 12, -10)
	win.title:SetText("WowGold plan")
	win.sub = win:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
	win.sub:SetPoint("TOPLEFT", 12, -30)
	win.sub:SetWidth(WIDTH - 24)
	win.sub:SetJustifyH("LEFT")
	local close = CreateFrame("Button", nil, win, "UIPanelCloseButton")
	close:SetPoint("TOPRIGHT", -2, -2)
	for i = 1, MAXROWS do
		local b = CreateFrame("Button", nil, win)
		b:SetSize(WIDTH - 24, ROW_H)
		b:SetPoint("TOPLEFT", 12, -50 - (i - 1) * ROW_H)
		b.text = b:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
		b.text:SetAllPoints()
		b.text:SetJustifyH("LEFT")
		b:SetHighlightTexture("Interface\\QuestFrame\\UI-QuestTitleHighlight", "ADD")
		b:SetScript("OnClick", function(self)
			if self.searchName and not searchAH(self.searchName) and self.detail then WG:Print(self.detail) end
		end)
		b:SetScript("OnEnter", function(self)
			if self.detail and GameTooltip then
				GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
				GameTooltip:AddLine(self.detail, 1, 1, 1, true)
				if self.searchName then GameTooltip:AddLine("Click with the auction house open to search it.", 0.6, 0.9, 1, true) end
				GameTooltip:Show()
			end
		end)
		b:SetScript("OnLeave", function() if GameTooltip then GameTooltip:Hide() end end)
		rows[i] = b
	end
	win:Hide()
end

local function fill()
	local d = WG.Data()
	local p = d.plan or {}
	win.sub:SetText(string.format("%s  (~%d min)  ·  data %s", p.headline or "", p.minutes or 0, ageText(d.dataAsOf)))
	local lines = {}
	local function header(t) table.insert(lines, { text = "|cffc9a227" .. t .. "|r" }) end
	local function add(text, name, detail) table.insert(lines, { text = text, name = name, detail = detail }) end
	if p.alerts and #p.alerts > 0 then
		header("Alerts")
		for _, a in ipairs(p.alerts) do add("|cffff7f50!|r " .. a, nil, a) end
	end
	if p.sell and #p.sell > 0 then
		header("Sell")
		for _, s in ipairs(p.sell) do add(string.format("%s x%d @ %s", s.n, s.q, fmt(s.p)), s.n, s.w) end
	end
	if p.buy and #p.buy > 0 then
		header("Buy (play money)")
		for _, b in ipairs(p.buy) do add(string.format("%s x%d at %s or less -> %s", b.n, b.q, fmt(b.p), fmt(b.t)), b.n, b.w) end
	end
	if p.hold and #p.hold > 0 then
		header("Hold")
		for _, h in ipairs(p.hold) do add(string.format("%s x%d", h.n, h.q), nil, h.w) end
	end
	if p.wild and #p.wild > 0 then
		header("Wild bets (small)")
		for _, w in ipairs(p.wild) do add(string.format("%s x%d at %s or less -> %s", w.n, w.q or 0, fmt(w.p), fmt(w.t)), w.n, w.w) end
	end
	if #lines == 0 then add("Nothing to do right now. Check back after the next sync.") end
	for i, r in ipairs(rows) do
		local l = lines[i]
		if l then
			r.text:SetText(l.text)
			r.searchName, r.detail = l.name, l.detail
			r:Show()
		else
			r:Hide()
		end
	end
end

function WG:TogglePlan()
	if not win then makeWindow() end
	if win:IsShown() then win:Hide() else fill(); win:Show() end
end

function WG:OnAuctionHouse(open)
	if open and WowGoldDB and WowGoldDB.showPlanAtAH ~= false then
		if not win then makeWindow() end
		fill()
		win:Show()
	elseif win and not open then
		win:Hide()
	end
end

function WG:OnLogin()
	local d = WG.Data()
	local p = d.plan or {}
	if p.headline and p.headline ~= "" then
		WG:Print(string.format("%s. Type /wg for the plan (data %s).", p.headline, ageText(d.dataAsOf)))
	end
end

SLASH_WOWGOLD1 = "/wg"
SLASH_WOWGOLD2 = "/wowgold"
SlashCmdList["WOWGOLD"] = function(msg)
	msg = (msg or ""):lower()
	if msg == "debug" then
		WG.debug = not WG.debug
		WG:Print("debug " .. (WG.debug and "on" or "off"))
	elseif msg == "ah" then
		WowGoldDB.showPlanAtAH = not (WowGoldDB.showPlanAtAH ~= false)
		WG:Print("show plan at the auction house: " .. tostring(WowGoldDB.showPlanAtAH ~= false))
	elseif msg == "scan" then
		WG:ScanBags(); WG:ScanProfessions()
		WG:Print("scanned bags and professions; /reload to save now")
	else
		WG:TogglePlan()
	end
end
