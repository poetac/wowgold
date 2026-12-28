# ruff: noqa: F811  (pytest fixtures imported from test_addon are parameters here by design)
"""Goblin Ledger 0.10.0: the trainer's bill (Trainer.lua), the quest reward pick (Rewards.lua), the live leveling
pace and the level-up lines (Pace.lua) and the town check (Town.lua). All four read and print; none acts."""

import pytest

pytest.importorskip("lupa")

from test_addon import ADDON, _to_py, login, wow  # noqa: E402,F401
from test_addon_loot import LOOT  # noqa: E402

from wowgold import ledger, training, xp  # noqa: E402

# A level 47 priest at his class trainer: Classic's window calls. Mind Flay is a talent he never took.
TRAINER = r"""
function UnitName(u) if u == "npc" then return NPC or "Aelthalyste" end return "Ada" end
TRADESKILL, FILTER_UN, LEVEL = false, true, 47
TRAINER = {
  { "Priest", nil, "header" },
  { "Renew", "Rank 8", "available", 44, 22000 },
  { "Holy Fire", "Rank 6", "available", 46, 24000 },
  { "Renew", "Rank 9", "unavailable", 50, 28000, { "Renew", false } },
  { "Mind Flay", "Rank 5", "unavailable", 52, 30000, { "Mind Flay", false } },
  { "Prayer of Healing", "Rank 4", "unavailable", 50, 26000 },
  { "Greater Heal", "Rank 1", "unavailable", 52, 38000 },
  { "Greater Heal", "Rank 2", "unavailable", 58, 44000, { "Greater Heal", false } },
  { "Smite", "Rank 7", "used", 46, 20000 },
  { "Shadow Word: Pain", "Rank 7", "unavailable", 50, 21000 },
  { "Power Word: Shield", "Rank 9", "unavailable", 54, 30000 },
  { "Holy Nova", "Rank 4", "unavailable", 48, 25000 },
}
function GetNumTrainerServices() return #TRAINER end
function GetTrainerServiceInfo(i) local t = TRAINER[i]; return t[1], t[2], t[3], false end
function GetTrainerServiceLevelReq(i) return TRAINER[i][4] end
function GetTrainerServiceCost(i) return TRAINER[i][5] or 0, 0, 0 end
function GetTrainerServiceNumAbilityReq(i) return TRAINER[i][6] and 1 or 0 end
function GetTrainerServiceAbilityReq(i, r) local q = TRAINER[i][6]; return q[1], q[2] end
function IsTradeskillTrainer() return TRADESKILL end
function GetTrainerServiceTypeFilter(k) return FILTER_UN end
function UnitLevel() return LEVEL end
RESTING = false
function IsResting() return RESTING end
"""


def setup(wow, money=30000):
    wow.execute(LOOT)
    wow.execute(TRAINER)
    g = login(wow)
    g.MONEY = money
    g.PRINTED = ""
    return g


def said(g):
    """What Goblin Ledger printed since the last look, plain, one entry a line."""
    import re
    out = [re.sub(r"\|Hitem:[^|]*\|h(\[[^\]]*\])\|h", r"\1", g.PLAIN(ln)).replace("Goblin Ledger ", "", 1)
           for ln in (g.PRINTED or "").splitlines()]
    g.PRINTED = ""
    return out


