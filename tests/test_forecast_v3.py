"""Forecast v3 (forecast_v3.py), a candidate that is not switched on: causality, the band's scaling, and the
default paths (legacy, v2) left as they were."""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import forecast_market as fm
from wowgold import forecast_v3 as v3
from wowgold.calendar import Calendar, Event
from wowgold.forecast import forecast_items

GOLDEN = Path(__file__).parent / "data" / "forecast_v3_default_paths_golden.json"


def _same(a, b, path=""):
    """Equal, floats within a rounding of 1e-9 (the reference was written by the code before v3 on this market)."""
    if isinstance(a, dict):
        assert set(a) == set(b), path
        for k in a:
            _same(a[k], b[k], f"{path}.{k}")
    elif isinstance(a, list):
        assert len(a) == len(b), path
        for i, (x, y) in enumerate(zip(a, b)):
            _same(x, y, f"{path}[{i}]")
    elif isinstance(a, float) and isinstance(b, (int, float)):
        assert abs(a - b) <= 1e-9 * max(1.0, abs(a)), (path, a, b)
    else:
        assert a == b, (path, a, b)


@pytest.mark.parametrize("model", ["legacy", "v2"])
def test_the_default_paths_are_unchanged(model):
    """forecast_items' legacy and v2 output on the selftest market equals what the code before v3 wrote (the
    reference in tests/data was written with the commit before forecast_v3.py; on the machine that wrote it the CSV
    of both frames also had the same sha256, recorded in the file)."""
    h, v, now = fm.market()
    ref = json.loads(GOLDEN.read_text(encoding="utf-8"))[model]
    s, p = forecast_items(v, h, fm.calendar(), fm.priors(), now, fm.LAUNCH, -0.02, recurring=True, model=model)
    _same(json.loads(s.reset_index().to_json(orient="records", double_precision=15)), ref["summary"], "summary")
    _same(json.loads(p.to_json(orient="records", double_precision=15)), ref["points"], "points")


def test_v3_is_v2_with_new_bands_and_the_same_median_by_default():
    h, v, now = fm.market()
    args = (v, h, fm.calendar(), fm.priors(), now, fm.LAUNCH, -0.02)
    s2, p2 = forecast_items(*args, recurring=True, model="v2")
    s3, p3 = forecast_items(*args, recurring=True, model="v3")
    assert len(p3) == len(p2) and list(p3["item"]) == list(p2["item"]) and list(p3["label"]) == list(p2["label"])
    assert (p3["median"] == p2["median"]).all()       # shrink 1: v2's median
    assert (p3["median_v2"] == p2["median"]).all()
    assert (p3["p10"] < p3["median"]).all() and (p3["median"] < p3["p90"]).all()
    assert not np.allclose(p3["p90"].to_numpy(float), p2["p90"].to_numpy(float))
    assert {"scale", "move", "event", "slow"} <= set(p3.columns)
    pd.testing.assert_series_equal(s3["level"], s2["level"])


def test_shrink_takes_the_event_and_drift_move_out_of_the_median():
    h, v, now = fm.market()
    args = (v, h, fm.calendar(), fm.priors(), now, fm.LAUNCH, -0.02)
    _, p2 = forecast_items(*args, recurring=True, model="v2")
    s0, p0 = forecast_items(*args, recurring=True, model="v3", v3_opts={"shrink": 0.0})
    want = np.round(p2["median"].to_numpy(float) * np.exp(-p0["move"].to_numpy(float)))
    capped = p0["median"].to_numpy(float) < want - 1
    assert np.allclose(p0["median"].to_numpy(float)[~capped], want[~capped], atol=1.0)
    assert (np.abs(p0["move"]) > 0.01).any()       # the market has raid and drift moves to take out
    assert s0.attrs["v3"]["shrink"] == 0.0
    has = s0["best_label"].notna()
    assert (s0.loc[has, "best_event_part"].abs() < 1e-12).all() and (s0.loc[has, "best_drift_part"].abs() < 1e-12).all()


