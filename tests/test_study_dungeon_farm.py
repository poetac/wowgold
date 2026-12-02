"""research/studies/dungeon_farm.py: the drop chance's Beta (prior, update, quantiles), a run's value an hour under
the reset cap, the break-even chance, and counting a boss's kills and drops from the loot log."""
import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def dg():
    path = ROOT / "research" / "studies" / "dungeon_farm.py"
    spec = importlib.util.spec_from_file_location("dungeon_farm", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["dungeon_farm"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_beta_quantiles_match_closed_forms(dg):
    assert dg.beta_quantile(0.3, 1, 1) == pytest.approx(0.3, abs=1e-6)          # uniform
    assert dg.beta_quantile(0.25, 2, 1) == pytest.approx(0.5, abs=1e-6)         # cdf x^2
    assert dg.beta_quantile(0.5, 1, 3) == pytest.approx(1 - 0.5 ** (1 / 3), abs=1e-6)
    assert dg.beta_cdf(0.07, 0.84, 11.16) + dg.beta_cdf(0.93, 11.16, 0.84) == pytest.approx(1, abs=1e-9)


def test_prior_is_wide_and_kills_narrow_it(dg):
    a, b = dg.beta_prior(0.07, 12)
    assert a / (a + b) == pytest.approx(0.07)
    lo, hi = dg.beta_quantile(0.05, a, b), dg.beta_quantile(0.95, a, b)
    assert lo < 0.01 and hi > 0.18                                              # covers 1% to 20%
    a2, b2 = dg.posterior(a, b, kills=60, drops=3)
    assert a2 / (a2 + b2) == pytest.approx((0.84 + 3) / 72)
    assert dg.beta_quantile(0.95, a2, b2) - dg.beta_quantile(0.05, a2, b2) < hi - lo
    with pytest.raises(ValueError):
        dg.posterior(a, b, kills=2, drops=3)


def test_an_hour_holds_at_most_five_runs_and_pays_the_walk_once(dg):
    assert dg.runs_an_hour(30) == 2
    assert dg.runs_an_hour(6) == 5                                              # the reset cap, not 10
    assert dg.per_hour(10000, 30, session_min=60, travel=0) == pytest.approx(20000)
    assert dg.per_hour(10000, 30, session_min=60, travel=30) == pytest.approx(20000 / 1.5)


def test_break_even_chance(dg):
    # 20-minute runs (3 an hour), 2g an hour wanted, 10s trash a run: a run must bring 66s67, so 56s67 from drops
    p = dg.break_even(20000, 20, 1000, [100000], session_min=60, travel=0)
    assert p == pytest.approx((20000 / 3 - 1000) / 100000)
    assert dg.break_even(20000, 20, 10000, [100000], session_min=60) == 0.0    # trash alone beats it
    assert dg.break_even(20000, 20, 0, [0], session_min=60) is None


def test_blueprint_net_takes_the_undercut_cut_and_deposit(dg):
    assert dg.blueprint_net(100000) == pytest.approx(100000 * 0.97 * 0.95 - 225)
    assert dg.blueprint_net(0) == 0


def test_kills_and_drops_from_the_loot_log(dg):
    bp, boss = 273096, 3886
    loot = [
        {"t": 0, "npc": boss, "items": [{"i": 1, "q": 1}]},
        {"t": 30, "npc": boss, "items": [{"i": bp, "q": 1}]},                 # the same corpse reopened: one kill
        {"t": 1000, "npc": boss, "items": [{"i": 2, "q": 1}]},
        {"t": 2000, "npc": boss, "items": [{"i": bp, "q": 1}]},
        {"t": 2010, "npc": 999, "items": [{"i": bp, "q": 1}]},                # another creature: not counted
    ]
    assert dg.kills_and_drops(loot, boss, bp) == (3, 2)
    assert dg.kills_and_drops(loot, None, bp) == (0, 0)


def test_item_market_counts_from_the_new_series(dg):
    ts = pd.date_range("2026-11-30T10:30Z", periods=48, freq="h")
    df = pd.DataFrame({"ts": ts, "item": 7, "min": [1000] * 24 + [1200] * 24, "n": 10,
                       "sold_lo": [2] * 24 + [1] * 24, "gap_h": 1.0})
    m = dg.item_market(df, 7, hours=24)
    assert m["low"] == 1200 and m["new_series"]
    assert m["gone_day"] == pytest.approx(24) and m["gone_day_old"] == pytest.approx(48)


def test_npcs_by_zone_names_the_bosses(dg):
    loot = [{"zone": "Shadowfang Keep", "npc": 3886}, {"zone": "Shadowfang Keep", "npc": 1},
            {"zone": "Shadowfang Keep", "npc": 1}, {"zone": "Duskwood", "npc": 5}, {"zone": "Shadowfang Keep"}]
    assert dg.npcs_by_zone(loot) == {"Shadowfang Keep": {3886: 1, 1: 2}, "Duskwood": {5: 1}}
    assert dg.npcs_by_zone(loot, {"Duskwood"}) == {"Duskwood": {5: 1}}


def test_every_run_evaluates(dg):
    ids = {d["item"]: 100 + k for k, d in enumerate(d for r in dg.RUNS for d in r["drops"])}
    market = {i: {"low": 100000, "gone_day": 5, "listed": 10, "lows": {}} for i in ids.values()}
    for r in dg.RUNS:
        x = dg.evaluate(r, market, ids, {}, [], alt=2.0)
        assert x["low"]["hour"] <= x["mid"]["hour"] <= x["high"]["hour"]
        assert x["break_even"] is not None and 0 <= x["break_even"] < 1