# ------------------------------------------------------------------------------------------------ the trainer's bill
def test_a_trainer_visit_says_what_to_learn_now_and_what_the_levels_ahead_cost(wow):
    g = setup(wow)
    g.FIRE("TRAINER_SHOW")
    assert said(g) == ["Aelthalyste: 2 spells to learn now for 4g 60s (you have 3g: 1g 60s short). "
                       "Levels 48-58: 7 more, 21g 20s. /gl train lists it by level."]
    g.FIRE("TRAINER_UPDATE")          # the list arriving again in the same visit says nothing more
    assert said(g) == []
    r = _to_py(wow.eval("WowGold.Char().trainers"))["Aelthalyste"]
    assert r["npc"] == "Aelthalyste" and r["lvl"] == 47 and r["un"] is True and "ts" not in r
    rows = {(s["n"], s.get("r")): s for s in r["s"]}
    assert len(r["s"]) == 11                                         # the header is not a line
    assert rows[("Renew", "Rank 8")] == {"n": "Renew", "r": "Rank 8", "s": "a", "lv": 44, "c": 22000}
    assert rows[("Smite", "Rank 7")]["s"] == "d"
    # a later rank of a talent he never took is left out of the bill; a rank waiting on the rank before it is not
    assert rows[("Mind Flay", "Rank 5")].get("x") is True
    assert "x" not in rows[("Renew", "Rank 9")] and "x" not in rows[("Greater Heal", "Rank 2")]


def test_gl_train_lists_the_bill_by_level_and_follows_his_level(wow):
    g = setup(wow)
    g.FIRE("TRAINER_SHOW")
    g.FIRE("TRAINER_CLOSED")
    said(g)
    g.SlashCmdList["GOBLINLEDGER"]("train")
    assert said(g) == [
        "Training (Aelthalyste's list, read Nov 28 at level 47): 2 spells for 4g 60s now (1 left out: later ranks of "
        "talents you don't have); 7 more spells to level 60, 21g 20s.",
        "  48: 2g 50s · 50: 7g 50s · 52: 3g 80s · 54: 3g · 58: 4g 40s"]
    # two levels later, away from the trainer: what was ahead at 48 and 50 is now waiting
    g.LEVEL = 50
    due = _to_py(wow.eval("WowGold.Trainer.Due()"))
    assert (due["n"], due["cost"]) == (6, 46000 + 25000 + 75000)
    g.SlashCmdList["GOBLINLEDGER"]("train")
    assert said(g)[0].startswith("Training (Aelthalyste's list, read Nov 28 at level 47): 6 spells for 14g 60s now")


def test_enough_gold_and_a_filter_that_hides_the_levels_ahead(wow):
    g = setup(wow, money=1000000)
    g.FILTER_UN = False
    wow.execute("local keep = {}; for _, t in ipairs(TRAINER) do if t[3] ~= 'unavailable' then table.insert(keep, t) end end; TRAINER = keep")
    g.FIRE("TRAINER_SHOW")
    assert said(g) == ["Aelthalyste: 2 spells to learn now for 4g 60s (you have 100g). Tick Unavailable in the "
                       "window's filter and I'll read the levels ahead too."]


def test_a_later_client_whose_window_answers_differently_is_still_read(wow):
    g = setup(wow)
    # name, kind, texture, level; no GetTrainerServiceLevelReq, no ability calls
    wow.execute("""
      GetTrainerServiceLevelReq, GetTrainerServiceNumAbilityReq, GetTrainerServiceAbilityReq = nil, nil, nil
      function GetTrainerServiceInfo(i) local t = TRAINER[i]; return t[1], t[3], "Interface\\\\Icons\\\\Spell_Holy_Renew", t[4] end
    """)
    g.FIRE("TRAINER_SHOW")
    r = _to_py(wow.eval("WowGold.Char().trainers"))["Aelthalyste"]
    assert r["api"] == "info" and len(r["s"]) == 11
    assert r["s"][0] == {"n": "Renew", "s": "a", "lv": 44, "c": 22000}                    # the texture is not a rank
    assert said(g)[0].startswith("Aelthalyste: 2 spells to learn now for 4g 60s")


