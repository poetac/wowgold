# ruff: noqa: F811  (pytest fixtures imported from test_addon are parameters here by design)
"""Legacy points, achievements and explored zones (Character.lua, 0.9.2): read only, into the character record,
through the sync into the inventory, and out as `wowgold legacy`'s page. The mock answers the calls the Forever
client's own Legacy window makes (Blizzard_LegacySystem, build 71542)."""

import pytest

pytest.importorskip("lupa")

from test_addon import _to_py, login, to_lua, wow  # noqa: E402,F401

from wowgold import ledger, legacy  # noqa: E402
from wowgold.store import Store  # noqa: E402

CLIENT = r"""
Constants = { LegacyConsts = { LEGACY_REWARD_TRACK_FACTION_ID = 2802, LEGACY_POINTS_TRAIT_CURRENCY_ID = 4225,
  LEGACY_TREE_PROFESSIONS_ID = 1187, LEGACY_TREE_ADVENTURE_ID = 1188, LEGACY_TREE_PROGRESSION_ID = 1189 } }
RENOWN = 7
C_MajorFactions = { GetCurrentRenownLevel = function(f) assert(f == 2802); return RENOWN end }
SPENT = { [1187] = 3, [1188] = 2, [1189] = 0 }
C_Traits = {
  GetMaxAvailableTraitCurrency = function(cur, limit) assert(cur == 4225 and limit == false); return 65 end,
  GetConfigIDByTreeID = function(tree) return tree + 10000 end,
  GetTreeCurrencyInfo = function(config, tree, staged) assert(config == tree + 10000)
    return { { traitCurrencyID = 4225, quantity = 2, spent = 5, spentInTree = SPENT[tree] } } end,
  GetTraitCurrencyForAchievement = function(cur, id) return LP[id] or 0 end,
}
LP = { [501] = 1, [502] = 1, [503] = 1 }
-- category -> achievements {id, name, completed, earned by me, month, day, year, criteria {name, done, have, need}}
CATS = { 15581, 97 }
CAT = { [15581] = { "Priest", -1 }, [97] = { "Exploration", -1 } }
ACH = {
  [15581] = {
    { 501, "Expert Enchanter", true, true, 12, 14, 26, {} },
    { 502, "Artisan Enchanter", false, false, nil, nil, nil, { { "Enchanting skill", false, 200, 300 } } },
    { 503, "Explorer", false, false, nil, nil, nil, { { "Explore Kalimdor", false }, { "Explore Eastern Kingdoms", false } } },
  },
  [97] = {
    { 601, "Explore Tirisfal Glades", true, true, 11, 5, 26, { { "Brill", true }, { "Deathknell", true } } },
    { 602, "Explore Tanaris", false, false, nil, nil, nil, { { "Gadgetzan", true }, { "Lost Rigger Cove", false }, { "Uldum", false } } },
    { 603, "Explore Elwynn Forest", true, false, 11, 20, 26, { { "Goldshire", false }, { "Northshire", false } } },
    { 604, "Explore Kalimdor", false, false, nil, nil, nil, { { "Explore Tanaris", false } } },
  },
}
BYID = {}
for _, list in pairs(ACH) do for _, a in ipairs(list) do BYID[a[1]] = a end end
function GetCategoryList() return CATS end
function GetCategoryInfo(c) return CAT[c][1], CAT[c][2], 0 end
function GetCategoryNumAchievements(c, all) return #ACH[c], 0, 0 end
function GetAchievementInfo(c, i) local a = ACH[c][i]
  return a[1], a[2], 0, a[3], a[5], a[6], a[7], "what to do", 0, 1, "", false, a[4], nil end
function GetAchievementNumCriteria(id) return #BYID[id][8] end
function GetAchievementCriteriaInfo(id, j) local k = BYID[id][8][j]
  return k[1], 0, k[2], k[3] or (k[2] and 1 or 0), k[4] or 1, "", 0, 0 end
Enum = { UIMapType = { Zone = 3 } }
ZONES = { { mapID = 1420, name = "Tirisfal Glades" }, { mapID = 1446, name = "Tanaris" }, { mapID = 1429, name = "Elwynn Forest" } }
OVERLAYS = { [1420] = 9, [1446] = 2 }
C_Map = { GetMapChildrenInfo = function(root, kind, all) if root == 947 and kind == 3 and all then return ZONES end end }
C_MapExplorationInfo = { GetExploredMapTextures = function(id)
  local t = {}; for i = 1, OVERLAYS[id] or 0 do t[i] = { textureWidth = 1 } end; return t end }
"""


def char(wow):
    return _to_py(wow.eval("WowGoldDB"))["chars"]["Ada-Normal"]


