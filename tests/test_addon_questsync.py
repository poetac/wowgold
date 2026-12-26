# ruff: noqa: F811  (pytest fixtures imported from test_addon are parameters here by design)
"""The quests he carries (QuestSync.lua), talents and Legacy perks from the trait trees (Traits.lua) and the rest of
the character (Extras.lua: quests done, where he is, the sheet's numbers, lockouts, /played, and what RestedXP and
Dungeon Journal already know) reach the character record, read only, in bounded readings."""

import re

import pytest

pytest.importorskip("lupa")

from test_addon import ADDON, _to_py, login, wow  # noqa: E402,F401

QUESTS = r"""
LOG = {
  { title = "Azshara", isHeader = true },
  { title = "Betrayed", questID = 3505, level = 52, suggestedGroup = 0, frequency = 0 },
  { title = "Kim'jael's \"Missing\" Equipment", questID = 5534, level = 53, frequency = 0 },
  { title = "Blackrock Depths", isHeader = true, isCollapsed = true },
  { title = "Lost Thunderbrew Recipe", questID = 4134, level = 55, suggestedGroup = 5, frequency = 0 },
  { title = "hidden tracking quest", questID = 9001, level = 1, isHidden = true },
  { title = "a world task", questID = 9002, level = 1, isTask = true },
}
OBJ = { [3505] = { { text = "Magus Rimtori slain: 0/1", finished = false, numFulfilled = 0, numRequired = 1 } },
        [5534] = { { text = "Kim'jael's Compass: 1/1", finished = true, numFulfilled = 1, numRequired = 1 },
                   { text = "Kim'jael's Scope: 1/1", finished = true, numFulfilled = 1, numRequired = 1 } },
        [4134] = { { text = "Lost Thunderbrew Recipe: 0/1", finished = false, numFulfilled = 0, numRequired = 1 },
                   { text = "Hurley Blackbreath slain: 3/15", finished = false, numFulfilled = 3, numRequired = 15 } } }
READY = { [5534] = true }
CALLS = 0
C_QuestLog = {
  GetNumQuestLogEntries = function() CALLS = CALLS + 1; local n = 0
    for _, q in ipairs(LOG) do if not q.isHeader and not q.isHidden and not q.isTask then n = n + 1 end end
    return #LOG, n end,
  GetInfo = function(i) return LOG[i] end,
  GetQuestObjectives = function(id) return OBJ[id] end,
  IsComplete = function(id) return READY[id] or false end,
  IsFailed = function(id) return false end,
  GetQuestTagInfo = function(id) if id == 4134 then return { tagName = "Dungeon", tagID = 81 } end end,
  GetMaxNumQuestsCanAccept = function() return 25 end,
  GetTitleForQuestID = function(id) return "?" end,
  GetAllCompletedQuestIDs = function() return { 4300, 81, 4494 } end,
}
"""