def test_profession_and_riding_trainers_are_kept_apart_from_the_class_bill(wow):
    g = setup(wow)
    g.FIRE("TRAINER_SHOW")
    g.FIRE("TRAINER_CLOSED")
    g.T = g.T + 60
    g.NPC, g.TRADESKILL = "Godan", True
    wow.execute("""TRAINER = { { "Enchant Chest - Superior Mana", nil, "available", 0, 5000 },
                               { "Enchant Boots - Stamina", nil, "unavailable", 0, 6000 } }
                   function GetTrainerServiceSkillLine(i) return "Enchanting" end""")
    g.FIRE("TRAINER_SHOW")
    g.FIRE("TRAINER_CLOSED")
    g.T = g.T + 60
    g.NPC, g.TRADESKILL = "Velma Warnam", False
    wow.execute('TRAINER = { { "Journeyman Riding", nil, "unavailable", 60, 9000000 } }')
    g.FIRE("TRAINER_SHOW")
    lines = said(g)
    assert lines[1] == "Godan: 1 recipe to learn now for 50s (you have 3g). 1 more wait on skill, 60s."
    assert lines[2] == "Velma Warnam: nothing to learn now. Level 60: 1 more, 900g."
    # the class bill is still Aelthalyste's: the riding trainer's one line is not a class trainer
    assert wow.eval("WowGold.Trainer.ClassReading().npc") == "Aelthalyste"
    g.SlashCmdList["GOBLINLEDGER"]("train")
    out = said(g)
    assert out[0].startswith("Training (Aelthalyste's list")
    assert out[-1] == "  Godan (Enchanting, Nov 28): 1 recipe to learn now, 50s; 1 waiting on skill, 60s."


def test_only_the_newest_trainers_are_kept_and_a_broken_window_never_errors(wow):
    g = setup(wow)
    for i in range(12):
        g.NPC = f"Trainer {i}"
        g.T = g.T + 10
        g.FIRE("TRAINER_SHOW")
        g.FIRE("TRAINER_CLOSED")
    kept = _to_py(wow.eval("WowGold.Char().trainers"))
    assert sorted(kept) == sorted(f"Trainer {i}" for i in range(4, 12))
    # a window that answers nonsense: nothing kept from it, nothing thrown
    wow.execute("""function GetTrainerServiceInfo(i) if i == 2 then error("boom") end return i == 3 and 7 or "Thing", nil, "weird" end
                   function GetTrainerServiceCost() return "free" end""")
    g.NPC = "Odd One"
    g.FIRE("TRAINER_SHOW")
    assert "Odd One" not in _to_py(wow.eval("WowGold.Char().trainers"))
    assert _to_py(wow.eval("#WowGold.errors")) == 0
    # no trainer calls at all (another client): the events do nothing
    wow.execute("GetNumTrainerServices, GetTrainerServiceInfo = nil, nil")
    g.FIRE("TRAINER_SHOW")
    assert _to_py(wow.eval("#WowGold.errors")) == 0


def test_the_toolkit_reads_the_bill_from_the_sync(wow, tmp_path):
    g = setup(wow)
    g.FIRE("TRAINER_SHOW")
    g.FIRE("PLAYER_LOGOUT")
    ch = _to_py(wow.eval("WowGold.Char()"))
    merged: dict = {}
    ledger._merge_char(merged, ch, written=float(g.T))
    t = merged["trainers"]["Aelthalyste"]
    assert t["level"] == 47 and t["unavailable_listed"] is True and len(t["services"]) == 11
    assert {"name": "Mind Flay", "rank": "Rank 5", "level": 52, "cost": 30000, "status": "unavailable", "locked": True} in t["services"]
    # an older reading never replaces a newer one of the same trainer; rubbish is dropped, not the character
    older = {"trainers": {"Aelthalyste": {"at": g.T - 500, "npc": "Aelthalyste", "s": [{"n": "X", "s": "a", "c": 1}]},
                          "Bad": "nope", "Worse": {"at": "x", "s": 3}}}
    ledger._merge_char(merged, older)
    assert len(merged["trainers"]["Aelthalyste"]["services"]) == 11 and set(merged["trainers"]) == {"Aelthalyste"}
    bill = training.bill(merged, level=47)
    assert bill["trainer"] == "Aelthalyste" and bill["now"] == {"n": 2, "cost": 46000}
    assert bill["ahead"] == {"n": 7, "cost": 212000} and bill["locked"] == 1 and bill["complete"] is True
    assert bill["by_level"] == [{"level": 48, "n": 1, "cost": 25000}, {"level": 50, "n": 3, "cost": 75000},
                                {"level": 52, "n": 1, "cost": 38000}, {"level": 54, "n": 1, "cost": 30000},
                                {"level": 58, "n": 1, "cost": 44000}]
    assert training.bill(merged, level=50)["now"] == {"n": 6, "cost": 146000}
    assert training.bill({}, level=47) is None
    text = training.report({"chars": {"Ada-Normal": {**merged, "name": "Ada", "level": 47}}})
    assert "Ada (level 47): Aelthalyste" in text and "to learn now: 2 for 4g 60s" in text and "to level 60: 7 more, 21g 20s" in text