def test_legacy_points_achievements_and_explored_zones_reach_the_character_record(wow):
    wow.execute(CLIENT)
    login(wow)
    ch = char(wow)
    assert ch["legacy"] == {"e": 7, "max": 65, "q": 2, "s": 5, "t": {1187: 3, 1188: 2, 1189: 0}}
    a = ch["ach"]["a"]
    assert set(a) == {501, 502, 503, 601, 602, 603, 604}
    assert a[501] == {"n": "Expert Enchanter", "c": 15581, "d": 1, "me": 1, "lp": 1, "on": "26-12-14"}
    assert a[502]["k"] == [0, 1] and a[502]["m"] == [{"n": "Enchanting skill", "q": 200, "r": 300}] and "d" not in a[502]
    assert a[602]["k"] == [1, 3] and [m["n"] for m in a[602]["m"]] == ["Lost Rigger Cove", "Uldum"] and "lp" not in a[602]
    # done on the account by another character: the areas this one still lacks are kept
    assert a[603]["d"] == 1 and "me" not in a[603] and len(a[603]["m"]) == 2
    assert "k" not in a[601]
    assert ch["ach"]["cats"][97] == {"n": "Exploration", "p": -1}
    assert ch["explored"] == {1420: {"n": "Tirisfal Glades", "o": 9}, 1446: {"n": "Tanaris", "o": 2},
                              1429: {"n": "Elwynn Forest", "o": 0}}
    assert ch["sheetApi"]["legacy"] == "renown+C_Traits" and ch["sheetApi"]["ach"] == "GetAchievementInfo 7"
    assert ch["sheetApi"]["explored"] == "C_MapExplorationInfo 3"
    assert ch["legacyAt"] and ch["achAt"] and ch["exploredAt"]
    assert not _to_py(wow.eval("WowGoldDB.uiErrors"))


def test_the_readings_follow_what_he_earns(wow):
    wow.execute(CLIENT)
    g = login(wow)
    wow.execute("BYID[602][8][2][2] = true; OVERLAYS[1446] = 3; RENOWN = 8")
    g.FIRE("CRITERIA_EARNED", 602, "Lost Rigger Cove", False)
    g.FIRE("MAP_EXPLORATION_UPDATED")
    ch = char(wow)
    assert ch["ach"]["a"][602]["k"] == [2, 3] and ch["explored"][1446]["o"] == 3 and ch["legacy"]["e"] == 8
    wow.execute("BYID[602][3] = true; BYID[602][4] = true; BYID[602][5] = 12; BYID[602][6] = 19; BYID[602][7] = 26")
    g.FIRE("ACHIEVEMENT_EARNED", 602, False)
    assert char(wow)["ach"]["a"][602] == {"n": "Explore Tanaris", "c": 97, "d": 1, "me": 1, "on": "26-12-19"}


def test_a_client_that_has_not_loaded_them_keeps_the_last_reading(wow):
    wow.execute(CLIENT)
    g = login(wow)
    wow.execute("function GetCategoryNumAchievements() return 0 end; ZONES = {}")
    g.FIRE("ACHIEVEMENT_EARNED", 1)
    g.FIRE("MAP_EXPLORATION_UPDATED")
    ch = char(wow)
    assert len(ch["ach"]["a"]) == 7 and len(ch["explored"]) == 3
    assert ch["sheetApi"]["ach"] == "empty" and ch["sheetApi"]["explored"] == "no zones"


def test_a_call_that_throws_costs_one_achievement_not_the_list(wow):
    wow.execute(CLIENT)
    wow.execute("local real = GetAchievementCriteriaInfo; "
                "function GetAchievementCriteriaInfo(id, j) if id == 602 then error('secret') end return real(id, j) end; "
                "local info = GetAchievementInfo; "
                "function GetAchievementInfo(c, i) if c == 15581 and i == 2 then error('boom') end return info(c, i) end")
    login(wow)
    a = char(wow)["ach"]["a"]
    assert set(a) == {501, 503, 601, 602, 603, 604} and a[602]["k"] == [0, 3] and "m" not in a[602]
    assert not _to_py(wow.eval("WowGoldDB.uiErrors"))


def test_nothing_here_tracks_searches_or_spends():
    """Read only: no call that tracks an achievement, sets the achievement search, or buys or refunds a Legacy node."""
    import re

    from test_addon import ADDON

    src = (ADDON / "Character.lua").read_text(encoding="utf-8")
    assert not re.search(r"\b(AddTrackedAchievement|SetAchievementSearchString|PurchaseRank|RefundRank|CommitConfig|"
                         r"SetSelection|ResetTree|StageConfig)\b", src)


