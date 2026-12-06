"""The fill simulator: what a replayed decision would really have got, from the hourly aggregates (SPEC.md, "The ledger").

    settled = settle(decisions, df, deposit_base=None, window=12, haircut=0.20)

`decisions`: one row per decision, columns `trader, house, item, t, side, qty, limit, score, hold` (t = decision hour,
hours since 2026-11-01 UTC as `harness.load`; hold = hours from the fill to the exit, 1..24; limit NaN = at the market).
`df`: the hourly rows in `harness.load` format (house, item, t, n, qty, min, mkt, p10, p25, p50, d5, d10, d25, cost10,
sold_lo, sold_hi, new_qty; `sold_sure` is used when present). Returns the decisions with `t_fill, qty_filled, px_fill,
t_exit, qty_sold, px_exit, pnl, ret, status` added, and three columns that show the working: `qty_unsold`,
`val_unsold` (copper the unsold units are booked at) and `ask` (copper per unit he posted at).
Everything is vectorized (numpy over every decision at once, in chunks); nothing loops over decisions.

What a side means and how it is settled
- `buy`: he buys one snapshot late (`t_fill` = the house's first snapshot after t, normally t + 1, at most
  MAX_LATE hours later, else `nofill`) at that hour's book, spending no more than the capital the engine set aside
  for it at t (qty x limit, or qty x (1 + MARKET_SLIP) x the market value at t; no row at t and no limit: `nofill`);
  the units the same trader bought of the good in the REPEAT_HOURS before are taken off the front of that book
  (`_buy_fills`: his purchases never leave the data's books, red team round 2), then posts at `t_exit` = t_fill + hold and sells
  over the next `window` hours. pnl = sale proceeds net of the cut + the unsold units' booked value - the cost of
  the buy - the deposit lost on unsold units. ret = pnl / cost.
- `sell`: he holds `qty` units. Graded as posting them now (at t_fill, the same snapshot-late rule) against posting
  them `hold` hours later, both through the same exit logic and the same valuation rules (the merchant floor and the
  thin-book cap at the usual low, for both: rounds 2 and 3). The later leg books its own unsold units without the
  haircut; the units the post made now does NOT sell are worth what waiting is worth, the later leg's value a unit,
  less the deposit they lost (an unsold auction comes back and joins the later post; round 3: booked at the window's
  median low, which stays at a spiked level for the whole window after a sweep, they carried 100-210% of the best sell
  traders' pnl). So pnl = units sold now x (his net ask now - the later value a unit) - units unsold now x the deposit:
  a sell is credited only for what it really sold. px_fill = net value per unit of posting now, px_exit = of posting
  later, ret = pnl / value later. qty_sold is the units the post made now sells inside its window.
- `post`: he holds `qty` units and posts them at t_fill at his ask `limit` (NaN = the lowest listing). Graded
  against posting at the lowest listing at the same hour: pnl = value at his ask - value at the market's low.
- `vendor`: sells `qty` to a merchant at `deposit_base[item]` (the merchant's buying price), graded against posting
  at the market at t_fill. Without that price the row is `unpriced`.

The buy: a cost curve from the aggregates (CALIBRATED below on the raw pairs of house 114)
The hourly row is a summary of the sorted book (snapshot.aggregate, parked listings left out). It pins:
  - the first unit's price exactly (`min`);
  - the AVERAGE price of the first d10 units exactly (`cost10 / d10`), and that all of them cost <= 1.10 x min;
  - d5 units at <= 1.05 x min, d25 at <= 1.25 x min (and the unit after each band costs more than its top);
  - the price of the unit at position ceil(f x qty) exactly for f = 0.10, 0.25, 0.50 (p10, p25, p50).
The curve is the marginal price against cumulative units, piecewise linear through those knots:
  - on [0, d10] a ramp from min that averages exactly cost10 / d10: a hinge (flat at min, then up to 1.10 x min)
    when the average is within 5% of min, else a straight line ending at 1.10 x min. A ramp to the top of the band
    puts the dear units at the back, which is how books look (and charges small buys a little more than a flat
    average would);
  - from d10 on, through (d25, D25_TOP x min) and the p10/p25/p50 points that lie beyond d10, prices made
    non-decreasing. D25_TOP is 1.25: the top of the band, the conservative end.
  - nothing beyond the last knot (the larger of d25 and ceil(0.5 x qty)) can be bought: the summary says nothing
    there. Rows without the shape columns (compact houses) fall back to a straight ramp from min to 1.25 x min over
    d25 units; a row with neither has one unit at min.
The units he gets = floor(min(qty wanted, units he can count on at or under the limit (`limit_units`, below), units
the curve knows)), at the curve's integral. Units are continuous on the curve (unit i occupies [i-1, i]).

The exit (posting after hold hours, or now for sell/post)
- He posts at `t_post` = the house's first snapshot at or after the exit hour (none in the data: `open`). His ask
  is that snapshot's lowest listing of the good (the last lowest listing within LOOKBACK hours when the good has no
  row then; none: `unpriced`), or his `limit` for `post`. He posts at the price, not under it: at an equal price
  the newest listing is bought first (snapshot.diff_snapshots), so a fresh post at the low is first in line.
- Over the next `window` hours (default 12: the shortest posting time) he sells, from each later snapshot of the
  house k (its row sold_* counts the hour since the snapshot before, so each sale is counted once):
      his_k = clip(sold_k - ahead_k, 0, units he still has)
  * sold_k, the market's units bought in that hour, from the row's sold_lo and sold_sure (snapshot.diff_snapshots):
    sold_sure is certain (units taken from a listing still there); the rest of sold_lo is whole listings gone from
    the front (bought, or pulled by their sellers: the API cannot say). Where an hour has a certain fill
    (sold_sure > 0) every whole listing counted before it was walked through by that buyer (sold_chain = sold_lo -
    sold_sure there, measured on both raw pairs), so SALES_LAMBDA = 1 counts all of sold_lo. An hour with no certain
    fill reads as nothing sold (SALES_NO_SURE = 0): its whole listings gone may all have been pulled. This is the
    listing-level "sure + chain" reading, the conservative one: whole stacks bought exactly, with no partial fill
    after them, are missed. Gear (one unit a listing, qty <= n: on the raw pairs that rule splits gear from
    commodities without an error among liquid goods) never has a sold_sure, so it reads GEAR_LO x sold_lo (0.5:
    gear's sold_lo already leaves out vanished pieces with a cheaper twin left or a relist beside them). A row
    without sold_sure (the column missing, as `harness.load` leaves it out, blank or -1): SALES_LO_ONLY x sold_lo
    (0.25). PASS sold_sure IN `df` when the archives have it (from Nov 29, 2026): the fallback is cruder.
    sold_lo -1 (no diff) or no row for the good in that snapshot (sold out, or unknown): 0.
  * ahead_k, units that stand before him: listed since he posted (bounded by the new_qty summed since t_post) AND
    priced at or under his ask in that snapshot's book (from the same curve). A cheaper or equal newer listing that
    is still there at the end of the hour may have arrived after the buyers did, but we cannot tell: the buyers are
    taken to have met it first. Every unit sold in the hour at any price is otherwise his first (he is the cheapest
    and newest at his price): buyers are taken to want the same units whoever sells them (his supply displaces
    other sellers, it adds no demand), and they do not walk the book differently because he is in it.
  * an ask above the low (`post`): every unit at or under his ask in the book at the START of the hour (the book at
    the post, then each later snapshot's) stands ahead, plus the hour's new units at or under it; when the ask is at
    or past the curve's last knot the whole book counts. A post above the market sells only what the market sold
    beyond all of those, i.e. after everything cheaper is gone (red team, round 2: read from the end-of-hour book,
    the cheaper units bought during the hour were credited to his ask, and above p50 only about half the book
    counted; 18,018 posts at up to 10x the low scored +16,653g).
  * a post at the low that the market later undercuts: ahead_k is at least the units STRICTLY under his ask in the
    book at the start of the hour (the previous snapshot's; the whole book when his ask is past its last knot) plus
    the hour's new units at or under it (round 3: a buy posted at a thin book's 660c after a sweep, the book refilled
    at 103c, and a buyer took 676 units at 103c; read from the end-of-hour book, the sweep was credited to his ask,
    311 units at 660c).
- qty_sold is an expected number of units and may be fractional (a 0.5 x sold_lo reading of one gear piece is half a
  sale): rounding each hour down would sell nothing in thin markets, rounding up would oversell.
- Sales are paid at his ask less the house's cut (5%, 15% on the neutral houses 116, 117, 118, 121, 125).
- Units unsold after the window are booked at the lowest of: the lowest listing at the window's last snapshot, the
  MEDIAN lowest listing over the window (the post's snapshot and every later one; round 2: penny goods whose low
  jumped 20x-200x by the window's end were booked far above cost on deep books) and his ask (they stood at the ask
  and the market did not take them); a buy's never above BASIS_MAX (2) x what he paid a unit; and when the last book
  is thin (under DEEP_N listings or DEEP_QTY units, or fewer units than he still holds), never above what he paid a
  unit (a buy) or the usual low, the median low of the USUAL_HOURS (24) up to the decision (a sell or post, both legs
  alike: round 3 removed round 2's one-sided cap of the graded leg at the market alternative's value, which tilted
  every sell toward "later"); less the cut, less the HAIRCUT (default 20%: they have to be posted again, after a
  market that did not take them at the low; not on a sell's later leg), and the deposit on them is lost. A sell's
  post-now leg then revalues its unsold units at the later leg's value a unit less the deposit (`sell` above). status `unsold`. `qty_unsold` and `val_unsold` show it; a grade that wants none
  of that can read pnl - val_unsold. (Red team, Dec 6: booked at the end low alone, the thin book a sweep leaves, a
  few dear listings, marked unsold units bought at a few copper up to hundreds of times their cost; on the dev
  replay that markup was more than all of the best traders' pnl, and all of the best null's.)
- Deposit (only with `deposit_base`, the merchant's buying price per unit): DEPOSIT_RATE (15%) of it per unit per
  12 hours posted, charged on unsold units only (a sold auction returns its deposit). Neutral houses: the same rate
  (their real rate is not measured here). Without `deposit_base` no deposit is charged.
- `open`: the house has no snapshot at the exit hour + window (the data ends first). pnl, ret are NaN.

Status, first that applies: `nofill` (no snapshot within MAX_LATE hours after t, no row for the good then, nothing
at or under the limit, or 0 units wanted), `open`, `unpriced` (no ask could be found; `vendor` without a merchant
price), `unsold` (some units unsold at
the end of the window), `partial` (a buy got fewer units than it wanted, all sold), `filled`.

What this cannot know (the honest limits of fills from hourly aggregates)
- The book between the summary's knots: the cost of a buy is an estimate (error percentiles: CALIBRATION below).
  Gear (one per auction) is the same curve.
- Who bought what inside an hour, listings posted and bought inside the hour (invisible), or whether a whole
  listing gone was bought or pulled (sold_lo vs sold_sure: the SALES_LAMBDA reading).
- His own buys do not change the later rows: the units he took are still in the data's book (only his own later
  buys of the good, within REPEAT_HOURS, are kept off them), and the units he posts do not lower the later lows;
  the market is not made to react to him.
- Demand is taken as fixed in units: a buyer at the low would buy as many from him as from anyone.
- The hour he acts in is the snapshot's: he buys and posts at the snapshot's book, not 10 minutes later.
- KNOWN CONSERVATIVE BIAS on posts at the live low (round 3, not corrected): the only exit truth for whole posts, the
  owner's own record on house 114 (Nov 28 to Dec 2), has 20 posts with an outcome and data; 14 sold in reality, 6 in
  this simulator over the same 8 hours (8 over 12 hours). It never sold one that did not sell, and missed 8 of the
  14 real sales: 9 of the 14 went within 15 minutes of posting, while the simulator starts selling only at the next
  snapshot and puts every newer listing at or under his ask ahead of him. Too few readings to fit a correction: a sell
  or post graded here is probably understated, not overstated, for goods posted at the live low.

CALIBRATION (`calibrate(raw_dir)`; Dec 5, 2026, house 114, raw pairs of Dec 1 (2.6 h apart) and Dec 2 (1 h);
aggregates rebuilt with snapshot.aggregate match the hourly rows exactly, and so do sold_lo and sold_sure from
diff_snapshots). Liquid goods (10+ listings, 50+ units), 4 snapshots x ~1,580 goods.
- Cost of a buy, estimated / true - 1 for the same units (positive: the replay charges more than the book did):
      all sizes      p1 -3.2%  p5 -1.0%  p50 0.0%  p95 +3.3%  p99 +17%   mean +3.1%   (n = 56,826)
      1 unit         p5  0.0%  p95 +2.3%;  5 units p5 -0.9% p95 +1.9%;  20 units p5 -1.7% p95 +4.1%
      100 units      p5 -1.6%  p95 +9.3%;  the units 10g buys: p5 -1.4%  p95 +10.5%  p99 +98%
      d10 units      exact (cost10);  d5 p5 -0.4% p95 +2.5%;  d25 p5 -0.2% p95 +2.9%
  RISE = 0.5 was chosen for that: a straight line between knots (RISE = 1) had p5 -2.4%, p1 -11% (charging too
  little where books step up); a step to the upper price (RISE = 0) p1 -1.7% but p99 +41%, mean +10%.
  A buy past the curve's end is cut there (status partial): 37% of 100-unit buys and 33% of 10g buys of liquid
  goods on those snapshots (mostly gear, where d25 and half the book are a few pieces).
- Units at or under a price on the curve (the units ahead of him), estimated / true - 1, p5 / p25 / p50 / p75 /
  p95: at 1.10 x min -4% / -0.3% / 0 / 0 / 0; at 1.05 x min -34% / -11% / -1% / 0 / +44%; at 1.20 x min -32% /
  -12% / -1.5% / 0 / +13%; at exactly min -100% / 0 / +25% / +248% / +1900%: the hinge cannot tell how many units
  sit at the very lowest price, so the units ahead of him at his ask are overstated (conservative for the exit).
  For a buy's limit that would be generous, so `limit_units` takes the smaller of the curve's count and a straight
  ramp's under 1.10 x min (never under what the bands guarantee): at exactly min p50 -95% (over in 0% of goods),
  at 1.02 x min p50 -78% (over in 6%), at 1.05 x min p50 -46% (over in 9%), at 1.10 x min p5 -13%, p50 0. A
  trader whose limit sits near the low gets few units; one at 1.10 x min or more (or NaN) is counted as the book.
  Units ahead (new since the post, at or under the ask, still there at the end): estimated 561,944 vs exact
  538,600 (Dec 1) and 127,169 vs 125,734 (Dec 2); goods with any ahead: 71% vs 71% and 71% vs 69%.
- The exit, posting Q units at the first snapshot's low and selling through the pair's hour, against the listing
  level (sure + chain, less the exact units ahead), commodities: Q = 5 / 20 / 100 sold 0.94 / 0.93 / 0.93 of it
  (Dec 1) and 1.01 / 1.01 / 0.99 (Dec 2); goods where the replay sells more: 0.8-1.3%, fewer: 0.7-3.5%. Against
  all of sold_lo: 0.52-0.54 (the whole listings gone in hours with no certain fill are what the reading drops).
  Gear, 1 piece posted: 0.94 (Dec 1) and 0.78 (Dec 2) of sold_lo's; 3 pieces: 0.83 and 0.69.
"""
from __future__ import annotations

