-- Goblin Ledger: shared widgets for the ledger window, the auction house panel and the settings page.
-- Native Blizzard templates when the client has them (asked with C_XMLUtil.GetTemplateInfo, so a missing template
-- never errors), plain frames otherwise; coin and item helpers; and a scrolling list that only builds the rows it
-- can show. Nothing here touches the game: it draws text and remembers where you put the windows.

local ADDON, ns = ...
local WG = ns.WG
local W = {}
WG.W = W

W.used = {}          -- template -> true when a frame was built with it (for /gl debug)
W.missing = {}       -- template -> true when the client didn't have it

-------------------------------------------------------------------------------- templates
local known = {}
function W.HasTemplate(name)
	if known[name] ~= nil then return known[name] end
	local has = true
	if C_XMLUtil and C_XMLUtil.GetTemplateInfo then
		local ok, info = pcall(C_XMLUtil.GetTemplateInfo, name)
		has = (ok and info ~= nil) and true or false
	end
	known[name] = has
	if not has then W.missing[name] = true end
	return has
end

-- CreateFrame with the first of the templates the client has; returns the frame and the template used (nil = plain).
function W.Frame(kind, name, parent, ...)
	for i = 1, select("#", ...) do
		local t = select(i, ...)
		if t and W.HasTemplate(t) then
			local ok, f = pcall(CreateFrame, kind, name, parent, t)
			if ok and f then
				W.used[t] = true
				return f, t
			end
			W.missing[t] = true
		end
	end
	return CreateFrame(kind, name, parent), nil
end

function W.Sound(key)
	if PlaySound and SOUNDKIT and SOUNDKIT[key] then pcall(PlaySound, SOUNDKIT[key]) end
end

-------------------------------------------------------------------------------- colours and text
-- The ledger's pages are parchment (it reads well in game): text on them is in dark inks, each at least 4.5:1 against
-- the page (ink 12:1, grey 6.1:1, gold 5.4:1, green 4.8:1, red 5.7:1, orange 5.4:1, blue 6.3:1, amber 4.6:1).
W.PARCHMENT = { 0.93, 0.85, 0.66 }
W.INK, W.INK2, W.INK_GOLD = { 0.17, 0.10, 0.04 }, { 0.35, 0.29, 0.23 }, { 0.48, 0.29, 0.07 }
W.GOLD, W.GRAY, W.GREEN, W.RED, W.ORANGE, W.BLUE, W.YELLOW, W.AMBER =
	"7a4a12", "5a4a3a", "1f6a1f", "a01818", "8a4000", "1a4a8a", "7a4a12", "7a5a00"
