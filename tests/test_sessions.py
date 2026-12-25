"""Dungeons against questing (sessions.py): XP and gold an hour of each, from Dungeon Journal's runs and his own logs."""

from datetime import datetime, timezone

import pandas as pd

from wowgold import ledger, sessions
from wowgold import xp as xp_mod

NOW = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)
T0 = NOW.timestamp() - 3 * 86400            # three days ago


def _samples(start, n, lvl, xp0, step, every=900):
    return [{"k": "xp", "c": "Edgarr", "t": start + i * every, "lvl": lvl, "xp": xp0 + i * step, "max": 135100}
            for i in range(n)]


def _run(t, minutes, kxp, coin, iv, rid=1, **kw):
    return {"c": "Edgarr", "id": rid, "dg": "Zul'Farrak", "t": t, "t1": t + minutes * 60, "kills": 40, "kxp": kxp,
            "oxp": 0, "coin": coin, "iv": iv, "done": True, **kw}


def test_dungeon_and_questing_rates_side_by_side():
    # questing: two hours of samples, 10,000 XP every 15 minutes = 40,000 XP an hour
    quest = _samples(T0, 9, 48, 0, 10000)
    # a one-hour dungeon right after, with its own samples inside (left out of questing), then a dungeon quest
    run_t = T0 + 3 * 3600
    inside = _samples(run_t + 300, 4, 48, 80000, 6000)
    runs = pd.DataFrame([_run(run_t, 60, 24000, 20000, 30000)])
    progress = pd.DataFrame(quest + inside)
    quests = pd.DataFrame([{"c": "Edgarr", "t": run_t + 4000, "q": 1109, "xp": 6000, "money": 5000, "lvl": 48},
                           {"c": "Edgarr", "t": T0 + 1000, "q": 42, "xp": 3000, "money": 2000, "lvl": 48}])
    money = pd.DataFrame([{"c": "Edgarr", "t": T0 + 1000, "d": 2000, "why": "quest"},
                          {"c": "Edgarr", "t": T0 + 2000, "d": 700, "why": "loot"},
                          {"c": "Edgarr", "t": T0 + 2500, "d": 9999, "why": "merchant"}])      # a sale is not income
    loot = pd.DataFrame([{"c": "Edgarr", "t": T0 + 2000, "items": [{"i": 4306, "q": 3}]}])
    meta = {4306: {"sell": 150}}
    char = {"level": 48, "dungeonQuests": [1109]}
    s = sessions.build(runs, progress, quests, money, loot, meta, char, "Edgarr-Allan", [], NOW)
    d, q = s["dungeon"], s["questing"]
    assert (d["runs"], d["hours"], d["kill_xp"], d["quest_xp"], d["quests"]) == (1, 1.0, 24000, 6000, 1)
    assert d["xp_hour"] == 30000 and d["kill_xp_hour"] == 24000
    assert d["gold_hour"] == 20000 + 30000 + 5000
    assert q["measured"] and q["hours"] == 2.0 and q["xp_hour"] == 40000
    assert q["gold"] == 2000 + 700 + 450
    assert s["verdict"].startswith("Questing paid 33% more XP an hour than dungeons")
    text = "\n".join(sessions.lines(s))
    assert "| Dungeons (1 run, 6.0k from 1 dungeon quest) | 1.0 | 30k (kills 24k) | 5g 50s |" in text
    assert "| Questing | 2.0 | 40k | 15s 75c |" in text
    assert sessions.card_line(s).startswith("**Dungeons vs questing** (14 days) dungeons 30k XP, 5g 50s an hour (1 run)")


def test_questing_not_measured_is_said_plainly_and_town_time_is_not_questing():
    progress = pd.DataFrame(_samples(T0, 5, 47, 6020, 0))           # logged in at the auction house: no XP at all
    runs = pd.DataFrame([_run(T0 - 86400, 90, 30000, 10000, 20000)])
    s = sessions.build(runs, progress, None, None, None, {}, {"level": 47}, "Edgarr", [], NOW)
    assert s["questing"]["hours"] == 0 and not s["questing"]["measured"]
    assert s["verdict"].startswith("Not comparable yet: questing hasn't been measured (the leveling guide assumes 40k")
    assert "guide: 40k XP an hour" in sessions.card_line(s)


