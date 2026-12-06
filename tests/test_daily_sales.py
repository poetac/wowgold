"""Sales a day for every item from the daily rows (auctionator.daily_sales, Dec 6, 2026). Until then an item the house
did not follow hour by hour had no count, and every tool guessed 30% of its listed quantity: some 6,400 goods on
house 114. Planted daily rows: API days with their measured hours, a partial day, a short day, Auctionator scan days,
a good first listed late, a one-day wall, and a joke listing; and the hourly view's rows left as they were."""
from __future__ import annotations

from datetime import datetime, timezone

import numpy as np
import pandas as pd
import pytest

from wowgold import auctionator as A
from wowgold.analytics import market_view
from wowgold.pipeline import with_daily_rows
from wowgold.store import DAILY_COLUMNS, HOURLY_COLUMNS

DAYS = ["2026-11-27", "2026-11-28", "2026-11-29", "2026-11-30", "2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"]
LAST = pd.Timestamp("2026-12-04")


def _row(day, item, sold, hours, price=100, qty=50, hi=None):
    return {"day": day, "item": item, "obs": 24, "min_low": price, "mkt_avg": price, "mkt_last": price, "p50_avg": price,
            "qty_avg": qty, "qty_max": qty, "n_avg": 5, "sold_lo": sold, "sold_hi": sold if hi is None else hi,
            "new_qty": sold, "min_med": price, "d25_avg": qty, "hours_covered": hours, "sold_sure": 0}


def _daily(rows):
    return pd.DataFrame(rows).reindex(columns=DAILY_COLUMNS)


@pytest.fixture
def uneven():
    """The house's measured hours by day: Nov 27 is the first two hours of the API, Dec 2 a short day (the Mac
    slept), Dec 3 an 18-hour day; the rest are whole. Every row of a day carries the house's hours."""
    hours = {"2026-11-27": 2.0, "2026-12-02": 6.0, "2026-12-03": 18.0}
    rows = []
    for day in DAYS:
        h = hours.get(day, 24.0)
        rows.append(_row(day, 1, {"2026-12-02": 100}.get(day, h), h))   # 24 a day, and a burst in the short day
    rows.append(_row("2026-12-03", 2, 9, 18.0))                        # first listed Dec 3, gone by Dec 4
    for day in ("2026-11-20", "2026-11-23", "2026-11-26"):              # Auctionator scan days: no count
        rows.append(_row(day, 7, -1, 0.0))
    return _daily(rows)


def test_the_figure_is_the_sales_over_the_measured_hours(uneven):
    s = A.daily_sales(uneven, LAST)
    # 24 a day: the partial first day and the short day are left out (the short day's burst would read 400 a day),
    # and the 18-hour day counts its 18 sold over its 18 hours
    assert s.loc[1, "sold_day_lo"] == pytest.approx(24.0)
    assert s.loc[1, "sold_days"] == 6 and s.loc[1, "sold_hours"] == pytest.approx(5 * 24 + 18)
    # a good first counted Dec 3 has two days behind it, and Dec 4 without a row is a day it sold nothing
    assert s.loc[2, "sold_day_lo"] == pytest.approx(9 * 24 / 42) and s.loc[2, "sold_days"] == 2
    # scan days say nothing about sales: no figure at all, never 0
    assert 7 not in s.index


def test_one_big_day_is_cut_to_twice_the_next_best_with_three_days_or_more():
    rows = []
    for day in DAYS[1:]:
        rows.append(_row(day, 3, 300 if day == "2026-12-04" else 10, 24.0))          # a wall gone on Dec 4
        rows.append(_row(day, 5, 40 if day == "2026-12-04" else 0, 24.0))            # one day of sales in seven
    rows += [_row("2026-12-03", 4, 10, 24.0), _row("2026-12-04", 4, 300, 24.0)]       # two days: nothing to cut against
    d = _daily(rows)
    s, uncut = A.daily_sales(d, LAST), A.daily_sales(d, LAST, top_x=None)
    assert s.loc[3, "sold_day_lo"] == pytest.approx((6 * 10 + 20) / 7)
    assert uncut.loc[3, "sold_day_lo"] == pytest.approx((6 * 10 + 300) / 7)
    assert s.loc[4, "sold_day_lo"] == pytest.approx(155.0)
    assert s.loc[5, "sold_day_lo"] == 0.0 and uncut.loc[5, "sold_day_lo"] == pytest.approx(40 / 7)


def test_the_high_count_is_never_under_the_low_one():
    rows = [_row(day, 6, 10, 24.0, hi=4 if day < "2026-12-02" else 30) for day in DAYS[1:]]
    s = A.daily_sales(_daily(rows), LAST)
    assert s.loc[6, "sold_day_hi"] >= s.loc[6, "sold_day_lo"] == pytest.approx(10.0)


def test_capped_rate_without_days_or_with_one():
    assert np.isnan(A.capped_rate(np.array([[np.nan, np.nan]]), np.array([[0.0, 0.0]]))[0])
    assert A.capped_rate(np.array([[50.0]]), np.array([[24.0]]))[0] == 50.0
    assert len(A.capped_rate(np.zeros((0, 3)), np.zeros((0, 3)))) == 0


