"""Gold and XP an hour by activity (rates.py), and Accountant Classic's ledger (ledger.ingest_accountant)."""
from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import yaml

from wowgold import ledger, rates
from wowgold import xp as xp_mod
from wowgold.store import Store

PHX = ZoneInfo("America/Phoenix")

ACCOUNTANT = """
Accountant_ClassicHistory = {
["recent"] = {
{["a"] = 5352, ["c"] = "PvE (US)|Edgarr-Allan", ["z"] = 1456, ["t"] = 1797300685, ["k"] = "QUEST"},
{["a"] = -189, ["c"] = "PvE (US)|Edgarr-Allan", ["z"] = 1442, ["s"] = "Sun Rock Retreat", ["t"] = 1797303918, ["k"] = "TAXI"},
},
["chars"] = {
["PvE (US)|Edgarr-Allan"] = {
["guid"] = "Player-6933-007FAAB9",
["name"] = "Edgarr-Allan",
["days"] = {
[20261214] = {
["QUEST"] = {["i"] = 30000, ["o"] = 0, ["ni"] = 3, ["no"] = 0},
["TAXI"] = {["i"] = 0, ["o"] = 1035},
["h"] = {[19] = {["i"] = 1, ["o"] = 2, ["m"] = 48}, [20] = {["i"] = 0, ["o"] = 0, ["m"] = 36}},
["z"] = {[1456] = {["QUEST"] = {["i"] = 30000}}},
["bal"] = 70287,
},
},
},
},
}
"""


def _store(tmp_path: Path) -> Store:
    return Store(tmp_path / "data", tmp_path / "cache")


def test_accountant_is_kept_once_by_name_without_guid_or_realm(tmp_path):
    s = _store(tmp_path)
    assert ledger.ingest_accountant(s, ACCOUNTANT) == (2, 1)
    assert ledger.ingest_accountant(s, ACCOUNTANT) == (0, 0)           # the same upload again adds nothing
    df = ledger.load_accountant(s)
    assert list(df["k"]) == ["QUEST", "TAXI"] and set(df["c"]) == {"Edgarr"}
    days = s.read_json(ledger.ACCOUNTANT_DAYS)
    assert days == {"Edgarr": {"2026-12-14": {"min": 84, "hours": {"19": 48, "20": 36},
                                              "kinds": {"QUEST": [30000, 0], "TAXI": [0, 1035]}}}}
    every = "".join(p.read_text(encoding="utf-8") for p in (s.root / "ledger").rglob("*") if p.is_file())
    assert "Player-6933" not in every and "Allan" not in every and "PvE" not in every


def test_ingest_sync_reads_an_uploaded_accountant_file(tmp_path):
    s = _store(tmp_path)
    up = s.root / "sync" / "acct-x"
    up.mkdir(parents=True)
    (up / "Accountant_Classic.lua").write_text(ACCOUNTANT, encoding="utf-8")
    rep = ledger.ingest_sync(s)
    assert rep["accountant_tx"] == 2 and rep["accountant_days"] == 1
    assert ledger.ingest_sync(s).get("accountant_tx", 0) == 0         # unchanged file: skipped by its hash


def _day(minutes, quest=0, loot=0, merch_in=0, merch_out=0, repairs=0, taxi=0, train=0):
    return {"min": minutes, "kinds": {"QUEST": [quest, 0], "LOOT": [loot, 0], "MERCH": [merch_in, merch_out],
                                      "REPAIRS": [0, repairs], "TAXI": [0, taxi], "TRAIN": [0, train], "AH": [99999, 0]}}


