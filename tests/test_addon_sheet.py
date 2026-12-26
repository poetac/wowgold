# ruff: noqa: F811  (pytest fixtures imported from test_addon are parameters here by design)
"""The character sheet (Character.lua): gear, talents and currencies reach the character record, read only, and a
client without one of the calls says so instead of failing. Also: a profession window that isn't his (a link in
chat, a guild list, an NPC crafter) never writes recipes onto his character."""

import pytest

pytest.importorskip("lupa")

from test_addon import _to_py, login, wow  # noqa: E402,F401

SHEET = r"""
GEAR = {
  [1] = { id = 9999, ench = 0, name = "Cassandra's Grace", q = 2, tip = { "Cassandra's Grace", "Equip: Increases healing done by spells and effects by up to 44." } },
  [5] = { id = 10041, ench = 1883, name = "Dreamweave Vest", q = 2, tip = { "Dreamweave Vest", "+12 Intellect" }, d = 40, dm = 80 },
  [16] = { id = 1, ench = 0, name = "Staff", q = 3, tip = { "Increases healing done by up to 20 and damage done by up to 7 for all magical spells and effects." } },
}
function GetInventoryItemLink(unit, slot)
  local g = GEAR[slot]
  if g then return "|cff1eff00|Hitem:" .. g.id .. ":" .. g.ench .. "::::::::|h[" .. g.name .. "]|h|r" end
end
function GetInventoryItemID(unit, slot) return GEAR[slot] and GEAR[slot].id end
function GetInventoryItemQuality(unit, slot) return GEAR[slot] and GEAR[slot].q end
function GetInventoryItemDurability(slot) local g = GEAR[slot]; if g and g.d then return g.d, g.dm end end
C_TooltipInfo = { GetInventoryItem = function(unit, slot)
  local g = GEAR[slot]; if not g then return nil end
  local lines = {}; for _, t in ipairs(g.tip) do table.insert(lines, { leftText = t }) end
  return { lines = lines } end }
TREES = { { "Discipline", { { "Unbreakable Will", 0 }, { "Improved Power Word: Fortitude", 2 } } },
          { "Holy", { { "Healing Focus", 2 }, { "Improved Renew", 3 }, { "Holy Specialization", 5 }, { "Spiritual Healing", 5 } } },
          { "Shadow", {} } }
FREE = 1
function GetNumTalentTabs() return #TREES end
function GetTalentTabInfo(t) return TREES[t][1], "icon", 0, "file" end
function GetNumTalents(t) return #TREES[t][2] end
function GetTalentInfo(t, i) local x = TREES[t][2][i]; return x[1], "icon", 1, 1, x[2], 5 end
function UnitCharacterPoints() return FREE end
CURRENCIES = { { name = "Supplies", isHeader = true }, { name = "Merchant's Favor", quantity = 340, maxQuantity = 0, id = 3402 } }
C_CurrencyInfo = {
  GetCurrencyListSize = function() return #CURRENCIES end,
  GetCurrencyListInfo = function(i) local c = CURRENCIES[i]
    return { name = c.name, isHeader = c.isHeader or false, quantity = c.quantity, maxQuantity = c.maxQuantity } end,
  GetCurrencyListLink = function(i) local c = CURRENCIES[i]; return c.id and ("|cffffffff|Hcurrency:" .. c.id .. ":0|h[x]|h|r") or nil end,
  GetCurrencyInfo = function(id) for _, c in ipairs(CURRENCIES) do if c.id == id then return { name = c.name, quantity = c.quantity, maxQuantity = c.maxQuantity } end end end,
}
"""


def char(wow):
    return _to_py(wow.eval("WowGoldDB"))["chars"]["Ada-Normal"]


def test_gear_talents_and_merchants_favor_reach_the_character_record(wow):
    wow.execute(SHEET)
    login(wow)
    ch = char(wow)
    gear = ch["gear"]
    assert set(gear) == {1, 5, 16}
    assert gear[1] == {"i": 9999, "n": "Cassandra's Grace", "h": 44, "q": 2}
    assert gear[5]["e"] == 1883 and gear[5]["d"] == 40 and gear[5]["dm"] == 80 and "h" not in gear[5]
    assert gear[16]["h"] == 20
    t = ch["talents"]
    assert [x["n"] for x in t["tabs"]] == ["Discipline", "Holy", "Shadow"]
    assert [x["p"] for x in t["tabs"]] == [2, 15, 0] and t["free"] == 1 and t["spent"] == 17
    assert t["tabs"][1]["r"]["Spiritual Healing"] == 5 and "Unbreakable Will" not in t["tabs"][0]["r"]
    assert ch["currency"][3402] == {"n": "Merchant's Favor", "q": 340, "m": 0}
    api = {k: ch["sheetApi"][k] for k in ("gear", "talents", "currency", "legacy", "ach", "explored")}
    assert api == {"gear": "GetInventoryItemLink+C_TooltipInfo", "talents": "GetTalentInfo",
                   "currency": "C_CurrencyInfo", "legacy": "missing", "ach": "missing", "explored": "missing"}
    assert ch["gearAt"] and ch["talentsAt"] and ch["currencyAt"]


