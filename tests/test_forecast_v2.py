"""Forecast v2 (forecast.model, levelmodel.py) and the legacy engine kept as it was."""

import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import forecast_market as fm
from wowgold import levelmodel
from wowgold.calendar import Calendar
from wowgold.configcheck import settings_errors as check_settings
from wowgold.forecast import Priors, effect_change_sd, forecast_items, item_effect

GOLDEN = Path(__file__).parent / "data" / "forecast_legacy_golden.json"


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


@pytest.mark.parametrize("name,kw", [("default", {}), ("clamped_risk", {"drift_mode": "clamped",
                                                                       "best_target": "risk_adjusted"})])
def test_legacy_output_is_unchanged_on_the_selftest_market(name, kw):
    """forecast_items' legacy output on the selftest market equals what it was before v2 was added (the reference
    in tests/data was written by the code of Dec 2, 2026 before the change). The view here has no
    vol_daily_legacy column, so the volatility it reads is the same as then."""
    h, v, now = fm.market()
    v = v.drop(columns=["vol_daily_legacy"], errors="ignore")
    ref = json.loads(GOLDEN.read_text(encoding="utf-8"))[name]
    for extra in ({}, {"model": "legacy"}, {"model": "legacy", "cross_house": "offset", "others": {1: h, 2: h}}):
        s, p = forecast_items(v, h, fm.calendar(), fm.priors(), now, fm.LAUNCH, -0.02, recurring=True, **kw, **extra)
        _close(json.loads(s.reset_index().to_json(orient="records")), ref["summary"], "summary")
        _close(json.loads(p.to_json(orient="records")), ref["points"], "points")


def test_legacy_reads_the_pre_audit_volatility_when_the_view_has_it():
    h, v, now = fm.market()
    assert "vol_daily_legacy" in v
    v2 = v.copy()
    v2["vol_daily_legacy"] = 0.5
    _, a = forecast_items(v, h, fm.calendar(), fm.priors(), now, fm.LAUNCH, 0.0)
    _, b = forecast_items(v2, h, fm.calendar(), fm.priors(), now, fm.LAUNCH, 0.0)
    wa = np.log(a["p90"] / a["p10"]).median()
    wb = np.log(b["p90"] / b["p10"]).median()
    assert wb > wa
    # v2 does not read it
    _, c = forecast_items(v, h, fm.calendar(), fm.priors(), now, fm.LAUNCH, 0.0, model="v2")
    _, d = forecast_items(v2, h, fm.calendar(), fm.priors(), now, fm.LAUNCH, 0.0, model="v2")
    pd.testing.assert_frame_equal(c, d)


def test_v2_runs_on_the_selftest_market_with_ordered_bands():
    h, v, now = fm.market()
    s, p = forecast_items(v, h, fm.calendar(), fm.priors(), now, fm.LAUNCH, -0.02, recurring=True, model="v2")
    assert len(s) == len(v) and not p.empty
    assert (p["p10"] <= p["median"]).all() and (p["median"] <= p["p90"]).all() and (p["p10"] > 0).all()
    info = s.attrs["levelmodel"]
    assert info["maxlag"] == levelmodel.MAX_LAG_H and info["items_v2"] == len(v)
    assert info["band_lags"]                                   # ten days of history: residual bands exist
    # the summary's level is the 12 h median, as in legacy (what betting, plan and wagers take moves from); the last
    # price the model starts from is level_last
    last = h[h["ts"] == h["ts"].max()].set_index("item")["mkt"]
    med12 = h[h["ts"] >= h["ts"].max() - pd.Timedelta(hours=12)].groupby("item")["mkt"].median()
    legacy_s, _ = forecast_items(v, h, fm.calendar(), fm.priors(), now, fm.LAUNCH, -0.02, recurring=True)
    for item in s.index:
        assert abs(s.loc[item, "level_last"] - last[item]) <= 1
        assert abs(s.loc[item, "level"] - med12[item]) <= 1
        assert s.loc[item, "level"] == legacy_s.loc[item, "level"]


