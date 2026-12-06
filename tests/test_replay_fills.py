"""The fill simulator (research/swarm/replay/fills.py) on synthetic books and hours: the cost curve against books whose
true cost is known, and every settlement rule worked out by hand. Synthetic rows only."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPLAY = Path(__file__).resolve().parents[1] / "research" / "swarm" / "replay"
sys.path.insert(0, str(REPLAY))
import fills as F  # noqa: E402
from wowgold import snapshot as S  # noqa: E402

FLAT = dict(n=20.0, qty=100.0, min=1000.0, mkt=1000.0, p10=1000.0, p25=1000.0, p50=1000.0, d5=100.0, d10=100.0,
            d25=100.0, cost10=100000.0, sold_lo=0.0, sold_hi=0.0, new_qty=0.0, sold_sure=0.0)


def market(hours=range(31), house=114, item=7, **over):
    """A flat book (100 units at 1000c) every hour; `over` maps a column to {hour: value} for the hours that differ."""
    rows = []
    for t in hours:
        r = dict(FLAT, house=house, item=item, t=t)
        for c, by in over.items():
            if t in by:
                r[c] = by[t]
        rows.append(r)
    return pd.DataFrame(rows)


def dec(side="buy", t=0, qty=10, limit=np.nan, hold=3, house=114, item=7):
    return pd.DataFrame([dict(trader="x", house=house, item=item, t=t, side=side, qty=qty, limit=limit, score=0.0,
                              hold=hold)])


def summary(units, qtys):
    """The hourly row snapshot.aggregate makes of a book, as a dict of arrays (one row)."""
    book = pd.DataFrame({"id": np.arange(len(units)), "item": 1, "qty": qtys, "unit": units, "tl": "LONG", "kind": "c"})
    a = S.aggregate(book).iloc[0]
    return {c: np.array([float(a[c])]) for c in F._SHAPE + ["n"]}, a


def true_cost(units, qtys, k):
    u, q = np.asarray(units), np.asarray(qtys)
    o = np.argsort(u, kind="stable")
    u, q = u[o], q[o]
    cum = np.cumsum(q)
    i = int(np.searchsorted(cum, k))
    return float((u[:i] * q[:i]).sum() + u[i] * (k - (cum[i - 1] if i else 0)))


# ---------------------------------------------------------------------------------------------- the cost curve
def test_flat_book_costs_exactly_and_stops_at_its_end():
    rows, _ = summary([1000], [100])
    q, cost = F.buy_fill(rows, np.array([10.0]), np.array([np.nan]))
    assert q[0] == 10 and cost[0] == pytest.approx(10_000)
    q, cost = F.buy_fill(rows, np.array([500.0]), np.array([np.nan]))
    assert q[0] == 100 and cost[0] == pytest.approx(100_000)       # never more than the book holds


def test_cost10_is_pinned_and_the_curve_rises():
    rng = np.random.default_rng(3)
    units = np.sort(rng.integers(1000, 1400, 60))
    qtys = rng.integers(1, 40, 60)
    rows, a = summary(units, qtys)
    X, Y = F.knots(rows)
    assert np.all(np.diff(X[0]) >= 0) and np.all(np.diff(Y[0]) >= 0)
    assert F.curve_cost(X, Y, np.array([a["d10"]], float))[0] == pytest.approx(a["cost10"])
    qs = np.arange(1, int(F.curve_end(X)[0]))
    c = F.curve_cost(np.repeat(X, len(qs), 0), np.repeat(Y, len(qs), 0), qs.astype(float))
    assert np.all(np.diff(c) > 0)
    # the estimate stays near the true cost over the curve's range
    err = c / np.array([true_cost(units, qtys, k) for k in qs]) - 1
    assert np.abs(err).max() < 0.15 and abs(np.median(err)) < 0.03


def test_limit_counts_no_more_than_the_bands_allow_near_the_low():
    # one unit at min, then a wall 4% up: a limit at min gets the one unit, not the hinge's flat part
    rows, a = summary([1000, 1040], [1, 99])
    q, cost = F.buy_fill(rows, np.array([50.0]), np.array([1000.0]))
    assert q[0] == 1
    q, _ = F.buy_fill(rows, np.array([50.0]), np.array([999.0]))
    assert q[0] == 0
    q, _ = F.buy_fill(rows, np.array([50.0]), np.array([1100.0]))  # 1.10 x min: the whole d10 band
    assert q[0] == 50


# ---------------------------------------------------------------------------------------------- settlement
def test_buy_by_hand():
    # bought at t=1 for 1000, posted at t=4 at that hour's low 1200; 4 certain sales at t=5 and t=6, then nothing
    df = market(min={t: 1200.0 for t in range(4, 31)}, sold_lo={5: 4.0, 6: 4.0}, sold_sure={5: 4.0, 6: 4.0})
    r = F.settle(dec(qty=10, hold=3), df).iloc[0]
    assert (r.t_fill, r.t_exit, r.qty_filled, r.px_fill, r.ask) == (1, 4, 10, 1000, 1200)
    assert r.qty_sold == 8 and r.qty_unsold == 2
    assert r.px_exit == pytest.approx(1200 * 0.95)
    assert r.val_unsold == pytest.approx(2 * 1200 * 0.95 * (1 - F.HAIRCUT))
    assert r.pnl == pytest.approx(8 * 1140 + 2 * 1140 * 0.8 - 10_000)
    assert r.ret == pytest.approx(r.pnl / 10_000)
    assert r.status == "unsold"


def test_all_sold_is_filled_and_a_short_book_is_partial():
    df = market(sold_lo={5: 50.0}, sold_sure={5: 50.0})
    r = F.settle(dec(qty=10), df).iloc[0]
    assert r.status == "filled" and r.qty_sold == 10 and r.pnl == pytest.approx(10 * 1000 * 0.95 - 10_000)
    r = F.settle(dec(qty=300), df).iloc[0]          # the book holds 100; 50 sell
    assert (r.qty_filled, r.qty_sold, r.status) == (100, 50, "unsold")
    df = market(sold_lo={5: 200.0}, sold_sure={5: 200.0})
    r = F.settle(dec(qty=300), df).iloc[0]
    assert (r.qty_filled, r.qty_sold, r.status) == (100, 100, "partial")


def test_neutral_house_cut():
    df = market(house=116, sold_lo={5: 50.0}, sold_sure={5: 50.0})
    r = F.settle(dec(qty=10, house=116), df).iloc[0]
    assert r.px_exit == pytest.approx(1000 * 0.85)


def test_no_row_a_snapshot_late_is_nofill_and_the_data_end_is_open():
    df = market(hours=[0] + list(range(5, 31)))      # no snapshot at 1..4: more than MAX_LATE hours late
    assert F.settle(dec(), df).iloc[0].status == "nofill"
    df = market()
    df = df[~((df.t == 1) & (df.item == 7))]
    df = pd.concat([df, market(item=8)])             # the house has a snapshot at 1, the good has no row
    assert F.settle(dec(), df).iloc[0].status == "nofill"
    r = F.settle(dec(t=20, hold=6), market()).iloc[0]   # exit at 27, window to 39: past the data
    assert r.status == "open" and np.isnan(r.pnl)
    assert F.settle(dec(limit=900.0), market()).iloc[0].status == "nofill"   # nothing at or under the limit


def test_newer_listings_at_or_under_his_ask_stand_ahead():
    # 10 new units at 1000 (his ask) arrive in the hour he hoped to sell 4: they are bought first
    sold = {5: 4.0, 6: 4.0}
    base = F.settle(dec(), market(sold_lo=sold, sold_sure=sold)).iloc[0]
    under = F.settle(dec(), market(sold_lo=sold, sold_sure=sold, new_qty={5: 10.0})).iloc[0]
    assert base.qty_sold == 8 and under.qty_sold == 0
    # new listings only dearer than him (the book's units at or under his ask stay 0): his sales stand
    dear = dict(min={t: 1300.0 for t in range(5, 31)}, mkt={t: 1300.0 for t in range(5, 31)},
                p10={t: 1300.0 for t in range(5, 31)}, p25={t: 1300.0 for t in range(5, 31)},
                p50={t: 1300.0 for t in range(5, 31)}, cost10={t: 130_000.0 for t in range(5, 31)})
    r = F.settle(dec(), market(sold_lo=sold, sold_sure=sold, new_qty={5: 10.0}, **dear)).iloc[0]
    assert r.qty_sold == 8


def test_the_sales_reading():
    # an hour with whole listings gone and no certain fill sells nothing; with one, all of sold_lo counts
    r = F.settle(dec(), market(sold_lo={5: 6.0}, sold_sure={5: 0.0})).iloc[0]
    assert r.qty_sold == 0
    r = F.settle(dec(), market(sold_lo={5: 6.0}, sold_sure={5: 1.0})).iloc[0]
    assert r.qty_sold == 6
    # no sold_sure column: a share of sold_lo
    r = F.settle(dec(), market(sold_lo={5: 8.0}).drop(columns="sold_sure")).iloc[0]
    assert r.qty_sold == pytest.approx(F.SALES_LO_ONLY * 8)
    # gear (one unit a listing): half of sold_lo, even without a certain fill; units may be fractional
    gear = dict(n={t: 100.0 for t in range(31)})
    r = F.settle(dec(qty=1), market(sold_lo={5: 1.0}, **gear)).iloc[0]
    assert r.qty_sold == pytest.approx(F.GEAR_LO) and r.qty_unsold == pytest.approx(1 - F.GEAR_LO)


def test_deposit_only_on_unsold_units():
    df = market(sold_lo={5: 4.0}, sold_sure={5: 4.0})
    a = F.settle(dec(qty=10), df).iloc[0]
    b = F.settle(dec(qty=10), df, deposit_base={7: 200.0}).iloc[0]
    assert a.qty_unsold == 6
    assert a.pnl - b.pnl == pytest.approx(6 * 200 * F.DEPOSIT_RATE)


def test_sell_now_against_later():
    # the low falls from 1000 to 800 after hour 4: posting now (t=1) beats posting at t=4 when both sell out
    df = market(min={t: 800.0 for t in range(4, 31)}, sold_lo={t: 50.0 for t in range(31)},
                sold_sure={t: 50.0 for t in range(31)})
    r = F.settle(dec(side="sell", qty=10, hold=3), df).iloc[0]
    assert r.px_fill == pytest.approx(1000 * 0.95) and r.px_exit == pytest.approx(800 * 0.95)
    assert r.pnl == pytest.approx(10 * 200 * 0.95) and r.status == "filled"


def test_post_above_the_market_waits_behind_the_cheaper_units():
    # the book holds 100 units at 1000; he asks 1100: an hour selling 30 never reaches him, one selling 150 does
    r = F.settle(dec(side="post", qty=10, limit=1100.0), market(sold_lo={3: 30.0}, sold_sure={3: 30.0})).iloc[0]
    assert r.qty_sold == 0
    r = F.settle(dec(side="post", qty=10, limit=1100.0), market(sold_lo={3: 150.0}, sold_sure={3: 150.0})).iloc[0]
    assert r.qty_sold == 10 and r.ask == 1100


def test_vendor_needs_a_price():
    df = market(sold_lo={3: 50.0}, sold_sure={3: 50.0})
    assert F.settle(dec(side="vendor"), df).iloc[0].status == "unpriced"
    r = F.settle(dec(side="vendor", qty=10), df, deposit_base={7: 300.0}).iloc[0]
    assert r.pnl == pytest.approx(10 * 300 - 10 * 1000 * 0.95)


def test_keeps_every_decision_in_order_and_is_vectorized():
    rng = np.random.default_rng(0)
    items = np.arange(1, 201)
    hours = np.arange(0, 120)
    t, it = np.meshgrid(hours, items, indexing="ij")
    n = t.size
    m = rng.integers(500, 1500, n).astype(float)
    df = pd.DataFrame(dict(house=114, item=it.ravel(), t=t.ravel(), n=30.0, qty=200.0, min=m, mkt=m * 1.02,
                           p10=m * 1.01, p25=m * 1.03, p50=m * 1.08, d5=40.0, d10=80.0, d25=150.0, cost10=m * 80 * 1.04,
                           sold_lo=rng.integers(0, 30, n).astype(float), sold_hi=0.0,
                           new_qty=rng.integers(0, 20, n).astype(float), sold_sure=rng.integers(0, 3, n).astype(float)))
    N = 200_000
    d = pd.DataFrame(dict(trader=np.arange(N).astype(str), house=114, item=rng.choice(items, N), t=rng.integers(0, 120, N),
                          side=rng.choice(["buy", "sell"], N), qty=rng.integers(1, 30, N),
                          limit=np.where(rng.random(N) < 0.5, np.nan, 2000.0), score=0.0, hold=rng.choice([1, 6], N)))
    t0 = time.time()
    out = F.settle(d, df)
    assert time.time() - t0 < 60
    assert len(out) == N and (out["t"].to_numpy() == d["t"].to_numpy()).all()
    assert set(out["status"]) <= {"filled", "partial", "unsold", "open", "nofill", "unpriced"}
    done = out[out.status.isin(["filled", "partial", "unsold"])]
    assert len(done) > N / 2 and done["pnl"].notna().all()
    assert (done["qty_sold"] + done["qty_unsold"] - done["qty_filled"]).abs().max() < 1e-6
    # one row settled alone gives the same as in the crowd
    i = int(done.index[17])
    alone = F.settle(d.iloc[[i]], df).iloc[0]
    assert alone.pnl == pytest.approx(out.loc[i, "pnl"])


# ---------------------------------------------------------------------------------------------- red team, Dec 6
def test_unsold_units_are_never_booked_above_the_ask_nor_above_cost_on_a_thin_book():
    # bought at 1000, posted at 1000, nothing sells; a sweep leaves one dear listing (90,000) at the window's end:
    # a thin book, so the unsold units are booked at what he paid, never at the dear low
    df = market(min={t: 90_000.0 for t in range(10, 31)}, qty={t: 1.0 for t in range(10, 31)},
                n={t: 1.0 for t in range(10, 31)})
    r = F.settle(dec(qty=10, hold=3), df).iloc[0]
    assert r.ask == 1000 and r.qty_sold == 0 and r.qty_unsold == 10
    assert r.val_unsold == pytest.approx(10 * 1000 * 0.95 * (1 - F.HAIRCUT))
    assert r.pnl < 0
    # posted at 1200 on a deep book whose low then rises to 5000: booked at the ask, not the end low
    df = market(min={**{t: 1200.0 for t in range(4, 10)}, **{t: 5000.0 for t in range(10, 31)}})
    r = F.settle(dec(qty=10, hold=3), df).iloc[0]
    assert r.ask == 1200 and r.val_unsold == pytest.approx(10 * 1200 * 0.95 * (1 - F.HAIRCUT))
    # a deep book that holds fewer units than he has left is thin for his stack: booked at cost
    df = market(min={t: 1200.0 for t in range(4, 31)}, qty={t: 60.0 for t in range(4, 31)})
    r = F.settle(dec(qty=80, hold=3), df).iloc[0]
    assert r.qty_unsold == 80 and r.val_unsold == pytest.approx(80 * 1000 * 0.95 * (1 - F.HAIRCUT))
    # a post above the market, unsold: booked at most at its ask, never at a higher end low
    p = F.settle(dec(side="post", qty=10, limit=1100.0), market(min={t: 5000.0 for t in range(5, 31)})).iloc[0]
    assert p.val_unsold == pytest.approx(10 * 1100 * 0.95 * (1 - F.HAIRCUT))


def test_a_buy_spends_no_more_than_the_capital_set_aside_at_the_decision_hour():
    # the market value at t=0 is 1000; a snapshot later every cheap unit is gone and the low is 20,000
    df = market(min={1: 20_000.0}, mkt={1: 20_000.0}, p10={1: 20_000.0}, p25={1: 20_000.0}, p50={1: 20_000.0},
                cost10={1: 2_000_000.0})
    r = F.settle(dec(qty=10), df).iloc[0]
    assert r.status == "nofill" and r.qty_filled == 0              # 10 x 1100 copper buys not one unit at 20,000
    # a smaller jump: he gets the units the budget pays for (10 x 1000 x 1.10 = 11,000 copper at 1,500 a unit)
    df = market(min={1: 1500.0}, mkt={1: 1500.0}, p10={1: 1500.0}, p25={1: 1500.0}, p50={1: 1500.0},
                cost10={1: 150_000.0})
    r = F.settle(dec(qty=10), df).iloc[0]
    assert r.qty_filled == 7 and r.qty_filled * r.px_fill <= 10 * 1000 * (1 + F.MARKET_SLIP)
    # a limit is its own budget (10 x 2000 pays for all 10 at 1,500); no row at the decision hour and no limit: no fill
    assert F.settle(dec(qty=10, limit=2000.0), df).iloc[0].qty_filled == 10
    df = market()
    df = df[~((df.t == 0) & (df.item == 7))]
    df = pd.concat([df, market(item=8)])
    assert F.settle(dec(qty=10), df).iloc[0].status == "nofill"


def test_a_merchant_takes_what_the_market_does_not():
    df = market(sold_lo={5: 4.0}, sold_sure={5: 4.0})
    # the merchant pays more than his ask after the cut: every unit goes to the merchant at the posting hour
    a = F.settle(dec(qty=10), df, deposit_base={7: 1200.0}).iloc[0]
    assert a.qty_sold == 10 and a.qty_unsold == 0
    assert a.pnl == pytest.approx(10 * 1200.0 - 10 * 1000.0)
    # the merchant pays less than the ask but more than the booked value of an unsold unit: the floor holds them up
    b = F.settle(dec(qty=10), df, deposit_base={7: 900.0}).iloc[0]
    dep = 900.0 * F.DEPOSIT_RATE * np.ceil(F.WINDOW / 12)
    assert b.val_unsold == pytest.approx(6 * (900.0 - dep))


# ---------------------------------------------------------------------------------------------- red team, round 2
def test_the_merchant_floor_holds_for_the_sell_post_and_vendor_sides_market_alternative():
    """Round 2: the merchant floor (unsold units worth at least the merchant's price; an ask under it after the cut
    goes to the merchant) was applied to buys only: the sell, post and vendor sides' market alternative ignored it."""
    df = market(sold_lo={5: 4.0}, sold_sure={5: 4.0})
    base = {7: 1200.0}                                  # the merchant pays more than the market's 1000 after the cut
    s = F.settle(dec(side="sell", qty=10), df, deposit_base=base).iloc[0]
    assert s.px_fill == pytest.approx(1200.0) and s.px_exit == pytest.approx(1200.0) and s.pnl == pytest.approx(0.0)
    v = F.settle(dec(side="vendor", qty=10), df, deposit_base=base).iloc[0]
    assert v.px_exit == pytest.approx(1200.0) and v.pnl == pytest.approx(0.0)       # was 10 x (1200 - 950) and more
    p = F.settle(dec(side="post", qty=10, limit=5000.0), df, deposit_base=base).iloc[0]
    assert p.px_exit == pytest.approx(1200.0) and p.pnl <= 0


