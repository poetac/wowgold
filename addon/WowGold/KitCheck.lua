-- Goblin Ledger: the kit check. A small window that says, for the spec you are in, which consumables are running,
-- which ran out, and what to take next (owner, Dec 27: "use our app UI to remind me which consumes to take on which
-- cooldown (separate for holy vs shadow)").
--
-- One row a slot (config/consumables.yaml `slot`): food (Well Fed), each kind of elixir, the weapon oil, the camp and
-- the potion. One buff of a slot counts at a time, so a row is green while any buff of its slot is up, whichever line
-- gave it, and names the best line you carry when it is not. Every potion shares one 2-minute cooldown, so the potion
-- row is one timer and names the potion your spec drinks first (Holy: Major Mana; Shadow: Major Healing). Every camp
-- feature shares a 1-hour cooldown: the camp row is that timer.
--
-- The spec is the talent tree with the most points in the active talent group (Traits.lua's reading), so switching
-- spec switches the lists; /gl buffs holy|shadow|auto fixes it by hand. Lines with no `spec` are for every spec.
--
-- Display only (rule 3): it reads your buffs, your weapon's oil, item cooldowns and your bags. It never uses an item;
-- you click your own bars. In combat the client may hide buff and cooldown numbers from addons: the window keeps
-- counting down what it read before the pull and says so, and reads again when the fight ends.
--
-- Bounded: buffs and items are read when the game says they changed (at most once a second); between reads a 1-second
-- ticker only redraws the minutes, and only while the window is shown.

local ADDON, ns = ...
local WG = ns.WG
local W = WG.W

local K = {}
WG.KitCheck = K

-- Slot -> what the row is called. ORDER is the row order: the timer first, then what lasts the fight, then the rest.
-- Short on purpose (owner, Dec 28: "less dialog in kit check - just the basic info no need to explain stuff").
K.NAMES = {
	potion = "Potion", food = "Food", oil = "Oil", camp = "Camp",
	["elixir-heal"] = "Healing", ["elixir-mp5"] = "Mp5", ["elixir-int"] = "Intellect",
	["elixir-crit"] = "Crit", ["elixir-spell"] = "Spell dmg", ["elixir-shadow"] = "Shadow dmg",
	["elixir-armor"] = "Armor", ["elixir-health"] = "Health", rum = "Rum",
}
-- Elixirs off the kits that fill a slot all the same (one elixir of a group counts: a second replaces the first), so
-- the row turns green when one of these is up and never asks for the kit's elixir on top. Owner, Dec 28: "i cant use
-- elixir of sage and greater intellect at the same time" (Elixir of the Sages is in the Intellect group: notes
-- 2026-12-25-minmax/16, 4.2). Ids from the item table (static/items.jsonl).
K.ALSO = {
	["elixir-int"] = { { i = 13447, n = "Elixir of the Sages" }, { i = 250354, n = "Elixir of Intellect" } },
	["elixir-crit"] = { { i = 250337, n = "Elixir of the Owl" }, { i = 250338, n = "Elixir of Sages" },
		{ i = 250348, n = "Elixir of the Whale" }, { i = 250351, n = "Elixir of the Grizzly" } },
	["elixir-heal"] = { { i = 250331, n = "Lesser Cleric's Elixir" } },
	["elixir-mp5"] = { { i = 20007, n = "Mageblood Elixir" } },
	["elixir-spell"] = { { i = 9155, n = "Arcane Elixir" } },
}

-- Buffs from a reusable item, kept up while you carry it (not kit lines: nothing to buy). Owner, Dec 28: "i also want
-- to ensure i keep magical awareness up to gather motes". Elemental Attractor (281371, from the quest Unstable Magic,
-- Mulgore, level 48) casts Magical Awareness (1297774): 2 hours, 30 s cooldown; only under it do casters and powerful
-- enemies drop Motes of Unstable Magic (Earthen Ring reputation). Ids from Forever's client data (wago.tools
-- ItemSparse 1.60.1.71619) and Wowhead Forever's tooltips, Dec 28.
K.KEEP = {
	{ key = "motes", name = "Motes", item = 281371, itemName = "Elemental Attractor", spell = 1297774,
		aura = "Magical Awareness", soon = 600 },
}
-- Profession cooldowns (owner, Jan 2, after a missed Mooncloth: "build mooncloth timer into our buff addon. Only when
-- out of combat in city or something so it's not a bother"): a row only while you rest (a city or an inn) and are out
-- of combat, for a recipe you know. Time left from the spell's own cooldown when the client gives it, else from the
-- ready time the addon saved when Tailoring was last opened (char `cooldowns`).
-- Owner, the same morning: "it would be helpful to have all the important, cool downs, such as moon cloth reminded".
-- The long ones his characters can have: Mooncloth (the priest's Tailoring), an Alchemy transmute (every transmute
-- shares one cooldown; the mage's Arcanite path), and the Hearthstone, which shows only while it cools (ready is the
-- normal state, so it stays out of the compact window). Dismissing a timer is for later (owner: "that's gonna take
-- some time and testing").
K.TIMERS = {
	{ key = "mooncloth", name = "Mooncloth", recipe = "Mooncloth", spell = 18560 },
	{ key = "transmute", name = "Transmute", prefix = "Transmute: ", spell = 17187 },
	{ key = "hearth", name = "Hearthstone", item = 6948, quietReady = true },
}
-- Your own spell buffs (owner, Dec 28: "reminders for inner fire touch of weakness along with fear ward"). Ranks from
-- Forever's SpellName table (wago.tools, 1.60.1.71619); text from Wowhead Forever's tooltips: Inner Fire 10 min or 20
-- charges; Touch of Weakness 10 min, one charge; Fear Ward 3 min on any friendly target, 3-minute cooldown, so its row
-- also says when it is cooling (cast on the tank).
-- Ranks from Forever's SpellName table (wago.tools, 1.60.1.71619); a row is matched by any of its buff names, so a
-- group version (Prayer of Fortitude, Arcane Brilliance) fills it too. A spell marked `off` is not tracked until
-- you tick it (none is today: he asked for Shadow Protection too, Dec 31).
-- Owner, Dec 31: "the user should be able to choose from a list or check boxes based on their class and level to
-- decide if they want to track relevant buff cooldowns" and "i want fear ward added to my tracker" (it showed only in
-- a group before: now it is a row solo too).
K.SPELLS = {
	priest = {
		{ key = "innerfire", name = "Inner Fire", auras = { "Inner Fire" }, ids = { 588, 7128, 602, 1006, 10951, 10952 },
			soon = 60, fewCharges = 5 },
		{ key = "touch", name = "Touch", auras = { "Touch of Weakness" },
			ids = { 2652, 2943, 19249, 19251, 19252, 19253, 19254 }, soon = 60 },
		{ key = "fearward", name = "Fear Ward", auras = { "Fear Ward" }, ids = { 6346 }, cooldown = true, soon = 30 },
		{ key = "fortitude", name = "Fortitude", auras = { "Power Word: Fortitude", "Prayer of Fortitude" },
			ids = { 1243, 1244, 1245, 2791, 10937, 10938 }, soon = 120 },
		{ key = "spirit", name = "Spirit", auras = { "Divine Spirit", "Prayer of Spirit" },
			ids = { 14752, 14818, 14819, 27841 }, soon = 120 },
		{ key = "shadowprot", name = "Shadow prot", auras = { "Shadow Protection", "Prayer of Shadow Protection" },
			ids = { 976, 10957, 10958 }, soon = 120 },
	},
	mage = {
		{ key = "intellect", name = "Intellect", auras = { "Arcane Intellect", "Arcane Brilliance" },
			ids = { 1459, 1460, 1461, 10156, 10157 }, soon = 120 },
		{ key = "armor", name = "Armor", auras = { "Mage Armor", "Ice Armor", "Frost Armor", "Molten Armor" },
			ids = { 168, 7300, 7301, 7302, 7320, 10219, 10220, 6117, 22782, 22783 }, soon = 60 },
	},
}
-- The camp's buffs: the Fish Bowl's (Forever's SpellName has three "Fish Bowl" ids; 1255254 is the 100-yard effect)
-- and the campfire's "Cozy Fire" (1232234, +8 Spirit). Matched by name too; the auras the window sees are kept in
-- WowGoldDB.kitAuras (name -> id, out of combat), so a sync shows the real ids.
-- Seen in his game (WowGoldDB.kitAuras, Dec 31 sync): the camp's hour-long buff is "Camp Benefits" (1229741: "Gained the
-- following camp benefits", 1 hour); the Fish Bowl puts no aura of its own name on him. "Welcoming Campfire" (1229739)
-- is the minute of sitting before it.
K.CAMP_AURAS = { ids = { 1229741, 1255254, 1229745, 1307245, 1232234 },
	names = { ["Camp Benefits"] = true, ["Fish Bowl"] = true, ["Cozy Fire"] = true } }
K.CAMP_SITTING = { id = 1229739, name = "Welcoming Campfire" }
K.ORDER = { "potion", "food", "elixir-heal", "elixir-mp5", "elixir-spell", "elixir-shadow", "elixir-int",
	"elixir-health", "rum", "elixir-crit", "oil", "camp", "elixir-armor" }
K.SOON = { food = 120, rum = 120 }  -- seconds left at which a buff reads "running out" (food and rum last 15 min)
K.SOON_DEFAULT = 300          -- elixirs and oils last 30-60 min: five minutes' warning
K.WELL_FED = "Well Fed"       -- the food buff's name (every Forever food and tea gives "Well Fed")
K.EATING = { Food = true, Drink = true, ["Food & Drink"] = true }
K.POTION_CD = 120             -- every potion: one 2-minute cooldown (category 4)
K.READ_GAP = 1                -- seconds: the most often buffs and items are read again
K.AURA_CAP = 40               -- buffs looked at
K.ROW_CAP = 16
K.SPECS = { "auto", "holy", "shadow" }

-- Until the data file carries slots (one made before 0.15.0's toolkit), the kit check reads them from this copy of
-- config/consumables.yaml's `slot` and `spec`, by line name. tests/test_addon_kitcheck.py keeps the two equal; the
-- data file's own fields win whenever any line has them.
K.FALLBACK = {
	["Superior Healing Potion"] = { "potion" },
	["Major Healing Potion"] = { "potion" },
	["Lobster Stew"] = { "food", "shadow" },
	["Sage's Tea"] = { "food", "holy" },
	["Fish Bowl"] = { "camp" },
	["Lesser Mana Oil"] = { "oil", "holy" },
	["Lesser Mageblood Elixir"] = { "elixir-mp5", "holy" },
	["Greater Mageblood Elixir"] = { "elixir-mp5", "holy" },
	["Cleric's Elixir"] = { "elixir-heal", "holy" },
	["Greater Cleric's Elixir"] = { "elixir-heal", "holy" },
	["Elixir of Greater Intellect"] = { "elixir-int" },
	["Superior Mana Potion"] = { "potion", "holy" },
	["Major Mana Potion"] = { "potion", "holy" },
	["Wizard Oil"] = { "oil", "shadow" },
	["Elixir of Greater Defense"] = { "elixir-armor" },
	["Elixir of the Mongoose"] = { "elixir-crit" },
	["Sweetpaw Jam"] = { "food", "shadow" },
	["Elixir of Shadow Power"] = { "elixir-shadow", "shadow" },
	["Greater Arcane Elixir"] = { "elixir-spell", "shadow" },
	["Greater Mana Potion"] = { "potion" },
	["Spotted Yellowtail"] = { "food", "shadow" },
	["Lesser Wizard Oil"] = { "oil", "shadow" },
	["Elixir of Fortitude"] = { "elixir-health" },
	["Elixir of Greater Fortitude"] = { "elixir-health" },
	["Rumsey Rum Black Label"] = { "rum" },
	["Rumsey Rum Dark"] = { "rum" },
	["Rumsey Rum"] = { "rum" },
}

local LIGHT = W.LIGHT
local RED = "ff6060"

local function num(v) return type(v) == "number" and v == v and v or nil end
local function g(name) return rawget(_G, name) end
local function secret(v) return WG.IsSecret ~= nil and WG.IsSecret(v) end
local function call(fn, ...)
	if type(fn) ~= "function" then return nil end
	local r = { pcall(fn, ...) }
	if not r[1] then return nil end
	return select(2, (unpack or table.unpack)(r))
end
local function clock()
	local t = num(call(g("GetTime")))
	return t or time()
end

-------------------------------------------------------------------------------- what you are
local function level() return WG.Consumables and WG.Consumables.Level() or nil end

local function class()
	local _, file = call(g("UnitClass"), "player")
	if type(file) == "string" and not secret(file) then return file:lower() end
	local ch = WG.Char and WG.Char()
	return ch and type(ch.class) == "string" and ch.class:lower() or nil
end

-- The spec whose lists apply: your choice (/gl buffs holy), else the tree with the most points in the active talent
-- group. nil when the talents are not read yet (then every line applies). Returns the spec and whether you chose it.
function K.Spec()
	local pick = WG.UI().kitSpec
	if type(pick) == "string" and pick ~= "auto" then return pick, true end
	local ch = WG.Char and WG.Char()
	local t = ch and type(ch.talents) == "table" and ch.talents
	if not t then return nil, false end
	local SI = g("C_SpecializationInfo")
	local group = SI and num(call(SI.GetActiveSpecGroup)) or num(t.g)
	local tabs = group and type(t.specs) == "table" and type(t.specs[group]) == "table" and t.specs[group].tabs or t.tabs
	local best, most = nil, 0
	for _, tab in pairs(type(tabs) == "table" and tabs or {}) do
		local p = type(tab) == "table" and num(tab.p) or 0
		-- the first word: Forever's Shadow tree is "Shadow Magic"
		if p > most and type(tab.n) == "string" then best, most = (tab.n:lower():match("^(%a+)") or tab.n:lower()), p end
	end
	return best, false
end

-- How many of an item are in your bags right now (what you can use), else the last bag reading.
local function inBags(id)
	local CI = g("C_Item")
	local n = num(call(CI and CI.GetItemCount or g("GetItemCount"), id))
	if n then return n end
	local ch = WG.Char and WG.Char()
	local items = ch and type(ch.bags) == "table" and type(ch.bags.items) == "table" and ch.bags.items
	return items and num(items[id]) or 0
end

-- The item's use spell: { id, n } (cached; nil while the client is still fetching the item).
local spellOf = {}
local function itemSpell(id)
	if spellOf[id] then return spellOf[id] end
	local CI = g("C_Item")
	local name, sid = call(CI and CI.GetItemSpell or g("GetItemSpell"), id)
	if secret(name) or secret(sid) then return nil end
	if type(name) == "string" or num(sid) then
		spellOf[id] = { id = num(sid), n = type(name) == "string" and name or nil }
		return spellOf[id]
	end
	return nil
end
K.ItemSpell = itemSpell

-------------------------------------------------------------------------------- the rows' lines
-- Every kit line with a slot, for this class: { [slot] = { lines for this level and spec, best first }, all = { every
-- line of the slot at any level and spec (a buff from any of them fills the slot) } }.
function K.Lines(lvl, cls, spec)
	lvl, cls = lvl or level(), cls or class()
	local out = {}
	if not lvl then return out end
	local cons = WG.Data().cons or {}
	local tagged = false
	for _, kit in ipairs(cons) do
		for _, l in ipairs(type(kit) == "table" and kit.l or {}) do
			if type(l) == "table" and l.s then tagged = true end
		end
	end
	for _, kit in ipairs(cons) do
		if type(kit) == "table" and (not kit.c or not cls or kit.c == cls) then
			for _, l in ipairs(kit.l or {}) do
				local fb = not tagged and type(l) == "table" and K.FALLBACK[l.n]
				if fb then l.s, l.sp = fb[1], fb[2] end
				if type(l) == "table" and l.i and type(l.s) == "string" and K.NAMES[l.s] then
					local s = out[l.s] or { slot = l.s, lines = {}, all = {} }
					out[l.s] = s
					table.insert(s.all, l)
					if (l.a or 1) <= lvl and lvl <= (l.b or 60) and (not l.sp or not spec or l.sp == spec) then
						table.insert(s.lines, l)
					end
				end
			end
		end
	end
	-- your spec's own lines before the lines for every spec, then by tier (the file's order within a tier)
	for _, s in pairs(out) do
		for i, l in ipairs(s.lines) do l._k = i end
		table.sort(s.lines, function(x, y)
			local mx, my = (spec and x.sp == spec) and 0 or 1, (spec and y.sp == spec) and 0 or 1
			if mx ~= my then return mx < my end
			local tx, ty = x.t or 2, y.t or 2
			if tx ~= ty then return tx < ty end
			return x._k < y._k
		end)
	end
	return out
end

-------------------------------------------------------------------------------- what is running
-- Your buffs: { byId = { [spellId] = aura }, byName = { [name] = aura }, ok = false when the client hid them }.
function K.ReadAuras()
	local out = { byId = {}, byName = {}, ok = true }
	local A = g("C_UnitAuras")
	local unitBuff = g("UnitBuff")
	for i = 1, K.AURA_CAP do
		local a
		if A and A.GetAuraDataByIndex then
			a = call(A.GetAuraDataByIndex, "player", i, "HELPFUL")
		elseif unitBuff then
			local name, _, _, _, dur, exp, _, _, _, id = call(unitBuff, "player", i)
			a = name and { name = name, duration = dur, expirationTime = exp, spellId = id } or nil
		end
		if secret(a) then out.ok = false; break end
		if type(a) ~= "table" then break end
		local id, name, exp = a.spellId, a.name, a.expirationTime
		if secret(id) or secret(name) or secret(exp) then out.ok = false; break end
		local count = a.applications or a.charges
		local e = { id = num(id), n = type(name) == "string" and name or nil, exp = num(exp) or 0,
			count = not secret(count) and num(count) or nil }
		if e.id then out.byId[e.id] = e end
		if e.n and not out.byName[e.n] then out.byName[e.n] = e end
	end
	return out
end

-- The main hand's temporary enchant (an oil): { exp, charges, enchant } or nil, false when the client hid it.
function K.ReadOil(now)
	local CI = g("C_Item")
	if CI and CI.GetWeaponEnchantInfo then
		local list = call(CI.GetWeaponEnchantInfo, 0)   -- Enum.WeaponSlot.MainHand
		if secret(list) then return nil, false end
		if type(list) == "table" then
			if list.hasEnchant ~= nil then list = { list } end
			for _, e in pairs(list) do
				if type(e) == "table" then
					if secret(e.hasEnchant) or secret(e.timeLeft) then return nil, false end
					if e.hasEnchant then
						return { exp = now + (num(e.timeLeft) or 0) / 1000, charges = num(e.charges), enchant = num(e.enchantID) }, true
					end
				end
			end
		end
		return nil, true
	end
	local has, ms, charges, enchant = call(g("GetWeaponEnchantInfo"))
	if secret(has) or secret(ms) then return nil, false end
	if has then return { exp = now + (num(ms) or 0) / 1000, charges = num(charges), enchant = num(enchant) }, true end
	return nil, true
end

-- An item's cooldown: seconds left (0 when ready), or nil when the client hid it or doesn't say.
local function cooldownLeft(id, now)
	local CC = g("C_Container")
	local start, dur = call(CC and CC.GetItemCooldown or g("GetItemCooldown"), id)
	if secret(start) or secret(dur) then return nil end
	start, dur = num(start), num(dur)
	if not (start and dur) then return nil end
	if start <= 0 or dur <= 1.5 then return 0 end   -- 1.5 s or less is the global cooldown, not the item's
	return math.max(0, start + dur - now)
end

-- The oils you applied, by the enchant they leave on the weapon (learned: an oil's cast, then a new enchant). Saved
-- account-wide in WowGoldDB.kitOils, so the window names the oil (Holy's mana oil or Shadow's wizard oil).
local function oils()
	if type(WowGoldDB) ~= "table" then return {} end
	if type(WowGoldDB.kitOils) ~= "table" then WowGoldDB.kitOils = {} end
	return WowGoldDB.kitOils
end

-------------------------------------------------------------------------------- state
K.state = nil          -- the last reading: { at, auras, oil, potion = {left, at}, camp = {left, at}, stale }
K.dirty = true
K.potionAt = nil       -- clock() of the last potion you drank, seen from its cast (a timer even when cooldowns are hidden)

function K.Read()
	local now = clock()
	local prev = K.state
	local st = { at = now }
	local auras = K.ReadAuras()
	if auras.ok then st.auras = auras else st.auras = prev and prev.auras or auras; st.stale = true end
	if auras.ok and type(WowGoldDB) == "table" then
		-- the buffs seen, name -> spell id (capped): the sync shows the camp's real buff ids
		if type(WowGoldDB.kitAuras) ~= "table" then WowGoldDB.kitAuras = {} end
		local seen, n = WowGoldDB.kitAuras, 0
		for _ in pairs(seen) do n = n + 1 end
		for name, e in pairs(auras.byName) do
			if seen[name] == nil and n < 80 and e.id then seen[name] = e.id; n = n + 1 end
		end
	end
	local oil, ok = K.ReadOil(now)
	if ok then st.oil = oil else st.oil = prev and prev.oil; st.stale = true end
	if st.oil and st.oil.enchant and K.pendingOil and now - K.pendingOil.at < 30 then
		local o = oils()
		if not o[st.oil.enchant] then o[st.oil.enchant] = K.pendingOil.item end
		K.pendingOil = nil
	end
	K.state = st
	K.dirty = false
	K.lines = nil
	return st
end

-- Seconds left on a slot's shared cooldown (potion, camp): the longest any of its items shows, at least what the last
-- potion's cast says. nil when nothing could be read.
local function sharedLeft(slot, s, now)
	local left
	for _, l in ipairs(s.all) do
		local c = cooldownLeft(l.i, now)
		if c then left = math.max(left or 0, c) end
		if left and left > 0 then break end
	end
	if slot == "potion" and K.potionAt then
		local p = K.potionAt + K.POTION_CD - now
		if p > 0 then left = math.max(left or 0, p) end
	end
	return left
end

-- What a slot's buff is, if one is up: { left (seconds; math.huge for no end), what (its name), line }.
local function running(slot, s, st, now)
	if slot == "food" then
		local a = st.auras.byName[K.WELL_FED]
		if a then return { left = a.exp > 0 and a.exp - now or math.huge, what = K.WELL_FED } end
		for name in pairs(K.EATING) do
			if st.auras.byName[name] then return { left = math.huge, what = "eating", eating = true } end
		end
		return nil
	end
	if slot == "oil" then
		local o = st.oil
		if not o then return nil end
		local item = o.enchant and oils()[o.enchant]
		local name
		for _, l in ipairs(s.all) do if l.i == item then name = l.n end end
		return { left = o.exp - now, what = name or "an oil", charges = o.charges, item = item }
	end
	for _, list in ipairs({ s.all, K.ALSO[slot] or {} }) do
		for _, l in ipairs(list) do
			local sp = itemSpell(l.i)
			local a = sp and ((sp.id and st.auras.byId[sp.id]) or (sp.n and st.auras.byName[sp.n]))
			if a then return { left = a.exp > 0 and a.exp - now or math.huge, what = l.n, line = l } end
		end
	end
	return nil
end

local function mmss(sec)
	sec = math.max(0, math.floor(sec + 0.5))
	if sec >= 3600 then return string.format("%d h %02d min", math.floor(sec / 3600), math.floor(sec % 3600 / 60)) end
	if sec >= 600 then return math.floor(sec / 60 + 0.5) .. " min" end
	return string.format("%d:%02d", math.floor(sec / 60), sec % 60)
end
K.Clock = mmss

-- The best line of a slot you carry, and the best line at all (what to buy when you carry none).
local function bestOf(s)
	local carry, want
	for _, l in ipairs(s.lines) do
		local n = inBags(l.i)
		if n > 0 and not carry then carry = { line = l, n = n } end
		if not want and not l.o then want = l end
	end
	return carry, want or s.lines[1]
end

-- The rows for this character now: { spec, chosen, stale, rows = { { slot, name, state, text, line, icon } } }.
-- state: "up" (running), "low" (running out), "take" (take one now), "ready" (the potion or camp cooldown is up),
-- "wait" (on cooldown), "buy" (you carry none), "eating", "could" (a tier 3-4 line you carry: offered, not pressed). A slot shows when you carry one of its lines, or a line of it is Need / Worth it (tier 1-2), or its buff is up.
function K.Rows()
	local now = clock()
	local st = K.state or K.Read()
	local spec, chosen = K.Spec()
	local slots = K.Lines(nil, nil, spec)
	local out = { spec = spec, chosen = chosen, stale = st.stale, rows = {} }
	for _, slot in ipairs(K.ORDER) do
		local s = slots[slot]
		if s and #s.all > 0 then
			local carry, want = bestOf(s)
			local key = false
			for _, l in ipairs(s.lines) do if (l.t or 2) <= 2 and not l.o then key = true end end
			local r = { slot = slot, name = K.NAMES[slot], line = carry and carry.line or want, have = carry and carry.n or 0 }
			if slot == "potion" then
				-- a Need / Worth it potion of this spec you carry none of (owner, Dec 31: "id rather only get a warning
				-- if i don't have a pot i should have")
				for _, l in ipairs(s.lines) do
					if not l.o and (l.t or 2) <= 2 and inBags(l.i) == 0 then r.missing = l; break end
				end
			end
			local camp = slot == "camp" and K.CampBuff(st, now)
			if camp then
				-- the Fish Bowl's buff is on you: its minutes, whatever the cooldown says
				r.state, r.left = camp.left <= K.SOON_DEFAULT and "low" or "up", camp.left
				r.text = camp.what .. (camp.left < math.huge and (" " .. mmss(camp.left)) or "")
				if camp.sitting then r.state, r.left = "eating", nil end
			elseif slot == "potion" or slot == "camp" then
				local left = sharedLeft(slot, s, now)
				if left and left > 0 then
					r.state, r.left = "wait", left
					r.text = (slot == "camp" and "cd " or "") .. mmss(left)
				elseif carry and slot == "camp" then
					r.state = "take"   -- no camp buff and the camp is off cooldown: place one
					r.text = carry.line.n .. " (" .. carry.n .. ")"
				elseif carry then
					r.state = "ready"
					r.text = carry.line.n .. " (" .. carry.n .. ")"
				elseif want then
					r.state, r.text = "buy", want.n .. " (0)"
				end
			else
				local run = running(slot, s, st, now)
				if run and run.eating then
					r.state, r.text = "eating", "eating"
				elseif run and run.left > 0 then
					local soon = K.SOON[slot] or K.SOON_DEFAULT
					r.state = run.left <= soon and "low" or "up"
					r.left = run.left
					r.text = run.what .. (run.left < math.huge and (" " .. mmss(run.left)) or "")
					-- the other spec's oil (or food) on: say what this spec wants
					if (slot == "oil" or slot == "food") and run.item and want and run.item ~= want.i
						and carry and carry.line.i ~= run.item and carry.line.sp then
						r.state = "take"
						r.text = "swap to " .. carry.line.n
					end
				elseif carry and (carry.line.t or 2) >= 3 and not key then
					-- a slot of Nice to have / probably don't need lines only: offered, never pressed (elites, hard
					-- pulls). In a slot with a Need / Worth it line, a stand-in you hold (an older rum) is pressed.
					r.state = "could"
					r.text = carry.line.n .. " (" .. carry.n .. ")"
				elseif carry then
					r.state = "take"
					r.text = carry.line.n .. " (" .. carry.n .. ")"
				elseif key and want then
					r.state, r.text = "buy", want.n .. " (0)"
				end
			end
			if r.state and (r.state ~= "buy" or key) then
				r.icon = r.line and W.ItemIcon(r.line.i)
				table.insert(out.rows, r)
			end
			if #out.rows >= K.ROW_CAP then break end
		end
	end
	-- the item buffs you keep up (Magical Awareness), third from the top
	for _, k in ipairs(K.KEEP) do
		if inBags(k.item) > 0 and #out.rows < K.ROW_CAP then
			local a = st.auras.byId[k.spell] or st.auras.byName[k.aura]
			local r = { slot = k.key, name = k.name, keep = k, icon = W.ItemIcon(k.item) }
			if a then
				local left = a.exp > 0 and a.exp - now or math.huge
				r.state, r.left = left <= k.soon and "low" or "up", left
				r.text = k.aura .. (left < math.huge and (" " .. mmss(left)) or "")
			else
				r.state, r.text = "take", k.itemName
			end
			table.insert(out.rows, math.min(3, #out.rows + 1), r)
		end
	end
	-- your own spell buffs, after the potion, food and motes
	local at = math.min(#out.rows + 1, 3 + (out.rows[3] and out.rows[3].keep and 1 or 0))
	for _, sp in ipairs(K.SPELLS[class() or ""] or {}) do
		local r = K.SpellRow(sp, st, now)
		if r and #out.rows < K.ROW_CAP then
			table.insert(out.rows, at, r)
			at = at + 1
		end
	end
	-- profession cooldowns, last, only at rest and out of combat
	if K.AtRest() then
		for _, t in ipairs(K.TIMERS) do
			local r = K.TimerRow(t, now)
			if r and #out.rows < K.ROW_CAP then table.insert(out.rows, r) end
		end
	end
	-- only what you chose to track (/gl buffs track)
	local chosen = {}
	for _, r in ipairs(out.rows) do if K.Tracked(r.slot) then table.insert(chosen, r) end end
	out.rows = chosen
	-- compact (the default; owner, Dec 28: "make the ui smaller so it doesn't get in the way during dungeons"): only
	-- what needs you. The potion row shows only when a potion you should carry is missing (owner, Dec 31), for
	-- healing and mana potions alike; /gl buffs full shows every row, the cooldown too
	if not WG.UI().kitFull then
		local keep = {}
		for _, r in ipairs(out.rows) do
			if r.slot == "potion" then
				if r.missing then
					r.state, r.left, r.line = "missing", nil, r.missing
					r.text = r.missing.n .. " (0)"
					r.icon = W.ItemIcon(r.missing.i)
					table.insert(keep, r)
				end
			elseif r.state ~= "up" then
				table.insert(keep, r)
			end
		end
		out.hidden = #out.rows - #keep
		out.rows = keep
	end
	return out
end

-- Do you know the spell (any rank)? A client without the call: yes, for a priest.
local function knows(ids)
	local SB = g("C_SpellBook")
	local fn = SB and SB.IsSpellKnown or g("IsPlayerSpell") or g("IsSpellKnown")
	if not fn then return true end
	for _, id in ipairs(ids) do
		local ok, v = pcall(fn, id)
		if ok and v and not secret(v) then return true end
	end
	return false
end
K.Knows = knows

-- A spell's cooldown left (seconds), nil when hidden or unknown.
local function spellCooldown(sp, now)
	local CS = g("C_Spell")
	local info = CS and CS.GetSpellCooldown and call(CS.GetSpellCooldown, sp.ids[1])
	if type(info) == "table" then
		local start, dur = info.startTime, info.duration
		if secret(start) or secret(dur) then return nil end
		start, dur = num(start), num(dur)
		if not (start and dur) or start <= 0 or dur <= 1.5 then return 0 end
		return math.max(0, start + dur - now)
	end
	local start, dur = call(g("GetSpellCooldown"), sp.ids[1])
	if secret(start) or secret(dur) or not (num(start) and num(dur)) then return nil end
	if start <= 0 or dur <= 1.5 then return 0 end
	return math.max(0, start + dur - now)
end

function K.SpellRow(sp, st, now)
	if not knows(sp.ids) then return nil end
	local a
	for _, name in ipairs(sp.auras) do a = a or st.auras.byName[name] end
	for _, id in ipairs(sp.ids) do a = a or st.auras.byId[id] end
	local r = { slot = sp.key, name = sp.name, spell = sp }
	if a then
		local left = a.exp > 0 and a.exp - now or math.huge
		local few = sp.fewCharges and a.count and a.count > 0 and a.count <= sp.fewCharges
		r.state, r.left = (left <= (sp.soon or K.SOON_DEFAULT) or few) and "low" or "up", left
		r.text = (left < math.huge and mmss(left) or "on") .. (a.count and a.count > 1 and (" · " .. a.count) or "")
	elseif sp.cooldown then
		local left = spellCooldown(sp, now)
		if left and left > 0 then
			r.state, r.left, r.text = "wait", left, "cd " .. mmss(left)
		else
			r.state, r.text = "cast", "ready"
		end
	else
		r.state, r.text = "take", "cast"
	end
	return r
end

-- In a city or an inn (the game's resting) and out of combat.
function K.AtRest()
	if call(g("InCombatLockdown")) or call(g("UnitAffectingCombat"), "player") then return false end
	local r = call(g("IsResting"))
	return r == true
end

-- The recipe of a timer this character knows (its name), or nil; an item timer: the item, when carried.
local function knowsRecipe(t)
	if t.item then return inBags(t.item) > 0 and t.name or nil end
	local ch = WG.Char and WG.Char()
	if not ch then return nil end
	local function match(n)
		return type(n) == "string" and (n == t.recipe or (t.prefix and n:sub(1, #t.prefix) == t.prefix))
	end
	for n in pairs(type(ch.cooldowns) == "table" and ch.cooldowns or {}) do if match(n) then return n end end
	for _, list in pairs(type(ch.recipes) == "table" and ch.recipes or {}) do
		for _, n in ipairs(type(list) == "table" and list or {}) do if match(n) then return n end end
	end
	return nil
end
K.KnowsRecipe = knowsRecipe

-- "1d 4h", "3h 20m", "12 min"
local function dhm(sec)
	sec = math.max(0, math.floor(sec))
	local d, h, m = math.floor(sec / 86400), math.floor(sec % 86400 / 3600), math.floor(sec % 3600 / 60)
	if d > 0 then return d .. "d " .. h .. "h" end
	if h > 0 then return h .. "h " .. m .. "m" end
	return math.max(1, m) .. " min"
end
K.DHM = dhm

function K.TimerRow(t, now)
	local recipe = knowsRecipe(t)
	if not recipe then return nil end
	if t.item then
		local left = cooldownLeft(t.item, now)
		local r = { slot = t.key, name = t.name, timer = t, recipe = recipe, icon = W.ItemIcon(t.item) }
		if left and left > 0 then r.state, r.left, r.text = "wait", left, dhm(left)
		else r.state, r.text = "up", "ready" end
		return r
	end
	local left
	local CS = g("C_Spell")
	local info = CS and CS.GetSpellCooldown and call(CS.GetSpellCooldown, t.spell)
	if type(info) == "table" and not secret(info.startTime) and not secret(info.duration) then
		local st0, dur = num(info.startTime), num(info.duration)
		if st0 and dur and st0 > 0 and dur > 60 then left = st0 + dur - now end
	end
	if not left then
		local ch = WG.Char()
		local at = nil
		for n, v in pairs(type(ch.cooldowns) == "table" and ch.cooldowns or {}) do
			if n == t.recipe or (t.prefix and type(n) == "string" and n:sub(1, #t.prefix) == t.prefix) then
				at = math.max(at or 0, num(v) or 0)
			end
		end
		left = at and (at - time()) or 0
	end
	local r = { slot = t.key, name = t.name, timer = t, recipe = recipe, icon = K.SpellIcon({ ids = { t.spell } }) }
	if left > 0 then
		r.state, r.left, r.text = "wait", left, dhm(left)
	else
		r.state, r.text = "cast", "ready"
	end
	return r
end

-- One chat line when you come to rest with a cooldown ready (once a session per cooldown, while it stays ready), so
-- a missed reminder is not only in a window you may have hidden. Follows the "Town check" setting.
K.nudged = {}
function K.RestNudge()
	if not K.AtRest() or not WG.UI().nudges then return end
	local now = clock()
	for _, t in ipairs(K.TIMERS) do
		local r = K.Tracked(t.key) and K.TimerRow(t, now)
		if r and r.state == "cast" and not K.nudged[t.key] then
			K.nudged[t.key] = true
			WG:Print(t.name .. " is ready to make.")
		elseif r and r.state == "wait" then
			K.nudged[t.key] = nil
		end
	end
end

-- The camp buff on you, if any: { left, what }.
function K.CampBuff(st, now)
	local a
	for _, id in ipairs(K.CAMP_AURAS.ids) do a = a or st.auras.byId[id] end
	for name in pairs(K.CAMP_AURAS.names) do a = a or st.auras.byName[name] end
	if not a then
		local sit = st.auras.byId[K.CAMP_SITTING.id] or st.auras.byName[K.CAMP_SITTING.name]
		if sit then return { left = math.huge, what = "sitting", sitting = true } end
		return nil
	end
	return { left = a.exp > 0 and a.exp - now or math.huge, what = a.n or "Camp" }
end

-- What you track (owner, Dec 31). WG.UI().kitTrack[key] = true / false; unset: on, except a spell marked `off`.
local function spellOf(key)
	for _, list in pairs(K.SPELLS) do
		for _, sp in ipairs(list) do if sp.key == key then return sp end end
	end
end

function K.Tracked(key)
	local t = WG.UI().kitTrack
	local v = nil
	if type(t) == "table" then v = t[key] end
	if v ~= nil then return v and true or false end
	local sp = spellOf(key)
	return not (sp and sp.off)
end

function K.SetTracked(key, on)
	local ui = WG.UI()
	if type(ui.kitTrack) ~= "table" then ui.kitTrack = {} end
	ui.kitTrack[key] = on and true or false
	K.dirty = true
	if K.frame and K.frame:IsShown() then K.Tick() end
end

-- Every row this character can have, for the picker: { key, name, kind = "spell" | "item" | "slot", on }, in the
-- window's order. Slots are the kit's for your class and level in either spec; spells the ones you know.
function K.Trackable()
	local out = {}
	local slots = K.Lines(nil, nil, nil)
	for _, slot in ipairs(K.ORDER) do
		local s = slots[slot]
		if s and #s.lines > 0 then
			table.insert(out, { key = slot, name = K.NAMES[slot], kind = "slot", on = K.Tracked(slot) })
		end
	end
	for _, k in ipairs(K.KEEP) do
		if inBags(k.item) > 0 then table.insert(out, { key = k.key, name = k.name, kind = "item", on = K.Tracked(k.key) }) end
	end
	for _, t in ipairs(K.TIMERS) do
		if knowsRecipe(t) then table.insert(out, { key = t.key, name = t.name, kind = "cooldown", on = K.Tracked(t.key) }) end
	end
	for _, sp in ipairs(K.SPELLS[class() or ""] or {}) do
		if K.Knows(sp.ids) then
			table.insert(out, { key = sp.key, name = sp.auras[1], kind = "spell", on = K.Tracked(sp.key) })
		end
	end
	return out
end

-- The picker: a small window of check boxes (/gl buffs track, the settings page, or right-click the kit check).
local PICK_ROW = 20
function K.Picker()
	local p = K.picker
	if not p then
		p = CreateFrame("Frame", "GoblinLedgerKitTrack", UIParent)
		K.picker = p
		W.Backdrop(p, 0.9)
		p:SetFrameStrata("DIALOG")
		p:SetPoint("CENTER")
		p:EnableMouse(true)
		p:SetMovable(true)
		p:RegisterForDrag("LeftButton")
		p:SetScript("OnDragStart", p.StartMoving)
		p:SetScript("OnDragStop", p.StopMovingOrSizing)
		p.title = W.Text(p, "GameFontNormal", "LEFT")
		p.title:SetPoint("TOPLEFT", p, "TOPLEFT", 10, -9)
		local close = W.Frame("Button", nil, p, "UIPanelCloseButton")
		close:SetPoint("TOPRIGHT", p, "TOPRIGHT", -2, -2)
		close:SetScript("OnClick", function() p:Hide() end)
		W.CloseOnEscape("GoblinLedgerKitTrack")
		p.boxes = {}
	end
	local list = K.Trackable()
	p.title:SetText(W.Color(LIGHT.YELLOW, "Kit check: what to track"))
	for i, t in ipairs(list) do
		local cb = p.boxes[i]
		if not cb then
			cb = W.Frame("CheckButton", nil, p, "UICheckButtonTemplate", "InterfaceOptionsCheckButtonTemplate")
			cb:SetSize(22, 22)
			cb:SetPoint("TOPLEFT", p, "TOPLEFT", 10, -28 - (i - 1) * PICK_ROW)
			cb.label = W.Text(cb, "GameFontHighlightSmall", "LEFT")
			cb.label:SetPoint("LEFT", cb, "RIGHT", 2, 1)
			cb:SetScript("OnClick", WG.Guard("kit track", function(self)
				K.SetTracked(self.key, self:GetChecked())
			end))
			p.boxes[i] = cb
		end
		cb.key = t.key
		local tag = t.kind == "spell" and " (spell)" or t.kind == "cooldown" and " (cooldown, in town)" or ""
		cb.label:SetText(t.name .. W.Color(LIGHT.GRAY, tag))
		cb:SetChecked(t.on)
		cb:Show()
	end
	for i = #list + 1, #p.boxes do p.boxes[i]:Hide() end
	p:SetSize(220, 40 + math.max(1, #list) * PICK_ROW)
	p:Show()
	return p, list
end

-- One chat line: what to take now (the rows that say "take"), and the potion's word.
function K.Summary()
	local d = K.Rows()
	if #d.rows == 0 then return nil end
	local take, low, cast, potion = {}, {}, {}, nil
	for _, r in ipairs(d.rows) do
		if r.slot == "potion" then
			potion = r.state == "wait" and ("potion " .. r.text) or (r.state == "ready" and "potion ready") or nil
		elseif r.spell then
			if r.state == "take" or r.state == "low" then table.insert(cast, r.name) end
		elseif r.state == "take" then
			table.insert(take, r.text)
		elseif r.state == "low" then
			table.insert(low, r.text)
		end
	end
	local parts = {}
	if #cast > 0 then table.insert(parts, "cast " .. table.concat(cast, ", ")) end
	if #take > 0 then table.insert(parts, table.concat(take, ", ")) end
	if #low > 0 then table.insert(parts, "low: " .. table.concat(low, ", ")) end
	if potion then table.insert(parts, potion) end
	if #parts == 0 then return nil end
	return "Kit check" .. (d.spec and (" (" .. d.spec:sub(1, 1):upper() .. d.spec:sub(2) .. ")") or "") .. ": "
		.. table.concat(parts, "; ") .. "."
end

function K.ChatLines()
	local d = K.Rows()
	if #d.rows == 0 then
		return { "Kit check: nothing for this spec." }
	end
	local out = { string.format("Kit check (%s%s):", d.spec or "all", d.chosen and ", set" or "") }
	for _, r in ipairs(d.rows) do table.insert(out, "  " .. r.name .. ": " .. W.Plain(r.text)) end
	if d.stale then table.insert(out, "  (combat: as of the pull)") end
	return out
end

-------------------------------------------------------------------------------- the window
local COLORS = { missing = RED, cast = LIGHT.YELLOW, could = LIGHT.GRAY, ready = LIGHT.GREEN, up = LIGHT.GREEN, low = LIGHT.YELLOW, take = RED, wait = LIGHT.GRAY, buy = LIGHT.GRAY, eating = LIGHT.YELLOW }
local ROW_H, WIDTH = 14, 190   -- small, out of the way in dungeons (owner, Dec 28)

local function specLabel(d)
	local s = d.spec and (d.spec:sub(1, 1):upper() .. d.spec:sub(2)) or "All"
	return s .. (d.chosen and "*" or "") .. (d.stale and " · combat" or "")
end

function K.Frame()
	if K.frame then return K.frame end
	local f = W.Frame("Frame", "GoblinLedgerKitCheck", UIParent, "BackdropTemplate")
	W.Backdrop(f, 0.55)
	f:SetFrameStrata("MEDIUM")
	f:SetClampedToScreen(true)
	f:SetMovable(true)
	f:EnableMouse(true)
	f:RegisterForDrag("LeftButton")
	f:SetScript("OnDragStart", function(self) self:StartMoving() end)
	f:SetScript("OnDragStop", WG.Guard("kit check drag", function(self)
		self:StopMovingOrSizing()
		W.SavePosition(self, "kitcheck")
	end))
	W.RestorePosition(f, "kitcheck", { "TOPLEFT", "TOPLEFT", 24, -220 }, WIDTH, 40)
	f.title = W.Text(f, "GameFontNormalSmall", "LEFT")
	f.title:SetPoint("TOPLEFT", f, "TOPLEFT", 6, -5)
	-- the spec word is a button: a click goes auto -> holy -> shadow -> auto
	f.spec = CreateFrame("Button", nil, f)
	f.spec:SetSize(90, 12)
	f.spec:SetPoint("TOPRIGHT", f, "TOPRIGHT", -32, -4)
	-- "+": what to track (the picker); a right-click anywhere on the window opens it too
	f.track = CreateFrame("Button", nil, f)
	f.track:SetSize(12, 12)
	f.track:SetPoint("TOPRIGHT", f, "TOPRIGHT", -18, -4)
	f.track.text = W.Text(f.track, "GameFontHighlightSmall", "CENTER")
	f.track.text:SetAllPoints()
	f.track.text:SetText(W.Color(LIGHT.GRAY, "+"))
	f.track:SetScript("OnClick", WG.Guard("kit check track", function() K.Picker() end))
	f:SetScript("OnMouseUp", WG.Guard("kit check menu", function(_, button)
		if button == "RightButton" then K.Picker() end
	end))
	f.spec.text = W.Text(f.spec, "GameFontHighlightSmall", "RIGHT")
	f.spec.text:SetAllPoints()
	f.spec:SetScript("OnClick", WG.Guard("kit check spec", function() K.CycleSpec() end))
	f.close = CreateFrame("Button", nil, f, "UIPanelCloseButton")
	f.close:SetSize(16, 16)
	f.close:SetPoint("TOPRIGHT", f, "TOPRIGHT", 0, 0)
	f.close:SetScript("OnClick", WG.Guard("kit check close", function()
		K.SetShown(false)
		WG:Print("kit check hidden; /gl buffs brings it back.")
	end))
	f.rows = {}
	for i = 1, K.ROW_CAP do
		local r = CreateFrame("Frame", nil, f)
		r:SetSize(WIDTH - 12, ROW_H)
		r:SetPoint("TOPLEFT", f, "TOPLEFT", 6, -17 - (i - 1) * ROW_H)
		r:EnableMouse(true)
		r.icon = r:CreateTexture(nil, "ARTWORK")
		r.icon:SetSize(12, 12)
		r.icon:SetPoint("LEFT", r, "LEFT", 0, 0)
		r.text = W.Text(r, "GameFontHighlightSmall", "LEFT")
		r.text:SetPoint("LEFT", r.icon, "RIGHT", 4, 0)
		r.text:SetPoint("RIGHT", r, "RIGHT", 0, 0)
		r:SetScript("OnEnter", WG.Guard("kit check tip", function(self) K.Tip(self) end))
		r:SetScript("OnLeave", function() if GameTooltip then GameTooltip:Hide() end end)
		r:Hide()
		f.rows[i] = r
	end
	f.note = W.Text(f, "GameFontDisableSmall", "LEFT")
	f:SetScale(WG.UI().scale or 1)
	f:Hide()
	K.frame = f
	return f
end

function K.SpellIcon(sp)
	local CS = g("C_Spell")
	local icon = CS and CS.GetSpellTexture and call(CS.GetSpellTexture, sp.ids[1])
	if icon == nil then icon = call(g("GetSpellTexture"), sp.ids[1]) end
	return not secret(icon) and icon or nil
end

function K.Tip(row)
	local r = row.data
	if not (r and GameTooltip) then return end
	GameTooltip:SetOwner(row, "ANCHOR_RIGHT")
	if r.keep then
		GameTooltip:AddLine(r.keep.itemName, 1, 1, 1)
		GameTooltip:AddLine("In bags: " .. inBags(r.keep.item), 0.7, 0.7, 0.7)
	elseif r.timer then
		GameTooltip:AddLine(r.recipe or r.timer.name, 1, 1, 1)
		GameTooltip:AddLine(r.state == "wait" and ("Ready in " .. r.text) or "Ready", 0.7, 0.7, 0.7)
	elseif r.spell then
		GameTooltip:AddLine(r.spell.auras[1], 1, 1, 1)
	elseif r.line then
		GameTooltip:AddLine(r.line.n, 1, 1, 1)
		GameTooltip:AddLine("In bags: " .. inBags(r.line.i), 0.7, 0.7, 0.7)
	end
	GameTooltip:Show()
end

function K.Draw()
	local f = K.frame
	if not (f and f:IsShown()) then return end
	local d = K.Rows()
	f.title:SetText(W.Color(LIGHT.YELLOW, "Kit"))
	f.spec.text:SetText(W.Color(LIGHT.GRAY, specLabel(d)))
	local n = 0
	for i, row in ipairs(f.rows) do
		local r = d.rows[i]
		row.data = r
		if r then
			n = i
			row.icon:SetTexture(r.icon or (r.spell and K.SpellIcon(r.spell)) or W.QUESTION)
			row.text:SetText(W.Color(LIGHT.GRAY, r.name .. ": ") .. W.Color(COLORS[r.state] or LIGHT.WHITE, r.text))
			row:Show()
		else
			row:Hide()
		end
	end
	local h = 22 + n * ROW_H
	if n == 0 then
		f.note:SetText(d.hidden and d.hidden > 0 and "all up" or "nothing for this spec")
		h = h + 12
	else
		f.note:SetText("")
	end
	f.note:SetPoint("TOPLEFT", f, "TOPLEFT", 6, -18 - n * ROW_H)
	f:SetHeight(h)
end

-- Redraw each second while shown; read buffs and items again when the game said they changed (K.dirty).
function K.Tick()
	if K.dirty and K.state and clock() - K.state.at < K.READ_GAP then return K.Draw() end
	if K.dirty then K.Read() end
	K.Draw()
end

function K.ResetPosition()
	WG.UI().frames.kitcheck = nil
	if K.frame then W.RestorePosition(K.frame, "kitcheck", { "TOPLEFT", "TOPLEFT", 24, -220 }, WIDTH, K.frame:GetHeight()) end
end

function K.SetShown(on)
	WG.UI().kitCheck = on and true or false
	K.Apply()
end

-- Show the window when it is on and this character has a slot at its level; start or stop the ticker with it.
function K.Apply()
	local want = WG.UI().kitCheck and next(K.Lines()) ~= nil
	local f = K.frame or (want and K.Frame()) or nil
	if not f then return end
	if want then
		f:SetScale(WG.UI().scale or 1)
		f:Show()
		K.dirty = true
		K.Tick()
		if not K.ticker and C_Timer and C_Timer.NewTicker then
			K.ticker = C_Timer.NewTicker(1, WG.Guard("kit check tick", K.Tick))
		end
	else
		f:Hide()
		if K.ticker then K.ticker:Cancel(); K.ticker = nil end
	end
end

function K.CycleSpec()
	local cur = WG.UI().kitSpec or "auto"
	local nxt = "auto"
	for i, s in ipairs(K.SPECS) do if s == cur then nxt = K.SPECS[i % #K.SPECS + 1] end end
	return K.SetSpec(nxt)
end

function K.SetSpec(s)
	s = tostring(s or ""):lower()
	if s == "" or s == "auto" then WG.UI().kitSpec = nil else WG.UI().kitSpec = s end
	K.dirty = true
	if K.frame and K.frame:IsShown() then K.Tick() end
	local spec, chosen = K.Spec()
	return "kit check: " .. (chosen and (spec .. " (set by hand; /gl buffs auto follows your talents)")
		or ("following your talents" .. (spec and (", now " .. spec) or "")))
end

-- /gl buffs: show or hide; /gl buffs holy|shadow|auto: the spec; /gl buffs list: the rows in chat.
function K.Command(rest)
	rest = tostring(rest or ""):lower():gsub("^%s+", ""):gsub("%s+$", "")
	if rest == "" then
		K.SetShown(not (K.frame and K.frame:IsShown()))
		if not (K.frame and K.frame:IsShown()) and WG.UI().kitCheck then
			WG:Print("kit check: nothing on your kits has a slot for this character at its level.")
		end
		return
	end
	local tkey = rest:match("^track%s+(%S+)$")
	if rest == "track" then
		K.Picker()
		return
	elseif tkey then
		for _, t in ipairs(K.Trackable()) do
			if t.key == tkey:lower() then
				K.SetTracked(t.key, not t.on)
				WG:Print("kit check: " .. t.name .. (t.on and " not tracked." or " tracked."))
				return
			end
		end
		WG:Print("kit check: no row called " .. tkey .. ". /gl buffs track opens the list.")
		return
	end
	if rest == "full" or rest == "compact" then
		WG.UI().kitFull = rest == "full" or nil
		K.dirty = true
		if K.frame and K.frame:IsShown() then K.Tick() end
		WG:Print(rest == "full" and "kit check: every row." or "kit check: only what needs you, and the potion.")
		return
	end
	if rest == "list" then
		K.dirty = true
		for _, l in ipairs(K.ChatLines()) do WG:Print(l) end
		return
	end
	if rest == "auto" or rest == "holy" or rest == "shadow" or rest == "discipline" or rest == "fire" or rest == "frost"
		or rest == "arcane" then
		WG:Print(K.SetSpec(rest))
		return
	end
	WG:Print("/gl buffs shows or hides the kit check; /gl buffs holy, shadow or auto picks the lists; /gl buffs full or compact; /gl buffs track chooses the rows; /gl buffs list prints them.")
end

-------------------------------------------------------------------------------- events
-- Entering a dungeon or raid: one chat line with what to take, when something is missing (the nudges setting).
function K.OnInstance()
	if not (WG.UI().nudges and WG.UI().kitCheck) then return end
	local inside, kind = call(g("IsInInstance"))
	if not inside or (kind ~= "party" and kind ~= "raid") then return end
	K.Read()
	local line = K.Summary()
	if line then WG:Print(line) end
end

local frame = CreateFrame("Frame")
frame:SetScript("OnEvent", function(_, event, a1, a2, a3)
	local ok, err = pcall(function()
		if event == "UNIT_SPELLCAST_SUCCEEDED" then
			if a1 ~= "player" or secret(a3) or not num(a3) then return end
			-- a potion or an oil you used: the potion's 2-minute timer, the oil's enchant to learn
			local slots = K.Lines(nil, nil, nil)
			for _, slot in ipairs({ "potion", "oil" }) do
				for _, l in ipairs(slots[slot] and slots[slot].all or {}) do
					local sp = itemSpell(l.i)
					if sp and sp.id == a3 then
						if slot == "potion" then K.potionAt = clock() else K.pendingOil = { item = l.i, at = clock() } end
					end
				end
			end
			K.dirty = true
		elseif event == "UNIT_AURA" or event == "UNIT_INVENTORY_CHANGED" then
			if a1 == "player" then K.dirty = true end
		elseif event == "PLAYER_REGEN_ENABLED" then
			K.dirty = true
			if K.frame and K.frame:IsShown() then K.Read(); K.Draw() end
		elseif event == "PLAYER_UPDATE_RESTING" then
			K.dirty = true
			if K.frame and K.frame:IsShown() then K.Tick() end
			K.RestNudge()
		elseif event == "PLAYER_LOGIN" then
			K.Apply()
		elseif event == "PLAYER_ENTERING_WORLD" then
			K.dirty = true
			K.Apply()
			K.OnInstance()
			K.RestNudge()
		elseif event == "PLAYER_LEVEL_UP" or event == "ACTIVE_TALENT_GROUP_CHANGED" or event == "TRAIT_CONFIG_UPDATED"
			or event == "PLAYER_TALENT_UPDATE" then
			K.dirty = true
			-- Traits.lua reads the new talents a few seconds later; look again after it
			WG.After(4, "kit check spec", function() K.dirty = true; K.Apply() end)
		else
			K.dirty = true
		end
	end)
	if not ok and WG.ReportError then WG:ReportError("kit check", err) end
end)
for _, e in ipairs({ "PLAYER_LOGIN", "PLAYER_ENTERING_WORLD", "UNIT_AURA", "UNIT_INVENTORY_CHANGED", "BAG_UPDATE_DELAYED",
	"BAG_UPDATE_COOLDOWN", "SPELL_UPDATE_COOLDOWN", "UNIT_SPELLCAST_SUCCEEDED", "PLAYER_REGEN_ENABLED", "PLAYER_LEVEL_UP",
	"ACTIVE_TALENT_GROUP_CHANGED", "TRAIT_CONFIG_UPDATED", "PLAYER_TALENT_UPDATE", "PLAYER_UPDATE_RESTING" }) do
	pcall(frame.RegisterEvent, frame, e)
end
