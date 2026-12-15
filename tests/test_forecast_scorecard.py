"""The forecast scorecard (forecast_scorecard.py): verdicts per kind of good and horizon against no change and the
weekday baseline, the inheritance of a verdict to unscored horizons, and the fallback the owner sees."""
from __future__ import annotations

import json
import math
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import numpy as np
import pandas as pd

from wowgold import forecast_scorecard as fsc
from wowgold import plan as plan_mod
from wowgold import shopping

T0 = datetime(2026, 12, 3, 10, 30, tzinfo=timezone.utc)
HERB, CLOTH = set(range(1, 41)), set(range(101, 141))


def tags_of(i):
    return {"farm_herb"} if i in HERB else {"farm_cloth", "raid_consumable"} if i in CLOTH else {"gear"}


def synth_rows(days=20, seed=3):
    """Herbs: a forecast that knows most of the move (it ADDS). Cloth: a forecast 25% too high every day (HARMS)."""
    rng = np.random.default_rng(seed)
    rows = []
    for d in range(days):
        made = T0 + timedelta(days=d)
        for i in sorted(HERB | CLOTH):
            lb = math.log(1000.0)
            la = lb + rng.normal(0, 0.10)
            if i in HERB:
                lm, w = la + rng.normal(0, 0.02), 0.08
            else:
                lm, w = lb + 0.25, 0.05
            rows.append({"item": i, "label": "+1d", "h_days": 1.0, "made": made.isoformat(),
                         "target": (made + timedelta(days=1)).isoformat(), "median": math.exp(lm),
                         "p10": math.exp(lm - w), "p90": math.exp(lm + w), "actual": math.exp(la),
                         "naive_err": la - lb, "model": "v2"})
    return rows


def test_group_of_puts_what_a_good_is_before_what_drives_it():
    assert fsc.group_of({"farm_cloth", "raid_consumable"}) == "cloth"      # Runecloth's tags
    assert fsc.group_of({"raid_consumable", "event_driven"}) == "raid consumables"
    assert fsc.group_of({"epic", "raid_consumable"}) == "gear"
    assert fsc.group_of({"holiday_winter_veil"}) == "event goods"
    assert fsc.group_of(set()) == "other"


def test_horizon_key_reads_the_nearest_scored_horizon_below():
    assert [fsc.horizon_key(h) for h in (1, 2, 3, 5, 7, 10, 14, 30, 0.5)] == [1, 1, 3, 3, 7, 7, 14, 14, 1]


def test_mode_of():
    assert fsc.mode_of(None) == "no_edge" and fsc.mode_of(True) == "no_edge"
    assert fsc.mode_of(False) == "off" and fsc.mode_of("harms") == "harms" and fsc.mode_of("bogus") == "no_edge"


def test_build_finds_adds_and_harms_on_held_out_days():
    df = fsc.frame_from_scores(synth_rows(), tags_of, model="v2", window_days=None)
    card = fsc.build(df, model="v2")
    cells = {(c["group"], c["h"]): c for c in card["cells"]}
    assert cells[("herbs", 1)]["verdict"] == fsc.ADDS
    assert cells[("herbs", 1)]["point"]["verdict"] == fsc.ADDS
    assert cells[("cloth", 1)]["verdict"] == fsc.HARMS
    assert cells[("cloth", 1)]["ratio"] > 1
    # the warm-up: the first days have no resolved rows for no change's band and are not scored
    assert cells[("herbs", 1)]["days"] < 20
    assert ["cloth", 1] in card["fallback"] and ["herbs", 1] not in card["fallback"]
    assert "herbs +1d" in fsc.edge_line(card) and "it adds nothing for cloth +1d" in fsc.edge_line(card)
    json.dumps(card)      # the state file and the Research page read it


