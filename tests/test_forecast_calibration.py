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


def _scores(store, days, err_of_day, items=200):
    rows = []
    for k, day in enumerate(days):
        made = pd.Timestamp(f"{day}T10:30:00Z")
        e = err_of_day(k)
        for i in range(items):
            rows.append({"item": i, "label": "+14d", "h_days": 14.0, "made": made.isoformat(),
                         "target": (made + pd.Timedelta(days=14)).isoformat(), "median": 100, "p10": 80, "p90": 130,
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
    _scores(steady, days, lambda k: 0.10 + (k % 2) * 0.01)
    out = find_forecast_bias(steady)
    assert len(out) == 1 and out[0]["evidence"]["days"] == 10 and out[0]["confidence"] < 0.8
    # one event: most days near zero, a few large ones; the median day is not biased and the range spans zero
    event = Store(tmp_path / "e" / "d", tmp_path / "e" / "c")
    _scores(event, days, lambda k: 0.4 if k in (3, 4) else (-0.02 if k % 2 else 0.02))
    assert find_forecast_bias(event) == []