def test_live_questing_counts_questing_days_net_of_leveling_costs():
    days = {"2026-12-15": _day(120, quest=30000, loot=5000, merch_in=10000, repairs=3000, taxi=1000, train=1000),
            "2026-12-16": _day(60, quest=10000),
            "2026-12-17": _day(120, quest=50000),          # no XP that day (town, the auction house): not questing
            "2026-12-18": _day(120, quest=50000),          # most of it in a dungeon: not questing
            "2026-12-19": _day(20, quest=50000)}           # under 30 minutes online
    xp_day = {"2026-12-15": 60000, "2026-12-16": 20000, "2026-12-18": 9000, "2026-12-19": 5000}
    q = rates.live_questing(days, xp_day, {"2026-12-18": 90})
    assert q["days"] == 2 and q["hours"] == 3.0
    assert q["gold_c"] == 30000 + 5000 + 10000 - 3000 - 1000 - 1000 + 10000      # the auction house is not in it
    assert q["gold_hour_c"] == [10000, 50000 / 3, 20000]                            # slowest day, pooled, fastest
    assert q["xp_hour"] == [20000, 80000 / 3, 30000]


def test_xp_by_day_goes_across_level_ups_and_to_the_later_days():
    t = datetime(2026, 12, 15, 19, tzinfo=timezone.utc).timestamp()           # noon in Phoenix
    rows = [{"t": t, "lvl": 47, "xp": 129000, "k": "xp"}, {"t": t + 600, "lvl": 48, "xp": 400, "k": "xp"},
            {"t": t + 86400, "lvl": 48, "xp": 1400, "k": "xp"}, {"t": t + 90000, "lvl": 48, "xp": 900, "k": "xp"}]
    assert rates.xp_by_day(rows, PHX) == {"2026-12-15": 500, "2026-12-16": 1000}
    assert xp_mod.total(48) - xp_mod.total(47) == 129100


def test_dates_take_the_fast_rate_at_the_most_hours_and_the_slow_at_the_fewest():
    d = rates.gold_dates(date(2026, 12, 15), 70000, 210000, [10000, 20000, 30000], (28, 42))
    assert d["early"] == date(2026, 12, 16) and d["mid"] == date(2026, 12, 17) and d["late"] == date(2026, 12, 19)
    assert d["hours"] == [140000 / 30000, 7.0, 14.0]
    assert rates.gold_dates(date(2026, 12, 15), 300000, 210000, [1, 2, 3], (30, 40))["mid"] == date(2026, 12, 15)
    lv = rates.level_dates(date(2026, 12, 15), 47, 0.0, [15000, 22500, 35000], (30, 40))
    assert lv["early"] < lv["mid"] < lv["late"] and lv["hours"][0] < lv["hours"][1] < lv["hours"][2]
    ep = rates.epic_dates(date(2026, 12, 15), 70000, 9_000_000, [10000, 20000, 30000], (30, 40), (lv, 300000))
    assert ep["early"] <= ep["mid"] <= ep["late"] and ep["early"] > lv["early"]


class _Settings:
    def __init__(self, d):
        self.d = d

    def get(self, key, default=None):
        cur = self.d
        for k in key.split("."):
            if not isinstance(cur, dict) or k not in cur:
                return default
            cur = cur[k]
        return cur


CFG = {"as_of": "2026-12-15", "live_min_hours": 3, "live_min_days": 2,
       "questing": {"window": ["2026-12-11", "2026-12-13"], "levels": [42, 46], "gold_c": 472270,
                    "hours": [20.5, 24.6, 35.1], "gold_hour_c": [13437, 19189, 23018], "xp_hour": [14579, 22548, 35163]},
       "dungeons": [{"name": "Krol'dok Stronghold", "runs": 1, "minutes": 111, "kill_xp": 24574, "coin_c": 8957,
                     "vendor_c": 40893, "blues_won": 2, "levels": [41, 41], "last": "2026-12-10"}],
       "disenchant_blue": [{"levels": [41, 45], "gives": {"Large Radiant Shard": 1}},
                           {"levels": [46, 50], "gives": {"Small Brilliant Shard": 1}}],
       "blue_vendor_c": 5000}


class _Pricer:
    def value(self, name):
        return {"Large Radiant Shard": 12000.0, "Small Brilliant Shard": 7000.0}.get(name)


