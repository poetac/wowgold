-- Goblin Ledger: talents and Legacy perks from the client's trait trees. Forever has no GetTalentInfo: its talent
-- window (Blizzard_PlayerSpells, the "camelot" game type) reads one trait tree per class whose node groups are the
-- three classic trees, with one saved build for each of the two talent groups (dual spec). The Legacy window
-- (Blizzard_LegacySystem) reads three more trait trees the same way. This file asks the same questions that those
-- windows ask and writes the answers into your character's record.
--
-- Read only: nothing is learned, refunded, staged, committed, loaded or switched; no talent window is opened.
-- Bounded: at most SPEC_CAP builds of NODE_CAP nodes each, a few calls a node, read at login and when the client
-- says the trees changed (one reading READ_GAP seconds after the last change).
--
-- Saved on the character (docs/ADDON.md "Character sheet"):
--   talents  {tabs = {{n = tree name, p = points spent, r = {[talent name] = rank}}}, free = unspent points,
--             spent = points spent, g = the active talent group (1 or 2),
--             specs = {[group] = {tabs = ..., free = ..., spent = ..., code = the build's export string}}}, talentsAt
--             (tabs, free and spent are the active group's, the shape the classic reading in Character.lua writes)
--   perks    {[Legacy tree id] = {n = tree name, p = points spent in it, r = {[perk name] = rank}}}, perksAt
--   sheetApi.talents / sheetApi.perks: which client call answered, or what was missing

local ADDON, ns = ...
local WG = ns.WG

local T = {}
WG.Traits = T
T.SPEC_CAP = 2          -- talent groups read (dual spec)
T.TREE_CAP = 3          -- trait trees in one build
T.NODE_CAP = 300        -- nodes looked at in one tree
T.CODE_CAP = 400        -- an export string longer than this is left out
T.READ_GAP = 3
-- Constants.LegacyConsts (build 71619), read from the client when it has them
T.LEGACY_TREES = { { "LEGACY_TREE_PROFESSIONS_ID", 1187, "Professions" }, { "LEGACY_TREE_ADVENTURE_ID", 1188, "Adventure" },
	{ "LEGACY_TREE_PROGRESSION_ID", 1189, "Progression" } }

local function now() return time() end
local function call(fn, ...)
	if type(fn) ~= "function" then return nil end
	local ok, a, b = pcall(fn, ...)
	if ok then return a, b end
	return nil
end
local function num(v) return type(v) == "number" and v or nil end
local function text(v, cap) return type(v) == "string" and v ~= "" and v:sub(1, cap or 60) or nil end
local function api(kind, how)
	local c = WG.Char and WG.Char()
	if not c then return end
	c.sheetApi = type(c.sheetApi) == "table" and c.sheetApi or {}
	c.sheetApi[kind] = how
end

local function spellName(id)
	if not num(id) then return nil end
	local S = rawget(_G, "C_Spell")
	local name = S and call(S.GetSpellName, id)
	if type(name) ~= "string" then name = call(rawget(_G, "GetSpellInfo"), id) end
	return text(name)
end

-- The name of what a node holds: its definition's own name, else its spell's.
local function nodeName(C, config, node)
	local entry = type(node.activeEntry) == "table" and num(node.activeEntry.entryID)
		or (type(node.entryIDs) == "table" and num(node.entryIDs[1]))
	local info = entry and call(C.GetEntryInfo, config, entry)
	local def = type(info) == "table" and num(info.definitionID) and call(C.GetDefinitionInfo, info.definitionID)
	if type(def) ~= "table" then return nil end
	return text(def.overrideName) or spellName(def.spellID) or spellName(def.overriddenSpellID)
end

-- The nodes of one tree with a rank bought: {{n = name, r = rank, groups = the node's group ids}}, and how many
-- nodes the tree has (nil: the client gave no node list).
function T.Nodes(config, tree)
	local C = rawget(_G, "C_Traits")
	local ids = C and call(C.GetTreeNodes, tree)
	if type(ids) ~= "table" then return nil end
	local out = {}
	for i = 1, math.min(#ids, T.NODE_CAP) do
		local node = call(C.GetNodeInfo, config, ids[i])
		if type(node) == "table" then
			local rank = num(node.activeRank) or num(node.ranksPurchased) or num(node.currentRank) or 0
			if rank > 0 then
				table.insert(out, { n = nodeName(C, config, node) or ("node " .. tostring(ids[i])), r = rank,
					groups = type(node.groupIDs) == "table" and node.groupIDs or {} })
			end
		end
	end
	return out, #ids
end

local function currency(C, config, tree)
	local info = call(C.GetTreeCurrencyInfo, config, tree, false)
	local ci = type(info) == "table" and info[1]
	if type(ci) ~= "table" then return nil end
	return num(ci.quantity), num(ci.spent), num(ci.spentInTree)
end

-- One saved build (a trait config) as tabs: the class tree's display groups in their own order (the three classic
-- trees), each with the talents bought in it. A talent in no display group goes under "Other".
function T.Build(config)
	local C = rawget(_G, "C_Traits")
	local info = C and call(C.GetConfigInfo, config)
	local trees = type(info) == "table" and info.treeIDs
	if type(trees) ~= "table" or #trees == 0 then return nil end
	local tabs, byGroup, other, spent, free, seen = {}, {}, nil, 0, nil, 0
	for ti = 1, math.min(#trees, T.TREE_CAP) do
		local tree = trees[ti]
		local groups = call(C.GetGroupDisplayInfoByTreeID, tree)
		if type(groups) == "table" then
			table.sort(groups, function(a, b) return (num(a.orderIndex) or 0) < (num(b.orderIndex) or 0) end)
			for _, g in ipairs(groups) do
				if num(g.groupID) and not byGroup[g.groupID] then
					local tab = { n = text(g.displayName, 40) or ("tree " .. (#tabs + 1)), p = 0, r = {} }
					byGroup[g.groupID] = tab
					table.insert(tabs, tab)
				end
			end
		end
		local nodes, total = T.Nodes(config, tree)
		seen = seen + (total or 0)
		for _, node in ipairs(nodes or {}) do
			local tab
			for _, gid in ipairs(node.groups) do
				if byGroup[gid] then tab = byGroup[gid]; break end
			end
			if not tab then
				other = other or { n = "Other", p = 0, r = {} }
				tab = other
			end
			tab.r[node.n] = (tab.r[node.n] or 0) + node.r
			tab.p = tab.p + node.r
			spent = spent + node.r
		end
		local unspent = currency(C, config, tree)
		if unspent then free = (free or 0) + unspent end
	end
	if seen == 0 then return nil end
	if other then table.insert(tabs, other) end
	local code = call(C.GenerateImportString, config)
	return { tabs = tabs, free = free, spent = spent,
		code = (type(code) == "string" and code ~= "" and #code <= T.CODE_CAP) and code or nil }
end

-- The talents of both talent groups. Character.lua's ScanTalents calls this when the client has no GetTalentInfo.
function T.ScanTalents()
	local c = WG.Char and WG.Char()
	if not c then return end
	local C, SI = rawget(_G, "C_Traits"), rawget(_G, "C_SpecializationInfo")
	if not (C and C.GetConfigInfo and C.GetTreeNodes and C.GetNodeInfo) then api("talents", "missing"); return end
	local specs, how = {}, nil
	if SI and SI.GetCombatConfigIDForSpecGroup then
		local groups = math.min(num(call(rawget(_G, "GetNumSpecGroups"))) or 1, T.SPEC_CAP)
		for g = 1, math.max(groups, 1) do
			local config = num(call(SI.GetCombatConfigIDForSpecGroup, g))
			local build = config and T.Build(config)
			if build then specs[g] = build; how = "C_Traits by talent group" end
		end
	end
	local active = SI and num(call(SI.GetActiveSpecGroup)) or 1
	if not specs[active] then
		-- no build by talent group: the active build, as the retail client names it
		local CT = rawget(_G, "C_ClassTalents")
		local config = CT and num(call(CT.GetActiveConfigID))
		local build = config and T.Build(config)
		if build then specs[active] = build; how = how or "C_Traits active build" end
	end
	local mine = specs[active]
	-- no build at all is a client that has not loaded the trees yet: keep the last reading
	if not mine then api("talents", "C_Traits: no build yet"); return end
	c.talents = { tabs = mine.tabs, free = mine.free, spent = mine.spent, g = active, specs = specs }
	c.talentsAt = now()
	api("talents", how)
end

-- The Legacy perks bought on this character, a tree at a time.
function T.ScanPerks()
	local c = WG.Char and WG.Char()
	if not c then return end
	local C = rawget(_G, "C_Traits")
	if not (C and C.GetConfigIDByTreeID and C.GetTreeNodes and C.GetNodeInfo) then api("perks", "missing"); return end
	local consts = rawget(_G, "Constants") and Constants.LegacyConsts
	local perks, read = {}, 0
	for _, t in ipairs(T.LEGACY_TREES) do
		local tree = (type(consts) == "table" and num(consts[t[1]])) or t[2]
		local config = num(call(C.GetConfigIDByTreeID, tree))
		local nodes, total = nil, nil
		if config then nodes, total = T.Nodes(config, tree) end
		if nodes and (total or 0) > 0 then
			local _, _, inTree = currency(C, config, tree)
			local row = { n = t[3], p = inTree, r = {} }
			for _, node in ipairs(nodes) do row.r[node.n] = (row.r[node.n] or 0) + node.r end
			perks[tree] = row
			read = read + 1
		end
	end
	-- no tree answered: the Legacy system is not open on this character yet, or not loaded: keep the last reading
	if read == 0 then api("perks", "C_Traits: no Legacy tree yet"); return end
	c.perks, c.perksAt = perks, now()
	api("perks", "C_Traits " .. read .. " trees")
end

function T.ScanAll()
	-- Character.lua reads classic talents itself and comes here only without them
	if not rawget(_G, "GetTalentInfo") then WG.Try("traits:talents", T.ScanTalents) end
	WG.Try("traits:perks", T.ScanPerks)
end

function T.Changed()
	if T.pending then return end
	T.pending = true
	WG.After(T.READ_GAP, "traits", function() T.pending = nil; T.ScanAll() end)
end

-------------------------------------------------------------------------------- events
local frame = CreateFrame("Frame")
local handlers = {}
function handlers.PLAYER_LOGIN()
	-- the trees load a moment after login: one reading then, and the client's events bring the rest
	WG.After(8, "traits", T.ScanAll)
end
for _, event in ipairs({ "TRAIT_CONFIG_UPDATED", "TRAIT_CONFIG_LIST_UPDATED", "TRAIT_TREE_CURRENCY_INFO_UPDATED",
	"ACTIVE_TALENT_GROUP_CHANGED", "ACTIVE_COMBAT_CONFIG_CHANGED", "PLAYER_TALENT_UPDATE" }) do
	handlers[event] = T.Changed
end

frame:SetScript("OnEvent", function(_, event, ...)
	local h = handlers[event]
	if h then
		local ok, err = pcall(h, ...)
		if not ok then WG:ReportError(event, err) end
	end
end)
for event in pairs(handlers) do
	pcall(frame.RegisterEvent, frame, event)
end