def test_rows_of_another_engine_or_before_v2_are_left_out():
    rows = synth_rows(days=3)
    rows[0]["model"] = "v3"
    old = dict(rows[1], made="2026-11-30T10:00:00+00:00", target="2026-12-01T10:00:00+00:00")
    old.pop("model")
    df = fsc.frame_from_scores(rows[:2] + [old], tags_of, model="v2", window_days=None)
    assert len(df) == 3 and df["own"].tolist() == [False, True, False]      # the others feed the baselines only


def test_verdict_inherits_down_the_horizons():
    card = {"cells": [{"group": "cloth", "h": 3, "verdict": fsc.NO_EDGE, "baseline": "no_change"},
                      {"group": "cloth", "h": 7, "verdict": fsc.THIN},
                      {"group": "gear", "h": 1, "verdict": fsc.THIN}],
            "all": [{"group": "all", "h": 1, "verdict": fsc.ADDS, "baseline": "no_change", "point": {"verdict": fsc.ADDS}},
                    {"group": "all", "h": 7, "verdict": fsc.THIN}]}
    assert fsc.verdict_for(card, "cloth", 7)[0] == fsc.NO_EDGE          # thin at +7: the +3 verdict counts
    assert fsc.verdict_for(card, "cloth", 30)[0] == fsc.NO_EDGE
    assert fsc.verdict_for(card, "gear", 1)[:1] == (fsc.ADDS,)          # thin cell: the all-goods verdict
    assert fsc.verdict_for(card, "gear", 1)[2] == "all +1d"
    assert fsc.verdict_for({}, "gear", 1)[0] == fsc.THIN
    assert fsc.moves_trusted(card, "gear", 1) and not fsc.moves_trusted(card, "cloth", 3)
    assert fsc.moves_trusted({}, "cloth", 3)      # nothing judged: as before


def _card():
    return fsc.build(fsc.frame_from_scores(synth_rows(), tags_of, model="v2", window_days=None), model="v2")


def _points(items=(5, 105), labels=("+1d", "+3d")):
    rows = []
    for i in items:
        for lab in labels:
            h = float(lab[1:-1])
            rows.append({"item": i, "label": lab, "h_days": h, "median": 900.0, "p10": 800.0, "p90": 1000.0})
    return pd.DataFrame(rows)


def test_apply_points_falls_back_and_keeps_the_raw():
    card = _card()
    p = fsc.apply_points(_points(), card, {5: 1000.0, 105: 1000.0}, tags_of, T0)
    herb = p[p["item"] == 5]
    cloth = p[p["item"] == 105]
    assert (herb["edge"] == "yes").all() and (herb["median"] == 900).all()
    assert (cloth["edge"] == "none").all()
    # no change, or no change moved by a weekday step of under 1% (the better baseline of the cell)
    assert np.allclose(cloth["median"], 1000, rtol=0.01) and (cloth["median_raw"] == 900).all()
    assert (cloth["p10"] < 1000).all() and (cloth["p90"] > 1000).all()
    # harms only: cloth HARMS still falls back; off: nothing changes
    assert (fsc.apply_points(_points(), card, {105: 1000.0}, tags_of, T0, mode="harms")
            .query("item == 105")["edge"] == "none").all()
    assert fsc.apply_points(_points(), card, {105: 1000.0}, tags_of, T0, mode="off") is not None
    assert "edge" not in fsc.apply_points(_points(), card, {105: 1000.0}, tags_of, T0, mode="off")


def test_apply_summary_takes_the_move_away_and_plan_says_no_edge():
    card = _card()
    pts = fsc.apply_points(_points(labels=("+7d",)), card, {5: 1000.0, 105: 1000.0}, tags_of, T0)
    target = (T0 + timedelta(days=7)).isoformat()
    summ = pd.DataFrame([{"item": i, "level": 1000.0, "best_label": "+7d", "best_median": 1400.0,
                          "best_target": target, "exp_return_best": 0.4, "best_event_part": 0.3,
                          "best_drift_part": 0.0} for i in (5, 105)]).set_index("item")
    s = fsc.apply_summary(summ, pts)
    assert s.at[105, "edge"] == "none" and s.at[105, "best_median"] == 1000
    assert s.at[105, "best_event_part"] == 0 and s.at[105, "best_median_raw"] == 1400
    assert s.at[5, "edge"] == "yes" and s.at[5, "best_median"] == 1400
    assert plan_mod._hold_call(s.loc[5], 1000.0, T0, False)               # an edge: the hold stands
    assert plan_mod._hold_call(s.loc[105], 1000.0, T0, False) is None     # none: no hold for the rise
    assert "no edge" in plan_mod._no_edge_words(s.loc[105], 1000.0, T0, False)
    assert plan_mod._no_edge_words(s.loc[5], 1000.0, T0, False) == ""


