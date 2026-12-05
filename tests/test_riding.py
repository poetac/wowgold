"""The riding outlook: a seeded Monte Carlo of the days until both gates open (the gold and level 40)."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import numpy as np

from wowgold import plan as P
from wowgold import riding as R
from wowgold import site
from wowgold.store import Store

NOW = datetime(2026, 12, 2, 18, 0, tzinfo=timezone.utc)      # 11 am Phoenix, Dec 2


def _steady(days: int, per_day: int, start: int = 100_000, end: str = "2026-12-02") -> list[list]:
    last = date.fromisoformat(end)
    return [[(last - timedelta(days=days - 1 - i)).isoformat(), start + i * per_day] for i in range(days)]


def test_the_outlook_is_the_same_every_run_with_its_seed():
    pts = _steady(10, 8_000)
    a = R.outlook(100_000, 900_000, 37, 40, pts, [], NOW, sell_gold=20_000)
    b = R.outlook(100_000, 900_000, 37, 40, pts, [], NOW, sell_gold=20_000)
    assert a == b
    c = R.outlook(100_000, 900_000, 37, 40, pts, [], NOW, cfg={"seed": 7})
    assert c["p50"] is not None and abs(c["p50"] - a["p50"]) <= 3      # another seed: about the same middle


def test_no_history_leans_on_the_prior_and_says_so():
    for pts in ([], [["2026-12-02", 100_000]]):        # zero days and one day of synced gold: no daily income yet
        o = R.outlook(100_000, 500_000, None, None, pts, [], NOW)
        assert o["income"]["days"] == 0 and o["income"]["day"] == 4_000        # the 40s-a-day prior
        assert o["p10"] <= o["p50"] <= o["p90"] and o["gate"] == "gold" and o["level"] is None
        # 40g at 40s a day is about 100 days; the range is wide
        assert 80 <= o["p50"] <= 130 and o["p90"] - o["p10"] > 40
        assert o["dates"]["p50"] == (date(2026, 12, 2) + timedelta(days=o["p50"])).isoformat()
        line = R.describe(o)
        assert line.startswith("Riding: about ") and "gold is the gate" in line and "leans on a guess of 40s a day" in line


def test_many_days_of_history_outweigh_the_prior():
    o = R.outlook(0, 100_000, None, None, _steady(29, 10_000), [], NOW)
    # 28 days at 1g a day, shrunk toward 40s by a week's weight: (28 x 1g + 7 x 40s) / 35 = 88s a day
    assert o["income"]["observed"] == 10_000 and o["income"]["day"] == 8_800
    assert 10 <= o["p50"] <= 14 and o["p10"] >= 8 and o["p90"] <= 20
    assert "leans on a guess" not in R.describe(o)


def test_a_one_off_sale_is_not_repeated_every_day():
    pts = _steady(15, 2_000)
    pts[7][1] += 200_000                       # one 20g sale, kept (the gold stays on him)
    for p in pts[8:]:
        p[1] += 200_000
    rates, w = R.daily_income(pts)
    assert rates.max() > 200_000
    clipped = R.clip_one_offs(rates)
    assert clipped.max() < 10_000              # the sale counts once at the edge of the usual, not 20g a day
    m = R.income_model(pts)
    assert m["observed"] < 3_000


def test_a_gap_counts_as_its_days_at_the_average_rate():
    rates, w = R.daily_income([["2026-11-28", 0], ["2026-12-01", 30_000], ["2026-12-02", 40_000], ["bad", 5], [1]])
    assert list(rates) == [10_000, 10_000] and list(w) == [3, 1]


def test_the_level_gate_binds_when_the_gold_is_nearly_there():
    o = R.outlook(880_000, 900_000, 37, 40, _steady(15, 10_000), [], NOW)
    assert o["gate"] == "level" and o["p_gate"] > 0.8
    assert o["level"]["p50"] >= 5 and o["gold"]["p50"] <= 3
    assert "level 40 is the gate" in R.describe(o) and "the gold by about" in R.describe(o)


def test_the_gold_gate_binds_far_from_the_goal():
    o = R.outlook(0, 900_000, 39, 40, _steady(15, 10_000), [], NOW)
    assert o["gate"] == "gold" and o["p_gate"] > 0.9 and o["level"]["p50"] <= 8
    assert "level 40 by about" in R.describe(o)


def test_at_level_40_only_the_gold_counts():
    o = R.outlook(100_000, 900_000, 40, 40, _steady(15, 10_000), [], NOW)
    assert o["level"]["p50"] == 0 and o["gate"] == "gold" and "you're level 40" in R.describe(o)
    assert R.describe(R.outlook(900_000, 900_000, 40, 40, [], [], NOW)) is None     # nothing to wait for


def test_level_pace_comes_from_his_synced_levels():
    pace = R.level_pace([["2026-11-20", 35], ["2026-11-24", 36], ["2026-11-27", 37], ["2026-12-02", 37]])
    # 2 levels in 12 days, with one level's weight of the 4-day prior: (4 + 12) / 3
    assert pace["gained"] == 2 and round(pace["days_per_level"], 2) == 5.33 and pace["since"] == 5
    assert pace["basis"] == "history"
    flat = R.level_pace([["2026-12-01", 37], ["2026-12-02", 37]])
    assert flat["since"] is None and flat["days_per_level"] == 5 and flat["basis"] == "assumed"
    assert R.level_pace([])["days_per_level"] == 4.0
    lv = R.level_days(37, 40, pace, np.random.default_rng(1), 1000)
    assert lv.min() >= 0 and 6 <= np.median(lv) <= 20


def test_sensitivity_says_what_moves_the_middle_date():
    o = R.outlook(100_000, 900_000, 37, 40, _steady(15, 10_000), [], NOW, sell_gold=100_000)
    sens = {s["what"]: s["days"] for s in o["sens"]}
    assert sens["50s more a day"] < -10                    # more income, sooner
    assert -15 < sens["sell what you hold now (10g)"] < 0   # 10g once at about 1g a day: some days sooner
    assert sens["level 25% faster"] == 0                     # gold is the gate: levelling faster changes nothing


def test_pausing_buys_for_use_is_a_knob_when_they_cost_something():
    """The riding study of Dec 5: 7g 44s of auction house buys for use in six days, more than his questing netted."""
    o = R.outlook(100_000, 900_000, 37, 40, _steady(15, 10_000), [], NOW, spend_day=12_400)
    sens = {s["what"]: s["days"] for s in o["sens"]}
    key = "pause auction house buys for use (1g 24s a day lately)"
    assert key in sens and sens[key] < sens["50s more a day"] < 0          # 1g 24s a day beats 50s a day
    quiet = R.outlook(100_000, 900_000, 37, 40, _steady(15, 10_000), [], NOW, spend_day=300)
    assert not any(s["what"].startswith("pause") for s in quiet["sens"])     # under 5s a day: no knob


def test_riding_status_keeps_its_fields_and_never_counts_the_war_chest():
    cap = {"gold": 200_000, "reserve_goal": {"name": "Riding", "gold": 900_000, "level": 40},
           "play_money": {"available": 50_000}}
    r = P.riding_status(cap, _steady(5, 10_000), [["2026-12-02", 37]], NOW, None, 0)
    assert {"goal", "have", "name", "eta_days", "pace_day"} <= set(r) and r["have"] == 150_000
    assert r["outlook"]["level"]["now"] == 37 and r["outlook"]["income"]["days"] == 4
    assert "outlook" not in P.riding_status(cap, _steady(5, 10_000))       # no clock, no outlook (as before)


def test_goal_level_and_the_capital_state():
    assert P.goal_level({"id": "riding40"}) == 40 and P.goal_level({"id": "x", "level": 60}) == 60
    assert P.goal_level({"id": "mount"}) is None

    class S(dict):
        def get(self, k, default=None):
            cur = self
            for part in k.split("."):
                if not isinstance(cur, dict) or part not in cur:
                    return default
                cur = cur[part]
            return cur
    cap = P.capital_state(S({"capital": {"reserve_goals": [{"id": "riding40", "name": "Riding", "gold": 90, "reserve": True}]}}),
                          100_000, 0)
    assert cap["reserve_goal"]["level"] == 40 and cap["reserve_goal"]["id"] == "riding40"


def test_next10_shows_the_range_and_the_addon_gets_new_keys_only():
    plan = {"generated": NOW.isoformat(), "capital": {"gold": 140_000, "reserve_goal": {"name": "Riding", "gold": 900_000, "level": 40},
                                                       "play_money": {"paused": {"until": "riding40"}}},
            "sell_batch": {"gold": 30_000, "text": "Post 2 items.", "count": 2, "minutes": 2}}
    n10 = P.next10(plan, _steady(8, 12_000), levels=[["2026-11-26", 36], ["2026-11-30", 37], ["2026-12-02", 37]])
    step = n10["steps"][-1]
    assert step["kind"] == "riding" and "about " in step["detail"] and "Riding: about " in step["detail"]
    assert "gold is the gate" in step["detail"] and "level 40 by about" in step["detail"]
    r = n10["riding"]
    assert r["eta_days"] is not None and r["outlook"]["sens"][1]["what"].startswith("sell what you hold now")
    a = site.addon_next10(n10)["riding"]
    assert set(a) == {"g", "h", "e", "p", "e10", "e50", "e90", "lv"}
    assert all(isinstance(a[k], int) for k in ("e10", "e50", "e90", "lv")) and a["e10"] <= a["e50"] <= a["e90"]
    assert a["e50"] == r["outlook"]["p50"] and a["lv"] == r["outlook"]["level"]["p50"]
    # without a clock (an old plan) the record is as before
    old = site.addon_next10(P.next10({k: v for k, v in plan.items() if k != "generated"}, _steady(8, 12_000)))["riding"]
    assert set(old) == {"g", "h", "e", "p"}


def test_with_the_gold_in_hand_the_step_waits_for_the_level():
    plan = {"generated": NOW.isoformat(), "capital": {"gold": 950_000, "reserve_goal": {"name": "Riding", "gold": 900_000, "level": 40}}}
    step = P.next10(plan, _steady(5, 1_000), levels=[["2026-12-02", 38]])["steps"][-1]
    assert step["detail"].startswith("You have the gold; level 40 by about ") and step["detail"].endswith("then go train riding.")
    step = P.next10(plan, _steady(5, 1_000), levels=[["2026-12-02", 40]])["steps"][-1]
    assert step["detail"] == "You have it: go train riding."


def test_track_level_keeps_one_point_per_market_day(tmp_path):
    store = Store(tmp_path / "data", tmp_path / "cache")
    inv = {"chars": {"a": {"level": 37}, "b": {"level": 22}}}
    assert P.track_level(store, inv, "2026-12-01") == [["2026-12-01", 37]]
    inv["chars"]["a"]["level"] = 38
    P.track_level(store, inv, "2026-12-02")
    assert P.track_level(store, {"chars": {"a": {"level": 38}}}, "2026-12-02") == [["2026-12-01", 37], ["2026-12-02", 38]]
    assert P.track_level(store, None, "2026-12-03") == [["2026-12-01", 37], ["2026-12-02", 38]]    # no sync: unchanged


def test_a_shrinking_purse_has_no_date_within_a_year():
    pts = _steady(20, -5_000, start=200_000)
    o = R.outlook(100_000, 900_000, 38, 40, pts, [], NOW)
    assert o["p50"] is None and o["p90"] is None and o["dates"]["p50"] is None
    assert R.describe(o).startswith("Riding: not within a year at this pace")
    a = site.addon_next10({"steps": [], "riding": {"goal": 900_000, "have": 100_000, "outlook": o}})["riding"]
    assert "e50" not in a and "e90" not in a and a["lv"] == o["level"]["p50"]      # unknown keys are left out