TRAITS = r"""
GetTalentInfo = nil; GetNumTalentTabs = nil; GetNumTalents = nil
-- one class tree (id 900) whose node groups are the three classic trees; two saved builds (dual spec)
GROUPS = { { groupID = 12, displayName = "Holy", orderIndex = 2 }, { groupID = 11, displayName = "Discipline", orderIndex = 1 },
           { groupID = 13, displayName = "Shadow", orderIndex = 3 } }
NODES = { [1] = { def = 101, group = 11 }, [2] = { def = 102, group = 12 }, [3] = { def = 103, group = 12 },
          [4] = { def = 104, group = 13 }, [5] = { def = 105, group = 13 },
          [50] = { def = 150, tree = 1187 }, [51] = { def = 151, tree = 1188 } }
NAMES = { [101] = "Meditation", [102] = "Spiritual Healing", [103] = "Holy Specialization", [104] = "Shadowform",
          [105] = "Shadow Focus", [150] = "Thrifty Crafter", [151] = "Pathfinder" }
RANKS = { [71] = { [1] = 3, [2] = 5, [3] = 5 }, [72] = { [1] = 3, [4] = 1, [5] = 5 }, [81] = { [50] = 2 }, [82] = {} }
FREE = { [71] = 1, [72] = 0 }
ACTIVE = 1
function GetNumSpecGroups() return 2 end
C_SpecializationInfo = {
  GetActiveSpecGroup = function() return ACTIVE end,
  GetCombatConfigIDForSpecGroup = function(g) return 70 + g end,
}
C_Traits = {
  GetConfigInfo = function(config) if config == 71 or config == 72 then return { ID = config, treeIDs = { 900 } } end end,
  GetConfigIDByTreeID = function(tree) return ({ [1187] = 81, [1188] = 82 })[tree] end,
  GetGroupDisplayInfoByTreeID = function(tree) if tree == 900 then return GROUPS end return {} end,
  GetTreeNodes = function(tree)
    local out = {}
    for id, n in pairs(NODES) do if (n.tree or 900) == tree then table.insert(out, id) end end
    table.sort(out); return out end,
  GetNodeInfo = function(config, id)
    local r = (RANKS[config] or {})[id] or 0
    return { ID = id, activeRank = r, ranksPurchased = r, maxRanks = 5, groupIDs = { 99, NODES[id].group },
             activeEntry = r > 0 and { entryID = id + 1000, rank = r } or nil, entryIDs = { id + 1000 } } end,
  GetEntryInfo = function(config, entry) return { definitionID = NODES[entry - 1000].def } end,
  GetDefinitionInfo = function(def) return { spellID = def } end,
  GetTreeCurrencyInfo = function(config, tree)
    local spent = 0; for id, r in pairs(RANKS[config] or {}) do spent = spent + r end
    return { { traitCurrencyID = 1, quantity = FREE[config] or 0, spent = spent, spentInTree = spent } } end,
  GenerateImportString = function(config) return "BUILD" .. config end,
}
C_Spell = { GetSpellName = function(id) return NAMES[id] end }
"""

EXTRAS = r"""
function GetRealZoneText() return "Azshara" end
function GetSubZoneText() return "Valormok" end
function GetBindLocation() return "Orgrimmar" end
function IsResting() return true end
C_Map = { GetBestMapForUnit = function() return 1447 end }
STAT = { 40, 45, 180, 260, 275 }
function UnitStat(unit, i) return STAT[i] - 10, STAT[i], 10, 0 end
function UnitHealthMax() return 3100 end
function UnitPowerMax() return 4800 end
function UnitArmor() return 600, 720 end
function GetSpellBonusHealing() return 310 end
function GetSpellBonusDamage(school) return school == 6 and 140 or 120 end
function GetSpellCritChance() return 7.4567 end
function GetManaRegen() return 22.504, 3.3 end
function UnitSpellHaste() return 0 end
function GetNumSavedInstances() return 2 end
function GetSavedInstanceInfo(i)
  if i == 1 then return "Molten Core", 409, 86400, 1, true, false, 0, true, 40, "40 Player", 10, 4 end
  return "Stratholme", 329, 0, 1, false, false, 0, false, 5, "Normal", 12, 0
end
RXPCData = { currentGuideGroup = "RestedXP Forever Guide (H)", currentGuideName = "52-53 Azshara", currentStep = 43,
  flightPaths = { [40] = "Gadgetzan, Tanaris", [22] = "Thunder Bluff, Mulgore" } }
RXPCComms = { players = { "Somebody-Else" } }
ForeverDungeonJournalCharacterDB = { flightPoints = { ["gadgetzan, tanaris"] = true, ["orgrimmar, durotar"] = true,
  ["valormok, azshara"] = true }, exportKey = "secret" }
ForeverDungeonJournalDB = { flightTimes = { ["Orgrimmar, Durotar>Valormok, Azshara"] = 133.4, ["bad"] = 5,
  ["A>B"] = "soon" }, runLogNames = { "Somebody-Else" } }
"""


def char(wow):
    return _to_py(wow.eval("WowGoldDB"))["chars"]["Ada-Normal"]