def test_an_open_run_uploaded_twice_counts_once_and_fragments_are_left_out():
    rows = [_run(T0, 20, 5000, 100, 100, open=True), _run(T0, 50, 12000, 300, 300),
            {**_run(T0 + 7200, 2, 300, 0, 0, rid=2), "kills": 2},
            {**_run(T0, 30, 1, 1, 1), "c": "Glas"}]                   # another character
    got = sessions.load_runs(pd.DataFrame(rows), "Edgarr")
    assert [(r["id"], r["t1"] - r["t"]) for r in got] == [(1, 3000), (2, 120)]
    s = sessions.build(pd.DataFrame(rows), None, None, None, None, {}, {"level": 48}, "Edgarr", [], NOW)
    assert s["dungeon"]["runs"] == 1 and s["dungeon"]["kill_xp"] == 12000


def test_level_of_a_run_and_nothing_to_show():
    runs = pd.DataFrame([_run(T0, 60, 1000, 0, 0)])
    day = datetime.fromtimestamp(T0, tz=timezone.utc).date().isoformat()
    s = sessions.build(runs, None, None, None, None, {}, None, "Edgarr", [[day, 45]], NOW)
    assert s["runs"][0]["level"] == 45 and s["prior_xp_hour"] == int(xp_mod.rate_for(45))
    assert sessions.build(None, None, None, None, None, {}, None, "Edgarr", [], NOW) is None


def test_dungeon_quests_reach_the_merged_character():
    merged = {}
    ledger._merge_char(merged, {"name": "Edgarr", "dungeonQuests": {1: 1109, 2: 96988, 3: "x"}})
    assert merged["dungeonQuests"] == [1109, 96988]
    assert "runs" in ledger.INCOME