# ------------------------------------------------------------------------------------------------ the quest reward pick
REWARDS = r"""
QUEST = { { 101, 1 }, { 102, 1 }, { 2447, 5 } }
function GetNumQuestChoices() return #QUEST end
function GetQuestItemLink(kind, i) local q = QUEST[i]; return q and kind == "choice" and LINK(q[1]) or nil end
function GetQuestItemInfo(kind, i) local q = QUEST[i]; return ITEMS[q[1]][1], "icon", q[2], ITEMS[q[1]][2], true end
function GetQuestID() return QUEST_ID or 4321 end
"""


def rewards(wow):
    g = setup(wow)
    wow.execute(REWARDS)
    wow.execute("""WowGold.Char().gear = { [9] = { i = 201, il = 50 }, [1] = { i = 202, il = 50 }, [10] = { i = 203, il = 50 },
                                           [5] = { i = 201, il = 52 }, [6] = { i = 201, il = 50 }, [16] = { i = 204, il = 55 } }""")
    return g


def test_the_reward_worth_most_gold_is_named_with_what_the_others_pay(wow):
    g = rewards(wow)
    g.FIRE("QUEST_COMPLETE")
    # the leather vest disenchants for 1g 3s (he can't wear leather in earnest); the cloth wrist for 66s 50c;
    # five Peacebloom at a merchant 25c
    assert said(g) == ["Reward: most gold is [Leather Vest of the Monkey], ~1g 3s disenchanted; "
                       "Wrist of the Owl 66s 50c, Peacebloom 25c."]
    g.FIRE("QUEST_ITEM_UPDATE")       # once a quest
    assert said(g) == []
    g.FIRE("QUEST_FINISHED")
    g.FIRE("QUEST_COMPLETE")          # the same quest opened again says it again
    assert len(said(g)) == 1


def test_an_upgrade_is_pointed_out_and_never_sent_to_be_sold_silently(wow):
    g = rewards(wow)
    wow.execute("QUEST = { { 103, 1 }, { 101, 1 } }")     # the hood (item level 52) beats the 50 he wears
    g.FIRE("QUEST_COMPLETE")
    assert said(g) == ["Reward: most gold is [Hood of the Eagle], ~1g 3s disenchanted; Wrist of the Owl 66s 50c. "
                       "But [Hood of the Eagle] (item level 52 against your 50) may be an upgrade."]


def test_without_enchanting_the_merchant_price_decides_and_one_choice_says_nothing(wow):
    g = rewards(wow)
    wow.execute('PROFS[1] = {"Herbalism", nil, 150, 225}')
    g.FIRE("SKILL_LINES_CHANGED")
    g.FIRE("QUEST_COMPLETE")
    assert said(g) == ["Reward: most gold is [Leather Vest of the Monkey], ~35s at a merchant; "
                       "Wrist of the Owl 20s, Peacebloom 25c."]
    g.FIRE("QUEST_FINISHED")
    wow.execute("QUEST = { { 101, 1 } }")
    g.FIRE("QUEST_COMPLETE")
    assert said(g) == []


