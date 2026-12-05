"""Forecast v2 after the red team of Dec 2, 2026 (scratch report redteam_v2): event-adjusted level model, no
reversion in what consumers read, path event sd, band floors, holdout houses kept out of the backtest's references,
and the legacy engine still equal to main's on the view the pipeline builds."""

from __future__ import annotations

import json
import math
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

import forecast_market as fm
from wowgold import backtest as bt
from wowgold.calendar import Calendar
from wowgold.forecast import Priors, effect_change_sd, forecast_items, item_effect

GOLDEN = Path(__file__).parent / "data" / "forecast_legacy_golden.json"
T0 = pd.Timestamp("2026-11-25T10:26Z")


def _close(a, b, path=""):
    if isinstance(a, dict):
        assert set(a) == set(b), path
        for k in a:
            _close(a[k], b[k], f"{path}.{k}")
    elif isinstance(a, list):
        assert len(a) == len(b), path
        for i, (x, y) in enumerate(zip(a, b)):
            _close(x, y, f"{path}[{i}]")
    elif isinstance(a, float) and isinstance(b, (int, float)):
        assert abs(a - b) <= max(1.0, 1e-6 * abs(a)) if abs(a) > 10 else abs(a - b) <= 1e-4, (path, a, b)
    else:
        assert a == b, (path, a, b)


def test_legacy_equals_main_on_the_view_the_pipeline_builds():
    """The view as analytics.market_view builds it carries vol_daily (the audit's) and vol_daily_legacy (main's):
    legacy reads vol_daily_legacy on purpose, and its output equals main's code on main's view (reference written by
    main, commit 2c3cce44, on the same selftest market)."""
    h, v, now = fm.market()
    assert {"vol_daily", "vol_daily_legacy"} <= set(v.columns)
    ref = json.loads(GOLDEN.read_text(encoding="utf-8"))["main_pipeline_view"]
    s, p = forecast_items(v, h, fm.calendar(), fm.priors(), now, fm.LAUNCH, -0.02, recurring=True)
    _close(json.loads(s.reset_index().to_json(orient="records")), ref["summary"], "summary")
    _close(json.loads(p.to_json(orient="records")), ref["points"], "points")


def _runup_market(n_items=30, hours=144, sd=0.03, seed=3):
    """Steady items (iid noise around a fixed base) tagged raid_consumable, with the raid's run-up in their prices."""
    rng = np.random.default_rng(seed)
    cal, pr = fm.calendar(), fm.priors()
    tags = {"raid_consumable"}
    ts = [T0 + pd.Timedelta(hours=k) for k in range(hours)]
    eff = [item_effect(tags, cal.events, pr, t.to_pydatetime())[0] for t in ts]
    rows, base = [], {}
    for i in range(n_items):
        b = 1000.0 * math.exp(rng.normal(0, 0.5))
        base[1000 + i] = b
        for t, e in zip(ts, eff):
            p = round(b * math.exp(e + rng.normal(0, sd)))
            rows.append({"ts": t, "item": 1000 + i, "mkt": p, "min": p, "sold_lo": 2, "gap_h": 1.0})
    h = pd.DataFrame(rows)
    from wowgold.analytics import market_view
    v = market_view(h.assign(n=5, qty=50, p10=h["mkt"], p25=h["mkt"], p50=h["mkt"], sold_hi=2, d5=0, d10=0, d25=0,
                             cost10=0, new_qty=0), lookback_days=7)
    v = v[v["mkt"] > 0].copy()
    v["tags"] = [sorted(tags) for _ in v.index]
    now = (h["ts"].max() + pd.Timedelta(minutes=5)).to_pydatetime()
    return h, v, now, base


def test_v2_keeps_an_event_run_up_already_in_the_price():
    """Red team #1: the run-up was faded as a spike and blended away; on event-adjusted prices the peak forecast is
    the base times the effect at the peak (here within 5%), at least as close as legacy."""
    h, v, now, base = _runup_market()
    cal, pr = fm.calendar(), fm.priors()
    peak_eff = item_effect({"raid_consumable"}, cal.events, pr, cal.events[0].start - timedelta(days=1))[0]
    assert peak_eff > item_effect({"raid_consumable"}, cal.events, pr, now)[0] + 0.1    # the run-up has begun
    miss = {}
    for model in ("legacy", "v2"):
        _, p = forecast_items(v, h, cal, pr, now, fm.LAUNCH, 0.0, model=model)
        pk = p[p["label"] == "raid-test-1d"]
        truth = pk["item"].map(base).to_numpy() * math.exp(peak_eff)
        miss[model] = float(np.median(np.log(pk["median"].to_numpy() / truth)))
    assert abs(miss["v2"]) < 0.05
    assert abs(miss["v2"]) <= abs(miss["legacy"]) + 0.01


