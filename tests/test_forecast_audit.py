"""The forecast engine's defects found by the Dec 2, 2026 audit, one test each."""

import math
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from wowgold.analytics import daily_vol, market_view
from wowgold.calendar import Calendar
from wowgold.forecast import Priors, cap_band, forecast_items, log_forecasts, score_forecasts, scorecard
from wowgold.store import Store

NOW = datetime(2026, 12, 2, 15, tzinfo=timezone.utc)
EMPTY_H = pd.DataFrame(columns=["ts", "item", "mkt"])


def _hourly(prices_by_hour: dict) -> pd.DataFrame:
    rows = [{"ts": pd.Timestamp(ts), "item": 1, "mkt": float(p), "min": float(p), "qty": 10, "n": 2, "p10": p, "p25": p,
             "p50": p, "d5": p, "d10": p, "d25": p, "cost10": p, "sold_lo": 0, "sold_hi": 0, "new_qty": 0, "gap_h": 1.0}
            for ts, p in prices_by_hour.items()]
    return pd.DataFrame(rows)


def _view(**kw) -> pd.DataFrame:
    row = dict(mkt=100.0, min=100.0, tags=[], vol_daily=0.10, hours=200.0, data_quality="good")
    row.update(kw)
    return pd.DataFrame([row], index=[1])


# 1 -------------------------------------------------------------------------------------------------- volatility
def test_volatility_uses_closed_market_days_inside_the_lookback():
    """Market days start 10:00 UTC; the open day and the days before the lookback stay out of the volatility."""
    prices = {}
    start = pd.Timestamp("2026-11-20T10:00Z")
    for d in range(12):                                   # market days Nov 20 .. Dec 1, hourly
        lvl = 1000.0 if d >= 3 else 5000.0                # three early days far away: before the lookback
        lvl *= 1.1 ** (d % 2)                             # alternate 0% / +10%: a steady day-to-day move
        for hr in range(24):
            prices[start + pd.Timedelta(days=d, hours=hr)] = lvl
    last = pd.Timestamp("2026-12-02T12:00Z")              # three hours into market day Dec 2 (still open) ...
    for hr in range(3):
        prices[pd.Timestamp("2026-12-02T10:00Z") + pd.Timedelta(hours=hr)] = 9000.0   # ... at a wild price
    h = _hourly(prices)
    v = market_view(h, lookback_days=7)
    expected = float(np.std([math.log(1.1) * (1 if i % 2 == 0 else -1) for i in range(6)], ddof=1))
    assert abs(v.loc[1, "vol_daily"] - expected) < 1e-6   # 7 closed days in the window, no open day, no early days
    # a UTC calendar day would split each market day: 09:00 UTC belongs to the market day before
    s = daily_vol(h, last)
    assert s.index.tolist() == [1]


def test_a_market_day_seen_in_few_snapshots_does_not_count():
    prices = {}
    for d, lvl in enumerate([100.0, 110.0, 100.0, 110.0]):
        for hr in range(24):
            prices[pd.Timestamp("2026-11-27T10:00Z") + pd.Timedelta(days=d, hours=hr)] = lvl
    prices[pd.Timestamp("2026-12-01T10:00Z")] = 900.0     # market day Dec 1: two snapshots only
    prices[pd.Timestamp("2026-12-01T11:00Z")] = 900.0
    prices[pd.Timestamp("2026-12-02T11:00Z")] = 110.0     # Dec 2 open
    s = daily_vol(_hourly(prices), pd.Timestamp("2026-12-02T11:00Z"))
    assert abs(s.loc[1] - float(np.std([math.log(1.1), -math.log(1.1), math.log(1.1)], ddof=1))) < 1e-9


# 2 -------------------------------------------------------------------------------------------------- scan trust
def test_scan_rows_are_trusted_by_their_real_hourly_snapshots():
    """A scan row's `hours` is scan days x 24: four scan days used to end the 'trust scan volatility less' halving
    and a backfill row never got the thin spread. `snap_hours` counts real snapshots."""
    def band(**kw):
        _, pts = forecast_items(_view(vol_daily=0.40, **kw), EMPTY_H, Calendar([], []), Priors({}), NOW, NOW - timedelta(days=28))
        p = pts[pts["label"] == "+3d"].iloc[0]
        return math.log(p["p90"] / p["p10"])
    legacy = band(hours=96.0, data_quality="backfill")                    # no field: as before
    scan_only = band(hours=96.0, snap_hours=0.0, data_quality="backfill")
    with_api = band(hours=96.0, snap_hours=96.0, data_quality="backfill")
    assert scan_only > legacy                     # less trust in its volatility, and the thin spread
    assert abs(with_api - legacy) < 1e-9          # 96 real snapshots: what it got before
    # a backfill view says it has no hourly snapshots
    from wowgold import auctionator
    daily = pd.DataFrame([{"day": f"2026-11-{d:02d}", "item": 1, "mkt_avg": 100.0 + d, "mkt_last": 100.0 + d,
                           "qty_avg": 10.0, "min_low": 99.0} for d in range(20, 27)])
    dv = auctionator.daily_view(daily, datetime(2026, 11, 27, tzinfo=timezone.utc))
    assert len(dv) == 1 and (dv["snap_hours"] == 0).all() and (dv["hours"] >= 72).all()