import math
import warnings
from typing import Mapping

import numpy as np
import pandas as pd

CUT = 0.05
NEUTRAL = {116, 117, 118, 121, 125}      # as harness.NEUTRAL: the neutral houses keep 15% of a sale
NEUTRAL_CUT = 0.15
MAX_LATE = 3            # hours: the buy (or a post) waits at most this long for the house's next snapshot
LOOKBACK = 24           # hours: a good with no row at the post hour takes its last lowest listing from this far back
SALES_LAMBDA = 1.0      # an hour with a certain fill: the whole listings gone ahead of it read as sales
SALES_NO_SURE = 0.0     # an hour without one (sold_sure 0): its whole listings gone read as pulled
SALES_LO_ONLY = 0.25    # sold_lo x this when the row has no sold_sure (no column, blank or -1)
GEAR_LO = 0.5           # one unit a listing (qty <= n: gear): sold_lo x this (sold_sure is always 0 there)
D25_TOP = 1.25          # price at the d25 knot, x min (the top of the band)
RISE = 0.5              # beyond d10 a segment between two knots rises over its first half, then is flat
DEPOSIT_RATE = 0.15     # of the merchant price, per unit per 12 hours posted
HAIRCUT = 0.20
DEEP_N, DEEP_QTY = 10, 50   # a book this deep (as harness.MIN_N, MIN_QTY) prices unsold units at its low
MARKET_SLIP = 0.10      # a buy at the market spends at most qty x (1 + this) x the market value at the decision hour
WINDOW = 12
CHUNK = 100_000
USUAL_HOURS = 24      # a sell or post's unsold units on a thin last book: at most the median low of this many hours
REPEAT_HOURS = 24     # a trader's own buys of a good stay out of its later books this long (round 2)
BASIS_MAX = 2.0       # a buy's unsold units are never booked above this many times what he paid a unit