def _dip_market():
    """40 steady items; item 1 dropped to half its price in the last two hours (no event, no drift)."""
    rng = np.random.default_rng(1)
    t0 = pd.Timestamp("2026-11-20T00:26Z")
    rows = []
    for i in range(1, 41):
        d = 0.0
        for k in range(240):
            d = 0.9 * d + 0.05 * rng.standard_normal()
            p = 1000 * math.exp(d)
            if i == 1 and k >= 238:
                p = 500.0
            rows.append({"ts": t0 + pd.Timedelta(hours=k), "item": i, "mkt": p, "min": p, "sold_lo": 3, "gap_h": 1.0})
    h = pd.DataFrame(rows)
    v = pd.DataFrame({"mkt": 500.0, "min": 500.0, "tags": [[]], "vol_daily": 0.05, "hours": 240.0,
                      "data_quality": "good"}, index=[1])
    return h, v, h["ts"].max().to_pydatetime()


def test_v2_summary_holds_no_reversion_and_ranks_only_scored_horizons():
    """Red team #2: a dip the model expects to recover is not an opportunity. The summary's level is the 12-hour
    median, its best point is ranked on events + drift (+ cost push) only, among +Nd points up to 2 days and event
    peaks; the level model's move is reported apart (best_reversion_part, best_model_median)."""
    h, v, now = _dip_market()
    kw = dict(horizons=(1, 3, 7, 14, 30))
    s, p = forecast_items(v, h, Calendar([], []), Priors({}), now, now - timedelta(days=30), 0.05, **kw, model="v2")
    r = s.loc[1]
    m = p.set_index("label")["median"]
    assert m["+3d"] > 1.3 * r["level_last"]                         # the points do forecast the recovery
    assert r["best_label"] == "+1d"                                   # never +30d on drift
    assert abs(r["exp_return_best"] - (math.exp(r["best_drift_part"]) - 1)) < 0.01
    assert abs(r["exp_return_best"]) < 0.05                           # the site/addon gate (|ret| >= 5%) skips it
    assert r["best_reversion_part"] != 0 and r["best_model_median"] == m["+1d"]
    sl, _ = forecast_items(v, h, Calendar([], []), Priors({}), now, now - timedelta(days=30), 0.05, **kw)
    assert r["level"] == sl.loc[1, "level"]
    assert sl.loc[1, "best_label"] == "+30d"                         # legacy unchanged
    assert "best_reversion_part" not in sl.columns


def test_v2_best_point_is_an_event_peak_or_up_to_two_days():
    h, v, now = fm.market()
    s, _ = forecast_items(v, h, fm.calendar(), fm.priors(), now, fm.LAUNCH, 0.05, recurring=True, model="v2")
    labs = s["best_label"].dropna()
    assert len(labs) and all(not lb.startswith("+") or lb in ("+1d",) for lb in labs)
    ok = s["best_label"].notna()
    move = s.loc[ok, "best_event_part"] + s.loc[ok, "best_drift_part"]
    assert np.allclose(s.loc[ok, "exp_return_best"], np.exp(move) - 1, atol=0.01)


def test_event_sd_keeps_the_largest_change_on_the_path():
    """Red team #7: after the peak the effect comes back toward today's, but the bump's uncertainty stays."""
    pr, ev = fm.priors(), fm.calendar().events
    tags = {"raid_consumable"}
    early = ev[0].start - timedelta(days=20)
    peak = ev[0].start - timedelta(days=1)
    at_peak = effect_change_sd(tags, ev, pr, early, peak)
    assert effect_change_sd(tags, ev, pr, early, peak + timedelta(days=40)) >= at_peak - 1e-9
    assert effect_change_sd(tags, ev, pr, early, peak + timedelta(days=10)) >= at_peak - 1e-9
    # on the way up the largest change is the endpoint's
    mid = peak - timedelta(days=5)
    assert effect_change_sd(tags, ev, pr, early, mid) < at_peak


