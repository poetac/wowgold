"""The forecast scorer and the forecast-bias finding, as the calibration audit of Dec 14, 2026 left them
(research/studies/2026-12-14-forecast-calibration.md)."""
from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd

from wowgold.forecast import bridge_actual, score_forecasts
from wowgold.research import find_forecast_bias
from wowgold.store import Store

T = pd.Timestamp("2026-12-08T10:04:00Z")


def _store(tmp_path):
    store = Store(tmp_path / "d", tmp_path / "c")
    store.append_jsonl("learn/forecasts/2026-12.jsonl", [
        {"item": 1, "label": "+3d", "made": "2026-12-05T10:04:00+00:00", "target": T.isoformat(), "h_days": 3.0,
         "median": 100, "p10": 80, "p90": 130}])
    store.write_json("state/scored_until.json", {"until": "2026-12-08T00:00:00+00:00"})
    return store


def _hourly(rows):
    return pd.DataFrame([{"ts": pd.Timestamp(ts), "item": i, "mkt": m} for ts, i, m in rows])


DAILY = pd.DataFrame([{"day": "2026-12-08", "item": 1, "mkt_avg": 200.0}])
NOW = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)


def test_a_gap_in_the_snapshots_is_bridged_not_scored_on_the_next_day_average(tmp_path):
    """No snapshot within 3 h of the target: the snapshots 5 h before (100) and 5 h after (144) give 120 (log
    midpoint), not the market day's average (200, the 24 h after a 10:04 target)."""
    h = _hourly([(T - pd.Timedelta(hours=5), 1, 100.0), (T + pd.Timedelta(hours=5), 1, 144.0),
                 (T - pd.Timedelta(days=3), 1, 100.0)])
    sc = score_forecasts(_store(tmp_path), h, NOW, DAILY)
    assert len(sc) == 1
    r = sc.iloc[0]
    assert r["actual_from"] == "hourly_bridge" and r["actual"] == 120 and bool(r["covered"])


def test_a_sold_out_target_or_a_gap_too_wide_keeps_the_daily_fallback(tmp_path):
    # rows near the target without a price: the item was sold out there, nothing to bridge
    h = _hourly([(T - pd.Timedelta(hours=5), 1, 100.0), (T, 1, float("nan")), (T + pd.Timedelta(hours=5), 1, 144.0)])
    sc = score_forecasts(_store(tmp_path / "a"), h, NOW, DAILY)
    assert sc.iloc[0]["actual_from"] == "daily" and sc.iloc[0]["actual"] == 200
    # the snapshot before the gap is more than 12 h away
    h = _hourly([(T - pd.Timedelta(hours=13), 1, 100.0), (T + pd.Timedelta(hours=5), 1, 144.0)])
    sc = score_forecasts(_store(tmp_path / "b"), h, NOW, DAILY)
    assert sc.iloc[0]["actual_from"] == "daily"


def test_an_item_missing_from_snapshots_that_were_taken_is_not_a_gap(tmp_path):
    """REDTEAM 2026-12-14b F1: the archive writes no row for an item while it is unlisted (only the hour it sold out),
    so an item absent near its target while the house was seen is sold out, not a heartbeat gap. The nine
    `hourly_bridge` rows scored on the data branch by Dec 14 were all of this kind (targets Dec 13 ~10:05 UTC, the
    house seen at 07:30)."""
    h = _hourly([(T - pd.Timedelta(hours=5), 1, 100.0), (T + pd.Timedelta(hours=5), 1, 144.0),
                 (T - pd.Timedelta(hours=2), 2, 50.0)])            # another item seen 2 h before the target
    sc = score_forecasts(_store(tmp_path), h, NOW, DAILY)
    assert sc.iloc[0]["actual_from"] == "daily" and sc.iloc[0]["actual"] == 200


def test_bridge_actual_skips_unpriced_rows_and_needs_both_sides():
    rows = _hourly([(T - pd.Timedelta(hours=2), 1, 0.0), (T - pd.Timedelta(hours=4), 1, 100.0),
                    (T + pd.Timedelta(hours=4), 1, 400.0)])
    assert round(bridge_actual(rows, T)) == 200
    assert bridge_actual(rows[rows["ts"] < T], T) is None


def _scores(store, days, err_of_day, items=200, h=14):
    rows = []
    for k, day in enumerate(days):
        made = pd.Timestamp(f"{day}T10:30:00Z")
        e = err_of_day(k)
        for i in range(items):
            rows.append({"item": i, "label": f"+{h}d", "h_days": float(h), "made": made.isoformat(),
                         "target": (made + pd.Timedelta(days=h)).isoformat(), "median": 100, "p10": 80, "p90": 130,
                         "actual": 110, "log_err": e + (i % 5 - 2) * 0.01, "covered": True})
    store.append_scores(rows)