def test_the_sheet_follows_changes(wow):
    wow.execute(SHEET)
    g = login(wow)
    wow.execute("GEAR[1] = nil; GEAR[7] = { id = 5, ench = 0, name = 'Pants', q = 2, tip = { '+15 Healing' } }")
    g.FIRE("PLAYER_EQUIPMENT_CHANGED", 1, True)
    assert set(char(wow)["gear"]) == {5, 7, 16} and char(wow)["gear"][7]["h"] == 15
    wow.execute("TREES[2][2][1][2] = 3; FREE = 0")
    g.FIRE("CHARACTER_POINTS_CHANGED", -1)
    assert char(wow)["talents"]["tabs"][1]["p"] == 16 and char(wow)["talents"]["free"] == 0
    wow.execute("CURRENCIES[2].quantity = 520")
    g.FIRE("CURRENCY_DISPLAY_UPDATE")
    assert char(wow)["currency"][3402]["q"] == 520


def test_a_folded_currency_is_still_read_by_id(wow):
    wow.execute(SHEET)
    wow.execute("C_CurrencyInfo.GetCurrencyListSize = function() return 1 end")
    login(wow)
    assert char(wow)["currency"][3402]["q"] == 340


def test_a_client_without_the_calls_says_so_and_keeps_going(wow):
    """No gear, talent or currency API at all: nothing recorded, nothing thrown, sheetApi names what is missing."""
    wow.execute("GetInventoryItemLink = nil; GetInventoryItemID = nil; GetNumTalentTabs = nil; GetTalentInfo = nil; "
                "C_CurrencyInfo = nil; GetCurrencyInfo = nil; GetCurrencyListSize = nil")
    login(wow)
    ch = char(wow)
    # every reading says so for itself (the sheet, Legacy, and since 0.11.0 the quest log, perks, stats and the rest)
    assert set(ch["sheetApi"]) >= {"gear", "talents", "currency", "legacy", "ach", "explored", "questlog", "perks"}
    assert set(ch["sheetApi"].values()) == {"missing"}
    assert not {"gear", "talents", "currency", "legacy", "ach", "explored", "questlog", "perks", "stats"} & set(ch)
    assert not _to_py(wow.eval("WowGoldDB.uiErrors"))


def test_an_empty_reading_keeps_the_last_gear(wow):
    """A character the client hasn't finished loading reads every slot empty: the last reading stays."""
    wow.execute(SHEET)
    g = login(wow)
    wow.execute("GEAR = {}")
    g.FIRE("PLAYER_EQUIPMENT_CHANGED", 1, False)
    assert set(char(wow)["gear"]) == {1, 5, 16}


def test_the_healing_line_is_read_in_both_wordings(wow):
    h = wow.eval("WowGold.Sheet.HealingIn")
    assert h("Equip: Increases healing done by spells and effects by up to 33.") == 33
    assert h("Equip: Increases healing done by up to 42 and damage done by up to 14 for all magical spells.") == 42
    assert h("+22 Healing Spells") == 22
    assert h("Equip: Increases damage done by Shadow spells by up to 10.") is None


def test_a_set_bonus_line_is_not_the_items_own_healing(wow):
    # Dec 25, 2026: each Devout piece read 29 (11 of its own and the grey 3-piece line's 18).
    is_set = wow.eval("WowGold.Sheet.IsSetLine")
    assert is_set("(3) Set: Increases damage and healing done by magical spells and effects by up to 18.")
    assert is_set("(4) Set : Increases healing done by up to 26 and damage done by up to 9 for all magical spells.")
    assert is_set("Set: Increases healing done by up to 44 and damage done by up to 15.")
    assert not is_set("Equip: Increases healing done by up to 11 and damage done by up to 4 for all magical spells.")
    assert not is_set("Devout Vestments (2/8)") and not is_set(None)


