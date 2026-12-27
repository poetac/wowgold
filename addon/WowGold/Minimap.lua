-- Goblin Ledger: the coin by the minimap (drag it around the edge), the entry in the game's addon compartment
-- (the button that lists addons by the minimap), and the key bindings (Key Bindings > AddOns > Goblin Ledger).
-- Click: open or close the ledger. Right-click: settings. The tooltip is a one-glance summary of the day.

local ADDON, ns = ...
local WG = ns.WG
local W = WG.W
local coins = W.Coins

local MB = {}
WG.MinimapButton = MB
local NAME = "GoblinLedgerMinimapButton"

-- Which quarters of the minimap are round, per shape (the minimap-button convention addons share).
local SHAPES = {
	["ROUND"] = { true, true, true, true }, ["SQUARE"] = { false, false, false, false },
	["CORNER-TOPLEFT"] = { false, false, false, true }, ["CORNER-TOPRIGHT"] = { false, false, true, false },
	["CORNER-BOTTOMLEFT"] = { false, true, false, false }, ["CORNER-BOTTOMRIGHT"] = { true, false, false, false },
	["SIDE-LEFT"] = { false, true, false, true }, ["SIDE-RIGHT"] = { true, false, true, false },
	["SIDE-TOP"] = { false, false, true, true }, ["SIDE-BOTTOM"] = { true, true, false, false },
	["TRICORNER-TOPLEFT"] = { false, true, true, true }, ["TRICORNER-TOPRIGHT"] = { true, false, true, true },
	["TRICORNER-BOTTOMLEFT"] = { true, true, false, true }, ["TRICORNER-BOTTOMRIGHT"] = { true, true, true, false },
}

-------------------------------------------------------------------------------- the day at a glance (shared tooltip)
function WG.SummaryTooltip(tip, hints)
	if not tip then return end
	local d = WG.Data()
	local p = d.plan or {}
	tip:SetText("Goblin Ledger", 0.79, 0.64, 0.15)
	local head = WG.Headline()
	if head ~= "" then
		tip:AddLine(head .. ((p.minutes and p.minutes > 0) and string.format(" (~%d min)", p.minutes) or ""), 1, 1, 1, true)
	end
	local g = WG.GoalInfo()
	if g then
		tip:AddDoubleLine(g.short or "Goal", string.format("%s / %s (%s)", coins(g.have), coins(g.need), W.Pct(g.pr)),
			1, 0.82, 0, 1, 1, 1)
	end
	local QL = WG.QuestLog
	local lv = not g and QL and QL.Leveling and QL.Leveling()
	if lv then
		local right = string.format("%d / %d", lv.level, lv.target)
		if lv.togo > 0 and lv.eta and lv.pace and lv.etaLabel then right = right .. " by ~" .. lv.etaLabel
		elseif lv.togo > 0 and lv.byLabel then right = right .. " by " .. lv.byLabel end
		tip:AddDoubleLine("Level", right, 1, 0.82, 0, 1, 1, 1)
		local gd = QL.Gold and QL.Gold()
		if gd and gd.week then tip:AddDoubleLine("Gold this week", coins(gd.week, true), 1, 0.82, 0, 1, 1, 1) end
	end
	local c = WG.ChestInfo()
	if c and c.paused then
		tip:AddDoubleLine("War Chest", "opens after " .. ((c.paused.s and c.paused.s ~= "") and c.paused.s or "your goal"), 1, 0.82, 0, 1, 1, 1)
	elseif c then
		tip:AddDoubleLine("War Chest", WG.ChestFree(c), 1, 0.82, 0, 1, 1, 1)
	end
	if c and c.unplaced and not c.paused then   -- while the War Chest waits, wagers are not his to think about
		-- bought on a card's tip without Place: plain purchases, not counted in the chest or the cap on one wager
		tip:AddDoubleLine("Bought without Place", string.format("%d buy%s, %s", c.unplaced.n, c.unplaced.n == 1 and "" or "s",
			coins(c.unplaced.c or 0, true)), 1, 0.82, 0, 0.7, 0.7, 0.7)
	end
	if WG.Clock then WG.Clock.Tooltip(tip) end   -- buy, sell or neutral time (Clock.lua)
	local todo = WG.TodoCounts()
	local parts = {}
	if todo.wagers > 0 then table.insert(parts, todo.wagers .. " wager" .. (todo.wagers == 1 and "" or "s") .. " to decide") end
	if todo.scout > 0 then table.insert(parts, todo.scout .. " scout finding" .. (todo.scout == 1 and "" or "s")) end
	if todo.flips > 0 then table.insert(parts, todo.flips .. " flip" .. (todo.flips == 1 and "" or "s")) end
	if #parts > 0 then tip:AddLine(table.concat(parts, ", "), 1, 0.82, 0, true) end
	if WG.DataStale() then
		tip:AddDoubleLine("Data", WG.AgeText(d.dataAsOf) .. ": is the Mac sync running?", 0.6, 0.6, 0.6, 1, 0.6, 0.25)
	else
		tip:AddDoubleLine("Data", WG.AgeText(d.dataAsOf), 0.6, 0.6, 0.6, 0.6, 0.6, 0.6)
	end
	if hints ~= false then
		tip:AddLine(" ")
		tip:AddLine("Click: open the ledger", 0.25, 0.85, 0.25)
		tip:AddLine("Right-click: settings", 0.25, 0.85, 0.25)
		if hints == "drag" then tip:AddLine("Drag: move this button", 0.25, 0.85, 0.25) end
	end