# 3 -------------------------------------------------------------------------------------------------- scoring
def _fc_store(tmp_path, targets):
    store = Store(tmp_path / "d", tmp_path / "c")
    store.append_jsonl("learn/forecasts/2026-11.jsonl", [
        {"item": 1, "target": t, "median": 100, "p10": 80, "p90": 130, "label": "+1d", "made": "2026-11-27T12:00:00+00:00"}
        for t in targets])
    store.write_json("state/scored_until.json", {"until": "2026-11-27T00:00:00+00:00"})
    return store


def test_a_forecast_whose_target_fell_in_a_gap_waits_for_its_actual(tmp_path):
    """Its market day closes later: it is scored then, once, instead of being skipped for good."""
    store = _fc_store(tmp_path, ["2026-11-28T12:00:00+00:00"])
    mday = lambda t: (pd.Timestamp(t) - pd.Timedelta(hours=10)).strftime("%Y-%m-%d")  # noqa: E731
    other = pd.DataFrame([{"day": "2026-11-20", "item": 2, "mkt_avg": 5.0}])
    sc = score_forecasts(store, pd.DataFrame(), datetime(2026, 11, 28, 18, tzinfo=timezone.utc), other, market_day=mday)
    assert sc.empty and len(store.read_json("state/scored_until.json")["pending"]) == 1
    daily = pd.DataFrame([{"day": "2026-11-28", "item": 1, "mkt_avg": 110.0}])
    sc = score_forecasts(store, pd.DataFrame(), datetime(2026, 11, 29, 12, tzinfo=timezone.utc), daily, market_day=mday)
    assert len(sc) == 1 and sc.iloc[0]["actual"] == 110
    st = store.read_json("state/scored_until.json")
    assert st["pending"] == [] and "unscored" not in st
    sc = score_forecasts(store, pd.DataFrame(), datetime(2026, 11, 29, 20, tzinfo=timezone.utc), daily, market_day=mday)
    assert sc.empty and len(store.read_scores(months=3)) == 1                    # never scored twice


def test_a_forecast_that_never_finds_an_actual_is_counted_unscored(tmp_path):
    store = _fc_store(tmp_path, ["2026-11-28T12:00:00+00:00", "2026-11-28T13:00:00+00:00"])
    other = pd.DataFrame([{"day": "2026-11-20", "item": 2, "mkt_avg": 5.0}])
    score_forecasts(store, pd.DataFrame(), datetime(2026, 11, 29, 0, tzinfo=timezone.utc), other)
    assert len(store.read_json("state/scored_until.json")["pending"]) == 2
    score_forecasts(store, pd.DataFrame(), datetime(2026, 11, 30, 18, tzinfo=timezone.utc), other)   # past 48h
    st = store.read_json("state/scored_until.json")
    assert st["pending"] == [] and st["unscored"] == {"reason": "no data", "total": 2, "by_label": {"+1d": 2}}
    score_forecasts(store, pd.DataFrame(), datetime(2026, 12, 1, 18, tzinfo=timezone.utc), other)
    assert store.read_json("state/scored_until.json")["unscored"]["total"] == 2                    # counted once


# 4, 5 ---------------------------------------------------------------------------------------- drift and best target
def _drift_priors():
    return Priors({"lifecycle_drift_per_week": {"rising": 0.03}})


def test_legacy_drift_adds_the_market_drift_after_the_clamp_and_clamped_mode_clamps_the_total():
    view = _view(tags=["rising"], vol_daily=0.05)
    args = (view, EMPTY_H, Calendar([], []), _drift_priors(), NOW, NOW - timedelta(days=28), 0.027)
    s0, _ = forecast_items(*args)
    assert abs(s0.loc[1, "drift_week"] - 0.057) < 1e-9 and s0.loc[1, "best_label"] == "+30d"     # today's behaviour
    s1, p1 = forecast_items(*args, drift_mode="clamped")
    assert abs(s1.loc[1, "drift_week"] - 0.03) < 1e-9
    assert s1.loc[1, "best_label"] == "+7d"           # drift alone never ranks a horizon past a week higher
    assert p1[p1["label"] == "+30d"]["median"].iloc[0] > p1[p1["label"] == "+7d"]["median"].iloc[0]   # points keep it