-- On the dark parts (the window's header, the toast, tooltips): the game's own light colours.
W.LIGHT = { GRAY = "a8a8a8", YELLOW = "ffd200", GREEN = "40d040", WHITE = "ffffff" }

function W.Color(hex, s)
	if s == nil or s == "" then return s or "" end
	return "|cff" .. hex .. s .. "|r"
end

-- What a line looks like without colours and icons ("12[gold] 5[silver]" -> "12g 5s"): /gl debug and the tests.
function W.Plain(s)
	if type(s) ~= "string" then return s end
	s = s:gsub("|T[^|]*GoldIcon[^|]*|t", "g"):gsub("|T[^|]*SilverIcon[^|]*|t", "s"):gsub("|T[^|]*CopperIcon[^|]*|t", "c")
	s = s:gsub("|T.-|t", ""):gsub("|A.-|a", ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|n", " ")
	s = s:gsub("|H.-|h(.-)|h", "%1")
	return s
end

-------------------------------------------------------------------------------- money
local COIN = { g = "Interface\\MoneyFrame\\UI-GoldIcon", s = "Interface\\MoneyFrame\\UI-SilverIcon",
	c = "Interface\\MoneyFrame\\UI-CopperIcon" }
local function coin(n, k) return n .. "|T" .. COIN[k] .. ":0:0:2:0|t" end

-- Copper as coins, game style and like the dashboard: the two biggest parts, zero parts dropped (14g 5s, 5s 20c,
-- 7c). Zero is "—" and never signed; unknown is "-". `exact` keeps every part that isn't zero (1g 48s 46c): for an
-- amount you check against the game to the copper, like the Amount Paid on an auction mail.
function W.Coins(c, signed, exact)
	if c == nil then return "-" end
	c = tonumber(c) or 0
	if math.floor(math.abs(c) + 0.5) == 0 then return WG.ZERO end
	local sign = ""
	if c < 0 then sign, c = "-", -c elseif signed and c > 0 then sign = "+" end
	c = math.floor(c + 0.5)
	local g, s, cc = math.floor(c / 10000), math.floor((c % 10000) / 100), c % 100
	local out
	if exact then
		local parts = {}
		if g > 0 then table.insert(parts, coin(g, "g")) end
		if s > 0 then table.insert(parts, coin(s, "s")) end
		if cc > 0 then table.insert(parts, coin(cc, "c")) end
		out = table.concat(parts, " ")
	elseif g > 0 then
		out = coin(g, "g") .. (s > 0 and (" " .. coin(s, "s")) or "")
	elseif s > 0 then
		out = coin(s, "s") .. (cc > 0 and (" " .. coin(cc, "c")) or "")
	else
		out = coin(cc, "c")
	end
	return sign .. out
end

-- Signed coins in green (gain) or red (loss); a grey "—" for zero.
function W.Gain(c)
	if c == nil then return "-" end
	local r = math.floor(c + 0.5)
	if r > 0 then return W.Color(W.GREEN, W.Coins(r, true)) end
	if r < 0 then return W.Color(W.RED, W.Coins(r)) end
	return W.Color(W.GRAY, WG.ZERO)
end

function W.Pct(x)
	if not x then return "?" end
	return string.format("%d%%", math.floor(x * 100 + 0.5))
end

-- "Dec 8". A deadline day comes as 12:00 UTC (see site.py; older data files sent 00:00 UTC), so it's read in UTC:
-- the same day everywhere, not the evening before in Phoenix.
function W.When(epoch)
	if not epoch or epoch <= 0 then return "" end
	local f = (epoch % 86400 == 43200 or epoch % 86400 == 0) and "!" or ""
	return date(f .. "%b ", epoch) .. tostring(tonumber(date(f .. "%d", epoch)))
end

-------------------------------------------------------------------------------- items
-- Item quality colours, darkened to read on the parchment (poor, common, uncommon, rare, epic, legendary, artifact,
-- heirloom).
local QUALITY = { [0] = "5a4a3a", [1] = "2b1a0a", [2] = "1f6a1f", [3] = "1a4a8a", [4] = "5a1f8a", [5] = "8a4000",
	[6] = "6a5a2a", [7] = "0a5a7a" }
W.QUESTION = "Interface\\Icons\\INV_Misc_QuestionMark"
W.COIN_ICON = "Interface\\Icons\\INV_Misc_Coin_01"
W.ALERT_ICON = "Interface\\DialogFrame\\UI-Dialog-Icon-AlertNew"

function W.ItemIcon(id)
	if not id then return nil end
	local f = (C_Item and C_Item.GetItemIconByID) or GetItemIcon
	if f then
		local ok, icon = pcall(f, id)
		if ok and icon then return icon end
	end
	local instant = (C_Item and C_Item.GetItemInfoInstant) or GetItemInfoInstant
	if instant then
		local ok, _, _, _, _, icon = pcall(instant, id)
		if ok and icon then return icon end
	end
	return W.QUESTION
end

-- The client's name and quality for an item (it may still be fetching it from the server), else the fallback.
function W.ItemName(id, fallback)
	local info = id and WG.ItemInfo and WG.ItemInfo(id)
	if info and info.n then return info.n, info.q end
	local saved = id and WowGoldDB and WowGoldDB.items and WowGoldDB.items[id]
	if saved and saved.n then return saved.n, saved.q end
	return fallback or (id and ("item " .. tostring(id))) or "?", nil
end

-- The name in its quality colour for the parchment ("|cff1f6a1fMageroyal|r"), plus the bare name.
function W.ItemText(id, fallback)
	local name, q = W.ItemName(id, fallback)
	return "|cff" .. (QUALITY[q or 1] or "2b1a0a") .. name .. "|r", name
end

function W.ItemLink(id)
	local f = (C_Item and C_Item.GetItemInfo) or GetItemInfo
	if not (f and id) then return nil end
	local ok, _, link = pcall(f, id)
	if ok and type(link) == "string" then return link end
	return nil
end

-- Shift-click: put the item's link in the chat box (the game's own handler when it has one).
function W.InsertLink(link)
	if not link then return false end
	if HandleModifiedItemClick then
		local ok, done = pcall(HandleModifiedItemClick, link)
		if ok and done then return true end
	end
	local insert = (ChatFrameUtil and ChatFrameUtil.InsertLink) or ChatEdit_InsertLink
	if insert then
		local ok, done = pcall(insert, link)
		return ok and done and true or false
	end
	return false
end

-------------------------------------------------------------------------------- small widgets
function W.Text(parent, font, justify)
	local fs = parent:CreateFontString(nil, "OVERLAY", font or "GameFontHighlight")
	if justify then fs:SetJustifyH(justify) end
	if fs.SetWordWrap then fs:SetWordWrap(false) end
	return fs
end

function W.Button(parent, text, w, h)
	local b, tpl = W.Frame("Button", nil, parent, "UIPanelButtonTemplate")
	if not tpl then
		local fs = b:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
		fs:SetPoint("CENTER")
		if b.SetFontString then b:SetFontString(fs) end
		local bg = b:CreateTexture(nil, "BACKGROUND")
		bg:SetAllPoints()
		bg:SetColorTexture(0.25, 0.04, 0.02, 0.9)
		b:SetHighlightTexture("Interface\\Buttons\\UI-Panel-Button-Highlight", "ADD")
	end
	b:SetSize(w or 60, h or 20)
	b:SetText(text or "")
	return b
end

-- A small progress bar (chance, trust, mount fund) with centred text.
function W.Bar(parent, w, h)
	local bar = CreateFrame("StatusBar", nil, parent)
	bar:SetSize(w, h)
	bar:SetMinMaxValues(0, 1)
	bar:SetValue(0)
	bar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar")
	local bg = bar:CreateTexture(nil, "BACKGROUND")
	bg:SetAllPoints()
	bg:SetColorTexture(0, 0, 0, 0.5)
	bar.bg = bg
	bar.text = bar:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
	bar.text:SetPoint("CENTER", 0, 0)
	return bar
end

function W.SetBar(bar, value, rgb, text)
	value = math.max(0, math.min(1, value or 0))
	bar:SetValue(value)
	rgb = rgb or { 0.2, 0.7, 0.2 }
	bar:SetStatusBarColor(rgb[1], rgb[2], rgb[3])
	bar.text:SetText(text or "")
	bar.value = value
end

-- Chance colours (inks for the parchment): green when likely, amber when a coin flip, orange when a long shot.
function W.ChanceRGB(p)
	if (p or 0) >= 0.6 then return { 0x1f / 255, 0x6a / 255, 0x1f / 255 } end
	if (p or 0) >= 0.35 then return { 0x7a / 255, 0x5a / 255, 0 } end
	return { 0x8a / 255, 0x40 / 255, 0 }
end

-- The parchment page under a list.
function W.Parchment(frame, inset)
	local page = frame:CreateTexture(nil, "BACKGROUND", nil, 2)
	page:SetPoint("TOPLEFT", frame, "TOPLEFT", inset or 3, -(inset or 3))
	page:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", -(inset or 3), inset or 3)
	page:SetColorTexture(W.PARCHMENT[1], W.PARCHMENT[2], W.PARCHMENT[3], 1)
	frame.page = page
	return page
end

-------------------------------------------------------------------------------- rows
-- A row is drawn from a table:
--   kind      "item" (default), "header" (section title; click folds it), "note" (small text), "empty" (centred message)
--   text      line 1; sub: line 2 (smaller, grey; wraps); right: right-aligned text on line 1
--   item      item id (icon, tooltip, shift-click link); icon: a texture instead
--   bar       0..1 at the start of line 2, with barText and barRGB
--   cols      { {text, width}, ... } right-aligned columns (Bags), drawn left of the buttons
--   actions   { {label = "Place", ...}, ... } up to two buttons; state: text shown instead of (or before) buttons
--   detail    tooltip text (string or list of strings); search: item name to look up at the AH on click
-- Text never gets cut off: a row is as tall as its wrapped lines need at the list's width (measured, then cached).
W.ROW_H, W.ROW2_H, W.HEADER_H = 22, 34, 20
local BTN_W, BTN_GAP, PAD, LINE1, LINE2 = 54, 3, 4, 14, 12
local MAX1, MAX2, MAXNOTE = 3, 6, 5
local FONT = { item = "GameFontHighlight", header = "GameFontNormal", note = "GameFontHighlightSmall", empty = "GameFontDisable" }
local SUB_FONT = "GameFontHighlightSmall"

local measurer
function W.Measure(text, font)
	if not text or text == "" then return 0 end
	if not measurer then
		measurer = UIParent:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
		measurer:Hide()
		if measurer.SetWordWrap then measurer:SetWordWrap(false) end
	end
	measurer:SetFontObject(font or "GameFontHighlight")
	measurer:SetWidth(0)
	measurer:SetText(text)
	return measurer:GetStringWidth() or 0
end

-- The game can count wrapped lines exactly (FontString:GetNumLines); the estimate from the width is the floor.
local wrapper
local function exactLines(text, font, width)
	if not wrapper then
		wrapper = UIParent:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
		wrapper:Hide()
		if wrapper.SetWordWrap then wrapper:SetWordWrap(true) end
	end
	if not wrapper.GetNumLines then return 0 end
	wrapper:SetFontObject(font or "GameFontHighlight")
	wrapper:SetWidth(width)
	wrapper:SetText(text)
	local ok, n = pcall(wrapper.GetNumLines, wrapper)
	return (ok and type(n) == "number") and n or 0
end

local function linesFor(text, font, width, cap)
	if not text or text == "" then return 0 end
	if width <= 0 then return cap end
	local w = W.Measure(text, font)
	-- text that fits is one line; past that, word wrapping loses part of a line at each break: count 12% more
	local estimate = (w <= width) and 1 or math.ceil(w * 1.12 / width)
	local exact = exactLines(text, font, width)
	local n = estimate
	if exact > 0 then
		-- the game's own count wins (the estimate overshot rows that fit, leaving gaps), unless it says one line
		-- for text clearly wider than the row (a hidden FontString may not have wrapped yet)
		n = (exact == 1 and w > width * 1.02) and estimate or exact
	end
	return math.max(1, math.min(cap, n))
end

-- Where everything goes in a row of this width (shared by the height and the drawing, so they agree).
local function geometry(d, width)
	local g = {}
	local kind = d.kind or "item"
	local x = width - 4
	local nActs = math.min(2, d.actions and #d.actions or 0)
	g.nActs = nActs
	x = x - nActs * (BTN_W + BTN_GAP)
	g.colsX = x
	if d.cols then
		for i = #d.cols, 1, -1 do x = x - ((d.cols[i][2] or 60) + 6) end
	end
	local rightText = d.right
	if d.state then rightText = rightText and (d.state .. "  " .. rightText) or d.state end
	g.rightText = rightText
	g.rightX = x
	g.rightW = 0
	if rightText and rightText ~= "" then
		local font = kind == "header" and "GameFontNormalSmall" or "GameFontHighlight"
		g.rightFont = font
		g.rightW = math.min(W.Measure(rightText, font) + 2, math.max(60, (x - 40) * 0.6))
		x = x - g.rightW - 6
	end
	local icon = kind ~= "header" and (d.icon or (d.item and W.ItemIcon(d.item))) or nil
	g.icon = icon
	g.two = (d.sub or d.bar) and true or false
	g.iconSize = g.two and 26 or 18
	g.left = icon and (4 + g.iconSize + 6) or 6
	g.textW = math.max(20, x - g.left)
	g.subLeft = g.left + (d.bar and (48 + 6) or 0)
	g.subW = math.max(20, width - 4 - nActs * (BTN_W + BTN_GAP) - g.subLeft)
	g.font = FONT[kind] or FONT.item
	return g
end

-- How tall a row is at a width.
function W.RowHeight(d, width)
	width = width or 300
	if d.height then return d.height end
	if d._h and d._w == width then return d._h end
	local kind = d.kind or "item"
	local h
	if kind == "header" then
		h = W.HEADER_H
	elseif kind == "empty" then
		h = math.max(64, 28 + linesFor(d.text, FONT.empty, width - 40, 6) * LINE1)
	else
		local g = geometry(d, width)
		local cap1 = kind == "note" and MAXNOTE or MAX1
		local l1 = math.max(1, linesFor(d.text, g.font, g.textW, cap1))
		local lineH = kind == "note" and LINE2 or LINE1
		if g.two then
			local l2 = math.max(1, linesFor(d.sub, SUB_FONT, g.subW, MAX2))
			h = math.max(W.ROW2_H, PAD + l1 * lineH + 2 + l2 * LINE2 + PAD)
			d._l2 = l2
		else
			h = math.max(W.ROW_H, PAD + l1 * lineH + PAD)
		end
		d._l1 = l1
	end
	d._h, d._w = h, width
	return h
end

local function rowEnter(self)
	local d = self.data
	if not (d and GameTooltip) then return end
	if not (d.item or d.detail or d.search or d.tip) then return end
	GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
	local shownItem = false
	if d.item and GameTooltip.SetItemByID then
		shownItem = pcall(GameTooltip.SetItemByID, GameTooltip, d.item)
	end
	if not shownItem and d.tip then GameTooltip:SetText(d.tip, 1, 0.82, 0) end
	local detail = d.detail
	if type(detail) == "string" then detail = { detail } end
	if detail and #detail > 0 then
		if shownItem then GameTooltip:AddLine(" ") end
		for _, line in ipairs(detail) do
			if line ~= "" then GameTooltip:AddLine(line, 1, 1, 1, true) end
		end
	end
	if d.search then GameTooltip:AddLine(d.searchHint or WG.SearchHint(), 0.45, 0.78, 1, true) end
	if d.item then GameTooltip:AddLine("Shift-click: link it in chat.", 0.6, 0.6, 0.6, true) end
	GameTooltip:Show()
end

rowEnter = WG.Guard("row tooltip", rowEnter)
local function rowLeave() if GameTooltip then GameTooltip:Hide() end end

local function rowClick(self, button)
	local d = self.data
	if not d then return end
	if d.item and IsShiftKeyDown and IsShiftKeyDown() then
		if W.InsertLink(W.ItemLink(d.item)) then return end
	end
	if d.onClick then d.onClick(d, button, self) return end
	if d.search and self.list and self.list.onSearch then self.list.onSearch(d) end
end

local function buttonClick(self)
	local row = self:GetParent()
	local list = row and row.list
	if self.act and list and list.onAction then list.onAction(self.act, row.data, self) end
end
-- a click is the player's: whatever breaks behind it is recorded, never thrown at the game
rowClick = WG.Guard("click", rowClick)
buttonClick = WG.Guard("click", buttonClick)

function W.NewRow(parent, list)
	local r = CreateFrame("Button", nil, parent)
	r.list = list
	if r.RegisterForClicks then r:RegisterForClicks("LeftButtonUp", "RightButtonUp") end
	r.stripe = r:CreateTexture(nil, "BACKGROUND", nil, 3)
	r.stripe:SetAllPoints()
	r.stripe:SetColorTexture(0, 0, 0, 0)
	r.hl = r:CreateTexture(nil, "HIGHLIGHT")
	r.hl:SetAllPoints()
	r.hl:SetColorTexture(0.55, 0.35, 0.1, 0.16)
	r.icon = r:CreateTexture(nil, "ARTWORK")
	r.icon:SetSize(20, 20)
	r.text = W.Text(r, "GameFontHighlight", "LEFT")
	r.sub = W.Text(r, SUB_FONT, "LEFT")
	r.sub:SetTextColor(W.INK2[1], W.INK2[2], W.INK2[3])
	r.right = W.Text(r, "GameFontHighlight", "RIGHT")
	r.right:SetTextColor(W.INK[1], W.INK[2], W.INK[3])
	r.cols = {}
	r.bar = W.Bar(r, 48, 11)
	r.b1 = W.Button(r, "", BTN_W, 20)
	r.b2 = W.Button(r, "", BTN_W, 20)
	r.b1:SetScript("OnClick", buttonClick)
	r.b2:SetScript("OnClick", buttonClick)
	r:SetScript("OnEnter", rowEnter)
	r:SetScript("OnLeave", rowLeave)
	r:SetScript("OnClick", rowClick)
	return r
end

local function col(r, i)
	local c = r.cols[i]
	if not c then
		c = W.Text(r, "GameFontHighlight", "RIGHT")
		r.cols[i] = c
	end
	return c
end

local function ink(fs, kind)
	local c = (kind == "header" and W.INK_GOLD) or (kind == "empty" and W.INK2) or W.INK
	fs:SetTextColor(c[1], c[2], c[3])
end

local function wrap(fs, on, maxLines)
	if fs.SetWordWrap then fs:SetWordWrap(on) end
	if fs.SetMaxLines then fs:SetMaxLines(on and maxLines or 1) end
	fs.wrapLines = on and maxLines or 1
end

-- Lay a row out for its data at a width. Everything is anchored to the row's edges, so it's cheap.
function W.DrawRow(r, d, width, index)
	r.data = d
	local kind = d.kind or "item"
	local h = W.RowHeight(d, width)
	r:SetHeight(h)
	r.icon:Hide(); r.sub:Hide(); r.right:Hide(); r.bar:Hide(); r.b1:Hide(); r.b2:Hide()
	r.b1.act, r.b2.act = nil, nil
	for _, c in ipairs(r.cols) do c:Hide() end
	r.text:ClearAllPoints(); r.sub:ClearAllPoints(); r.right:ClearAllPoints()
	r.text:SetFontObject(FONT[kind] or FONT.item)
	ink(r.text, kind)
	if kind == "header" then
		r.stripe:SetColorTexture(0.55, 0.35, 0.1, 0.14)
	elseif kind == "item" and index and index % 2 == 0 then
		r.stripe:SetColorTexture(0.4, 0.25, 0.1, 0.07)
	else
		r.stripe:SetColorTexture(0, 0, 0, 0)
	end
	if kind == "empty" then
		wrap(r.text, true, 6)
		r.text:SetJustifyH("CENTER")
		r.text:SetPoint("TOPLEFT", r, "TOPLEFT", 20, -14)
		r.text:SetWidth(math.max(40, width - 40))
		r.text:SetText(d.text or "")
		return h
	end
	r.text:SetJustifyH("LEFT")
	local g = geometry(d, width)
	-- right side, from the edge inwards: buttons, columns, the right text (or the decision state)
	local acts = d.actions or {}
	local btns = { r.b2, r.b1 }
	for k = g.nActs, 1, -1 do
		local b = btns[g.nActs - k + 1]
		b.act = acts[k]
		b:SetText(acts[k].label)
		b:ClearAllPoints()
		b:SetPoint("RIGHT", r, "RIGHT", -4 - (g.nActs - k) * (BTN_W + BTN_GAP), 0)
		b:Show()
	end
	if d.cols then
		local x = g.colsX
		for i = #d.cols, 1, -1 do
			local c, spec = col(r, i), d.cols[i]
			c:ClearAllPoints()
			c:SetPoint("TOPRIGHT", r, "TOPLEFT", x, -((h - 12) / 2))
			c:SetWidth(spec[2] or 60)
			c:SetFontObject(kind == "header" and "GameFontNormalSmall" or "GameFontHighlight")
			ink(c, kind)
			c:SetText(spec[1] or "")
			c:Show()
			x = x - (spec[2] or 60) - 6
		end
	end
	if g.rightW > 0 then
		r.right:SetFontObject(g.rightFont)
		ink(r.right, kind)
		r.right:SetText(g.rightText)
		r.right:SetWidth(g.rightW)
		r.right:SetPoint("TOPRIGHT", r, "TOPLEFT", g.rightX, g.two and -PAD or -((h - 12) / 2))
		r.right:Show()
	end
	if g.icon then
		r.icon:SetTexture(g.icon)
		r.icon:ClearAllPoints()
		r.icon:SetSize(g.iconSize, g.iconSize)
		r.icon:SetPoint(g.two and "TOPLEFT" or "LEFT", r, g.two and "TOPLEFT" or "LEFT", 4, g.two and -4 or 0)
		r.icon:Show()
	end
	local l1 = d._l1 or 1
	wrap(r.text, l1 > 1, l1)
	if r.list and r.list.shownItems and d.item then r.list.shownItems[d.item] = true end
	r.text:SetWidth(g.textW)
	if g.two then
		r.text:SetPoint("TOPLEFT", r, "TOPLEFT", g.left, -PAD)
		local subTop = PAD + l1 * LINE1 + 2
		if d.bar then
			r.bar:ClearAllPoints()
			r.bar:SetPoint("TOPLEFT", r, "TOPLEFT", g.left, -subTop)
			W.SetBar(r.bar, d.bar, d.barRGB, d.barText)
			r.bar:Show()
		end
		if d.sub then
			-- as many lines as the row was made tall for: never spilling into the next row
			wrap(r.sub, true, d._l2 or MAX2)
			r.sub:SetTextColor(W.INK2[1], W.INK2[2], W.INK2[3])
			r.sub:SetPoint("TOPLEFT", r, "TOPLEFT", g.subLeft, -subTop)
			r.sub:SetWidth(g.subW)
			r.sub:SetText(d.sub)
			r.sub:Show()
		end
	elseif l1 > 1 then
		r.text:SetPoint("TOPLEFT", r, "TOPLEFT", g.left, -PAD)
	else
		r.text:SetPoint("LEFT", r, "LEFT", g.left, 0)
	end
	r.text:SetText(d.text or "")
	return h
end

-------------------------------------------------------------------------------- the scrolling list
-- Like the auction house's lists: it scrolls whole rows (so nothing needs clipping) and only creates as many row
-- frames as fit; the mouse wheel and the scroll bar move it. Rows are tables (see W.DrawRow).
local List = {}
List.__index = List

function W.List(parent, name)
	local self = setmetatable({ rows = {}, pool = {}, first = 1, width = 300, height = 200 }, List)
	local f = CreateFrame("Frame", name, parent)
	self.frame = f
	f.list = self
	f:EnableMouseWheel(true)
	f:SetScript("OnMouseWheel", function(_, delta) self:Scroll(delta > 0 and -3 or 3) end)
	local s = CreateFrame("Slider", name and (name .. "ScrollBar") or nil, f)
	self.scroll = s
	s:SetOrientation("VERTICAL")
	s:SetWidth(12)
	s:SetPoint("TOPRIGHT", f, "TOPRIGHT", 0, -2)
	s:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", 0, 2)
	s:SetThumbTexture("Interface\\Buttons\\UI-ScrollBar-Knob")
	local thumb = s.GetThumbTexture and s:GetThumbTexture()
	if thumb then thumb:SetSize(16, 24) end
	local track = s:CreateTexture(nil, "BACKGROUND")
	track:SetAllPoints()
	track:SetColorTexture(0, 0, 0, 0.35)
	s:SetMinMaxValues(1, 1)
	s:SetValueStep(1)
	if s.SetObeyStepOnDrag then s:SetObeyStepOnDrag(true) end
	s:SetValue(1)
	s:EnableMouse(true)
	s:EnableMouseWheel(true)
	s:SetScript("OnMouseWheel", function(_, delta) self:Scroll(delta > 0 and -3 or 3) end)
	s:SetScript("OnValueChanged", function(_, v)
		if self.updating then return end
		v = math.floor((v or 1) + 0.5)
		if v ~= self.first then
			self.first = v
			self:Layout()
		end
	end)
	s:Hide()
	return self
end

function List:SetSize(w, h)
	self.width, self.height = math.max(40, w or self.width), math.max(20, h or self.height)
	self.frame:SetSize(self.width, self.height)
end

function List:SetRows(rows, keep)
	self.rows = rows or {}
	if not keep then self.first = 1 end
	self:Layout()
end

-- The last useful first row at a row width: from there on, the remaining rows fit.
function List:MaxFirst(w)
	w = w or self.rowWidth or self.width
	local h = 0
	for k = #self.rows, 1, -1 do
		h = h + W.RowHeight(self.rows[k], w)
		if h > self.height then return math.min(#self.rows, k + 1) end
	end
	return 1
end

-- Rows are narrower when the scroll bar shows, and narrower rows can be taller: decide both together.
function List:Fit()
	local full = self.width
	local maxFirst = self:MaxFirst(full)
	if maxFirst > 1 then
		self.rowWidth = full - 16
		maxFirst = math.max(2, self:MaxFirst(self.rowWidth))
	else
		self.rowWidth = full
	end
	return maxFirst
end

function List:Scroll(n)
	local maxFirst = self:Fit()
	local v = math.max(1, math.min(maxFirst, self.first + n))
	if v ~= self.first then
		self.first = v
		self:Layout()
	end
end

function List:Layout()
	self.shownItems = {}   -- item ids on screen: their names arriving from the server redraw the list
	local maxFirst = self:Fit()
	if self.first > maxFirst then self.first = maxFirst end
	if self.first < 1 then self.first = 1 end
	local scrolls = self.rowWidth < self.width
	local w = self.rowWidth
	local y, shown, i = 0, 0, self.first
	while self.rows[i] do
		local d = self.rows[i]
		local h = W.RowHeight(d, w)
		if y + h > self.height + 0.5 and shown > 0 then break end
		shown = shown + 1
		local r = self.pool[shown]
		if not r then
			r = W.NewRow(self.frame, self)
			self.pool[shown] = r
		end
		r:ClearAllPoints()
		r:SetPoint("TOPLEFT", self.frame, "TOPLEFT", 0, -y)
		r:SetWidth(w)
		local ok, err = pcall(W.DrawRow, r, d, w, i)
		if not ok and WG.ReportError then WG:ReportError("row", err) end
		r:Show()
		y = y + h
		i = i + 1
	end
	for k = shown + 1, #self.pool do
		self.pool[k]:Hide()
		self.pool[k].data = nil
	end
	self.shown = shown
	self.updating = true
	self.scroll:SetMinMaxValues(1, math.max(1, maxFirst))
	self.scroll:SetValue(self.first)
	self.updating = false
	if scrolls then self.scroll:Show() else self.scroll:Hide() end
end

-- The rows on screen right now (for tests and /gl debug).
function List:Visible()
	local out = {}
	for k = 1, self.shown or 0 do
		local r = self.pool[k]
		if r and r.data then table.insert(out, r) end
	end
	return out
end

-- One plain-text line per row: "text | sub | right | cols | state | [buttons]".
local function trim(s) return (W.Plain(s or ""):gsub("^%s+", ""):gsub("%s+$", "")) end
function W.RowPlain(d)
	local parts = { trim(d.text) }
	if d.sub and d.sub ~= "" then table.insert(parts, trim(d.sub)) end
	if d.bar then table.insert(parts, "[" .. trim(d.barText or W.Pct(d.bar)) .. "]") end
	if d.right and d.right ~= "" then table.insert(parts, trim(d.right)) end
	if d.cols then
		local c = {}
		for _, spec in ipairs(d.cols) do table.insert(c, trim(spec[1])) end
		table.insert(parts, table.concat(c, " / "))
	end
	if d.state then table.insert(parts, trim(d.state)) end
	if d.actions and #d.actions > 0 then
		local b = {}
		for _, a in ipairs(d.actions) do table.insert(b, a.label) end
		table.insert(parts, "[" .. table.concat(b, "] [") .. "]")
	end
	local prefix = (d.kind == "header" and "## ") or (d.kind == "empty" and "(empty) ") or ""
	return prefix .. table.concat(parts, " | ")
end

-------------------------------------------------------------------------------- windows
-- A plain dark window for clients without the templates (and the toast).
function W.Backdrop(f, alpha)
	if f.SetBackdrop then
		f:SetBackdrop({ bgFile = "Interface\\Tooltips\\UI-Tooltip-Background",
			edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border", tile = true, tileSize = 16, edgeSize = 16,
			insets = { left = 4, right = 4, top = 4, bottom = 4 } })
		if f.SetBackdropColor then f:SetBackdropColor(0.06, 0.05, 0.04, alpha or 0.95) end
		if f.SetBackdropBorderColor then f:SetBackdropBorderColor(0.79, 0.64, 0.15, 1) end
	else
		local bg = f:CreateTexture(nil, "BACKGROUND")
		bg:SetAllPoints()
		bg:SetColorTexture(0.06, 0.05, 0.04, alpha or 0.95)
	end
end

-- Title and close button, from the template when it has them. The template's close button would go through
-- HideUIPanel, which does nothing in combat: our windows hide themselves instead.
function W.Decorate(f, tpl, title)
	f.onCloseCallback = function() f:Hide(); return false end
	if f.SetTitle and f.TitleContainer then
		f:SetTitle(title)
		f.titleText = f.TitleContainer.TitleText
	else
		if not tpl then W.Backdrop(f) end
		f.titleText = W.Text(f, "GameFontNormal", "CENTER")
		f.titleText:SetPoint("TOP", f, "TOP", 0, -8)
		f.titleText:SetText(title)
	end
	f.close = f.CloseButton
	if not f.close then
		f.close = W.Frame("Button", nil, f, "UIPanelCloseButtonDefaultAnchors", "UIPanelCloseButton")
		f.close:ClearAllPoints()
		f.close:SetPoint("TOPRIGHT", f, "TOPRIGHT", 1, 0)
		f.close:SetScript("OnClick", function(self) self:GetParent():Hide() end)
	end
end

-- Remembered position and size (WowGoldDB.ui.frames[key] = {point, relPoint, x, y, w, h}).
function W.SavePosition(f, key)
	local ui = WG.UI and WG.UI()
	if not ui then return end
	local point, _, relPoint, x, y = f:GetPoint(1)
	if not point then return end
	ui.frames = ui.frames or {}
	ui.frames[key] = { point, relPoint, math.floor((x or 0) + 0.5), math.floor((y or 0) + 0.5),
		math.floor(f:GetWidth() + 0.5), math.floor(f:GetHeight() + 0.5) }
end

function W.RestorePosition(f, key, defaultPoint, w, h)
	local ui = WG.UI and WG.UI()
	local p = ui and ui.frames and ui.frames[key]
	f:ClearAllPoints()
	if type(p) == "table" and p[1] then
		f:SetPoint(p[1], UIParent, p[2] or p[1], p[3] or 0, p[4] or 0)
		if p[5] and p[6] and p[5] > 0 and p[6] > 0 then w, h = p[5], p[6] end
	else
		f:SetPoint(defaultPoint[1], UIParent, defaultPoint[2], defaultPoint[3], defaultPoint[4])
	end
	if w and h then f:SetSize(w, h) end
end

function W.SetResizeBounds(f, minW, minH, maxW, maxH)
	if f.SetResizeBounds then
		pcall(f.SetResizeBounds, f, minW, minH, maxW, maxH)
	elseif f.SetMinResize then
		pcall(f.SetMinResize, f, minW, minH)
		if f.SetMaxResize then pcall(f.SetMaxResize, f, maxW, maxH) end
	end
end

-- Escape closes it, like the game's own windows.
function W.CloseOnEscape(name)
	if not (name and UISpecialFrames) then return end
	for _, n in ipairs(UISpecialFrames) do if n == name then return end end
	table.insert(UISpecialFrames, name)
end