def test_rewards_that_sell_for_the_same_and_the_setting_that_turns_it_off(wow):
    g = rewards(wow)
    wow.execute("ITEMS[109] = { 'Other Wrist', 2, 47, 42, 'INVTYPE_WRIST', 2000, 4, 1, 2 }; QUEST = { { 101, 1 }, { 109, 1 } }")
    g.FIRE("QUEST_COMPLETE")
    assert said(g) == ["Reward: the rewards sell for about the same (66s 50c at most)."]
    g.FIRE("QUEST_FINISHED")
    wow.execute('WowGold.Options.Set("rewardHint", false)')
    g.FIRE("QUEST_COMPLETE")
    assert said(g) == []


def test_a_reward_the_client_has_not_loaded_yet_is_looked_at_again(wow):
    g = rewards(wow)
    wow.execute("HIDE = true; local real = GetItemInfo; function GetItemInfo(x) if HIDE then return nil end return real(x) end")
    g.FIRE("QUEST_COMPLETE")
    assert said(g) == []
    g.HIDE = False
    g.FIRE("QUEST_ITEM_UPDATE")
    assert len(said(g)) == 1
    # a client without the quest calls: nothing, and no error
    wow.execute("GetNumQuestChoices, GetQuestItemLink = nil, nil")
    g.FIRE("QUEST_FINISHED")
    g.FIRE("QUEST_COMPLETE")
    assert said(g) == [] and _to_py(wow.eval("#WowGold.errors")) == 0


# ------------------------------------------------------------------------------------------------ the pace and the level up
def test_the_addon_xp_table_is_the_toolkits():
    src = (ADDON / "Pace.lua").read_text(encoding="utf-8")
    body = src[src.index("P.TO_NEXT = {") + len("P.TO_NEXT = {"):src.index("}", src.index("P.TO_NEXT = {"))]
    nums = [int(x) for x in body.replace("\n", " ").split(",") if x.strip()]
    assert nums == [xp.TO_NEXT[lv] for lv in range(1, 60)]


def pace(wow):
    g = setup(wow)
    wow.execute("XP, XPMAX, RESTED = 53000, 129100, 45000")
    wow.execute("WowGold.Pace.Start()")
    return g


def test_gl_xp_says_the_session_rate_the_next_level_and_the_hours_to_60(wow):
    g = pace(wow)
    g.SlashCmdList["GOBLINLEDGER"]("xp")
    assert said(g) == ["Level 47, 53k of 129k (41%): 76k to 48. Rested 45k: kills pay double until it is spent "
                       "(quests don't use it).", "This session: no XP yet.", "To 60: 2.13M XP."]
    # half an hour of kills three minutes apart, then twenty minutes away, then a quest
    for _ in range(10):
        g.T = g.T + 180
        g.XP = g.XP + 800
        g.FIRE("PLAYER_XP_UPDATE", "player")
    g.T = g.T + 1200
    g.XP = g.XP + 6000
    g.FIRE("PLAYER_XP_UPDATE", "player")
    g.T = g.T + 600
    s = _to_py(wow.eval("WowGold.Pace.Now()"))
    assert s["gained"] == 14000 and s["seconds"] == 3600 and s["play"] == 1800      # the long gap is not play
    assert round(s["hour"]) == 14000 and round(s["playHour"]) == 28000
    g.SlashCmdList["GOBLINLEDGER"]("xp")
    out = said(g)
    assert out[1] == "This session: +14k XP in 1 h 00 min, 14k an hour logged in (28k an hour in play). Level 48 in about 4 h 26 min at that."
    assert out[2] == "To 60: 2.12M XP, 151 h at this session's pace."


def test_the_plans_rate_and_the_raid_week_are_said_when_the_data_has_them(wow):
    g = pace(wow)
    wow.execute("""WowGoldData.plan.n10 = { m = 10, steps = {}, lv = { l = 47, t = 60, b = os.date("%Y-%m-%d", T + 24 * 86400),
                   p = 10, n = 54, e = 130, d = 24, o = 0, h = 95, w = 10, x = 22500, m = 1 } }""")
    g.SlashCmdList["GOBLINLEDGER"]("xp")
    out = said(g)
    assert out[2].startswith("To 60: 2.13M XP, 95 h at 22k an hour (your measured rate). ")
    assert out[2].endswith(" is 24 days away: 3.9 hours a day.")
    # the leveling row's tooltip gets the session line once there is one
    assert _to_py(wow.eval("#WowGold.Pace.DetailLines()")) == 0
    g.T = g.T + 600
    g.XP = g.XP + 5000
    g.FIRE("PLAYER_XP_UPDATE", "player")
    detail = _to_py(wow.eval("WowGold.QuestLog.LevelingDetail(WowGold.QuestLog.Leveling())"))
    assert detail[-1].startswith("This session: +5.0k XP in 10 min, 30k an hour logged in.")