end

-------------------------------------------------------------------------------- the minimap button
local function minimapSize()
	local w = Minimap and Minimap.GetWidth and Minimap:GetWidth() or 140
	local h = Minimap and Minimap.GetHeight and Minimap:GetHeight() or 140
	if not w or w <= 0 then w = 140 end
	if not h or h <= 0 then h = 140 end
	return w, h
end

function MB.Offset(angle)
	local rad = math.rad(angle or 205)
	local x, y = math.cos(rad), math.sin(rad)
	local q = 1
	if x < 0 then q = q + 1 end
	if y > 0 then q = q + 2 end
	local shape = (GetMinimapShape and GetMinimapShape()) or "ROUND"
	local quads = SHAPES[shape] or SHAPES.ROUND
	local w, h = minimapSize()
	w, h = w / 2 + 5, h / 2 + 5
	if quads[q] then
		return x * w, y * h
	end
	local dw, dh = math.sqrt(2 * w * w) - 10, math.sqrt(2 * h * h) - 10
	return math.max(-w, math.min(x * dw, w)), math.max(-h, math.min(y * dh, h))
end

function MB:Position()
	local b = self.button
	if not b then return end
	local ui = WG.UI()
	local x, y = MB.Offset(ui.minimap.angle)
	b:ClearAllPoints()
	b:SetPoint("CENTER", Minimap, "CENTER", x, y)
end

-- Follow the cursor round the edge while dragging (OnUpdate only runs during a drag; an error stops the drag
-- instead of firing every frame).
local dragUpdate
local function dragStep(self)
	local mx, my = Minimap:GetCenter()
	local px, py = GetCursorPosition()
	local scale = Minimap:GetEffectiveScale() or 1
	if not (mx and px) then return end
	px, py = px / scale, py / scale
	local angle = math.deg(math.atan2(py - my, px - mx)) % 360
	WG.UI().minimap.angle = math.floor(angle * 10 + 0.5) / 10
	MB:Position()
end
dragUpdate = function(self)
	local ok, err = pcall(dragStep, self)
	if not ok then
		self:SetScript("OnUpdate", nil)
		self.dragging = false
		WG:ReportError("minimap drag", err)
	end
end