def test_levels_whose_boundaries_restedxp_lost_count_as_one_span():
    """His levels 50 to 52 (Dec 22-24): 50 has no end, 51 neither end, 52 no start. Their hours and XP are whole."""
    def lv(s, f, xp):
        return {"s": s, "f": f, "mob": {"Felwood": xp // 2}, "quest": {"Felwood": xp - xp // 2}}
    log = {"48": lv(1000, 37000, 80000), "49": lv(37001, 73000, 90000),
           "50": lv(73001, None, 100000), "51": lv(2, 0, 96000), "52": lv(1, 181000, 110000),
           "53": lv(181001, None, 17000)}                          # the level he is on: no end, left out
    h = sessions.history_questing({"levelLog": log})
    assert [(r.get("from_level"), r["level"]) for r in h["levels"]] == [(None, 48), (None, 49), (50, 52)]
    assert h["levels"][-1]["hours"] == 30.0 and h["levels"][-1]["xp"] == 306000
    # a lost run with a dungeon level in it is left out whole
    log["51"]["mob"] = {"Sunken Temple": 5000}
    assert [r["level"] for r in sessions.history_questing({"levelLog": log})["levels"]] == [48, 49]


def test_restedxp_history_is_a_floor_and_a_focused_pace_without_dungeon_levels():
    def lv(s, hours, xp, zone="Stranglethorn Vale", ws=None):
        return {"s": s, "f": s + hours * 3600, "ws": ws, "wf": ws + hours * 3600 if ws else None,
                "mob": {zone: xp // 3}, "quest": {zone: xp - xp // 3}}
    log = {"30": lv(10, 2, 60000),                                 # too old (more than 8 below his latest)
           "40": lv(1000, 4, 40000, "Razorfen Downs"),             # kills in a dungeon zone
           "41": lv(20000, 10, 60000, ws=T0),                      # a journal run inside it (the Drowned City)
           "42": lv(60000, 4, 100000), "43": lv(80000, 3, 105000), "44": lv(100000, 8, 110000),
           "45": lv(130000, 5, 115000), "46": lv(150000, 4, 124000),
           "47": {"s": 170000, "f": -1, "mob": {}, "quest": {}}}  # RestedXP's broken boundary
    h = sessions.history_questing({"levelLog": log}, {"The Drowned City"}, run_spans=[(T0 + 600, T0 + 6000)])
    assert [r["level"] for r in h["levels"]] == [42, 43, 44, 45, 46]
    assert h["floor_xp_hour"] == round(554000 / 24) and h["focused_levels"] == [43, 46]
    assert h["focused_xp_hour"] == round((105000 + 124000) / 7)
    runs = pd.DataFrame([_run(T0, 60, 21000, 10000, 10000)])
    s = sessions.build(runs, None, None, None, None, {}, {"level": 47, "levelLog": log}, "Edgarr", [], NOW)
    assert s["verdict"].startswith("Questing ahead: dungeons ran 21k XP an hour, no better than questing's 23k")
    s = sessions.build(pd.DataFrame([_run(T0, 60, 27000, 0, 0)]), None, None, None, None, {},
                       {"level": 47, "levelLog": log}, "Edgarr", [], NOW)
    assert s["verdict"].startswith("Too close to call")
    assert "| Questing, RestedXP levels 42-46 | 24 /played | 23k floor, 33k focused | |" in "\n".join(sessions.lines(s))


def test_a_whole_trip_adds_getting_there_and_the_turn_ins_less_time_away():
    """Dec 21 (the owner: "does the dungeon figure factor in the quest xp"): Zul'Farrak on Dec 20 was 63 minutes from
    first pull, but 119 with the 17 minutes before it and the turn-ins after, less a 37-minute stretch away."""
    t = T0
    pre = [{"k": "xp", "c": "Edgarr", "t": t + m * 60, "lvl": 47, "xp": 54789, "max": 129100, "rest": 108226}
           for m in (0, 10, 12)]                                       # logged in, travelling, forming the group
    run_t = t + 17 * 60
    inside = [{"k": "xp", "c": "Edgarr", "t": run_t + m * 60, "lvl": 47, "xp": 54789 + m * 880, "max": 129100,
               "rest": 108226 - m * 880} for m in (0, 15, 30, 45, 60)]
    end = run_t + 63 * 60
    after = [{"k": "xp", "c": "Edgarr", "t": end + m * 60, "lvl": 48, "xp": 1000 + m * 100, "max": 135100,
              "rest": 55000} for m in (3, 15, 33)]
    after += [{"k": "xp", "c": "Edgarr", "t": end + 70 * 60, "lvl": 48, "xp": 1000 + 33 * 100, "max": 135100,
               "rest": 55000}]                                         # 37 minutes away, no XP
    runs = pd.DataFrame([_run(run_t, 63, 55000, 0, 0)])
    quests = pd.DataFrame([{"c": "Edgarr", "t": end + m * 60, "q": q, "xp": 12000, "money": 0, "lvl": 48}
                           for m, q in ((4, 2768), (33, 2770), (77, 2936))])
    char = {"level": 48, "dungeonQuests": [2768, 2770, 2936]}
    s = sessions.build(runs, pd.DataFrame(pre + inside + after), quests, None, None, {}, char, "Edgarr", [],
                       NOW)
    r = s["runs"][0]
    assert (r["before_min"], r["quests"], r["quest_xp"]) == (17.0, 3, 36000)
    assert r["after_min"] == 77 - 37 and r["trip_min"] == 17 + 63 + 40
    assert r["rest_spent"] == 60 * 880
    tr = s["dungeon"]["trips"]
    assert tr["hours"] == round(120 / 60, 2) and tr["xp_hour"] == round((55000 + 36000) / 2)
    assert tr["repeat_rested_xp_hour"] == round(55000 / (80 / 60))
    assert tr["repeat_xp_hour"] == round((55000 - 60 * 880 / 2) / (80 / 60))
    assert "whole trip 120 min (17 before, 40 turning in 3 quests" in "\n".join(sessions.lines(s))