def test_a_level_up_counts_the_xp_across_it_whichever_event_comes_first(wow):
    g = pace(wow)
    g.T = g.T + 600
    # the level-up event first, the bar still reading the old level, then the XP event with the new bar
    g.LEVEL = 48
    g.FIRE("PLAYER_LEVEL_UP", 48)
    wow.execute("XP, XPMAX = 900, 135100")
    g.FIRE("PLAYER_XP_UPDATE", "player")
    assert wow.eval("WowGold.Pace.s.gained") == 129100 - 53000 + 900
    # the other order at the next level: the XP event with the new bar first, the level after
    g.T = g.T + 600
    wow.execute("XP, XPMAX = 400, 141200")
    g.FIRE("PLAYER_XP_UPDATE", "player")
    g.LEVEL = 49
    g.FIRE("PLAYER_LEVEL_UP", 49)
    assert wow.eval("WowGold.Pace.s.gained") == (129100 - 53000 + 900) + (135100 - 900 + 400)
    assert wow.eval("WowGold.Pace.s.lvl") == 49


CONS = r"""
WowGoldData.cons = { { k = "leveling", n = "Leveling", c = "priest", l = {
  { i = 3928, n = "Superior Healing Potion", q = 5, a = 35, b = 60, u = 900 },
  { i = 13443, n = "Superior Mana Potion", q = 10, a = 48, b = 60, u = 1500 },
  { i = 9999, n = "Fancy Elixir", q = 2, a = 48, b = 60, u = 9000, o = true },
} }, { k = "mage", n = "Mage", c = "mage", l = { { i = 3827, n = "Mana Potion", q = 5, a = 1, b = 60, u = 300 } } } }
"""


def test_a_level_up_says_what_is_left_what_training_waits_and_what_joins_the_kit(wow):
    g = pace(wow)
    wow.execute(CONS)
    g.FIRE("TRAINER_SHOW")
    g.FIRE("TRAINER_CLOSED")
    said(g)
    g.LEVEL = 48
    g.FIRE("PLAYER_LEVEL_UP", 48)
    assert said(g) == ["Level 48. 12 to go to 60, 2.05M XP.",
                       "Training: 3 spells waiting, 7g 10s (you have 3g); new in your kit: Superior Mana Potion x10."]
    # with the reminders off the level up is still counted, and nothing is said
    wow.execute('WowGold.Options.Set("nudges", false)')
    g.LEVEL = 49
    g.FIRE("PLAYER_LEVEL_UP", 49)
    assert said(g) == []


def test_reaching_the_goal_level(wow):
    g = pace(wow)
    g.LEVEL = 60
    g.FIRE("PLAYER_LEVEL_UP", 60)
    assert said(g)[0] == "Level 60. That is the goal."
    g.SlashCmdList["GOBLINLEDGER"]("xp")
    assert said(g) == ["Level 60: nothing left to level."]


# ------------------------------------------------------------------------------------------------ the town check
def town(wow):
    g = pace(wow)
    wow.execute(CONS)
    wow.execute("""BAGS = { [0] = { {itemID = 101, stackCount = 1, hyperlink = LINK(101)}, {itemID = 3928, stackCount = 2, hyperlink = "|Hitem:3928::|h[Superior Healing Potion]|h"}, false, false, false, false } }
      local real = C_Container.GetContainerItemInfo
      C_Container.GetContainerItemInfo = function(bag, slot) local v = real(bag, slot); return v or nil end
      WowGold.Char().gear = { [5] = { i = 201, il = 52, d = 20, dm = 80 }, [9] = { i = 201, il = 50 },
                              [16] = { i = 204, il = 55, d = 60, dm = 75 } }""")
    g.FIRE("BAG_UPDATE_DELAYED")
    g.FIRE("TRAINER_SHOW")
    g.FIRE("TRAINER_CLOSED")
    said(g)
    return g