def test_v2_level_relaxes_from_the_last_price_toward_the_median():
    """A spike on a steady item: v2 starts at the spike and falls back toward the level; legacy sits at the 12 h
    median at every horizon."""
    rng = np.random.default_rng(1)
    t0 = pd.Timestamp("2026-11-20T00:26Z")
    rows = []
    for i in range(1, 41):                                     # 40 items, 10 days: swings that fade in ~10 hours
        d = 0.0
        for k in range(240):
            d = 0.9 * d + 0.05 * rng.standard_normal()
            p = 1000 * math.exp(d)
            if i == 1 and k >= 238:
                p = 2000.0                                     # item 1 spikes in the last two hours
            rows.append({"ts": t0 + pd.Timedelta(hours=k), "item": i, "mkt": p, "min": p, "sold_lo": 3,
                         "gap_h": 1.0})
    h = pd.DataFrame(rows)
    now = h["ts"].max().to_pydatetime()
    v = pd.DataFrame({"mkt": 2000.0, "min": 2000.0, "tags": [[]], "vol_daily": 0.05, "hours": 240.0,
                      "data_quality": "good"}, index=[1])
    _, p = forecast_items(v, h, Calendar([], []), Priors({}), now, now - timedelta(days=30), 0.0,
                          horizons=(0.25, 1, 3), model="v2")
    m = p.set_index("label")["median"]
    assert m["+0.25d"] > m["+1d"] > m["+3d"]
    assert m["+0.25d"] > 1300                                  # still well above the level after six hours
    assert 900 < m["+3d"] < 1100                               # back at the level
    _, q = forecast_items(v, h, Calendar([], []), Priors({}), now, now - timedelta(days=30), 0.0,
                          horizons=(0.25, 1, 3))
    assert q["median"].nunique() == 1                          # legacy: flat at the 12 h median


def test_level_model_is_causal():
    """Rows after the last snapshot never reach the fit: the model of a frame cut at T equals the model of the same
    frame with every later row tripled, cut at T."""
    h, _, _ = fm.market()
    cut = h["ts"].sort_values().unique()[-30]
    a = levelmodel.fit(h[h["ts"] <= cut])
    later = h[h["ts"] > cut].assign(mkt=lambda f: f["mkt"] * 3)
    b = levelmodel.fit(pd.concat([h[h["ts"] <= cut], later])[lambda f: f["ts"] <= cut])
    assert np.allclose(a.median_log(24), b.median_log(24), equal_nan=True)
    # the other houses' rows after the cut are dropped inside the fit
    others = {1: h.assign(mkt=h["mkt"] * 1.1), 2: h.assign(mkt=h["mkt"] * 0.9)}
    c = levelmodel.fit(h[h["ts"] <= cut], others)
    o2 = {k: pd.concat([d[d["ts"] <= cut], d[d["ts"] > cut].assign(mkt=lambda f: f["mkt"] * 5)]) for k, d in others.items()}
    d = levelmodel.fit(h[h["ts"] <= cut], o2)
    assert np.allclose(c.median_log(24), d.median_log(24), equal_nan=True)


def test_no_history_prior_is_last_then_level():
    t0 = pd.Timestamp("2026-11-30T00:26Z")
    rows = [{"ts": t0 + pd.Timedelta(hours=k), "item": 1, "mkt": 100.0 if k < 5 else 200.0} for k in range(6)]
    m = levelmodel.fit(pd.DataFrame(rows))
    assert m.maxlag == 0 and m.band(6) is None
    assert math.isclose(math.exp(m.median_log(6)[0]), 200.0)          # <= 12 h: the last price
    assert math.isclose(math.exp(m.median_log(24)[0]), 100.0)         # beyond: the 48 h median