def test_build_uses_the_history_until_accountant_has_enough_questing_hours(tmp_path):
    s = _store(tmp_path)
    cfg_dir = tmp_path / "config"
    cfg_dir.mkdir()
    (cfg_dir / "measured_rates.yaml").write_text(yaml.safe_dump(CFG), encoding="utf-8")
    s.write_json("ledger/inventory.json", {"chars": {"Edgarr": {"name": "Edgarr", "level": 47, "xp": 0, "xpMax": 129100}}})
    settings = _Settings({"time": {"timezone": "America/Phoenix"}, "capital": {"goals": {"leveling": {"hours_week": [30, 40]}}}})
    now = datetime(2026, 12, 18, 19, tzinfo=timezone.utc)
    events = pd.DataFrame([{"e": "sold", "t": now.timestamp() - 3600, "net": 70000, "c": "Edgarr"},
                           {"e": "sold", "t": now.timestamp() - 30 * 86400, "net": 99999, "c": "Edgarr"}])
    r = rates.build(s, settings, cfg_dir, now, pricer=_Pricer(), events=events)
    assert r["questing"]["basis"] == "history" and r["questing"]["thin"]
    assert r["questing"]["gold_hour_c"] == [13437, 19189, 23018]
    assert r["auction"]["gold_c"] == 70000 and r["auction"]["per_day_c"] == 5000
    (k,) = r["dungeons"]
    assert k["gold_hour_c"] == (8957 + 40893) / 111 * 60 and k["disenchant_run_c"] == (12000 - 5000) * 2
    assert r["disenchant"] == {"blue_c": 2000.0, "level": 47}
    # two questing days in Accountant Classic, with XP samples on both: the live line takes over
    s.write_json(ledger.ACCOUNTANT_DAYS, {"Edgarr": {"2026-12-16": _day(120, quest=40000),
                                                     "2026-12-17": _day(90, quest=20000)}})
    t16 = datetime(2026, 12, 16, 20, tzinfo=timezone.utc).timestamp()
    t17 = datetime(2026, 12, 17, 20, tzinfo=timezone.utc).timestamp()
    s.append_jsonl("ledger/progress/2026-12.jsonl", [
        {"c": "Edgarr", "k": "xp", "lvl": 47, "xp": 0, "t": t16, "key": "a"},
        {"c": "Edgarr", "k": "xp", "lvl": 47, "xp": 50000, "t": t16 + 7000, "key": "b"},
        {"c": "Edgarr", "k": "xp", "lvl": 47, "xp": 80000, "t": t17, "key": "c"}])
    r = rates.build(s, settings, cfg_dir, now, pricer=_Pricer(), events=events)
    assert r["questing"]["basis"] == "live" and not r["questing"]["thin"]
    assert r["questing"]["gold_hour_c"][1] == 60000 / 3.5
    fc = rates.forecasts(r, date(2026, 12, 18), 70000, settings,
                         {"trip_gold": 21, "trigger_gold": 40, "epic_gold": 900}, {"xp": 0, "xpMax": 129100}, 330000)
    assert fc["trip"]["mid"] and fc["switch"]["mid"] >= fc["trip"]["mid"] and fc["level60"]["what"] == "from 47"
    assert fc["epic"]["mid"] >= fc["level60"]["mid"]
    text = "\n".join(rates.lines(r, fc))
    assert "Questing, live" in text and "Krol'dok Stronghold at 41" in text and "First Tailoring trip (21g)" in text
    # a Tailoring switch that is done (the goal marked done in settings) is not dated any more: Dec 25, the page
    # still said "First Tailoring trip (21g): Dec 26" to a tailor at 231
    done = rates.forecasts(r, date(2026, 12, 18), 70000, settings,
                           {"trip_gold": 21, "trigger_gold": 40, "epic_gold": 900, "tailoring_done": True},
                           {"xp": 0, "xpMax": 129100}, 330000)
    assert "trip" not in done and "switch" not in done and done["epic"]["mid"] == fc["epic"]["mid"]
    assert "Tailoring" not in "\n".join(ln for ln in rates.lines(r, done) if ln.startswith("- "))