OUT_COLS = ["t_fill", "qty_filled", "px_fill", "t_exit", "qty_sold", "px_exit", "pnl", "ret", "status",
            "qty_unsold", "val_unsold", "ask"]
_SHAPE = ["min", "qty", "d5", "d10", "d25", "cost10", "p10", "p25", "p50"]


# ---------------------------------------------------------------------------------------------- the cost curve
def knots(rows: Mapping[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """Knots (positions X, prices Y), each (n, 13), of the marginal price against cumulative units of each book
    summary (arrays min, qty, d10, d25, cost10, p10, p25, p50; d5 is read nowhere: the hinge already keeps the d5
    band's units under 1.05 x min whenever the average allows it). Unused knots repeat the last one (a zero-width
    segment), so the curve is the piecewise-linear line through them."""
    f = {c: np.asarray(rows[c], dtype=np.float64) for c in _SHAPE if c in rows}
    m = f["min"]
    n = len(m)
    nan = np.full(n, np.nan)
    qty, d10, d25 = f.get("qty", nan), f.get("d10", nan), f.get("d25", nan)
    c10 = f.get("cost10", nan)
    has10 = np.isfinite(d10) & (d10 > 0) & np.isfinite(c10) & (c10 > 0)
    top = 1.10 * m
    avg = np.where(has10, c10 / np.where(has10, d10, 1.0), m)
    avg = np.clip(avg, m, top)
    # [0, d10]: a hinge (flat at min to c0, then up to 1.10 x min) when avg - min <= 0.05 min, else a line from
    # 2 avg - top up to top. Both average exactly avg over d10 units.
    excess = (avg - m) / np.where(m > 0, m, 1.0)
    hinge = excess <= 0.05
    width = np.where(hinge, 2 * d10 * excess / 0.10, d10)        # the length of the ramp
    c0 = np.where(has10, d10 - width, 0.0)
    y0 = np.where(hinge, m, 2 * avg - top)
    y1 = np.where(has10, top, m)
    X = np.empty((n, 8))
    Y = np.empty((n, 8))
    X[:, 0], Y[:, 0] = 0.0, m
    X[:, 1], Y[:, 1] = np.where(has10, c0, 0.0), np.where(has10, y0, m)
    X[:, 2], Y[:, 2] = np.where(has10, d10, 0.0), y1
    # beyond d10: d25 at the band's top and the quantile points that lie beyond d10
    base = np.where(has10, d10, 0.0)
    pts_x, pts_y = [], []
    ok25 = np.isfinite(d25) & (d25 > base)
    pts_x.append(np.where(ok25, d25, np.nan))
    pts_y.append(D25_TOP * m)
    for col, frac in (("p10", 0.10), ("p25", 0.25), ("p50", 0.50)):
        p = f.get(col, nan)
        pos = np.ceil(np.maximum(1.0, frac * qty))
        ok = np.isfinite(p) & np.isfinite(qty) & (pos > base)
        pts_x.append(np.where(ok, pos, np.nan))
        pts_y.append(p)
    px = np.stack(pts_x, 1)
    py = np.stack(pts_y, 1)
    order = np.argsort(np.where(np.isfinite(px), px, np.inf), axis=1, kind="stable")
    px = np.take_along_axis(px, order, 1)
    py = np.take_along_axis(py, order, 1)
    # no shape columns at all: one unit at min
    lone = ~has10 & ~np.isfinite(px[:, 0])
    X[:, 2] = np.where(lone, 1.0, X[:, 2])
    lastx, lasty = X[:, 2].copy(), Y[:, 2].copy()
    for j in range(4):
        okj = np.isfinite(px[:, j])
        lastx = np.where(okj, px[:, j], lastx)
        lasty = np.where(okj, np.maximum(py[:, j], lasty), lasty)
        X[:, 3 + j], Y[:, 3 + j] = lastx, lasty
    X[:, 7], Y[:, 7] = lastx, lasty
    Y = np.maximum.accumulate(Y, axis=1)
    # beyond d10 each segment rises over its first RISE of width, then stays at its upper price (calibrated)
    xs, ys = [X[:, :3]], [Y[:, :3]]
    for j in range(2, 7):
        x0, x1, y1 = X[:, j], X[:, j + 1], Y[:, j + 1]
        xs += [(x0 + RISE * (x1 - x0))[:, None], x1[:, None]]
        ys += [y1[:, None], y1[:, None]]
    return np.hstack(xs), np.hstack(ys)


def curve_cost(X: np.ndarray, Y: np.ndarray, q: np.ndarray) -> np.ndarray:
    """Copper to buy the first q units (q per row, clipped to the curve's end)."""
    q = np.asarray(q, dtype=np.float64)[:, None]
    x0, x1, y0, y1 = X[:, :-1], X[:, 1:], Y[:, :-1], Y[:, 1:]
    w = x1 - x0
    a = np.clip(q - x0, 0.0, w)
    slope = np.divide(y1 - y0, w, out=np.zeros_like(w), where=w > 0)
    return (a * y0 + 0.5 * slope * a * a).sum(1)


def curve_units(X: np.ndarray, Y: np.ndarray, price: np.ndarray) -> np.ndarray:
    """Units priced at or under `price` (per row) on the curve."""
    p = np.asarray(price, dtype=np.float64)[:, None]
    x0, x1, y0, y1 = X[:, :-1], X[:, 1:], Y[:, :-1], Y[:, 1:]
    w = x1 - x0
    dy = y1 - y0
    frac = np.where(y1 <= p, 1.0, np.where(y0 > p, 0.0, np.divide(p - y0, dy, out=np.ones_like(dy), where=dy > 0)))
    return (np.clip(frac, 0.0, 1.0) * w).sum(1)


def limit_units(rows: Mapping[str, np.ndarray], X: np.ndarray, Y: np.ndarray, price: np.ndarray) -> np.ndarray:
    """Units a buy capped at `price` can count on: under 1.10 x min the curve's hinge can put far too many units at
    the lowest price, so there the count is the smaller of the curve's and a straight ramp's (min to 1.10 x min over
    d10 units), and never under what the bands guarantee (1 unit at min, d5 at 1.05 x min, d10 at 1.10, d25 at 1.25)."""
    p = np.asarray(price, dtype=np.float64)
    m = np.asarray(rows["min"], dtype=np.float64)
    nan = np.full(len(m), np.nan)
    d5, d10, d25 = (np.nan_to_num(np.asarray(rows.get(c, nan), dtype=np.float64)) for c in ("d5", "d10", "d25"))
    on_curve = curve_units(X, Y, p)
    ramp = np.where(p >= 1.10 * m, np.inf, d10 * np.clip((p - m) / (0.10 * m), 0.0, None))
    floor = np.where(p >= m, 1.0, 0.0)
    floor = np.where(p >= 1.05 * m, np.maximum(floor, d5), floor)
    floor = np.where(p >= 1.10 * m, np.maximum(floor, d10), floor)
    floor = np.where(p >= 1.25 * m, np.maximum(floor, d25), floor)
    return np.maximum(np.minimum(on_curve, ramp), floor)


def curve_end(X: np.ndarray) -> np.ndarray:
    return X[:, -1]


def budget_units(X: np.ndarray, Y: np.ndarray, budget: np.ndarray, hi: np.ndarray, iters: int = 48,
                 offset: np.ndarray | None = None) -> np.ndarray:
    """The most units (continuous, <= hi) whose cost on the curve stays within `budget` copper (bisection; the cost
    rises with the units), the units bought after the first `offset` units of the curve. NaN or infinite budget: hi."""
    budget = np.asarray(budget, dtype=np.float64)
    hi = np.asarray(hi, dtype=np.float64)
    off = np.zeros(len(hi)) if offset is None else np.asarray(offset, dtype=np.float64)
    base = curve_cost(X, Y, off)
    free = ~np.isfinite(budget)
    lo_, up = np.zeros(len(hi)), hi.copy()
    ok = curve_cost(X, Y, off + up) - base <= np.where(free, np.inf, budget)
    for _ in range(iters):
        mid = 0.5 * (lo_ + up)
        fits = curve_cost(X, Y, off + mid) - base <= budget
        lo_, up = np.where(fits, mid, lo_), np.where(fits, up, mid)
    return np.where(free | ok, hi, lo_)


def buy_fill(rows: Mapping[str, np.ndarray], want: np.ndarray, limit: np.ndarray,
             budget: np.ndarray | None = None, taken: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """(units, copper) a buy of `want` units at most `limit` per unit (NaN: any) gets from each book summary, spending
    at most `budget` copper (None or NaN: no budget). `taken`: units at the front of the book the same trader already
    bought (they are still in the data's book, not in the market's): he gets only the units behind them, at their
    price."""
    X, Y = knots(rows)
    lim = np.where(np.isfinite(limit), limit, np.inf)
    tk = np.zeros(len(X)) if taken is None else np.nan_to_num(np.asarray(taken, np.float64))
    total = np.minimum(limit_units(rows, X, Y, lim), curve_end(X))
    avail = np.clip(np.minimum(total - tk, np.asarray(want, np.float64)), 0, None)
    if budget is not None:
        avail = np.minimum(avail, budget_units(X, Y, budget, avail, offset=tk))
    q = np.floor(avail + 1e-9)
    return q, curve_cost(X, Y, tk + q) - curve_cost(X, Y, tk)


# ---------------------------------------------------------------------------------------------- lookups
class _Book:
    """Row lookup by (house, item, t) and the house's snapshot hours, all by searchsorted on int64 keys."""

    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.cols = {c: df[c].to_numpy(np.float64) for c in _SHAPE + ["n", "mkt", "sold_lo", "new_qty"] if c in df}
        self.sure = df["sold_sure"].to_numpy(np.float64) if "sold_sure" in df else None
        self.T = int(df["t"].max()) + 1000 if len(df) else 1000
        pair = df["house"].to_numpy(np.int64) * (1 << 32) + df["item"].to_numpy(np.int64)
        codes, uniq = pd.factorize(pair)
        self.pairs = pd.Index(uniq)
        key = codes.astype(np.int64) * self.T + df["t"].to_numpy(np.int64)
        self.order = np.argsort(key, kind="stable")
        self.key = key[self.order]
        hs = df[["house", "t"]].drop_duplicates()
        hkey = np.sort(hs["house"].to_numpy(np.int64) * self.T + hs["t"].to_numpy(np.int64))
        self.hkey = hkey
        self.last_t = df.groupby("house")["t"].max().to_dict()

    def code(self, house: np.ndarray, item: np.ndarray) -> np.ndarray:
        pair = np.asarray(house, np.int64) * (1 << 32) + np.asarray(item, np.int64)
        return self.pairs.get_indexer(pair).astype(np.int64)

    def row(self, code: np.ndarray, t: np.ndarray) -> np.ndarray:
        """Row position in df of (code, t), -1 where there is none."""
        k = code * self.T + t
        i = np.searchsorted(self.key, k)
        i = np.minimum(i, len(self.key) - 1)
        hit = (code >= 0) & (len(self.key) > 0) & (self.key[i] == k)
        return np.where(hit, self.order[i], -1)

    def row_before(self, code: np.ndarray, t: np.ndarray, back: int) -> np.ndarray:
        """The latest row of the good at or before t, at most `back` hours before; -1 where there is none."""
        k = code * self.T + t
        i = np.searchsorted(self.key, k, side="right") - 1
        ok = (i >= 0) & (code >= 0)
        i = np.maximum(i, 0)
        kk = self.key[i] if len(self.key) else np.zeros_like(k)
        ok &= (kk // self.T == code) & (k - kk <= back)
        return np.where(ok, self.order[i], -1)

    def snap_at_or_after(self, house: np.ndarray, t: np.ndarray) -> np.ndarray:
        """The house's first snapshot hour >= t; -1 where there is none."""
        k = house * self.T + t
        i = np.searchsorted(self.hkey, k)
        ok = i < len(self.hkey)
        i = np.minimum(i, len(self.hkey) - 1)
        kk = self.hkey[i]
        ok &= kk // self.T == house
        return np.where(ok, kk - house * self.T, -1)

    def get(self, col: str, r: np.ndarray) -> np.ndarray:
        a = self.cols.get(col)
        if a is None:
            return np.full(len(r), np.nan)
        return np.where(r >= 0, a[np.maximum(r, 0)], np.nan)

    def shape(self, r: np.ndarray) -> dict:
        return {c: self.get(c, r) for c in _SHAPE}

    def sold(self, r: np.ndarray) -> np.ndarray:
        """The market's units bought in the hour before each row (module docstring: the sales reading)."""
        lo = self.get("sold_lo", r)
        lo = np.where(np.isfinite(lo) & (lo >= 0), lo, 0.0)
        single = self.get("qty", r) <= self.get("n", r)          # one unit a listing: gear, read by GEAR_LO
        if self.sure is not None:
            s = np.where(r >= 0, self.sure[np.maximum(r, 0)], np.nan)
            known = np.isfinite(s) & (s >= 0)
            s = np.minimum(np.where(known, s, 0.0), lo)
            com = np.where(s > 0, s + SALES_LAMBDA * (lo - s), np.where(known, SALES_NO_SURE * lo, SALES_LO_ONLY * lo))
        else:
            com = SALES_LO_ONLY * lo
        return np.where(r >= 0, np.where(single, GEAR_LO * lo, com), 0.0)


# ---------------------------------------------------------------------------------------------- the exit
def _units_upto(book: _Book, r: np.ndarray, price: np.ndarray, strict: bool = False, plain: bool = False):
    """Units priced at or under `price` in each row's book; the whole book when the price is at or above the curve's
    last knot (the summary says nothing past it, and a dearer ask stands behind all of it). No row: 0.
    strict=True also returns the units STRICTLY under `price` (the whole book when the price is above the last knot);
    plain=True also returns the curve's own count at or under it (without the whole-book rule)."""
    X, Y = knots(book.shape(r))
    qty = np.nan_to_num(book.get("qty", r))
    cu = curve_units(X, Y, price)
    whole = np.isfinite(price) & (price >= Y[:, -1])
    u = np.where(r >= 0, np.where(whole, np.fmax(cu, qty), cu), 0.0)
    if not strict:
        return u
    lt = curve_units(X, Y, price * (1 - 1e-9))
    lt = np.where(np.isfinite(price) & (price > Y[:, -1]), np.fmax(lt, qty), lt)
    out = (u, np.where(r >= 0, lt, 0.0))
    return out + (np.where(r >= 0, cu, 0.0),) if plain else out


def usual_low(book: _Book, code: np.ndarray, t: np.ndarray, hours: int = USUAL_HOURS) -> np.ndarray:
    """The median lowest listing of each good over the `hours` snapshots up to and including hour t (NaN: no row)."""
    lows = np.stack([book.get("min", book.row(code, t - k)) for k in range(hours)], 1)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmedian(lows, axis=1)


def _exit(book: _Book, house, code, t_from, units, ask_limit, window, haircut, dep_unit, cut, market_ask=False,
          basis=None, floor_unit=None, basis_max=None):
    """Post `units` at the house's first snapshot >= t_from and sell for `window` hours.
    `basis`: copper a unit, the most an unsold unit is booked at when the window's last book is thin; `basis_max`: the
    most on any book; `floor_unit`: the merchant's price.
    Returns dict of arrays: t_post, ask, sold, proceeds (net of cut), unsold, val_unsold, open, unpriced."""
    n = len(code)
    t_post = book.snap_at_or_after(house, t_from)
    late = (t_post >= 0) & (t_post - t_from > MAX_LATE)
    r0 = book.row(code, np.where(t_post >= 0, t_post, 0))
    r0 = np.where(t_post >= 0, r0, -1)
    rb = book.row_before(code, np.where(t_post >= 0, t_post, 0), LOOKBACK)
    rb = np.where(t_post >= 0, rb, -1)
    low = book.get("min", np.where(r0 >= 0, r0, rb))
    ask = low.copy() if market_ask else np.where(np.isfinite(ask_limit), ask_limit, low)
    house_last = pd.Series(house).map(book.last_t).fillna(-1).to_numpy(np.int64)
    is_open = (t_post < 0) | (t_post + window > house_last)
    unpriced = ~is_open & ~(np.isfinite(ask) & (ask > 0))
    left = np.where(is_open | unpriced, 0.0, units.astype(np.float64))
    sold = np.zeros(n)
    cum_new = np.zeros(n)
    end_low = np.where(np.isfinite(low), low, np.nan)
    lows = np.full((n, window + 1), np.nan)
    lows[:, 0] = end_low
    r_start = np.where(r0 >= 0, r0, rb)
    end_n, end_q = book.get("n", r_start), book.get("qty", r_start)
    above_market = np.isfinite(ask) & np.isfinite(low) & (ask > low)
    # an ask above the low waits behind every unit at or under it in the book at the start of each hour (the book at
    # the post, then each later snapshot's), plus the hour's new units at or under it (red team, round 2: read from
    # the end-of-hour book alone, the cheaper units bought during the hour were credited to his dearer ask). A post
    # at the low waits at least behind the units STRICTLY cheaper than his ask in the book at the start of each hour
    # plus the hour's new units at or under it (round 3: when the market's low fell under his ask after the post, a
    # buyer who swept those cheaper units during the hour was credited to his dearer ask)
    start_le, start_lt = _units_upto(book, r0, ask, strict=True)
    start = np.where(above_market, start_le, start_lt)
    for k in range(1, window + 1):
        tk = t_post + k
        r = np.where(t_post >= 0, book.row(code, tk), -1)
        s = book.sold(r)
        nq = book.get("new_qty", r)
        nq = np.nan_to_num(np.where(nq > 0, nq, 0.0))
        cum_new += nq
        le_all, lt_all, le = _units_upto(book, r, ask, strict=True, plain=True)
        ahead = np.where(above_market, start + np.minimum(nq, le_all),
                         np.maximum(np.minimum(le, cum_new), start + np.minimum(nq, le)))
        snap = book.snap_at_or_after(house, tk) == tk         # the house has a snapshot: no row means no listing
        start = np.where(r >= 0, np.where(above_market, le_all, lt_all), np.where(snap, 0.0, start))
        ahead = np.where(r >= 0, ahead, 0.0)
        mine = np.where(r >= 0, np.clip(s - ahead, 0.0, None), 0.0)
        mine = np.minimum(mine, left)                     # expected units: may be fractional
        sold += mine
        left -= mine
        lowk = book.get("min", r)
        lows[:, k] = np.where(r >= 0, lowk, np.nan)
        end_low = np.where(r >= 0, lowk, end_low)
        end_n = np.where(r >= 0, book.get("n", r), end_n)
        end_q = np.where(r >= 0, book.get("qty", r), end_q)
    proceeds = sold * ask * (1 - cut)
    # unsold units are listed at his ask: a later low above it does not make them worth more (the market did not take
    # them at the ask; a low above the ask at the window's end is most often a thin book after a sweep, one dear
    # listing left). Booked at the lowest of the ask, the end low and the MEDIAN low over the window (round 2: a penny
    # good whose low jumped 20x-200x by the window's end was booked far above cost on a deep book); when the window's
    # last book is thin (fewer than DEEP_N listings or DEEP_QTY units, or fewer units than he still holds) never above
    # `basis` (a buy: what he paid a unit; a sell or post: the usual low); never above `basis_max` (a buy: twice what
    # he paid a unit) on any book (red team, Dec 6 and round 2). A sell's post-now leg revalues its unsold units in
    # _settle_chunk (round 3).
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        med_low = np.nanmedian(lows, axis=1)
    rest = np.fmin(np.fmin(np.where(np.isfinite(end_low), end_low, np.nan), med_low),
                   np.where(np.isfinite(ask), ask, np.nan))
    deep = (np.nan_to_num(end_n) >= DEEP_N) & (np.nan_to_num(end_q) >= np.maximum(DEEP_QTY, left))
    if basis is not None:
        rest = np.where(deep, rest, np.fmin(rest, np.where(np.isfinite(basis), basis, np.nan)))
    if basis_max is not None:
        rest = np.fmin(rest, np.where(np.isfinite(basis_max), basis_max, np.nan))
    val_unsold = left * (np.nan_to_num(rest) * (1 - cut) * (1 - haircut) - dep_unit)
    if floor_unit is not None:
        # a merchant takes what the market does not (floor family, Dec 6): unsold units are worth at least the
        # merchant's price less the deposit already lost; and when his ask after the cut is at or under the merchant's
        # price he sells every unit to the merchant at the posting hour (no cut, no deposit)
        fu = np.nan_to_num(floor_unit)
        val_unsold = np.where(fu > 0, np.maximum(val_unsold, left * (fu - dep_unit)), val_unsold)
        to_merchant = (fu > 0) & np.isfinite(ask) & (ask * (1 - cut) <= fu) & ~is_open
        proceeds = np.where(to_merchant, units * fu, proceeds)
        sold = np.where(to_merchant, units.astype(np.float64), sold)
        val_unsold = np.where(to_merchant, 0.0, val_unsold)
        left = np.where(to_merchant, 0.0, left)
    return {"t_post": t_post, "ask": ask, "sold": sold, "proceeds": proceeds, "unsold": left,
            "val_unsold": val_unsold, "open": is_open, "unpriced": unpriced, "late": late}


# ---------------------------------------------------------------------------------------------- settle
def settle(decisions: pd.DataFrame, df: pd.DataFrame, deposit_base: Mapping[int, float] | None = None,
           window: int = WINDOW, haircut: float = HAIRCUT, chunk: int = CHUNK,
           repeat_hours: int = REPEAT_HOURS) -> pd.DataFrame:
    """Settle every decision (see the module docstring). Returns a copy of `decisions` with OUT_COLS added."""
    out = decisions.copy().reset_index(drop=True)
    for c in OUT_COLS:
        out[c] = np.nan
    out["status"] = ""
    if len(out) == 0:
        return out
    book = _Book(df.reset_index(drop=True))
    q, c = _buy_fills(out, book, repeat_hours)
    work = out.assign(_q=q, _c=c)
    res = [_settle_chunk(work.iloc[s:s + chunk], book, deposit_base, window, haircut)
           for s in range(0, len(out), chunk)]
    r = pd.concat(res)
    for c in OUT_COLS:
        out[c] = r[c].to_numpy()
    for c in ("t_fill", "t_exit"):
        out[c] = out[c].astype("Int64")
    return out


def _fill_hour(book: _Book, house: np.ndarray, t: np.ndarray) -> np.ndarray:
    """The house's first snapshot after t within MAX_LATE hours of t + 1; -1 where there is none."""
    tf = book.snap_at_or_after(house, t + 1)
    return np.where((tf >= 0) & (tf - (t + 1) <= MAX_LATE), tf, -1)


def _buy_fills(d: pd.DataFrame, book: _Book, repeat_hours: int = REPEAT_HOURS) -> tuple[np.ndarray, np.ndarray]:
    """(units, copper) of every buy (0 elsewhere). The units a trader bought of a good in the `repeat_hours` before
    (its earlier decisions, the same hour's earlier rows included) are taken off the front of the book it buys from
    (fills.buy_fill `taken`): the replay does not take his purchases out of the data's later books, so without this
    the same cheap units were bought hour after hour (red team, round 2). Decisions are settled in time order per
    (trader, good): one vectorized pass per rank inside those groups."""
    n = len(d)
    q_all, c_all = np.zeros(n), np.zeros(n)
    side = d["side"].astype(str).str.lower().to_numpy()
    idx = np.flatnonzero(side == "buy")
    if not len(idx):
        return q_all, c_all
    b = d.iloc[idx]
    house = b["house"].to_numpy(np.int64)
    t = b["t"].to_numpy(np.int64)
    code = book.code(house, b["item"].to_numpy(np.int64))
    want = np.nan_to_num(b["qty"].to_numpy(np.float64))
    limit = b["limit"].to_numpy(np.float64) if "limit" in b else np.full(len(b), np.nan)
    tr = pd.factorize(b["trader"].astype(str))[0] if "trader" in b else np.zeros(len(b), np.int64)
    t_fill = _fill_hour(book, house, t)
    r1 = np.where(t_fill >= 0, book.row(code, np.maximum(t_fill, 0)), -1)
    # the capital he set aside at the decision hour (engine.cap: qty x limit, or qty x the market value then)
    # is all he spends a snapshot later: a book that jumped in between buys fewer units, never more copper.
    # At the market he pays up to MARKET_SLIP over the value he saw; no row at the decision hour: no fill.
    mkt_t = book.get("mkt", book.row(code, t))
    ref = np.where(np.isfinite(limit), limit, mkt_t * (1 + MARKET_SLIP))
    budget = np.where(np.isfinite(ref) & (ref > 0), want * ref, 0.0)
    m = len(b)
    order = np.lexsort((np.arange(m), t, code, tr))
    trs, cs_ = tr[order], code[order]
    new = np.ones(m, bool)
    new[1:] = (trs[1:] != trs[:-1]) | (cs_[1:] != cs_[:-1])
    gid = np.cumsum(new) - 1
    first = np.flatnonzero(new)
    level = np.arange(m) - first[gid]
    tfk = np.where(t_fill >= 0, t_fill, t + 1)[order].astype(np.int64)
    big = int(tfk.max()) + repeat_hours + 2
    key = gid.astype(np.int64) * big + tfk
    lo = np.searchsorted(key, key - repeat_hours, side="right")      # the first earlier row bought within the hours
    shp = book.shape(r1[order])
    w_s, l_s, b_s, ok_s = want[order], limit[order], budget[order], r1[order] >= 0
    qs, cs = np.zeros(m), np.zeros(m)
    by_level = np.argsort(level, kind="stable")
    bounds = np.searchsorted(level[by_level], np.arange(int(level.max()) + 2))
    for L in range(int(level.max()) + 1):
        sel = by_level[bounds[L]:bounds[L + 1]]
        if L == 0:
            taken = np.zeros(len(sel))
        else:
            C = np.concatenate([[0.0], np.cumsum(qs)])
            taken = C[sel] - C[lo[sel]]
        q, c = buy_fill({k: v[sel] for k, v in shp.items()}, w_s[sel], l_s[sel], b_s[sel], taken)
        qs[sel] = np.where(ok_s[sel], q, 0.0)
        cs[sel] = np.where(ok_s[sel], c, 0.0)
    q_b, c_b = np.zeros(m), np.zeros(m)
    q_b[order], c_b[order] = qs, cs
    q_all[idx], c_all[idx] = q_b, c_b
    return q_all, c_all


def _settle_chunk(d: pd.DataFrame, book: _Book, deposit_base, window, haircut) -> pd.DataFrame:
    n = len(d)
    house = d["house"].to_numpy(np.int64)
    item = d["item"].to_numpy(np.int64)
    t = d["t"].to_numpy(np.int64)
    side = d["side"].astype(str).str.lower().to_numpy()
    want = np.nan_to_num(d["qty"].to_numpy(np.float64))
    limit = d["limit"].to_numpy(np.float64) if "limit" in d else np.full(n, np.nan)
    hold = np.clip(np.nan_to_num(d["hold"].to_numpy(np.float64), nan=6).astype(np.int64), 0, None)
    cut = np.where(np.isin(house, list(NEUTRAL)), NEUTRAL_CUT, CUT)
    code = book.code(house, item)
    if deposit_base is not None:
        base = pd.Series(deposit_base, dtype=np.float64)
        vend = base.reindex(item).to_numpy(np.float64)
    else:
        vend = np.full(n, np.nan)
    dep_unit = np.nan_to_num(vend) * DEPOSIT_RATE * math.ceil(window / 12)

    t_fill = _fill_hour(book, house, t)
    r1 = np.where(t_fill >= 0, book.row(code, np.maximum(t_fill, 0)), -1)
    o = {c: np.full(n, np.nan) for c in OUT_COLS if c != "status"}
    status = np.full(n, "", dtype=object)
    o["t_fill"] = np.where(t_fill >= 0, t_fill, np.nan)

    # ---- buy
    b = side == "buy"
    if b.any():
        q, cost = d["_q"].to_numpy(np.float64)[b], d["_c"].to_numpy(np.float64)[b]       # _buy_fills
        ok = (r1[b] >= 0) & (q > 0)
        q = np.where(ok, q, 0.0)
        cost = np.where(ok, cost, 0.0)
        t_ex = t_fill[b] + hold[b]
        ex = _exit(book, house[b], code[b], np.where(ok, t_ex, -10**9), q, np.full(len(q), np.nan),
                   window, haircut, dep_unit[b], cut[b], basis=np.where(ok, cost / np.where(q > 0, q, 1), np.nan),
                   floor_unit=vend[b] if deposit_base is not None else None,
                   basis_max=np.where(ok, BASIS_MAX * cost / np.where(q > 0, q, 1), np.nan))
        pnl = ex["proceeds"] + ex["val_unsold"] - cost
        st = np.where(~ok, "nofill", np.where(ex["open"], "open", np.where(ex["unpriced"], "unpriced",
                      np.where(ex["unsold"] > 0, "unsold", np.where(q < np.floor(want[b] + 1e-9), "partial", "filled")))))
        good = ok & ~ex["open"] & ~ex["unpriced"]
        o["qty_filled"][b] = q
        o["px_fill"][b] = np.where(ok, cost / np.where(q > 0, q, 1), np.nan)
        o["t_exit"][b] = np.where(ok, t_ex, np.nan)
        o["qty_sold"][b] = np.where(good, ex["sold"], np.nan)
        o["px_exit"][b] = np.where(good & (ex["sold"] > 0), ex["proceeds"] / np.where(ex["sold"] > 0, ex["sold"], 1), np.nan)
        o["pnl"][b] = np.where(good, pnl, np.nan)
        o["ret"][b] = np.where(good, pnl / np.where(cost > 0, cost, np.nan), np.nan)
        o["qty_unsold"][b] = np.where(good, ex["unsold"], np.nan)
        o["val_unsold"][b] = np.where(good, ex["val_unsold"], np.nan)
        o["ask"][b] = np.where(ok, ex["ask"], np.nan)
        status[b] = st

    # ---- sell / post / vendor: he holds `want` units
    for s_name in ("sell", "post", "vendor"):
        m = side == s_name
        if not m.any():
            continue
        units = np.floor(want[m] + 1e-9)
        has = (t_fill[m] >= 0) & (units > 0)
        tf = np.where(has, t_fill[m], -10**9)
        # the market alternative first (posting at the low `hold` hours later for sell, at the low now for post and
        # vendor); unsold units on a thin last book are booked at most at the usual low (median low over the 24 hours
        # up to the decision), and the merchant floor holds for both (round 2)
        floor = vend[m] if deposit_base is not None else None
        usual = usual_low(book, code[m], t[m])
        if s_name == "sell":
            t_ex = np.where(has, t_fill[m] + hold[m], -10**9)
        else:
            t_ex = np.where(has, t_fill[m], -10**9)
        # Round 3: a sell's market alternative (posting later) books its own unsold units without the haircut, and
        # the units the post made now does not sell are worth what waiting is worth (the later leg's value a unit)
        # less the deposit they lost: an unsold auction comes back and joins the later post. Both legs follow the same
        # rules (the thin-book cap at the usual low, the merchant floor); round 2's one-sided cap of the post-now leg
        # at the later leg's value is gone (it favoured "later" on every thin last book).
        ref = _exit(book, house[m], code[m], t_ex, units, np.full(m.sum(), np.nan), window,
                    0.0 if s_name == "sell" else haircut, dep_unit[m], cut[m], market_ask=True, basis=usual,
                    floor_unit=floor)
        ref_unit = (ref["proceeds"] + ref["val_unsold"]) / np.where(units > 0, units, 1.0)
        if s_name == "post":
            now = _exit(book, house[m], code[m], tf, units, limit[m], window, haircut, dep_unit[m], cut[m],
                        basis=usual, floor_unit=floor)
        else:
            now = _exit(book, house[m], code[m], tf, units, np.full(m.sum(), np.nan), window, haircut, dep_unit[m],
                        cut[m], market_ask=True, basis=usual, floor_unit=floor)
        if s_name == "sell":
            now["val_unsold"] = now["unsold"] * (ref_unit - dep_unit[m])
        v_now = now["proceeds"] + now["val_unsold"]
        if s_name == "vendor":
            v_now = units * vend[m]
            bad_now = ~np.isfinite(v_now)
            now_open = np.zeros(len(units), bool)
            now_unp = bad_now
        else:
            now_open, now_unp = now["open"], now["unpriced"]
        v_ref = ref["proceeds"] + ref["val_unsold"]
        is_open = now_open | ref["open"]
        unp = now_unp | ref["unpriced"]
        good = has & ~is_open & ~unp
        pnl = v_now - v_ref
        unsold_now = now["unsold"] if s_name != "vendor" else np.zeros(len(units))
        st = np.where(~has, "nofill", np.where(unp & ~is_open, "unpriced", np.where(is_open, "open",
                      np.where(unsold_now > 0, "unsold", "filled"))))
        o["qty_filled"][m] = np.where(has, units, 0.0)
        o["px_fill"][m] = np.where(good, v_now / units, np.nan)
        o["t_exit"][m] = np.where(has, t_ex, np.nan)
        o["qty_sold"][m] = np.where(good, units if s_name == "vendor" else now["sold"], np.nan)
        o["px_exit"][m] = np.where(good, v_ref / units, np.nan)
        o["pnl"][m] = np.where(good, pnl, np.nan)
        o["ret"][m] = np.where(good, pnl / np.where(np.abs(v_ref) > 0, np.abs(v_ref), np.nan), np.nan)
        o["qty_unsold"][m] = np.where(good, unsold_now, np.nan)
        o["val_unsold"][m] = np.where(good, now["val_unsold"] if s_name != "vendor" else 0.0, np.nan)
        o["ask"][m] = np.where(has, now["ask"], np.nan)
        status[m] = st

    other = ~np.isin(side, ["buy", "sell", "post", "vendor"])
    status[other] = "unknown_side"
    res = pd.DataFrame(o, index=d.index)
    res["status"] = status
    return res


# ---------------------------------------------------------------------------------------------- calibration
def calibrate(raw_dir: str, house: int = 114) -> dict:
    """Measure the cost curve and the exit reading against the raw listing pairs (raw<house>_<day>.csv.gz and
    rawb<house>_<day>.csv.gz) in `raw_dir`. Needs the wowgold package (snapshot.aggregate, diff_snapshots). Liquid
    goods only (10+ listings, 50+ units), as the harness. Returns percentiles of the cost error (estimated / true - 1
    for the same units) by buy size, and per pair and size the units the exit reading sells in the pair's hour
    against two listing-level references: sure + chain (units taken from a listing still there, and whole listings
    gone ahead of such a fill) and sold_lo; both less the new listings at or under the ask still there at the end
    (exact, from the raw rows), clipped to the units posted."""
    import glob
    import os

    from wowgold import snapshot as S

    def read(p):
        r = pd.read_csv(p)
        r["tl"] = pd.Categorical(r["tl"], categories=list(S.TIME_LEFT_ORDER))
        return r

    pct = [0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99]
    errs: dict[str, list] = {}
    exits = []
    for pa in sorted(glob.glob(os.path.join(raw_dir, f"raw{house}_*.csv.gz"))):
        pb = pa.replace(f"raw{house}_", f"rawb{house}_")
        if not os.path.exists(pb):
            continue
        a, b = read(pa), read(pb)
        for snap in (a, b):
            ag = S.aggregate(snap)
            ag = ag[(ag["n"] >= 10) & (ag["qty"] >= 50)]
            d = snap[snap["item"].isin(ag.index)].sort_values(["item", "unit"], kind="mergesort")
            rows, truth = [], []
            for item, g in d.groupby("item", sort=False):
                u, q = g["unit"].to_numpy(), g["qty"].to_numpy()
                cum = np.cumsum(q)
                p25 = S._quantile_price(u, cum, int(cum[-1]), 0.25)
                ok = u <= max(p25 * S.PARKED_RATIO, p25 + 1)
                u, q = u[ok], q[ok]
                cum, cc = np.cumsum(q), np.cumsum(u * q)
                a_ = ag.loc[item]
                j = np.searchsorted(cc, 100_000, side="right")
                sizes = {"1": 1, "5": 5, "20": 20, "100": 100, "d5": a_["d5"], "d10": a_["d10"], "d25": a_["d25"],
                         "0.25qty": 0.25 * a_["qty"], "10g": cum[j - 1] if j > 0 else 1}
                X, Y = knots({c: np.array([a_[c]], dtype=np.float64) for c in _SHAPE})
                end = curve_end(X)[0]
                for lab, k in sizes.items():
                    k = int(min(max(1, round(float(k))), cum[-1], math.floor(end)))
                    if k < 1:
                        continue
                    i = int(np.searchsorted(cum, k, side="left"))
                    true = float((cc[i - 1] if i else 0) + u[i] * (k - (cum[i - 1] if i else 0)))
                    rows.append((lab, k, *[a_[c] for c in _SHAPE]))
                    truth.append(true)
            R = pd.DataFrame(rows, columns=["lab", "k"] + _SHAPE)
            X, Y = knots({c: R[c].to_numpy(np.float64) for c in _SHAPE})
            R["err"] = curve_cost(X, Y, R["k"].to_numpy(np.float64)) / np.array(truth) - 1
            for lab, g in R.groupby("lab"):
                errs.setdefault(lab, []).append(g["err"].to_numpy())
            errs.setdefault("all", []).append(R["err"].to_numpy())
        # the exit: he posts at the first snapshot's low and the pair's hour passes
        gap = (pd.Timestamp(b["ts"].iloc[0]) - pd.Timestamp(a["ts"].iloc[0])).total_seconds() / 3600
        A, B = S.aggregate(a), S.aggregate(b)
        res = S.diff_snapshots(a, b, gap).per_item
        items = A[(A["n"] >= 10) & (A["qty"] >= 50)].index.intersection(B.index)
        ask = A.loc[items, "min"].astype(float)
        new = b[~b["id"].isin(a["id"])].merge(ask.rename("ask"), left_on="item", right_index=True)
        ahead_x = new[new["unit"] <= new["ask"]].groupby("item")["qty"].sum().reindex(items).fillna(0).to_numpy()
        r = res.reindex(items).fillna(0)
        hb = B.loc[items].reset_index().assign(house=house, t=1, sold_lo=r["sold_lo"].to_numpy(),
                                               sold_sure=r["sold_sure"].to_numpy(), new_qty=r["new_qty"].to_numpy())
        bk = _Book(hb)
        rr = np.arange(len(hb))
        X, Y = knots(bk.shape(rr))
        ahead_e = np.minimum(curve_units(X, Y, ask.to_numpy()), hb["new_qty"].to_numpy(np.float64))
        sold = bk.sold(rr)
        gear = (hb["qty"] <= hb["n"]).to_numpy()
        for grp, m, sizes in (("commodity", ~gear, (5, 20, 100)), ("gear", gear, (1, 3))):
            for Q in sizes:
                sim = np.clip(sold - ahead_e, 0, Q)[m]
                row = {"pair": os.path.basename(pa), "gap_h": round(gap, 2), "goods": grp, "posted": Q,
                       "items": int(m.sum()), "sim_units": round(float(sim.sum()), 1)}
                for nm, ref in (("sure_chain", r["sold_sure"] + r["sold_chain"]), ("sold_lo", r["sold_lo"])):
                    rf = np.clip(ref.to_numpy() - ahead_x, 0, Q)[m]
                    row[f"ref_{nm}"] = float(rf.sum())
                    row[f"ratio_{nm}"] = round(float(sim.sum() / max(rf.sum(), 1)), 3)
                    row[f"items_over_{nm}"] = round(float(np.mean(sim > rf + 1e-9)), 3)
                    row[f"items_under_{nm}"] = round(float(np.mean(sim < rf - 1e-9)), 3)
                exits.append(row)
        exits.append({"pair": os.path.basename(pa), "ahead_units_exact": float(ahead_x.sum()),
                      "ahead_units_est": round(float(ahead_e.sum()), 1)})
    cost = {lab: dict(zip([f"p{int(p * 100)}" for p in pct], np.round(np.quantile(np.concatenate(v), pct), 4).tolist()))
            | {"mean": round(float(np.concatenate(v).mean()), 4), "n": int(sum(len(x) for x in v))}
            for lab, v in errs.items()}
    return {"cost_error": cost, "exit": exits}