def test_v2_without_hourly_prices_keeps_the_legacy_formula():
    now = datetime(2026, 12, 2, 15, tzinfo=timezone.utc)
    v = pd.DataFrame([dict(mkt=100.0, min=100.0, tags=[], vol_daily=0.10, hours=200.0, data_quality="good")], index=[1])
    empty = pd.DataFrame(columns=["ts", "item", "mkt"])
    a = forecast_items(v, empty, Calendar([], []), Priors({}), now, now - timedelta(days=30), 0.0)[1]
    b = forecast_items(v, empty, Calendar([], []), Priors({}), now, now - timedelta(days=30), 0.0, model="v2")[1]
    pd.testing.assert_frame_equal(a, b)


def test_event_spread_counts_only_the_change_of_the_effect():
    pr = fm.priors()
    cal = fm.calendar()
    ev = cal.events
    tags = {"raid_consumable"}
    peak = ev[0].start - timedelta(days=1)
    # at the peak and one hour later the effect barely changes: almost no event spread
    assert effect_change_sd(tags, ev, pr, peak, peak + timedelta(hours=1)) < 0.01
    _, full, _ = item_effect(tags, ev, pr, peak + timedelta(hours=1))
    assert full > 0.2                                             # the legacy sd counts the whole effect
    # from well before the run-up to the peak: the whole bump is new
    early = ev[0].start - timedelta(days=20)
    assert effect_change_sd(tags, ev, pr, early, peak) == pytest.approx(0.25, abs=1e-6)


def test_settings_switches_are_checked():
    def raw(**fc):
        return {"forecast": fc}
    assert not [e for e in check_settings(raw(model="v2", cross_house="offset")) if "forecast" in e]
    assert not [e for e in check_settings(raw(model="legacy", cross_house=False)) if "forecast" in e]
    assert not [e for e in check_settings(raw(model="v3", cross_house="offset")) if "forecast" in e]   # live v3: Jan 2027
    assert any("forecast.model" in e for e in check_settings(raw(model="v4")))
    assert any("forecast.cross_house" in e for e in check_settings(raw(model="v2", cross_house="gap")))
    assert any("v2 or v3 only" in e for e in check_settings(raw(model="legacy", cross_house="offset")))
    with pytest.raises(ValueError):
        forecast_items(pd.DataFrame({"mkt": [1.0]}), pd.DataFrame(), Calendar([], []), Priors({}),
                       datetime(2026, 12, 2, tzinfo=timezone.utc), datetime(2026, 11, 4, tzinfo=timezone.utc),
                       model="v9")      # an unknown engine (v3 is a candidate engine since Dec 14, 2026)


def test_backtest_registers_v2():
    from wowgold import backtest as bt
    assert {"engine_v2", "engine_v2_x"} <= set(bt.REGISTRY)
    assert callable(bt.engine_v2_xd)


def test_others_from_daily_dates_a_row_at_its_market_days_close():
    d = pd.DataFrame({"day": ["2026-11-30"], "item": [5], "mkt_avg": [120.0]})
    o = levelmodel.others_from_daily(d)
    assert o.loc[0, "ts"] == pd.Timestamp("2026-12-01T10:00Z") and o.loc[0, "mkt"] == 120.0


def test_a_tie_between_two_tags_names_the_same_driver_in_every_process():
    # two tags with the same profile give the same effect: the driver named was the set's first, which hash
    # randomization changed from run to run (a site diff of two runs on the same data, Dec 14, 2026); now sorted
    pr = fm.priors()
    cal = fm.calendar()
    ev = cal.events
    p = next(iter(pr.tag_profiles(ev[0].type).values()))
    pr.tag_profiles = lambda et: {"zz_twin": p, "aa_twin": p}
    peak = ev[0].start - timedelta(days=1)
    eff, _, drivers = item_effect({"zz_twin", "aa_twin"}, ev[:1], pr, peak)
    assert abs(eff) > 1e-4 and drivers == [f"{ev[0].id}:aa_twin"]