def test_the_quests_he_carries_reach_the_character_record(wow):
    wow.execute(QUESTS)
    g = login(wow)
    g.FIRE("QUEST_LOG_UPDATE")
    ch = char(wow)
    ql = ch["questlog"]
    assert ql["n"] == 3 and ql["max"] == 25 and ch["questlogAt"] and ch["sheetApi"]["questlog"] == "C_QuestLog.GetInfo"
    rows = {q["i"]: q for q in ql["q"]}
    assert set(rows) == {3505, 5534, 4134}                      # hidden and task lines are not his quests
    assert rows[3505]["t"] == "Betrayed" and rows[3505]["l"] == 52 and rows[3505]["z"] == "Azshara"
    assert "c" not in rows[3505] and rows[3505]["o"] == [{"t": "Magus Rimtori slain: 0/1"}]
    assert rows[5534]["c"] == 1 and all(o["d"] == 1 for o in rows[5534]["o"])      # ready to turn in
    bd = rows[4134]                                               # under a folded header: still listed
    assert bd["z"] == "Blackrock Depths" and bd["k"] == "Dungeon" and bd["g"] == 5
    assert bd["o"][1] == {"t": "Hurley Blackbreath slain: 3/15", "h": 3, "r": 15}


def test_the_quest_log_follows_changes(wow):
    wow.execute(QUESTS)
    g = login(wow)
    g.FIRE("QUEST_LOG_UPDATE")
    wow.execute("OBJ[4134][2].numFulfilled = 15; OBJ[4134][2].finished = true; table.remove(LOG, 3)")
    g.FIRE("QUEST_REMOVED", 5534)
    ch = char(wow)
    assert [q["i"] for q in ch["questlog"]["q"]] == [3505, 4134]
    assert ch["questlog"]["q"][1]["o"][1] == {"t": "Hurley Blackbreath slain: 3/15", "h": 15, "r": 15, "d": 1}


def test_an_unloaded_log_keeps_the_last_reading_and_an_emptied_one_is_read(wow):
    wow.execute(QUESTS)
    wow.execute("SAVED = LOG; LOG = {}")
    g = login(wow)
    assert "questlog" not in char(wow)                 # nothing said the log is loaded yet
    wow.execute("LOG = SAVED")
    g.FIRE("QUEST_LOG_UPDATE")
    assert char(wow)["questlog"]["n"] == 3
    wow.execute("LOG = {}")
    g.FIRE("QUEST_LOG_UPDATE")                         # he really did empty it
    assert char(wow)["questlog"]["n"] == 0 and not char(wow)["questlog"]["q"]


def test_a_burst_of_quest_events_is_one_reading(wow):
    """Every kill that counts fires QUEST_LOG_UPDATE: with the reading still waiting, more changes add none."""
    wow.execute(QUESTS)
    g = login(wow)
    wow.execute("WAITING = {}; C_Timer.After = function(d, fn) table.insert(WAITING, fn) end; CALLS = 0")
    for _ in range(40):
        g.FIRE("QUEST_LOG_UPDATE")
        g.FIRE("UNIT_QUEST_LOG_CHANGED", "player")
    assert wow.eval("#WAITING") == 1 and wow.eval("CALLS") == 0
    wow.execute("WAITING[1]()")
    assert wow.eval("CALLS") == 1 and char(wow)["questlog"]["n"] == 3
    wow.execute("OBJ[3505][1].finished = true; WAITING = {}")
    g.FIRE("QUEST_WATCH_UPDATE", 3505)
    g.FIRE("PLAYER_LOGOUT")                            # a change still waiting is read before the game saves
    assert char(wow)["questlog"]["q"][0]["o"][0]["d"] == 1


def test_talents_of_both_talent_groups_come_from_the_trait_trees(wow):
    wow.execute(TRAITS)
    g = login(wow)
    ch = char(wow)
    t = ch["talents"]
    assert ch["sheetApi"]["talents"] == "C_Traits by talent group" and ch["talentsAt"]
    assert [(x["n"], x["p"]) for x in t["tabs"]] == [("Discipline", 3), ("Holy", 10), ("Shadow", 0)]
    assert t["tabs"][1]["r"] == {"Spiritual Healing": 5, "Holy Specialization": 5}
    assert t["free"] == 1 and t["spent"] == 13 and t["g"] == 1
    two = t["specs"][1]                              # the second talent group (a Lua array)
    assert [(x["n"], x["p"]) for x in two["tabs"]] == [("Discipline", 3), ("Holy", 0), ("Shadow", 6)]
    assert two["tabs"][2]["r"] == {"Shadowform": 1, "Shadow Focus": 5} and two["code"] == "BUILD72"
    wow.execute("ACTIVE = 2")
    g.FIRE("ACTIVE_TALENT_GROUP_CHANGED", 2, 1)
    assert char(wow)["talents"]["g"] == 2 and char(wow)["talents"]["tabs"][2]["p"] == 6