def test_a_sell_or_post_on_a_thin_last_book_is_booked_no_higher_than_the_usual_low():
    """Round 2: the thin-book cap on unsold units applied to buys only. A sell posted into a low that jumped (a sweep
    left 1 listing at 3000 against a usual 1000) is booked at most at the usual low (median low of the 24 hours up to
    the decision), never at the thin book's 3000."""
    thin = {t: 1.0 for t in range(25, 60)}
    df = market(hours=range(60), min={t: 3000.0 for t in range(25, 60)}, n=thin, qty=thin)
    # (round 3: a sell's unsold units are worth the later leg's value a unit, whose own unsold units are booked by the
    # same thin-book rule, without the haircut; nothing sold either way: pnl 0)
    r = F.settle(dec(side="sell", t=24, qty=10, hold=3), df).iloc[0]
    assert r.ask == 3000 and r.qty_sold == 0
    assert r.val_unsold == pytest.approx(10 * 1000 * 0.95) and r.pnl == pytest.approx(0.0)
    p = F.settle(dec(side="post", t=24, qty=10, limit=3000.0), df).iloc[0]
    assert p.val_unsold == pytest.approx(10 * 1000 * 0.95 * (1 - F.HAIRCUT))
    # on a deep book the usual low does not bind
    deep = market(hours=range(60), min={t: 3000.0 for t in range(25, 60)})
    r = F.settle(dec(side="sell", t=24, qty=10, hold=3), deep).iloc[0]
    assert r.val_unsold == pytest.approx(10 * 3000 * 0.95)
    p = F.settle(dec(side="post", t=24, qty=10, limit=3000.0), deep).iloc[0]
    assert p.val_unsold == pytest.approx(10 * 3000 * 0.95 * (1 - F.HAIRCUT))