def test_the_daily_view_carries_the_count_and_says_where_it_came_from(uneven):
    v = A.daily_view(uneven, datetime(2026, 12, 5, 1, tzinfo=timezone.utc))
    assert v.loc[1, "sold_from"] == "daily" and v.loc[1, "sold_day_lo"] == pytest.approx(24.0)
    assert v.loc[1, "sold_day"] == pytest.approx((v.loc[1, "sold_day_lo"] + v.loc[1, "sold_day_hi"]) / 2)
    assert v.loc[1, "turnover_day"] == pytest.approx(24.0 * 100)
    assert v.loc[1, "data_quality"] == "backfill"
    # an item with only scan days keeps no count: the tools fall back to 30% of its listings and say so
    old = A.daily_view(uneven[uneven["item"] == 7], datetime(2026, 11, 26, 20, tzinfo=timezone.utc))
    assert np.isnan(old.loc[7, "sold_day_lo"]) and old.loc[7, "sold_from"] is None and old.loc[7, "turnover_day"] == 0


def test_a_joke_listing_is_not_the_price_of_the_gold_traded():
    """House 117, Nov 29: boots at 9g a day earlier, 10,000,000g for most of that day. With two days of rows the
    window's median is no guard: the price is capped at ten times the lowest daily low."""
    joke = 99_999_999_999
    rows = [_row("2026-12-03", 8, 2, 24.0, price=90_000, qty=1),
            _row("2026-12-04", 8, 2, 24.0, price=joke, qty=1)]
    v = A.daily_view(_daily(rows), datetime(2026, 12, 5, 1, tzinfo=timezone.utc))
    assert v.loc[8, "mkt"] == joke and v.loc[8, "sold_day_lo"] == pytest.approx(2.0)
    assert v.loc[8, "turnover_day"] == pytest.approx(2.0 * 10 * 90_000)


def _hourly(item, hours, sold, price, qty, end=pd.Timestamp("2026-12-05T09:04Z")):
    ts = [end - pd.Timedelta(hours=k) for k in range(hours)][::-1]
    return pd.DataFrame({"ts": ts, "item": item, "n": 5, "qty": qty, "min": price, "mkt": price, "p10": price,
                         "p25": price, "p50": price, "d5": 3, "d10": 6, "d25": 9, "cost10": price * 6, "sold_lo": sold,
                         "sold_hi": sold, "new_qty": sold, "gap_h": 1.0, "sold_sure": 0}).reindex(columns=HOURLY_COLUMNS)


def test_an_hourly_item_keeps_its_row_and_a_thin_one_takes_the_daily_count():
    """Item 1 is followed hour by hour (100 snapshots): its row, count and gold stay the hourly view's. Item 2 has
    five snapshots (thin): its history and count come from the daily rows, its price now from the newest snapshot.
    Item 3 is on the house but not in the hourly rows."""
    h = pd.concat([_hourly(1, 100, 2, 100, 400), _hourly(2, 5, 1, 80, 40)], ignore_index=True)
    v = market_view(h, lookback_days=7)
    assert v.loc[1, "data_quality"] == "good" and v.loc[2, "data_quality"] == "thin"
    rows = []
    for day in DAYS[1:]:
        rows += [_row(day, 1, 999, 24.0), _row(day, 2, 30, 24.0), _row(day, 3, 12, 24.0, price=500)]
    dv = A.daily_view(_daily(rows), datetime(2026, 12, 5, 9, 30, tzinfo=timezone.utc))
    out = with_daily_rows(v, dv)
    assert sorted(out.index) == [1, 2, 3]
    pd.testing.assert_series_equal(out.loc[1, v.columns], v.loc[1], check_dtype=False, check_names=False)
    assert out.loc[1, "sold_from"] == "hourly" and out.loc[1, "sold_day_lo"] == pytest.approx(48.0)
    t = out.loc[2]
    assert t["sold_from"] == "daily" and t["sold_day_lo"] == pytest.approx(30.0)
    assert t["mkt"] == 80 and t["now_from"] == "api" and t["snap_hours"] == 5
    assert pd.Timestamp(t["ts"]) == pd.Timestamp("2026-12-05T09:04Z")          # seen in the snapshot, not on Dec 4
    assert t["turnover_day"] == pytest.approx(30.0 * 80)                     # at the newest price, the lower one
    assert out.loc[3, "sold_from"] == "daily" and out.loc[3, "sold_day_lo"] == pytest.approx(12.0)
    assert out.loc[3, "turnover_day"] == pytest.approx(12.0 * 500)
    assert with_daily_rows(v, pd.DataFrame()) is v


def test_a_daily_count_needs_a_day_of_measured_hours_to_be_a_new_mover():
    """research.find_new_movers believes a figure with 24 measured hours behind it: for a count from the daily rows
    those are the hours of its measured days, not the 24 a day of every day the good had a price."""
    from wowgold.research import find_new_movers
    from wowgold.universe import Universe

    def row(name, sold_hours):
        return {"name": name, "turnover_day": 50 * 10_000, "sold_day_lo": 40.0, "hours": 168, "tags": ["trade_goods"],
                "named": True, "sold_from": "daily", "sold_hours": sold_hours}
    view = pd.DataFrame.from_dict({1: row("Thick Spider's Silk", 160.6), 2: row("Iron Bar", 18.0)}, orient="index")
    found = find_new_movers(view, Universe())
    assert [op["line"].split(" |")[0] for f in found for op in f["patch"]] == ["Thick Spider's Silk"]
