"""Red-team review of the money paths (Nov 28): one regression test per fixed bug."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

from wowgold import pipeline

NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)
REPO = Path(__file__).resolve().parents[1]


class S:
    def __init__(self, d):
        self.d = d

    def get(self, k, default=None):
        return self.d.get(k, default)

    def market_day(self, ts):
        return "2026-11-28"


def test_wagers_leave_out_what_you_gather_yourself():
    # pipeline.py called gatherable_ids(settings, inv, view, meta) against its (settings, view, meta, inv) signature:
    # it raised every run, the error was swallowed, and Peacebloom swings were offered to a herbalist
    view = pd.DataFrame.from_dict({
        2447: dict(name="Peacebloom", mkt=50, min=35, qty=11000, qty_med=11000, tags=["farm_herb"]),
        15997: dict(name="Thorium Shells", mkt=46, min=46, qty=53000, qty_med=48000, tags=["curated"]),
    }, orient="index")
    meta = {2447: {"name": "Peacebloom", "class_id": 7, "subclass_id": 9},
            15997: {"name": "Thorium Shells", "class_id": 6, "subclass_id": 3}}
    inv = {"chars": {"Edgarr": {"name": "Edgarr", "level": 37,
                                "professions": [{"name": "Herbalism", "rank": 140}, {"name": "Fishing", "rank": 242}]}}}
    ctx = SimpleNamespace(settings=S({}), view=view, meta=meta, inv=inv, paths=SimpleNamespace(config=REPO / "config"))
    got = pipeline.gathered_items(ctx)
    assert 2447 in got and 15997 not in got


class Nested(dict):
    def get(self, k, default=None):
        cur = self
        for part in k.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return default
            cur = cur[part]
        return cur

    def market_day(self, ts):
        return "2026-11-28"


# Thorium Shells on Nov 28: 99c -> 90c -> 52c -> 46c in four hourly snapshots. The forecast starts from the 12-hour
# median of the typical price (71c) and peaks at 82c (+16% from 71c) for the Dec 9 raids; the book sits at 46c.
SHELLS = dict(name="Thorium Shells", min=46, mkt=46, min_b15=34, min_b50=36, min_b75=46, b10=34, b15=34, b25=35,
              b50=36, b75=46, b90=62, qty=53474, qty_med=48289, d5=24475, d10=27475, sold_day_lo=float("nan"),
              hours=96, vol_daily=0.11, chg_7d=0.2, band_pos=0.43, tags=["curated", "raid_hunter"], named=True,
              data_quality="backfill")
SHELLS_FC = pd.DataFrame({"level": [71], "best_median": [82.0], "best_label": ["raids-dec9-1d"],
                          "best_target": ["2026-12-08T15:00:00+00:00"], "exp_return_best": [82 / 71 - 1],
                          "best_event_part": [0.216], "best_drift_part": [-0.067], "drivers": ["raids-dec9:raid_hunter"],
                          "best_drivers": ["raids-dec9:raid_hunter"], "prior_conf": [0.35]}, index=[15997])


def _shell_points():
    rows = [("+1d", 1.0, 72, 56, 91, 0.0485, 0.0654), ("+3d", 3.0, 73, 52, 102, 0.0826, 0.1115),
            ("+7d", 7.0, 78, 47, 128, 0.1668, 0.2252), ("raids-dec9-1d", 10.31, 82, 43, 157, 0.25, 0.3375)]
    return pd.DataFrame([{"item": 15997, "label": lb, "h_days": h, "median": m, "p10": lo, "p90": hi, "effect": e,
                          "eff_sd": es, "drivers": "raids-dec9:raid_hunter"} for lb, h, m, lo, hi, e, es in rows])


def test_a_forecast_is_a_move_from_its_own_level_not_from_todays_price():
    from wowgold import betting, farming, plan
    from wowgold import wagers as W

    view = pd.DataFrame.from_dict({15997: SHELLS}, orient="index")
    pts = _shell_points()
    bet = {"id": "event:15997:2026-11-28", "kind": "event", "item": 15997, "name": "Thorium Shells", "entry_max": 47,
           "qty": 300, "target": 82, "target_date": "2026-12-08T15:00:00+00:00", "events": ["raids-dec9"]}
    card = W.card_from_bet(bet, view, pts, {}, NOW, {}, {15997: 0.35}, None, {15997: 71.0})
    # the median path ends near 46c x 82/71 = 53c (it used to run through the forecast's own 72c-82c prices)
    assert abs(card["model"]["median_by"] - 53) <= 2
    assert card["_unit"]["p_hit"] < 0.35 and card["p_hit_forecast"] < 0.2   # was 0.71 and 0.65 (82c is +78% from 46c)

    # the bet generator: +16% from 46c doesn't clear the 15% bar after the cut (it booked 82c, +66%)
    s = Nested({"bets": {"min_expected_return": 0.15}, "capital": {"play_money": {"max_per_bet_gold": 1.0}},
                "game": {"fees": {"faction_cut": 0.05}}})
    best, wild = betting.generate(view, SHELLS_FC, pts, s, NOW)
    assert not [b for b in best + wild if b["kind"] in ("event", "wild-event")]

    # the plan's hold call: +16% is not "+78%", and while saving for riding it's under the 25% bar
    f = SHELLS_FC.loc[15997]
    assert plan._hold_call(f, 46.0, NOW, saving=True) is None
    hold = plan._hold_call(f, 46.0, NOW, saving=False)
    assert hold and "(+15%)" in hold["why"] and "53c" in hold["why"]
    # farming's advice reads the same move
    code, why, _ = farming._advice(pd.Series(SHELLS), f, {"raids-dec9": "the Dec 9 raids"}, 0.05, saving=True, now=NOW)
    assert code != "hold"