def test_legacy_perks_are_read_a_tree_at_a_time(wow):
    wow.execute(TRAITS)
    login(wow)
    ch = char(wow)
    assert ch["perks"][1187] == {"n": "Professions", "p": 2, "r": {"Thrifty Crafter": 2}}
    assert not ch["perks"][1188]["r"]                   # a tree with nothing bought yet
    assert 1189 not in ch["perks"]                      # a tree the client has no build for is left out
    assert ch["sheetApi"]["perks"] == "C_Traits 2 trees" and ch["perksAt"]


def test_trees_that_are_not_loaded_keep_the_last_reading(wow):
    wow.execute(TRAITS)
    g = login(wow)
    wow.execute("C_Traits.GetConfigInfo = function() return nil end; C_Traits.GetConfigIDByTreeID = function() return nil end")
    g.FIRE("TRAIT_CONFIG_UPDATED", 71)
    ch = char(wow)
    assert ch["talents"]["spent"] == 13 and ch["perks"][1187]["p"] == 2
    assert ch["sheetApi"]["talents"] == "C_Traits: no build yet"


def test_the_rest_of_the_character_reaches_the_record(wow):
    wow.execute(QUESTS + EXTRAS)
    g = login(wow)
    ch = char(wow)
    assert ch["done"] == {"n": 3, "ids": [81, 4300, 4494]} and ch["doneAt"]
    assert ch["where"] == {"z": "Azshara", "s": "Valormok", "m": 1447, "h": "Orgrimmar", "r": 1}
    st = ch["stats"]
    assert (st["int"], st["spi"], st["sta"], st["hp"], st["mana"], st["armor"], st["heal"]) == (260, 275, 180, 3100, 4800, 720, 310)
    assert st["sp"][6] == 140 and st["sp"][2] == 120 and st["crit"] == 7.46 and st["regen"] == 22.5 and st["regenCast"] == 3.3
    assert ch["lockouts"] == [{"n": "Molten Core", "d": "40 Player", "raid": 1, "r": wow.eval("T") + 86400, "k": 4, "of": 10}]
    assert ch["guide"] == {"g": "RestedXP Forever Guide (H)", "n": "52-53 Azshara", "s": 43}
    # the longer of the two addons' lists
    assert ch["flights"] == ["gadgetzan, tanaris", "orgrimmar, durotar", "valormok, azshara"]
    assert ch["sheetApi"]["flights"] == "ForeverDungeonJournal"
    db = _to_py(wow.eval("WowGoldDB"))
    assert db["flightTimes"] == {"Orgrimmar, Durotar>Valormok, Azshara": 133} and db["flightTimesAt"]
    g.FIRE("TIME_PLAYED_MSG", 500000, 7200)
    assert char(wow)["played"] == {"t": 500000, "l": 7200}
    wow.execute("function GetSubZoneText() return 'Ravencrest Monument' end")
    g.FIRE("ZONE_CHANGED")
    assert char(wow)["where"]["s"] == "Ravencrest Monument"


def test_nothing_of_another_player_or_another_addons_key_is_copied(wow):
    wow.execute(QUESTS + EXTRAS)
    g = login(wow)
    g.FIRE("PLAYER_LOGOUT")
    blob = repr(_to_py(wow.eval("WowGoldDB")))
    assert "Somebody-Else" not in blob and "secret" not in blob


NEW_FILES = ("QuestSync.lua", "Traits.lua", "Extras.lua")
# every client call these files may make: questions only. Anything that accepts, abandons, tracks, shares, learns,
# refunds, commits, loads, switches or asks the server is not on the list, so adding one fails here first.
ALLOWED = {
    "C_QuestLog": {"GetNumQuestLogEntries", "GetInfo", "GetQuestObjectives", "GetQuestTagInfo", "IsFailed", "IsComplete",
                   "ReadyForTurnIn", "GetMaxNumQuestsCanAccept", "GetAllCompletedQuestIDs"},
    "C_Traits": {"GetTreeNodes", "GetNodeInfo", "GetEntryInfo", "GetDefinitionInfo", "GetTreeCurrencyInfo",
                 "GetConfigInfo", "GetGroupDisplayInfoByTreeID", "GenerateImportString", "GetConfigIDByTreeID"},
    "C_SpecializationInfo": {"GetCombatConfigIDForSpecGroup", "GetActiveSpecGroup"},
    "C_ClassTalents": {"GetActiveConfigID"},
    "C_Map": {"GetBestMapForUnit"},
    "C_Spell": {"GetSpellName"},
}
ALIAS = {"QL": "C_QuestLog", "C": "C_Traits", "SI": "C_SpecializationInfo", "CT": "C_ClassTalents", "M": "C_Map",
         "S": "C_Spell"}