function MB:Create()
	if self.button or not Minimap then return self.button end
	local b = CreateFrame("Button", NAME, Minimap)
	self.button = b
	b:SetSize(31, 31)
	b:SetFrameStrata("MEDIUM")
	if b.SetFixedFrameStrata then b:SetFixedFrameStrata(true) end
	b:SetFrameLevel(8)
	if b.SetFixedFrameLevel then b:SetFixedFrameLevel(true) end
	b:RegisterForClicks("LeftButtonUp", "RightButtonUp")
	b:RegisterForDrag("LeftButton")
	b:SetHighlightTexture("Interface\\Minimap\\UI-Minimap-ZoomButton-Highlight")
	local overlay = b:CreateTexture(nil, "OVERLAY")
	overlay:SetSize(50, 50)
	overlay:SetTexture("Interface\\Minimap\\MiniMap-TrackingBorder")
	overlay:SetPoint("TOPLEFT", b, "TOPLEFT", 0, 0)
	local bg = b:CreateTexture(nil, "BACKGROUND")
	bg:SetSize(24, 24)
	bg:SetTexture("Interface\\Minimap\\UI-Minimap-Background")
	bg:SetPoint("CENTER", b, "CENTER", 0, 1)
	local icon = b:CreateTexture(nil, "ARTWORK")
	icon:SetSize(18, 18)
	icon:SetTexture(W.COIN_ICON)
	icon:SetTexCoord(0.05, 0.95, 0.05, 0.95)
	icon:SetPoint("CENTER", b, "CENTER", 0, 1)
	b.icon = icon
	b:SetScript("OnClick", WG.Guard("minimap", function(_, button)
		if button == "RightButton" then
			if WG.Options then WG.Options:Open() end
		elseif WG.QuestLog then
			WG.QuestLog:Toggle()
		end
	end))
	b:SetScript("OnMouseDown", function() icon:SetTexCoord(0, 1, 0, 1) end)
	b:SetScript("OnMouseUp", function() icon:SetTexCoord(0.05, 0.95, 0.05, 0.95) end)
	b:SetScript("OnDragStart", function(self)
		if GameTooltip then GameTooltip:Hide() end
		self.dragging = true
		self:SetScript("OnUpdate", dragUpdate)
	end)
	b:SetScript("OnDragStop", function(self)
		self.dragging = false
		self:SetScript("OnUpdate", nil)
		icon:SetTexCoord(0.05, 0.95, 0.05, 0.95)
	end)
	b:SetScript("OnEnter", function(self)
		if self.dragging or not GameTooltip then return end
		GameTooltip:SetOwner(self, "ANCHOR_LEFT")
		pcall(WG.SummaryTooltip, GameTooltip, "drag")
		GameTooltip:Show()
	end)
	b:SetScript("OnLeave", function() if GameTooltip then GameTooltip:Hide() end end)
	self:Position()
	self:Update()
	return b
end

function MB:Update()
	if not self.button then return end
	if WG.UI().minimap.hide then self.button:Hide() else self.button:Show(); self:Position() end
end

-------------------------------------------------------------------------------- addon compartment, key bindings
-- The TOC names these for the addon compartment (the game calls them with the addon's name first).
GoblinLedger_OnAddonCompartmentClick = WG.Guard("compartment", function(_, button)
	if button == "RightButton" then
		if WG.Options then WG.Options:Open() end
	elseif WG.QuestLog then
		WG.QuestLog:Toggle()
	end
end)

GoblinLedger_OnAddonCompartmentEnter = WG.Guard("compartment", function(_, menuButton)
	if not GameTooltip then return end
	GameTooltip:SetOwner(menuButton or UIParent, "ANCHOR_LEFT")
	pcall(WG.SummaryTooltip, GameTooltip, true)
	GameTooltip:Show()
end)

function GoblinLedger_OnAddonCompartmentLeave()
	if GameTooltip then GameTooltip:Hide() end
end

-- Bindings.xml calls these.
GoblinLedger_Toggle = WG.Guard("binding", function(tab)
	if WG.QuestLog then WG.QuestLog:Toggle(tab) end
end)

GoblinLedger_ToggleAHPanel = WG.Guard("binding", function()
	if WG.AHPanel then
		if WG.atAH then WG.AHPanel:Toggle() else WG:Print("The auction house panel opens with the auction house.") end
	end
end)

BINDING_HEADER_GOBLINLEDGER = "Goblin Ledger"
BINDING_NAME_GOBLINLEDGER_TOGGLE = "Open or close the ledger"
BINDING_NAME_GOBLINLEDGER_WAGERS = "Open the Wagers page"
BINDING_NAME_GOBLINLEDGER_FLIPS = "Open the Flips page"
BINDING_NAME_GOBLINLEDGER_AHPANEL = "Show or hide the auction house panel"