def test_forecast_bias_counts_forecast_days_not_rows(tmp_path):
    """Two forecast days of a thousand items each are two observations: no finding however many rows (before Dec 14,
    2026: 'run 9% low' at confidence 0.8 from the rows of the raid fortnight)."""
    store = Store(tmp_path / "d", tmp_path / "c")
    _scores(store, ["2026-11-28", "2026-11-29"], lambda k: 0.09, items=1000)
    assert find_forecast_bias(store) == []


def test_forecast_bias_needs_a_steady_bias_over_enough_days(tmp_path):
    days = [f"2026-12-{d:02d}" for d in range(1, 11)]
    steady = Store(tmp_path / "s" / "d", tmp_path / "s" / "c")
    _scores(steady, days, lambda k: 0.10 + (k % 2) * 0.01, h=1)
    out = find_forecast_bias(steady)
    assert len(out) == 1 and out[0]["evidence"]["days"] == 10 and out[0]["confidence"] < 0.8
    ev = out[0]["evidence"]
    assert ev["blocks"] == 10 and ev["block_days"] == 1
    assert ev["mean_range"][0] < ev["mean_log_err"] < ev["mean_range"][1]
    # the patch is built from the same center as the gate and the interval
    assert out[0]["patch"][0]["value"] == round(ev["mean_log_err"] / 1 * 7 * 0.5, 4)
    assert "90% interval of that mean" in out[0]["summary"] and "range of the daily errors" not in out[0]["summary"]
    # one event: most days near zero, a few large ones; the range spans zero
    event = Store(tmp_path / "e" / "d", tmp_path / "e" / "c")
    _scores(event, days, lambda k: 0.4 if k in (3, 4) else (-0.02 if k % 2 else 0.02), h=1)
    assert find_forecast_bias(event) == []


def test_forecast_bias_counts_overlapping_days_as_blocks(tmp_path):
    """REDTEAM 2026-12-14b F2: ten days of 14-day forecasts are about one fortnight seen ten times. The same steady
    bias that fires at +1 day is one block at +14 days, and no finding."""
    days = [f"2026-12-{d:02d}" for d in range(1, 11)]
    st = Store(tmp_path / "d", tmp_path / "c")
    _scores(st, days, lambda k: 0.10 + (k % 2) * 0.01, h=14)
    assert find_forecast_bias(st) == []
    # +3 days over 10 days: 4 blocks of 3 (the last holds one day), enough to read
    st3 = Store(tmp_path / "d3", tmp_path / "c3")
    _scores(st3, days, lambda k: 0.10 + (k % 2) * 0.01, h=3)
    (f,) = find_forecast_bias(st3)
    assert f["evidence"]["blocks"] == 4 and f["evidence"]["block_days"] == 3


def test_forecast_day_blocks_widen_for_autocorrelated_days():
    """A slow wave across the days (each day like the one before) is fewer independent observations than days: the
    effective n is cut and the interval is wider than the naive t-interval over the days."""
    import math

    import numpy as np

    from wowgold.research import forecast_day_blocks
    from wowgold.research_stats import t_ppf

    idx = [f"2026-12-{d:02d}" for d in range(1, 21)]
    rng, x = np.random.default_rng(5), [0.0]
    for _ in range(19):
        x.append(0.6 * x[-1] + rng.normal(0, 0.02))       # AR(1), rho 0.6
    wave = pd.Series(0.05 + np.array(x), index=idx)
    st = forecast_day_blocks(wave, 1.0)
    assert st["blocks"] == 20 and st["rho"] > 0.3 and 2 <= st["n_eff"] < 10
    naive = t_ppf(0.95, 19) * wave.std(ddof=1) / math.sqrt(20)
    assert (st["hi"] - st["lo"]) / 2 > 1.3 * naive
    assert abs(st["mean"] - wave.mean()) < 1e-12
    # a gap in the days leaves its block slot empty; blocks follow the calendar, not the row count
    gappy = pd.Series([0.1, 0.1, 0.2, 0.2], index=["2026-12-01", "2026-12-02", "2026-12-07", "2026-12-08"])
    g = forecast_day_blocks(gappy, 3.0)
    assert g["blocks"] == 2 and abs(g["mean"] - 0.15) < 1e-12
    assert forecast_day_blocks(gappy, 14.0)["lo"] is None          # one block: no interval