def _walk(n_hours=240, seed=0, items=(1, 2), vols=(0.02, 0.08)):
    rng = np.random.default_rng(seed)
    t0 = pd.Timestamp("2026-12-01T00:30Z")
    rows = []
    for i, s in zip(items, vols):
        x = np.cumsum(rng.normal(0, s, n_hours)) + np.log(10_000)
        rows += [{"ts": t0 + pd.Timedelta(hours=k), "item": i, "mkt": float(np.exp(x[k]))} for k in range(n_hours)]
    return pd.DataFrame(rows)


def test_realized_scale_reads_nothing_after_now():
    h = _walk()
    now = pd.Timestamp("2026-12-08T00:30Z")
    a = v3.realized_scale(h, now, (1.0, 3.0, 7.0))
    future = h[h["ts"] > now].copy()
    future["mkt"] = future["mkt"] * np.exp(np.random.default_rng(1).normal(0, 2.0, len(future)))   # wild
    b = v3.realized_scale(pd.concat([h[h["ts"] <= now], future]), now, (1.0, 3.0, 7.0))
    pd.testing.assert_frame_equal(a, b)
    # and a precomputed grid holding later hours is cut at now as well
    g = v3.smoothed_grid(pd.concat([h[h["ts"] <= now], future]), h["ts"].max())
    c = v3.realized_scale(None, now, (1.0, 3.0, 7.0), grid=g)
    pd.testing.assert_frame_equal(a, c)


def test_a_more_volatile_good_gets_a_wider_scale_growing_with_the_horizon():
    h = _walk(vols=(0.01, 0.04))
    now = h["ts"].max()
    s = v3.realized_scale(h, now, (1.0, 3.0, 7.0), opts={"k_items": 0.0})
    for hz in (1.0, 3.0, 7.0):
        r = s.at[2, hz] / s.at[1, hz]
        assert 2.0 < r < 8.0, (hz, r)      # 4 in truth; a week of 7-day changes is a noisy measure
    assert s.at[2, 1.0] < s.at[2, 3.0] < s.at[2, 7.0]
    # a random walk: about sqrt(24) * 0.04 at one day
    assert 0.1 < s.at[2, 1.0] < 0.3


def _resolved(now, n=400, event_scale=3.0, seed=0, future_rows=0):
    rng = np.random.default_rng(seed)
    t = pd.Timestamp(now)
    rows = []
    for k in range(n):
        ev = k % 2
        z = rng.normal(0, event_scale if ev else 1.0)
        rows.append({"target": t - pd.Timedelta(hours=1 + k % 48), "h": 1.0, "lmed_v2": 0.0, "move": 0.0,
                     "scale": 0.1, "event": ev, "slow": 0, "median": 5000.0, "la": 0.1 * z})
    for k in range(future_rows):
        rows.append({"target": t + pd.Timedelta(hours=1 + k), "h": 1.0, "lmed_v2": 0.0, "move": 0.0, "scale": 0.1,
                     "event": 0, "slow": 0, "median": 5000.0, "la": 50.0})
    return pd.DataFrame(rows)


def test_the_calibration_drops_resolved_rows_whose_target_is_after_the_origin():
    now = pd.Timestamp("2026-12-10T10:30Z")
    a = v3.fit_calibration(_resolved(now), now)
    b = v3.fit_calibration(_resolved(now, future_rows=300), now)
    assert a.q == b.q and a.n == b.n == 400