def test_arriving_in_town_lists_the_errands_once(wow):
    g = town(wow)
    g.RESTING = True
    g.FIRE("PLAYER_UPDATE_RESTING")
    assert said(g) == ["In town: restock 1 consumable under its min (~27s; /gl kit), train 2 spells (4g 60s, you have 3g), repair "
                       "(your most worn piece is at 25%), disenchant 1 piece before you sell (~66s 50c)."]
    # out and straight back in: not again inside 15 minutes; later, again
    g.RESTING = False
    g.FIRE("PLAYER_UPDATE_RESTING")
    g.RESTING = True
    g.FIRE("PLAYER_UPDATE_RESTING")
    assert said(g) == []
    g.RESTING = False
    g.FIRE("PLAYER_UPDATE_RESTING")
    g.T = g.T + 16 * 60
    g.RESTING = True
    g.FIRE("PLAYER_UPDATE_RESTING")
    assert len(said(g)) == 1


def test_logging_in_inside_a_city_says_nothing_but_a_hearthstone_does(wow):
    wow.execute("RESTING = true; function IsResting() return RESTING end")
    g = town(wow)                      # login happened while resting
    g.FIRE("PLAYER_UPDATE_RESTING")
    assert said(g) == []
    g.RESTING = False
    g.FIRE("PLAYER_UPDATE_RESTING")
    g.RESTING = True
    g.FIRE("PLAYER_ENTERING_WORLD", False, False)      # a loading screen that ends in an inn
    assert len(said(g)) == 1


def test_nothing_to_do_says_nothing_and_gl_town_answers_any_time(wow):
    g = pace(wow)
    wow.execute("BAGS = { [0] = { {itemID = 2447, stackCount = 1, hyperlink = LINK(2447)}, false, false, false, false, false } }")
    wow.execute("local real = C_Container.GetContainerItemInfo; C_Container.GetContainerItemInfo = function(b, s) return real(b, s) or nil end")
    g.FIRE("BAG_UPDATE_DELAYED")
    g.RESTING = True
    g.FIRE("PLAYER_UPDATE_RESTING")
    assert said(g) == []
    g.SlashCmdList["GOBLINLEDGER"]("town")
    assert said(g) == ["Town check: nothing waiting. Your kit is stocked, no training is due, nothing needs a repair."]
    # full bags are said; the setting turns the automatic line off but not the command
    wow.execute("BAGS = { [0] = { {itemID = 2447, stackCount = 1, hyperlink = LINK(2447)} } }")
    g.FIRE("BAG_UPDATE_DELAYED")
    wow.execute('WowGold.Options.Set("nudges", false)')
    g.RESTING = False
    g.FIRE("PLAYER_UPDATE_RESTING")
    g.RESTING = True
    g.FIRE("PLAYER_UPDATE_RESTING")
    assert said(g) == []
    g.SlashCmdList["GOBLINLEDGER"]("town")
    assert said(g) == ["In town: your bags are full."]


def test_the_debug_report_carries_the_new_lines(wow):
    g = town(wow)
    g.SlashCmdList["GOBLINLEDGER"]("debug")
    lines = [str(x) for x in _to_py(wow.eval("WowGoldDB.uiReport.lines"))]
    assert "trainers read: 1" in lines
    assert any(ln.startswith("  Training (Aelthalyste's list") for ln in lines)
    assert any(ln.startswith("xp: Level 47, 53k of 129k") for ln in lines)
    assert any(ln.startswith("town: resting false; In town: restock 1 consumable") for ln in lines)
