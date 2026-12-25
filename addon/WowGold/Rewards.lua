-- Goblin Ledger: the quest reward pick. When a quest offers a choice of rewards, one chat line says which is worth
-- the most gold and how (a merchant, disenchanting, the auction house), what the others are worth, and which may be
-- an upgrade for you. Quest gold was 0.5 to 1.9g an hour of play in December: the reward you don't wear is part of
-- it, and the best one to sell is often not the one with the biggest merchant price once Enchanting counts.
--
-- Read only (rule 3): it reads the rewards the quest window already shows and prints a line. It never picks a
-- reward, never completes a quest. You click the reward yourself.
--
-- The numbers are Loot.lua's (docs/ADDON.md "Disenchant, auction or vendor"): the client's merchant price, the
-- disenchant table at synced prices less the 5% cut (only with Enchanting), and the auction house only for a
-- reward that doesn't bind when picked up. Anything that is not gear (a potion, a bag, a recipe) counts at its
-- merchant price times how many, or its market price when it can be sold.

local ADDON, ns = ...
local WG = ns.WG
local fmt = WG.FormatMoney

local R = {}
WG.Rewards = R
R.RETRY = 0.6          -- seconds before a second look when a reward's item isn't in the client's cache yet
R.MIN_SPREAD = 100     -- under 1s between the best and the rest the line only says so

local function num(v) return type(v) == "number" and v == v and v or nil end
local function call(fn, ...)
	if type(fn) ~= "function" then return nil end
	local ok, a, b, c, d, e = pcall(fn, ...)
	if ok then return a, b, c, d, e end
	return nil
end
local function g(name) return rawget(_G, name) end

-- One reward: { link, id, name, count, value (the most it turns into, copper), how = "de" | "ah" | "vendor" |
-- "market", upgrade = true/false/nil, il, worn }, or nil while the item isn't cached.
function R.Value(link, count)
	local L = WG.Loot
	local id = type(link) == "string" and tonumber(link:match("item:(%d+)")) or nil
	if not (L and id) then return nil end
	local info = L.Info(link)
	if not info then return nil end
	count = (num(count) and count > 0) and count or 1
	local out = { link = link, id = id, name = info.name, count = count }
	local vendor = (WG.Merchant and WG.Merchant.VendorPrice(id)) or info.sell
	vendor = (vendor and vendor > 0) and vendor * count or nil
	local best, how = vendor, vendor and "vendor" or nil
	local function try(v, kind) if v and v > (best or 0) then best, how = v, kind end end
	local v = L.Verdict(id, link, nil)
	if v then
		out.upgrade, out.il, out.worn = v.upgrade, v.info.il, v.worn
		if v.de and v.skill > 0 then try(v.de, "de") end
		-- the auction house under Loot's own rule: only when it clearly beats the rest
		if v.call == "ah" then try(v.ah, "ah") end
	elseif info.bind ~= 1 and info.bind ~= 4 then
		-- not gear and not bound when picked up (a potion, cloth): what the market pays, less the cut
		local each = L.MatPrice(id)
		if each then try(math.floor(each * count + 0.5), "market") end
	end
	out.value, out.how = best, how
	return out
end

-- Every choice of the open quest window, or nil when one isn't cached yet (look again in a moment).
function R.Choices()
	local n = num(call(g("GetNumQuestChoices"))) or 0
	local out = {}
	for i = 1, math.min(n, 10) do
		local link = call(g("GetQuestItemLink"), "choice", i)
		local _, _, count = call(g("GetQuestItemInfo"), "choice", i)
		local v = R.Value(link, count)
		if not v then return nil, n end
		v.index = i
		table.insert(out, v)
	end
	return out, n
end

local HOW = { de = "disenchanted", ah = "on the auction house", vendor = "at a merchant", market = "on the auction house" }

-- The line for a set of choices, or nil when there is nothing to say (one choice, nothing priced).
function R.Line(choices)
	if type(choices) ~= "table" or #choices < 2 then return nil end
	local best
	for _, c in ipairs(choices) do
		if c.value and (not best or c.value > best.value) then best = c end
	end
	local ups = {}
	for _, c in ipairs(choices) do
		if c.upgrade then
			table.insert(ups, string.format("%s (item level %d against your %d)", c.link or c.name, c.il or 0, c.worn or 0))
		end
	end
	local parts = {}
	if best then
		local rest, second = {}, 0
		for _, c in ipairs(choices) do
			if c ~= best then
				table.insert(rest, (c.name or "?") .. " " .. (c.value and fmt(c.value) or "nothing"))
				if c.value and c.value > second then second = c.value end
			end
		end
		if best.value - second < R.MIN_SPREAD then
			table.insert(parts, string.format("the rewards sell for about the same (%s at most)", fmt(best.value)))
		else
			table.insert(parts, string.format("most gold is %s, ~%s %s; %s", best.link or best.name, fmt(best.value),
				HOW[best.how] or "", table.concat(rest, ", ")))
		end
	end
	if #ups > 0 then
		table.insert(parts, (best and "But " or "") .. table.concat(ups, " and ")
			.. (#ups == 1 and " may be an upgrade" or " may be upgrades"))
	end
	if #parts == 0 then return nil end
	return "Reward: " .. table.concat(parts, ". ") .. "."
end

-- Look at the open quest window and say the line once for this quest.
function R.Check(again)
	if not (WG.UI and WG.UI().rewardHint) then return end
	local choices, n = R.Choices()
	if (n or 0) < 2 then return end
	if not choices then
		if not again then WG.After(R.RETRY, "rewards", function() R.Check(true) end) end
		return
	end
	local key = tostring(call(g("GetQuestID")) or call(g("GetTitleText")) or "?")
	if R.said == key then return end
	local line = R.Line(choices)
	R.last = { at = time(), quest = key, line = line }
	if line then
		R.said = key
		WG:Print(line)
	end
end

-------------------------------------------------------------------------------- events
local frame = CreateFrame("Frame")
frame:SetScript("OnEvent", function(_, event)
	local ok, err = pcall(function()
		if event == "QUEST_COMPLETE" then
			R.open = true
			R.Check()
		elseif event == "QUEST_ITEM_UPDATE" then
			if R.open then R.Check(true) end
		elseif event == "QUEST_FINISHED" then
			R.open, R.said = nil, nil
		end
	end)
	if not ok and WG.ReportError then WG:ReportError("rewards", err) end
end)
for _, e in ipairs({ "QUEST_COMPLETE", "QUEST_ITEM_UPDATE", "QUEST_FINISHED" }) do
	pcall(frame.RegisterEvent, frame, e)
end