def test_shopping_says_no_edge_instead_of_wait():
    card = _card()
    raw = pd.DataFrame([{"item": i, "label": f"+{d}d", "h_days": float(d), "median": 800.0, "p10": 700.0,
                         "p90": 900.0} for i in (5, 105) for d in (1, 2, 3)])
    pts = fsc.apply_points(raw, card, {5: 1000.0, 105: 1000.0}, tags_of, T0)
    view = pd.DataFrame([{"item": i, "min": 1000, "mkt": 1000, "qty": 500, "d5": 100} for i in (5, 105)]).set_index("item")
    meta = {5: {"name": "Herb A"}, 105: {"name": "Cloth B"}}
    lists = [{"id": "t", "name": "Test", "note": "", "need_by": T0.date() + timedelta(days=5), "skip_over": 0.25,
              "lines": [{"name": n, "qty": 10, "group": "core", "need_by": None, "note": ""} for n in ("Herb A", "Cloth B")]}]
    built = shopping.build(lists, view, pts, T0.date().isoformat(), None, meta, {})
    by = {ln["name"]: ln for ln in built["lists"][0]["lines"]}
    assert by["Herb A"]["call"] == "wait"                  # the forecast has an edge on herbs: its dip stands
    assert by["Cloth B"]["call"] == "buy" and by["Cloth B"]["no_edge"]
    assert by["Cloth B"]["say"].startswith("No edge")


def test_edge_fallback_in_the_pipeline_logs_the_raw(tmp_path):
    from wowgold import pipeline
    from wowgold.store import Store

    store = Store(tmp_path / "data", tmp_path / "cache")
    store.write_json(fsc.STATE, _card())
    pts = _points()
    summ = pd.DataFrame([{"item": i, "level": 1000.0, "best_label": "+3d", "best_median": 900.0,
                          "best_target": (T0 + timedelta(days=3)).isoformat(), "exp_return_best": -0.1,
                          "best_event_part": 0.0, "best_drift_part": -0.1} for i in (5, 105)]).set_index("item")
    hourly = pd.DataFrame([{"ts": pd.Timestamp(T0) - pd.Timedelta(hours=1), "item": i, "mkt": 1000.0} for i in (5, 105)])
    settings = SimpleNamespace(get=lambda k, d=None: d)
    ctx = SimpleNamespace(settings=settings, fc_points=pts, fc_summary=summ, hourly=hourly, now=T0,
                          universe=SimpleNamespace(tags_for=lambda i, meta: tags_of(i)), meta={}, health={},
                          fc_points_raw=None, fc_edge=None)
    pipeline.edge_fallback(ctx, store, "v2")
    assert ctx.fc_points_raw is pts
    assert ctx.health["forecast_edge"]["fallback_points"] == 2
    assert np.allclose(ctx.fc_points.query("item == 105")["median"], 1000, rtol=0.01)
    assert ctx.fc_summary.at[105, "edge"] == "none"
    # off: nothing changes
    ctx2 = SimpleNamespace(**dict(vars(ctx), fc_points=pts, fc_summary=summ, fc_points_raw=None, health={},
                                  settings=SimpleNamespace(get=lambda k, d=None: False if k == "forecast.scorecard_fallback" else d)))
    pipeline.edge_fallback(ctx2, store, "v2")
    assert ctx2.fc_points is pts and ctx2.fc_points_raw is None