def test_v2_band_floors_for_flat_and_one_copper_items():
    """Red team #8: p10 never rounds to 0 and a flat-priced item's band is not zero wide."""
    t0 = pd.Timestamp("2026-11-25T10:26Z")
    rng = np.random.default_rng(0)
    rows = []
    for i in range(60):
        for k in range(120):
            if i < 20:
                p = 2 if rng.random() < 0.7 else 1                     # 1-2 copper items
            elif i < 40:
                p = 5000                                               # flat items
            else:
                p = round(5000 * math.exp(rng.normal(0, 0.1)))
            rows.append({"ts": t0 + pd.Timedelta(hours=k), "item": i, "mkt": p, "min": p, "sold_lo": 1, "gap_h": 1.0})
    h = pd.DataFrame(rows)
    last = h[h["ts"] == h["ts"].max()].set_index("item")["mkt"]
    v = pd.DataFrame({"mkt": last.astype(float), "min": last.astype(float), "tags": [[] for _ in last],
                      "vol_daily": 0.05, "hours": 120.0, "data_quality": "good"})
    now = h["ts"].max().to_pydatetime()
    _, p = forecast_items(v, h, Calendar([], []), Priors({}), now, now - timedelta(days=30), 0.0, model="v2")
    assert (p["p10"] >= 1).all()
    assert (p["p90"] > p["median"]).all()
    flat = p[p["item"].between(20, 39)]
    assert (flat["p10"] < flat["median"]).all()


def test_backtest_keeps_the_holdout_out_of_the_references(tmp_path):
    """Red team #5: a dev run reads no holdout house as a cross-house reference; the exam run may."""
    env = bt.BacktestEnv(house=111, no_refs=bt.HOLDOUT)
    assert not set(bt._ref_houses(env)) & {111, 114, 124}
    assert set(bt._ref_houses(bt.BacktestEnv(house=111))) == {113, 114, 116, 117, 120, 124}
    rows = []
    for house in (113, 114, 116):
        for k in range(30):
            for it in (1, 2, 3):
                p = 100 * it
                rows.append({"ts": (T0 + pd.Timedelta(hours=k)).strftime(bt.TS_FORMAT), "item": it, "n": 1, "qty": 1,
                             "min": p, "mkt": p, "p10": p, "p25": p, "p50": p, "d5": 0, "d10": 0, "d25": 0,
                             "cost10": 0, "sold_lo": 1, "sold_hi": 1, "new_qty": 0, "gap_h": 1.0, "sold_sure": 0,
                             "house": house})
    df = pd.DataFrame(rows)
    for house, g in df.groupby("house"):
        g.drop(columns="house").to_csv(tmp_path / f"h{house}_2026-11-25.csv.gz", index=False)
    env = bt.BacktestEnv(house=111, archives=str(tmp_path), no_refs=bt.HOLDOUT)
    a = bt._other_hourly(env, [1, 2])
    assert set(a) == {113, 116} and set(a[113]["item"]) == {1, 2}
    b = bt._other_hourly(env, [1, 3])                                  # same size, other items: not the cached set
    assert set(b[113]["item"]) == {1, 3}
    c = bt._other_hourly(bt.BacktestEnv(house=111, archives=str(tmp_path)), [1, 3])
    assert set(c) == {113, 114, 116}


def test_backtest_cli_refuses_the_holdout_without_exam(tmp_path):
    import importlib.util
    import pytest
    spec = importlib.util.spec_from_file_location("bt_cli", Path(__file__).parents[1] / "research" / "forecast"
                                                  / "backtest.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with pytest.raises(SystemExit):
        mod.main(["--archives", str(tmp_path), "--houses", "114", "--out", str(tmp_path / "x")])


def test_v2_runs_without_events_or_tags():
    """The event adjustment is a no-op without matching priors (no tags column at all)."""
    h, v, now = _dip_market()
    v = v.drop(columns=["tags"])
    s, p = forecast_items(v, h, Calendar([], []), Priors({}), now, now - timedelta(days=30), 0.0, model="v2")
    assert s.attrs["levelmodel"]["event_adjusted"] and not p.empty