def test_risk_adjusted_best_target_picks_by_the_lower_quartile_within_the_max_horizon():
    view = _view(tags=["rising"], vol_daily=0.30)
    args = (view, EMPTY_H, Calendar([], []), _drift_priors(), NOW, NOW - timedelta(days=28), 0.0)
    s0, _ = forecast_items(*args)
    assert s0.loc[1, "best_label"] == "+30d"
    s1, pts = forecast_items(*args, best_target="risk_adjusted", best_max_days=14)
    assert s1.loc[1, "best_label"] in {"+1d", "+3d", "+7d", "+14d"}
    p25 = {}
    for _, r in pts.iterrows():
        if r["h_days"] <= 14 and r["h_days"] >= 0.5:
            sd = math.log(r["p90"] / r["p10"]) / (2 * 1.2816)
            p25[r["label"]] = math.log(r["median"]) - 0.6745 * sd
    assert s1.loc[1, "best_label"] == max(p25, key=p25.get)


def test_the_switches_default_to_legacy_in_settings_and_are_checked():
    from wowgold.config import load_yaml
    from wowgold.configcheck import settings_errors
    from pathlib import Path

    raw = load_yaml(Path(__file__).resolve().parents[1] / "config" / "settings.yaml", {})
    assert raw["forecast"]["drift_mode"] == "legacy" and raw["forecast"]["best_target"] == "legacy"
    assert not settings_errors(raw)
    bad = {"forecast": {"drift_mode": "wild", "best_target": "max", "best_max_days": 0}}
    assert len(settings_errors(bad)) == 3


# 6 -------------------------------------------------------------------------------------------------- the cap
def test_a_level_above_the_cap_keeps_an_ordered_band():
    med, p10, p90, p25 = cap_band(200.0, 150.0, 260.0, 100.0, 180.0)
    assert med == 100.0 and p90 == 100.0 and abs(p10 - 75.0) < 1e-9 and abs(p25 - 90.0) < 1e-9
    assert cap_band(80.0, 60.0, 120.0, 100.0)[:3] == (80.0, 60.0, 100.0)          # only the p90 crosses: clipped
    _, pts = forecast_items(_view(mkt=500.0, min=500.0, cap=300.0), EMPTY_H, Calendar([], []), Priors({}), NOW,
                            NOW - timedelta(days=28))
    assert (pts["p90"] >= pts["median"]).all() and (pts["median"] > pts["p10"]).all() and (pts["median"] <= 300).all()


# 7 -------------------------------------------------------------------------------------------------- day and miss
def test_forecasts_are_logged_once_per_market_day(tmp_path):
    store = Store(tmp_path / "d", tmp_path / "c")
    mday = lambda t: (pd.Timestamp(t) - pd.Timedelta(hours=10)).strftime("%Y-%m-%d")  # noqa: E731
    pts = pd.DataFrame([{"item": 1, "label": "+1d", "target": "x", "median": 1, "p10": 1, "p90": 1}])
    assert log_forecasts(store, pts, datetime(2026, 12, 2, 12, tzinfo=timezone.utc), market_day=mday) == 1
    # 02:00 UTC Dec 3 is still market day Dec 2 (the UTC date said a new day)
    assert log_forecasts(store, pts, datetime(2026, 12, 3, 2, tzinfo=timezone.utc), market_day=mday) == 0
    assert log_forecasts(store, pts, datetime(2026, 12, 3, 11, tzinfo=timezone.utc), market_day=mday) == 1
    # a stamp from the UTC-date version: its day may already be logged, never twice
    store.write_json("state/forecast_log_day.json", {"day": "2026-12-05"})
    assert log_forecasts(store, pts, datetime(2026, 12, 5, 8, tzinfo=timezone.utc), market_day=mday) == 0
    assert log_forecasts(store, pts, datetime(2026, 12, 5, 11, tzinfo=timezone.utc), market_day=mday) == 0
    assert log_forecasts(store, pts, datetime(2026, 12, 6, 11, tzinfo=timezone.utc), market_day=mday) == 1


def test_the_scorecard_reports_the_miss_on_the_paired_rows_too():
    rows = [{"label": "+1d", "h_days": 1.0, "log_err": 0.5, "covered": False, "made": "2026-11-20T00:00:00+00:00"}
            for _ in range(10)]
    rows += [{"label": "+1d", "h_days": 1.0, "log_err": 0.05, "naive_err": 0.1, "covered": True,
              "made": "2026-11-21T00:00:00+00:00"} for _ in range(10)]
    r = scorecard(rows)["rows"][0]
    assert r["paired"] == 10 and abs(r["miss_paired"] - math.expm1(0.05)) < 1e-4
    assert r["miss"] > r["miss_paired"] and r["skill"] == 0.5
