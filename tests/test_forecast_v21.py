"""Forecast v2's own switches (settings forecast.v2, levelmodel.DEFAULT_OPTS): the defaults reproduce v2 exactly."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import forecast_market as fm
from wowgold import levelmodel
from wowgold.configcheck import settings_errors as check_settings
from wowgold.forecast import forecast_items

GOLDEN = Path(__file__).parent / "data" / "forecast_v2_golden.json"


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


def _run(h, v, now, **kw):
    return forecast_items(v, h, fm.calendar(), fm.priors(), now, fm.LAUNCH, -0.02, recurring=True, model="v2", **kw)


@pytest.mark.parametrize("opts", [None, {}, dict(levelmodel.DEFAULT_OPTS)])
def test_v2_defaults_reproduce_the_live_v2_output(opts):
    """The reference in tests/data was written by v2 as switched on (Dec 2, 2026), before the switches existed."""
    h, v, now = fm.market()
    ref = json.loads(GOLDEN.read_text(encoding="utf-8"))
    for name, kw in (("v2", {}), ("v2_offset", {"cross_house": "offset", "others": {1: h, 2: h}})):
        s, p = _run(h, v, now, v2_opts=opts, **kw)
        _close(json.loads(s.reset_index().to_json(orient="records")), ref[name]["summary"], "summary")
        _close(json.loads(p.to_json(orient="records")), ref[name]["points"], "points")


@pytest.mark.parametrize("opts", [{"liquidity": "sold_sure"}, {"liquidity": "mix"}, {"band_growth": "tail"},
                                  {"short_shrink": "on"}])
def test_each_switch_runs_with_ordered_bands(opts):
    h, v, now = fm.market()
    s, p = _run(h, v, now, v2_opts=opts)
    assert len(s) == len(v) and not p.empty
    assert (p["p10"] <= p["median"]).all() and (p["median"] <= p["p90"]).all() and (p["p10"] > 0).all()


def test_unknown_switch_or_value_raises():
    with pytest.raises(ValueError):
        levelmodel.options({"liquidity": "sold_hi"})
    with pytest.raises(ValueError):
        levelmodel.options({"nope": "on"})


def _toy(n_h=72, items=40, seed=0, sure=True):
    rng = np.random.default_rng(seed)
    t0 = pd.Timestamp("2026-11-28T10:26Z")
    rows = []
    for i in range(items):
        p = 1000.0 * (1 + i)
        for k in range(n_h):
            p *= float(np.exp(rng.normal(0, 0.05)))
            lo = int(rng.poisson(5))
            rows.append({"ts": t0 + pd.Timedelta(hours=k), "item": 100 + i, "mkt": round(p), "sold_lo": lo,
                         "gap_h": 1.0, "sold_sure": (int(rng.binomial(lo, 0.1)) if sure and k >= 24 else np.nan)})
    return pd.DataFrame(rows)


def test_liquidity_sold_sure_uses_the_certain_count_where_it_exists():
    h = _toy()
    a = levelmodel.fit(h)
    b = levelmodel.fit(h, opts={"liquidity": "sold_sure"})
    # 5 sold_lo an hour (50+ a day, sold every hour) vs about 0.5 certain sales an hour
    assert (a.lb == 3).all() and (a.bucket == 3).all()
    assert (b.lb < 3).all()
    # no certain counts at all: the sold_lo buckets stand
    c = levelmodel.fit(_toy(sure=False), opts={"liquidity": "sold_sure"})
    assert (c.lb == a.lb).all() and (c.bucket == a.bucket).all()


def test_short_shrink_is_fitted_and_only_moves_short_horizons():
    h = _toy()
    a = levelmodel.fit(h)
    b = levelmodel.fit(h, opts={"short_shrink": "on"})
    assert set(b.shrink) <= set(levelmodel.SHRINK_LAGS_H) and b.shrink
    assert all(0.0 <= s <= 1.0 for s in b.shrink.values())
    for k in (24, 36, 48):
        np.testing.assert_allclose(a.median_log(k), b.median_log(k))
    s1 = levelmodel._shrink_at(b.shrink, 1.0)
    ok = b.ok()
    np.testing.assert_allclose(b.median_log(1)[ok], a.median_log(1)[ok] + s1 * (b.L[ok] - a.median_log(1)[ok]),
                               atol=1e-12)


def test_short_shrink_goes_to_the_last_price_where_prices_mostly_stand_still():
    """A thin house: most hours the price does not move, so the last price hits exactly and the blend takes it."""
    rng = np.random.default_rng(1)
    t0 = pd.Timestamp("2026-11-28T10:26Z")
    rows = []
    for i in range(60):
        p = 1000.0 * (1 + i)
        for k in range(60):
            if rng.random() < 0.1:
                p *= float(np.exp(rng.normal(0, 0.3)))
            rows.append({"ts": t0 + pd.Timedelta(hours=k), "item": 100 + i, "mkt": round(p), "sold_lo": 0, "gap_h": 1.0})
    m = levelmodel.fit(pd.DataFrame(rows), opts={"short_shrink": "on"})
    assert m.shrink[1] >= 0.9


def test_shrink_at_interpolates_and_ends_at_a_day():
    sh = {1: 1.0, 3: 0.5, 12: 0.2}
    assert levelmodel._shrink_at(sh, 0.5) == 1.0
    assert levelmodel._shrink_at(sh, 2.0) == pytest.approx(0.75)
    assert levelmodel._shrink_at(sh, 18.0) == pytest.approx(0.1)
    assert levelmodel._shrink_at(sh, 24.0) == 0.0 and levelmodel._shrink_at(sh, 48.0) == 0.0


def test_band_growth_tail_changes_only_the_extrapolation():
    h = _toy(n_h=60)
    a = levelmodel.fit(h)
    b = levelmodel.fit(h, opts={"band_growth": "tail"})
    for k in sorted(a.bands):
        np.testing.assert_allclose(a.band(k)[0], b.band(k)[0])
        np.testing.assert_allclose(a.band(k)[1], b.band(k)[1])
    assert 0.0 <= b.beta <= levelmodel.TAIL_BETA_MAX
    lag = max(a.bands)
    if a.beta > b.beta:
        assert (b.band(lag * 3)[1] <= a.band(lag * 3)[1] + 1e-12).all()


def test_settings_check_knows_the_switches():
    ok = {"forecast": {"model": "v2", "v2": {"liquidity": "sold_sure", "band_growth": "tail", "short_shrink": "on"}}}
    assert not [e for e in check_settings(ok) if "forecast.v2" in e]
    bad = {"forecast": {"model": "v2", "v2": {"liquidity": "sold_hi", "shrink": "on"}}}
    errs = [e for e in check_settings(bad) if "forecast.v2" in e]
    assert len(errs) == 2


def test_band_growth_tail_keeps_the_legacy_beta_below_the_first_lag():
    h = _toy(n_h=60)
    a = levelmodel.fit(h)
    b = levelmodel.fit(h, opts={"band_growth": "tail"})
    assert a.beta_short is None and b.beta_short == pytest.approx(a.beta)
    first = min(a.bands)
    for k in (0.25, first / 2):
        if k < first:
            np.testing.assert_allclose(a.band(k)[0], b.band(k)[0])
            np.testing.assert_allclose(a.band(k)[1], b.band(k)[1])


def test_a_bad_forecast_v2_setting_falls_back_to_the_defaults_with_a_note():
    from wowgold.pipeline import v2_options

    ok = {"band_growth": "tail"}
    health = {}
    assert v2_options(ok, health) == ok and health == {}
    assert v2_options(None, health) == {} and health == {}
    for raw in ("tail", ["band_growth"], {"band_growth": "fast"}, {"shrink": "on"}):
        health = {}
        assert v2_options(raw, health) == {}
        assert "the defaults are used" in health["forecast_v2_settings"]