GLOBALS = {"GetRealZoneText", "GetZoneText", "GetSubZoneText", "GetBindLocation", "IsResting", "UnitStat", "UnitHealthMax",
           "UnitPowerMax", "UnitArmor", "GetSpellBonusHealing", "GetSpellBonusDamage", "GetSpellCritChance", "GetManaRegen",
           "UnitSpellHaste", "GetNumSavedInstances", "GetSavedInstanceInfo", "GetNumSpecGroups", "GetSpellInfo",
           "GetTalentInfo", "GetNumQuestLogEntries",
           # tables: the client's namespaces and constants, and the two addons' saved tables that are read
           "C_QuestLog", "C_Traits", "C_SpecializationInfo", "C_ClassTalents", "C_Map", "C_Spell", "Constants",
           "RXPCData", "ForeverDungeonJournalCharacterDB", "ForeverDungeonJournalDB", "WowGoldDB"}


def test_the_new_readings_only_ask_questions():
    for name in NEW_FILES:
        src = re.sub(r"--[^\n]*", "", (ADDON / name).read_text(encoding="utf-8"))
        for alias, fn in re.findall(r"\b(QL|C|SI|CT|M|S)\.(\w+)", src):
            assert fn in ALLOWED[ALIAS[alias]], f"{name}: {ALIAS[alias]}.{fn} is not an allowed question"
        for g in re.findall(r"\bG\(\"(\w+)\"\)|rawget\(_G, \"(\w+)\"\)", src):
            assert (g[0] or g[1]) in GLOBALS, f"{name}: {g[0] or g[1]} is not an allowed call"
        # no client namespace is reached any other way, and nothing is requested from the server
        bare = re.sub(r'"[^"\n]*"', '""', src)
        assert not re.search(r"\b(C_\w+|Request\w+|AbandonQuest|SetAbandonQuest|AcceptQuest|CompleteQuest|"
                             r"AddQuestWatch|RemoveQuestWatch|SetSelectedQuest|QuestLogPushQuest)\s*[.(]", bare), name


