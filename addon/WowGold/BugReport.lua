-- Goblin Ledger: "Report a bug". A WoW addon can't reach the internet, so a report is written into WowGoldDB.bugs
-- with what the addon knows at that moment (version, client build, the page you were on, how old the data is, the
-- last errors it caught). The Mac sync uploads the file after your next logout or /reload, and the toolkit files it
-- as a GitHub issue (src/wowgold/bugs.py). No sync (a friend)? The report window shows one line to copy and paste
-- into the Discord channel after `bug`; Nixxle files that the same way.
--
-- Open it from the settings ("Report a bug..."), with /gl bug, or /gl bug <what happened> to save it at once.

local ADDON, ns = ...
local WG = ns.WG

local B = {}
WG.Bug = B
B.CAP = 20           -- reports kept until the toolkit has them (the oldest go first)
B.TEXT_MAX = 1000

local function db()
	if type(WowGoldDB) ~= "table" then return nil end
	if type(WowGoldDB.bugs) ~= "table" then WowGoldDB.bugs = {} end
	return WowGoldDB.bugs
end

-- What the addon can say about the moment: kept short, and never anything about other players.
function B.Context()
	local d = WG.Data and WG.Data() or {}
	local c = { v = WG.version }
	if GetBuildInfo then c.build = tostring(select(2, GetBuildInfo()) or "") end
	local ui = WG.UI and WG.UI() or {}
	c.page = WG.QuestLog and WG.QuestLog.tab or ui.tab
	if d.generated and d.generated > 0 then c.dataAgeH = math.floor((time() - d.generated) / 360) / 10 end
	if WG.dataError then c.dataError = tostring(WG.dataError):sub(1, 200) end
	c.atAH = WG.atAH and true or nil
	local errs = {}
	for i = math.max(1, #WG.errors - 2), #WG.errors do
		local e = WG.errors[i]
		if e then table.insert(errs, (e.where or "?") .. ": " .. (e.err or "?")) end
	end
	if #errs > 0 then c.errors = errs end
	c.auctionator = (Auctionator and Auctionator.API and Auctionator.API.v1) and true or nil
	-- which client calls the character sheet found (Character.lua): what this client allows, in one short line
	local ch = WG.Char and WG.Char()
	if ch and type(ch.sheetApi) == "table" then
		local bits = {}
		for _, k in ipairs({ "gear", "talents", "currency", "legacy", "ach", "explored" }) do
			if ch.sheetApi[k] then table.insert(bits, k .. "=" .. tostring(ch.sheetApi[k])) end
		end
		if #bits > 0 then c.sheet = table.concat(bits, " ") end
	end
	return c
end

-- Save a report; returns it, or nil and what to say.
function B.Save(text)
	text = tostring(text or ""):gsub("^%s+", ""):gsub("%s+$", "")
	if text == "" then return nil, "Say what went wrong, e.g. /gl bug the wagers page is empty after a reload" end
	local list = db()
	if not list then return nil, "The addon's saved data isn't loaded yet; try again in a moment." end
	local r = B.Context()
	r.u = string.format("%d-%04x", time(), math.random(0, 65535))
	r.t = time()
	r.text = text:sub(1, B.TEXT_MAX)
	r.addon = "ledger"
	table.insert(list, r)
	while #list > B.CAP do table.remove(list, 1) end
	return r
end

-- The line a friend pastes into Discord (Nixxle files it the same way).
function B.Line(r)
	local bits = { "Goblin Ledger " .. tostring(r.v or WG.version) }
	if r.build and r.build ~= "" then table.insert(bits, "build " .. r.build) end
	if r.page then table.insert(bits, "page " .. r.page) end
	if r.dataAgeH then table.insert(bits, "data " .. r.dataAgeH .. "h old") end
	if r.errors then table.insert(bits, "errors: " .. table.concat(r.errors, " | ")) end
	return ("bug " .. r.text .. " (" .. table.concat(bits, ", ") .. ")"):sub(1, 1800)
end

local function editBox(popup)
	return popup and ((popup.GetEditBox and popup:GetEditBox()) or popup.editBox or popup.EditBox)
end

local function saved(r)
	WG:Print("Bug report saved. It becomes a GitHub issue after your next logout or /reload (the sync uploads it).")
	if StaticPopup_Show then StaticPopup_Show("GOBLIN_LEDGER_BUG_COPY", nil, nil, B.Line(r)) end
end

-- Two small windows: write the report, then the line to copy.
function B.Register()
	if type(StaticPopupDialogs) ~= "table" then return end
	StaticPopupDialogs["GOBLIN_LEDGER_BUG"] = {
		text = "Report a bug in Goblin Ledger\n\nWhat happened, and what did you expect?",
		button1 = "Save report", button2 = CANCEL or "Cancel",
		hasEditBox = 1, editBoxWidth = 360, maxLetters = B.TEXT_MAX,
		timeout = 0, whileDead = 1, hideOnEscape = 1, preferredIndex = 3,
		OnAccept = function(self)
			local eb = editBox(self)
			local r, err = B.Save(eb and eb:GetText())
			if r then saved(r) else WG:Print(err) end
		end,
		EditBoxOnEnterPressed = function(self)
			local parent = self:GetParent()
			local r, err = B.Save(self:GetText())
			if parent then parent:Hide() end
			if r then saved(r) else WG:Print(err) end
		end,
		EditBoxOnEscapePressed = function(self) local parent = self:GetParent(); if parent then parent:Hide() end end,
	}
	StaticPopupDialogs["GOBLIN_LEDGER_BUG_COPY"] = {
		text = "Saved. It's filed after your next logout or /reload.\n\nNo sync on this computer? Copy this line "
			.. "(Ctrl+C, or Cmd+C on a Mac) and paste it into the Discord channel:",
		button1 = OKAY or "OK",
		hasEditBox = 1, editBoxWidth = 360,
		timeout = 0, whileDead = 1, hideOnEscape = 1, preferredIndex = 3,
		OnShow = function(self, line)
			local eb = editBox(self)
			if eb then eb:SetText(line or ""); eb:HighlightText(); eb:SetFocus() end
		end,
		EditBoxOnEnterPressed = function(self) local parent = self:GetParent(); if parent then parent:Hide() end end,
		EditBoxOnEscapePressed = function(self) local parent = self:GetParent(); if parent then parent:Hide() end end,
	}
end
B.Register()

-- /gl bug opens the window; /gl bug <text> saves at once.
function B.Command(rest)
	rest = tostring(rest or ""):gsub("^%s+", ""):gsub("%s+$", "")
	if rest == "" then
		if StaticPopup_Show and StaticPopupDialogs and StaticPopupDialogs["GOBLIN_LEDGER_BUG"] then
			StaticPopup_Show("GOBLIN_LEDGER_BUG")
		else
			WG:Print("Type /gl bug followed by what went wrong.")
		end
		return
	end
	local r, err = B.Save(rest)
	if r then saved(r) else WG:Print(err) end
end

function B.Open() B.Command("") end