def test_long_horizons_calibrate_apart_from_the_seven_day_bin():
    """Red team Dec 15 (R4): the live shadow logs +14 and +30 days, which the race never had; their residuals (wide:
    the scale is extrapolated from the 7-day lag) must not widen the +7 days' quantiles."""
    assert [v3.hbin_of(h) for h in (1, 3, 7, 14, 30)] == [0, 1, 2, 3, 3]
    now = pd.Timestamp("2026-12-10T10:30Z")
    rng = np.random.default_rng(3)
    o = v3.options({"k_cell": 1.0, "k0": 1.0})

    def rows(h, sd, n):
        return pd.DataFrame({"target": [now - pd.Timedelta(hours=1 + k % 100) for k in range(n)], "h": float(h),
                             "lmed_v2": 0.0, "move": 0.0, "scale": 0.1, "event": 0, "slow": 0, "median": 5000.0,
                             "la": 0.1 * rng.normal(0, sd, n)})
    seven = rows(7, 1.0, 3000)
    a = v3.fit_calibration(seven, now, o)
    b = v3.fit_calibration(pd.concat([seven, rows(30, 3.0, 3000)], ignore_index=True), now, o)
    k7 = (2,) + (None,) * len(o["cells"])
    assert abs(b.q[k7][1] - a.q[k7][1]) < 0.02 and abs(b.q[k7][0] - a.q[k7][0]) < 0.02
    k30 = (3,) + (None,) * len(o["cells"])
    assert b.q[k30][1] > 2 * a.q[k7][1]


def test_the_event_cell_widens_the_band_near_an_event():
    now = pd.Timestamp("2026-12-10T10:30Z")
    o = v3.options({"k_cell": 50.0, "cells": ("event",)})
    cal = v3.fit_calibration(_resolved(now, n=2000), now, o)
    calm = cal.quantiles(0, (0,), o)
    near = cal.quantiles(0, (1,), o)
    assert near[1] - near[0] > 2.0 * (calm[1] - calm[0])
    # an unseen cell falls back to its horizon, an unseen horizon to the pool; nothing resolved: the prior
    assert cal.quantiles(0, (2,), o) == cal.q[(0, None)]
    assert cal.quantiles(2, (1,), o) == cal.q[(None, None)]
    empty = v3.fit_calibration(None, now, o)
    assert empty.quantiles(0, (1,), o) == (-v3.Z90, v3.Z90)


def test_event_cells_flag_targets_near_a_major_event_and_the_goods_it_touches():
    cal = Calendar([Event(id="r", name="R", type="raid_unlock", start=datetime(2026, 12, 9, 23, tzinfo=timezone.utc))],
                   [])
    view = pd.DataFrame({"tags": [["resist_fire"], ["gear"]]}, index=[1, 2])
    now = datetime(2026, 12, 1, 10, 30, tzinfo=timezone.utc)
    t = {"+1d": now + timedelta(days=1), "+7d": now + timedelta(days=7)}
    ev = v3.event_cells(view, cal, fm.priors(), now, t)
    assert ev["+1d"].to_dict() == {1: 0, 2: 0}          # Dec 2: the raid is 7 days past the target
    assert ev["+7d"].to_dict() == {1: 2, 2: 1}          # Dec 8: one day before it; resist_fire has a prior
    late = datetime(2026, 12, 15, 10, 30, tzinfo=timezone.utc)   # 5.5 days after: no longer near
    assert v3.event_cells(view, cal, fm.priors(), late, {"+1d": late + timedelta(days=1)})["+1d"].max() == 0


def test_apply_scales_the_band_with_the_calibration():
    h, v, now = fm.market()
    args = (v, h, fm.calendar(), fm.priors(), now, fm.LAUNCH, -0.02)
    wide = v3.Calibration(q={(None, None): (-3.0, 3.0)}, shrink=1.0)
    narrow = v3.Calibration(q={(None, None): (-1.0, 1.0)}, shrink=1.0)
    _, pw = forecast_items(*args, recurring=True, model="v3", v3_calib=wide)
    _, pn = forecast_items(*args, recurring=True, model="v3", v3_calib=narrow)
    ww = np.log(pw["p90"] / pw["p10"])
    wn = np.log(pn["p90"] / pn["p10"])
    big = wn > 0.2       # away from the one-copper floor and the caps
    assert big.any()
    assert np.allclose((ww / wn)[big & (pw["p90"] > pw["median"] + 1)], 3.0, rtol=0.1)


def test_unknown_options_are_refused():
    with pytest.raises(ValueError):
        v3.options({"nope": 1})
    with pytest.raises(ValueError):
        v3.options({"shrink_mode": "sometimes"})
    with pytest.raises(ValueError):
        v3.options({"cells": ("weather",)})