def test_it_all_survives_the_sync_and_reads_back_for_a_session(wow, tmp_path):
    """Addon -> SavedVariables -> upload -> ingest_sync -> `wowgold quests`: the log, what is ready, where he is."""
    from test_addon import to_lua

    from wowgold import ledger, questlog
    from wowgold.store import Store

    wow.execute(QUESTS + TRAITS + EXTRAS)
    g = login(wow)
    g.FIRE("QUEST_LOG_UPDATE")
    g.FIRE("TIME_PLAYED_MSG", 500000, 7200)
    g.FIRE("PLAYER_LOGOUT")
    store = Store(tmp_path / "data", tmp_path / "cache")
    sv = store.root / "sync" / "acct-test" / "WowGold.lua"
    sv.parent.mkdir(parents=True)
    sv.write_text("WowGoldDB = " + to_lua(_to_py(g.WowGoldDB)) + "\n", encoding="utf-8")
    ledger.ingest_sync(store)
    inv = store.read_json("ledger/inventory.json")
    ch = inv["chars"]["Ada-Normal"]
    ql = ch["questlog"]
    assert ql["count"] == 3 and ql["max"] == 25 and ch["questlogAt"]
    by = {q["id"]: q for q in ql["quests"]}
    assert by[5534]["ready"] and not by[3505]["ready"] and by[4134]["tag"] == "Dungeon" and by[4134]["group"] == 5
    assert by[4134]["objectives"][1] == {"text": "Hurley Blackbreath slain: 3/15", "done": False, "have": 3, "need": 15}
    assert ch["done"] == {"count": 3, "ids": [81, 4300, 4494]}
    assert ch["where"] == {"zone": "Azshara", "subzone": "Valormok", "map": 1447, "hearth": "Orgrimmar", "resting": True}
    assert ch["stats"]["heal"] == 310 and ch["stats"]["spell_power"]["shadow"] == 140 and ch["stats"]["regen_casting"] == 3.3
    assert ch["lockouts"][0]["name"] == "Molten Core" and ch["lockouts"][0]["raid"] is True
    assert ch["played"] == {"total": 500000, "level": 7200}
    assert ch["guide"]["name"] == "52-53 Azshara" and ch["guide"]["step"] == 43
    assert "valormok, azshara" in ch["flights"]
    assert ch["perks"]["1187"] == {"name": "Professions", "points": 2, "ranks": {"Thrifty Crafter": 2}}
    t = ch["talents"]
    assert [(x["name"], x["points"]) for x in t["trees"]] == [("Discipline", 3), ("Holy", 10), ("Shadow", 0)]
    assert t["active"] == 1 and [s["group"] for s in t["specs"]] == [1, 2] and t["specs"][1]["code"] == "BUILD72"
    assert t["specs"][1]["trees"][2]["ranks"] == {"Shadowform": 1, "Shadow Focus": 5}
    assert inv["flight_times"] == {"Orgrimmar, Durotar>Valormok, Azshara": 133}
    text = questlog.main(store)
    assert "## Quest log: 3 of 25 quests, 1 ready to turn in" in text
    assert "- [53] Kim'jael's \"Missing\" Equipment (quest 5534): **ready to turn in**" in text
    assert "- [55] Lost Thunderbrew Recipe (quest 4134): Dungeon, group of 5" in text
    assert "  - Hurley Blackbreath slain: 3/15" in text
    assert "**Where**: Azshara, Valormok (resting); hearthstone: Orgrimmar" in text
    assert "**RestedXP guide**: 52-53 Azshara, step 43" in text
    assert "**Talents, group 2**: Discipline 3 / Holy 0 / Shadow 6; build `BUILD72`" in text
    assert "Somebody-Else" not in sv.read_text(encoding="utf-8") and "secret" not in sv.read_text(encoding="utf-8")


def test_an_older_upload_never_takes_the_quest_log_back():
    from wowgold import questlog

    merged: dict = {}
    new = {"questlog": {"n": 1, "q": [{"i": 7, "t": "New", "l": 53}]}, "questlogAt": 200}
    old = {"questlog": {"n": 1, "q": [{"i": 5, "t": "Old", "l": 50}]}, "questlogAt": 100}
    questlog.merge(merged, new)
    questlog.merge(merged, old)
    assert merged["questlog"]["quests"][0]["title"] == "New" and merged["questlogAt"] == 200
    questlog.merge(merged, {"questlog": "torn", "questlogAt": 300, "where": {"z": ""}, "whereAt": 300})
    assert merged["questlog"]["quests"][0]["title"] == "New" and "where" not in merged


def test_a_character_without_the_reading_says_what_is_needed():
    from wowgold import questlog

    text = "\n".join(questlog.lines({"name": "Ada", "level": 53, "sheetApi": {"questlog": "missing"}}, {}, now=0))
    assert "Quest log: not synced yet** (the client said: missing)" in text
    assert "0.11.0" in "\n".join(questlog.lines({"name": "Ada", "level": 53}, {}, now=0))
    assert questlog.find_char({"chars": {"a": {"name": "Ada", "level": 53}, "b": {"name": "Bo", "level": 20}}}, "alt")["name"] == "Bo"


def test_a_sheet_of_zeros_at_logout_keeps_the_last_reading(wow):
    # Dec 25, 2026: while logging out the client answered 0 for every stat, and 0.11.1 saved it over a good sheet.
    wow.execute(QUESTS + EXTRAS)
    g = login(wow)
    good = char(wow)["stats"]
    assert good["hp"] == 3100
    wow.execute("""
function UnitStat() return 0, 0, 0, 0 end
function UnitHealthMax() return 0 end
function UnitPowerMax() return 0 end
function GetSpellBonusHealing() return 0 end
""")
    g.FIRE("PLAYER_LOGOUT")
    ch = char(wow)
    assert ch["stats"] == good and ch["sheetApi"]["stats"] == "zero"