TRADE = r"""
LINKED = false
C_TradeSkillUI = {
  GetAllRecipeIDs = function() return { 1, 2 } end,
  GetRecipeInfo = function(id) return { name = id == 1 and "Enchant Bracer - Minor Health" or "Runed Copper Rod", learned = true } end,
  GetBaseProfessionInfo = function() return { professionName = PROF_NAME } end,
  IsTradeSkillLinked = function() return LINKED end,
}
PROF_NAME = "Enchanting"
"""


def test_someone_elses_profession_window_writes_no_recipes(wow):
    wow.execute(TRADE)
    wow.execute('PROFS[1] = {"Enchanting", nil, 40, 75}')
    g = login(wow)
    wow.execute("LINKED = true")
    g.FIRE("TRADE_SKILL_SHOW")
    assert not char(wow).get("recipes")
    # his own window: kept
    wow.execute("LINKED = false")
    g.FIRE("TRADE_SKILL_SHOW")
    assert char(wow)["recipes"]["Enchanting"] == ["Enchant Bracer - Minor Health", "Runed Copper Rod"]


def test_a_profession_he_does_not_have_writes_no_recipes_and_old_ones_go(wow):
    """An NPC crafter or a window the link flags miss: the profession must be one of his own."""
    wow.execute(TRADE)
    g = login(wow)   # his professions: Herbalism, Skinning, Fishing, Cooking
    g.FIRE("TRADE_SKILL_SHOW")
    assert not char(wow).get("recipes")
    # recipes an older version wrote from someone's window are dropped at the next profession read
    wow.execute('WowGoldDB.chars["Ada-Normal"].recipes = { Enchanting = { "x" }, Cooking = { "Roast Raptor" } }')
    g.FIRE("SKILL_LINES_CHANGED")
    assert char(wow)["recipes"] == {"Cooking": ["Roast Raptor"]}


def test_the_sheet_survives_the_sync_into_the_inventory(wow, tmp_path):
    """Addon -> SavedVariables -> upload -> ingest_sync: gear, talents and Merchant's Favor land in the inventory,
    the addon's version with them, and recipes under a profession he doesn't have are dropped."""
    from test_addon import to_lua

    from wowgold import ledger
    from wowgold.store import Store

    wow.execute(SHEET)
    g = login(wow)
    wow.execute('WowGoldDB.chars["Ada-Normal"].recipes = { Enchanting = { "x" }, Cooking = { "Roast Raptor" } }')
    g.FIRE("PLAYER_LOGOUT")
    store = Store(tmp_path / "data", tmp_path / "cache")
    sv = store.root / "sync" / "acct-test" / "WowGold.lua"
    sv.parent.mkdir(parents=True)
    sv.write_text("WowGoldDB = " + to_lua(_to_py(g.WowGoldDB)) + "\n", encoding="utf-8")
    ledger.ingest_sync(store)
    inv = store.read_json("ledger/inventory.json")
    ch = inv["chars"]["Ada-Normal"]
    assert inv["addon_version"] == "0.11.2"
    assert ch["gear"]["1"] == {"item": 9999, "name": "Cassandra's Grace", "healing": 44, "quality": 2}
    assert ch["gear"]["5"]["enchant"] == 1883
    assert [(t["name"], t["points"]) for t in ch["talents"]["trees"]] == [("Discipline", 2), ("Holy", 15), ("Shadow", 0)]
    assert ch["talents"]["free"] == 1 and ch["talents"]["trees"][1]["ranks"]["Improved Renew"] == 3
    assert ch["currency"]["3402"] == {"name": "Merchant's Favor", "quantity": 340}
    assert ch["sheetApi"]["talents"] == "GetTalentInfo"
    assert ch["recipes"] == {"Cooking": ["Roast Raptor"]}


def test_an_older_upload_never_takes_the_sheet_back():
    from wowgold.ledger import _merge_char

    merged = {}
    _merge_char(merged, {"gear": {1: {"i": 5, "h": 10}}, "gearAt": 200, "currency": {3402: {"q": 9}}, "currencyAt": 200})
    _merge_char(merged, {"gear": {1: {"i": 4}}, "gearAt": 100, "currency": {3402: {"q": "lots"}}, "currencyAt": 300})
    assert merged["gear"] == {"1": {"item": 5, "healing": 10}} and merged["currency"]["3402"]["quantity"] == 9