@pytest.mark.parametrize("mult", [1.2, 2, 3, 10])
def test_posting_above_the_low_loses_against_posting_at_the_low(mult):
    """Round 2: units ahead of a dearer ask were read from the end-of-hour book only (the cheaper units bought during
    the hour were credited to his ask) and only up to the curve's last point (above p50 about half the book counted).
    Now every unit at or under the ask in the book at the start of the hour stands ahead, plus the hour's new ones
    at or under it, and the whole book when the ask is past the curve's end: a fresh post above the low sells only
    after everything cheaper is gone."""
    # a liquid book: 300 units from 1000 up to 1600 (p50 1300); every hour buyers take 40 from the front and sellers
    # list 40 new at the low, so the book's shape stays
    hrs = range(40)
    over = dict(qty={t: 300.0 for t in hrs}, n={t: 60.0 for t in hrs}, d5={t: 30.0 for t in hrs},
                d10={t: 60.0 for t in hrs}, d25={t: 120.0 for t in hrs}, cost10={t: 60 * 1050.0 for t in hrs},
                p10={t: 1050.0 for t in hrs}, p25={t: 1150.0 for t in hrs}, p50={t: 1300.0 for t in hrs},
                sold_lo={t: 40.0 for t in hrs}, sold_sure={t: 40.0 for t in hrs}, new_qty={t: 40.0 for t in hrs})
    df = market(hours=hrs, **over)
    at_low = F.settle(dec(side="post", qty=20, limit=np.nan), df).iloc[0]
    above = F.settle(dec(side="post", qty=20, limit=1000.0 * mult), df).iloc[0]
    assert at_low.pnl == pytest.approx(0.0) and at_low.qty_sold > 0
    assert above.qty_sold == 0                       # 40 sold an hour never clears the 100+ units under his ask
    assert above.pnl < 0
    # a sweep that takes more than the whole book in an hour does reach him (the old test, kept)
    r = F.settle(dec(side="post", qty=10, limit=1100.0), market(sold_lo={3: 150.0}, sold_sure={3: 150.0})).iloc[0]
    assert r.qty_sold == 10