def _inventory(wow, tmp_path):
    g = wow.globals()
    g.FIRE("PLAYER_LOGOUT")
    store = Store(tmp_path / "data", tmp_path / "cache")
    sv = store.root / "sync" / "acct-test" / "WowGold.lua"
    sv.parent.mkdir(parents=True)
    sv.write_text("WowGoldDB = " + to_lua(_to_py(g.WowGoldDB)) + "\n", encoding="utf-8")
    ledger.ingest_sync(store)
    return store.read_json("ledger/inventory.json")


def test_the_sync_keeps_them_and_the_page_reads_them(wow, tmp_path):
    wow.execute(CLIENT)
    login(wow)
    ch = _inventory(wow, tmp_path)["chars"]["Ada-Normal"]
    assert ch["legacy"] == {"earned": 7, "max": 65, "unspent": 2, "spent": 5, "trees": {"1187": 3, "1188": 2, "1189": 0}}
    assert ch["ach"]["list"]["501"] == {"name": "Expert Enchanter", "done": True, "mine": True, "cat": 15581,
                                        "points": 1, "on": "2026-12-14"}
    assert ch["ach"]["list"]["502"]["missing"] == [{"name": "Enchanting skill", "have": 200, "need": 300}]
    assert ch["ach"]["list"]["602"]["criteria"] == [1, 3]
    assert ch["ach"]["cats"]["97"] == {"name": "Exploration", "parent": -1}
    assert ch["explored"]["1429"] == {"name": "Elwynn Forest", "areas": 0}
    r = legacy.summary(ch)
    assert r["points"]["earned"] == 7 and r["challenges"]["points_done"] == 1 and r["challenges"]["points_open"] == 2
    e = r["explorer"]
    assert [z["zone"] for z in e["mine"]] == ["Tirisfal Glades"] and [z["zone"] for z in e["open"]] == ["Tanaris"]
    assert [z["zone"] for z in e["other"]] == ["Elwynn Forest"] and [z["zone"] for z in e["rollups"]] == ["Kalimdor"]
    assert r["maps"]["blank"] == ["Elwynn Forest"]
    text = legacy.render(r)
    assert "7 earned of 65, 5 spent and 2 unspent on this character" in text
    assert "1 done (1 points), 2 open (2 points)." in text
    assert "- Artisan Enchanter [Priest]: 200 of 300" in text and "- Explorer [Priest]: 0 of 2" in text
    assert "1 of 3 zones explored on this character, 1 open, 1 done only on another character." in text
    assert "- Tanaris (1 of 3): Lost Rigger Cove, Uldum" in text
    assert "- Elwynn Forest (another character has it; 0 of 2 here): Goldshire, Northshire" in text
    assert "2 of 3 zone maps have something uncovered. Still blank: Elwynn Forest." in text


def test_before_the_first_sync_the_page_says_so():
    text = legacy.render(legacy.summary({"name": "Ada", "level": 47}))
    assert "Not synced yet" in text and "0.9.2" in text


def test_an_older_upload_never_takes_them_back_and_bad_values_are_left_out():
    merged: dict = {}
    ledger._merge_char(merged, {"legacy": {"e": 7}, "legacyAt": 200, "explored": {1446: {"n": "Tanaris", "o": 2}},
                                "exploredAt": 200, "achAt": 200,
                                "ach": {"a": {602: {"n": "Explore Tanaris", "k": [1, 3], "on": "26-13-40",
                                                    "m": [{"n": "Uldum"}, {"q": 1}, "x"]}, "x": {"n": "bad id"}}}})
    ledger._merge_char(merged, {"legacy": {"e": 3}, "legacyAt": 100, "explored": {1446: {"o": "many"}}, "exploredAt": 300,
                                "ach": {"a": {}}, "achAt": 300})
    assert merged["legacy"] == {"earned": 7} and merged["explored"]["1446"]["areas"] == 2
    assert merged["ach"]["list"] == {"602": {"name": "Explore Tanaris", "done": False, "mine": False,
                                             "criteria": [1, 3], "missing": [{"name": "Uldum"}]}}
    assert merged["achAt"] == 200


def test_zone_achievements_under_other_names_are_found_by_their_category():
    ch = {"achAt": 1, "ach": {"cats": {"97": {"name": "Exploration"}, "5": {"name": "Priest"}},
                              "list": {"1": {"name": "Tanaris Cartographer", "cat": 97, "done": False, "mine": False},
                                       "2": {"name": "Expert Enchanter", "cat": 5, "done": True, "mine": True}}}}
    assert [z["zone"] for z in legacy.summary(ch)["explorer"]["open"]] == ["Tanaris Cartographer"]