def test_a_trader_does_not_buy_the_same_units_twice():
    """Round 2: the replay never takes a trader's purchases out of later books, so the same cheap units were bought
    hour after hour. The units a trader bought of a good in the 24 hours before are taken off the front of the book
    it buys from; another trader is not affected, and after 24 hours the book is his again."""
    book15 = dict(qty=15.0, n=20.0, d5=15.0, d10=15.0, d25=15.0, cost10=15_000.0)
    df = market(hours=range(80), **{c: {t: v for t in range(80)} for c, v in book15.items()})
    d = pd.concat([dec(qty=10, t=0), dec(qty=10, t=1), dec(qty=10, t=1).assign(trader="other"),
                   dec(qty=10, t=2), dec(qty=10, t=30)], ignore_index=True)
    r = F.settle(d, df)
    assert r["qty_filled"].tolist() == [10, 5, 10, 0, 10]
    assert r.loc[1, "px_fill"] == pytest.approx(1000.0)
    assert r.loc[3, "status"] == "nofill"
    # dearer units behind the taken ones are paid at their price: 10 units at 1000, then up to 2000 at unit 20
    steps = dict(qty=40.0, n=20.0, d5=10.0, d10=10.0, d25=10.0, cost10=10_000.0, p10=1000.0, p25=1000.0, p50=2000.0)
    df2 = market(hours=range(40), **{c: {t: v for t in range(40)} for c, v in steps.items()})
    two = F.settle(pd.concat([dec(qty=10, t=0, limit=5000.0), dec(qty=5, t=1, limit=5000.0)], ignore_index=True), df2)
    assert two.loc[1, "qty_filled"] <= 5 and two.loc[1, "px_fill"] > 1000.0


def test_repeat_buys_stay_fast_on_many_decisions():
    rng = np.random.default_rng(1)
    items, hours = np.arange(1, 101), np.arange(0, 150)
    t, it = np.meshgrid(hours, items, indexing="ij")
    n = t.size
    m = rng.integers(500, 1500, n).astype(float)
    df = pd.DataFrame(dict(house=114, item=it.ravel(), t=t.ravel(), n=30.0, qty=200.0, min=m, mkt=m * 1.02,
                           p10=m * 1.01, p25=m * 1.03, p50=m * 1.08, d5=40.0, d10=80.0, d25=150.0, cost10=m * 80 * 1.04,
                           sold_lo=5.0, sold_hi=0.0, new_qty=5.0, sold_sure=1.0))
    N = 300_000                                        # 10 traders x 100 goods x 150 hours, 2 a (trader, good, hour)
    d = pd.DataFrame(dict(trader=rng.choice([f"tr{i}" for i in range(10)], N), house=114, item=rng.choice(items, N),
                          t=rng.integers(0, 130, N), side="buy", qty=rng.integers(1, 30, N).astype(float),
                          limit=np.nan, score=0.0, hold=6))
    t0 = time.time()
    out = F.settle(d, df)
    assert time.time() - t0 < 120
    # per (trader, good), the units bought over any 24 hours never exceed what the book offers (curve's end, 200 units
    # at most within its knots) by much: without the rule they would reach thousands
    o = out[out["qty_filled"] > 0].assign(day=lambda x: x["t"] // 24)
    assert o.groupby(["trader", "item", "day"])["qty_filled"].sum().max() <= 2 * 150 + 30


def test_unsold_units_after_a_jump_are_booked_at_the_median_low_and_at_most_twice_their_cost():
    """Round 2: penny goods whose low jumped 20x-200x by the window's end were booked far above cost on deep books.
    Unsold units are booked at the lowest of the ask, the end low and the median low over the selling window, and
    never above twice what he paid a unit."""
    pen = dict(min=10.0, mkt=10.0, p10=10.0, p25=10.0, p50=10.0, cost10=1000.0)
    # bought at 10c (t=1), posted at t=4 at 10c; in the window's last two hours the low jumps to 1000c, deep book
    over = {c: {t: v for t in range(0, 31)} for c, v in pen.items()}
    for t in range(15, 31):
        over["min"][t] = 1000.0
    r = F.settle(dec(qty=10, hold=3), market(**over)).iloc[0]
    assert r.qty_unsold == 10 and r.val_unsold == pytest.approx(10 * 10 * 0.95 * (1 - F.HAIRCUT))
    # the jump came before he posted (his ask is 1000c, the window's median low too): at most twice his cost
    over2 = {c: {t: v for t in range(0, 31)} for c, v in pen.items()}
    for t in range(3, 31):
        over2["min"][t] = 1000.0
    r = F.settle(dec(qty=10, hold=3), market(**over2)).iloc[0]
    assert r.ask == 1000 and r.qty_unsold == 10
    assert r.val_unsold == pytest.approx(10 * F.BASIS_MAX * 10 * 0.95 * (1 - F.HAIRCUT))


# ---------------------------------------------------------------------------------------------- red team, round 3
def _book(lo, qty, n, p50=None):
    """Columns of a book of `qty` units from `lo` up (p50 at `p50`), as {column: value}."""
    p50 = lo if p50 is None else p50
    d = min(qty, max(1.0, qty / 4))
    return dict(min=lo, mkt=lo, p10=lo, p25=lo, p50=p50, d5=d, d10=d, d25=d, cost10=d * lo, qty=qty, n=n)


def _hours(over, hours, book):
    for c, v in book.items():
        over.setdefault(c, {}).update({t: v for t in hours})
    return over


def test_a_sweep_of_cheaper_units_is_not_credited_to_his_dearer_ask():
    """Round 3: units ahead of a post at the low were read from the end-of-hour book. Bought at 100c, he posts at a
    thin book's 660c; the next hour 1,041 units arrive at 103c to 110c, the hour after a buyer takes 676 of them: the
    simulator credited the sweep to his ask. Units strictly under his ask in the book at the start of each hour stand
    ahead of him."""
    over = _hours({}, range(0, 4), _book(100.0, 100.0, 20.0))
    over = _hours(over, [4], _book(660.0, 7.0, 7.0))                       # the post: a thin book at 660
    over = _hours(over, [5], _book(103.0, 1041.0, 40.0, p50=110.0))
    over = _hours(over, range(6, 31), _book(103.0, 365.0, 30.0, p50=110.0))
    over["new_qty"] = {5: 1041.0}
    sweep = {6: 676.0}
    r = F.settle(dec(qty=50, hold=3), market(sold_lo=sweep, sold_sure=sweep, **over)).iloc[0]
    assert r.qty_filled == 50 and r.ask == 660
    assert r.qty_sold == 0                       # every swept unit was under his ask at the start of the hour
    # the refill dearer than him: the same sweep reaches his cheaper ask (he is the front of the book)
    dear = _hours({c: dict(v) for c, v in over.items()}, [5], _book(800.0, 1041.0, 40.0))
    dear = _hours(dear, range(6, 31), _book(800.0, 365.0, 30.0))
    r = F.settle(dec(qty=50, hold=3), market(sold_lo=sweep, sold_sure=sweep, **dear)).iloc[0]
    assert r.qty_sold == 50
    # a sweep that takes every cheaper unit and more does reach him: 1,100 bought against 1,041 under his ask
    r = F.settle(dec(qty=50, hold=3), market(sold_lo={6: 1100.0}, sold_sure={6: 1100.0}, **over)).iloc[0]
    assert r.qty_sold == pytest.approx(50)


def _spike(hold_low_from, sales=None):
    """A deep book at 1000 until t=24, at 3000 from t=25 (a sweep reset it) to `hold_low_from` - 1, at 1000 after; 50
    units bought an hour once the low is back (plus `sales`)."""
    hrs = range(70)
    over = {c: {t: v for t in hrs} for c, v in _book(1000.0, 100.0, 20.0).items()}
    for t in range(25, hold_low_from):
        for c, v in _book(3000.0, 100.0, 20.0).items():
            over[c][t] = v
    sold = {t: 50.0 for t in range(hold_low_from + 1, 70)}
    sold.update(sales or {})
    return market(hours=hrs, sold_lo=sold, sold_sure=sold, **over)


def test_a_sells_unsold_units_are_worth_what_waiting_is_worth():
    """Round 3: the post-now leg's unsold units were booked at the window's median low, which stays spiked for the
    whole window after a sweep: a sell into a spike that sold nothing was credited with the spike. Its unsold units
    are now worth the later leg's value a unit less the deposit they lost (an unsold auction comes back and joins
    the later post); only units really sold now earn their premium over waiting."""
    df = _spike(38)                                   # posted now at 3000 (t=25), nothing sells; later (t=38) at 1000
    r = F.settle(dec(side="sell", t=24, qty=10, hold=13), df).iloc[0]
    assert r.ask == 3000 and r.qty_sold == 0 and r.px_exit == pytest.approx(1000 * 0.95)
    assert r.pnl == pytest.approx(0.0)               # was 10 x (3000 x 0.95 x 0.8 - 950) = +13,300
    dep = 200.0 * F.DEPOSIT_RATE * np.ceil(F.WINDOW / 12)
    r = F.settle(dec(side="sell", t=24, qty=10, hold=13), df, deposit_base={7: 200.0}).iloc[0]
    assert r.pnl == pytest.approx(-10 * dep)
    # 4 units really sold at the spike: they earn their premium over waiting, the other 6 lose their deposit
    r = F.settle(dec(side="sell", t=24, qty=10, hold=13), _spike(38, {26: 4.0}), deposit_base={7: 200.0}).iloc[0]
    assert r.qty_sold == 4
    assert r.pnl == pytest.approx(4 * (3000 - 1000) * 0.95 - 6 * dep)


@pytest.mark.parametrize("now_low,later_low,thin", [(1000.0, 2000.0, False), (2000.0, 1000.0, False),
                                                     (1000.0, 2000.0, True), (2000.0, 1000.0, True)])
def test_a_sell_that_sells_nothing_either_way_is_graded_even(now_low, later_low, thin):
    """Round 3: the thin-book cap held the post-now leg's unsold units at most at the later leg's value, never the
    reverse, which tilted every sell toward "later" (random one-unit sells over every liquid good-hour: -222g without
    the cap, -1,556g with it at HOLD 12). Both legs follow the same rules: when neither sells, neither is favoured,
    whether the low rose or fell and on thin or deep books."""
    hrs = range(70)
    qty, n = (5.0, 3.0) if thin else (100.0, 20.0)
    over = {c: {t: v for t in hrs} for c, v in _book(now_low, qty, n).items()}
    for t in range(30, 70):
        for c, v in _book(later_low, qty, n).items():
            over[c][t] = v
    r = F.settle(dec(side="sell", t=24, qty=3, hold=6), market(hours=hrs, **over)).iloc[0]
    assert r.qty_sold == 0 and r.status == "unsold"
    assert r.pnl == pytest.approx(0.0)
