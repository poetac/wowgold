"""Forecast v2's level model: where an item's price goes in the next hours and days, with calibrated 10-90% bands.

Used by forecast.forecast_items when the owner switches `forecast.model` to "v2" (default "legacy"). The event effects,
the drift and the cost push are added on top of it exactly as in the legacy engine; this module only replaces the
legacy level (the 12-hour median, flat over every horizon) and the legacy volatility bands. Ported from the backtest
variants research/forecast/variants/level.py, bands.py and crosshouse.py (ch_offset), Dec 2, 2026; their reports give
the evidence (docs/MODEL.md, "Forecast v2").

Model, per item, in log prices, at the last snapshot (all on an hourly grid):

    A  = median mkt of the last 48 hours (or all there is)                    the level
    L  = the last mkt (carried forward up to 48 hours)                         the last price
    M  = median mkt of the last 7 days (or all there is)                       the multi-day level
    e  = L - A
    median(+k hours) = C(k) + a(k) * e
    a(k) = exp(-k / tau[bucket, sign(e)])  up to the longest lag fitted (maxlag), then a(maxlag) * exp(-(k-maxlag)/24h)
    C(k) = A + w(k) * (M - A),  w = 0 up to 2 days, rising to 0.5 at 3 days and beyond (the drift study: a multi-day
           median beats the last price and the drift at 3-14 days; a log-halfway blend was best at 7-14 days)

`bucket` is the share of the last 24 hours in which the item sold anything (0 | up to 15% | 15-40% | over 40%), and
spikes (e > 0) and dips (e < 0) get their own tau: spikes fade within a day, dips on thin items stay. The taus are
fitted at every run from the house's own past: every hour with 12+ hours of history before it (the last week of such
hours) is a pseudo-origin, paired with what the price did 1..48 hours later (the median of the three hourly values
around the target, once those hours have passed). tau is chosen on a fixed grid by least absolute error, each cell
shrunk toward the pooled-over-buckets loss at the weight of 200 pairs. With no pairs at all (under a day of history)
the prior is the last price up to 12 hours and the 48-hour median beyond.

Bands: the 10th and 90th percentiles of the same model's own residuals on those pseudo-origins (target minus the
model's median), per horizon x liquidity bucket (sales a day over the last 24 hours: <1 or unknown | 1-10 | 10-50 |
50+) x own-volatility tier (robust sd of the item's hour-to-hour log changes over 24 hours: <0.05 | 0.05-0.15 |
0.15+), each cell shrunk toward the horizon's pooled quantiles by n_items / (n_items + 30). Horizons are fitted at
fixed lags (BAND_LAGS_H) where pairs exist; between two fitted lags the quantiles are interpolated in log time, beyond
the longest one they grow as (k / k_max)^beta with beta fitted on the fitted lags (clipped to 0..0.5). With no fitted
lag at all there is no band here and forecast_items keeps the legacy formula for it. With `band_growth: tail` beta
is fitted only on the lags from half the longest one on, capped at 0.25 (the cap itself when only one such lag
exists); below the first fitted lag the legacy beta still applies.

Cross-house offset (optional, `others`): g = the item's 24-hour median minus the median over the other houses of
theirs (two other houses at least), minus the item's usual g (its mean over the history up to 24 hours ago, from 12
values on; until then there is no term: with the raw gap in its place the term hurt at 12 h-1 d in the backtest),
clipped to +-1 and split into its dear (g > 0) and cheap (g < 0) parts. Its coefficients are fitted by least absolute deviations on the
level model's residuals at lags 6/12/24/48 hours (interpolated between, held beyond); the term is added to the median
and the band residuals include it. With the other houses' daily rows only (their market day's average, known at the
day's close), the gap is up to a day old: the coarse version of what the backtest measured on hourly rows.

Event-adjusted (`effect`, forecast_items passes it): the level model runs on log prices minus each row's event effect
(the calendar and priors' item_effect at that hour), and forecast_items adds the effect at the target back. Without
it a run-up already in the price looks like a spike above the 48-hour median (faded) and its days are under-weighted
in the 7-day median (blended away from day 2): the red team of Dec 2, 2026 measured v2 at 1.10 x the last price at a
raid's peak where the truth was 1.22 and legacy 1.16. The cross-house gap stays on raw prices (every house has the
same calendar, so the effect cancels in the gap).

Switches (`opts`, settings forecast.v2; DEFAULT_OPTS is the model above, docs/MODEL.md "Forecast v2.1"):
`liquidity` sold_sure | mix buckets on the certain-sale count; `band_growth` tail grows the band past the longest
fitted lag like the lags from half of it, at most t^0.25; `short_shrink` on blends the median toward the last price up
to 12 hours as far as the house's own past pairs say (by the median miss).

Everything is computed from rows at or before the last snapshot: nothing after it is read.
"""

from __future__ import annotations

import math
import time
import warnings
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

ANCHOR_H = 48            # A: median of the last this many hours
LONG_H = 168             # M: median of the last this many hours (the multi-day level)
LONG_W = 0.5             # weight of M in the level at 3 days and beyond
LONG_FROM_D, LONG_FULL_D = 2.0, 3.0    # the blend toward M starts at 2 days and is full at 3
MIN_HIST_H = 12          # a pseudo-origin needs this much history
MAX_LAG_H = 48           # the point fit's longest lag
FIT_ORIGINS_H = 168      # pseudo-origins of the point fit: the last week of them (speed; recent behaviour)
PRIOR_LAST_H = 12.0      # no pairs at all: the last price up to this horizon, the level beyond
TAU0_H = 24.0            # generic decay of the gap beyond the longest fitted lag
SHRINK_N = 200.0         # pooled loss added at the weight of this many pairs
MIN_PAIRS_LAG = 200      # a lag counts toward maxlag once it has this many pairs
RATE_EDGES = np.array([0.0, 0.15, 0.40])           # share of hours with a sale: 0 | (0, .15] | (.15, .4] | > .4
NB = 4
TAUS = np.array([2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 72, 96, 144, 1e9], float)

BAND_LAGS_H = (1, 3, 6, 9, 12, 18, 24, 30, 36, 42, 48, 60, 72, 96, 120, 168, 240, 336)
BAND_ORIGINS_H = 168     # residuals from the last week of pseudo-origins whose target has passed
BAND_MIN_PAIRS = 200
BAND_K = 30.0            # shrinkage of a cell toward the pooled quantiles, in items
LIQ_EDGES = np.array([1.0, 10.0, 50.0])            # sales a day: <1 (or unknown) | 1-10 | 10-50 | 50+
VOL_EDGES = np.array([0.05, 0.15])                 # robust sd of hourly log changes: <.05 | .05-.15 | .15+
NLB, NVB = 4, 3
Q_LO, Q_HI = 0.1, 0.9
BAND_FLOOR = 0.5         # a cell's side is at least this share of the horizon's pooled quantile (flat items)

XH_LAGS_H = (6, 12, 24, 48)
XH_MIN_PAIRS = 200
XH_MAX_FIT = 80_000
XH_OFFSET_MIN = 12       # the usual gap needs this many hourly values
XH_FFILL_H = 3           # an hourly price of another house is carried forward this long
XH_REQUIRE_OFFSET = True    # no gap term until the item's usual gap is known (False: the raw gap meanwhile, as ch_offset)

# v2.1 switches (settings forecast.v2.*; the defaults are v2 as switched on Dec 2, 2026, output unchanged)
DEFAULT_OPTS = {"liquidity": "sold_lo", "band_growth": "legacy", "short_shrink": "off"}
OPT_VALUES = {"liquidity": ("sold_lo", "sold_sure", "mix"), "band_growth": ("legacy", "tail"),
              "short_shrink": ("off", "on")}
SURE_MIN_H = 12          # liquidity sold_sure/mix: the certain-sale count is used where 12 of the last 24 hours have it
SHRINK_LAGS_H = (1, 2, 3, 4, 6, 9, 12)   # short_shrink: the lags its blend toward the last price is fitted at
SHRINK_END_H = 24.0      # ... and the blend falls linearly from the last fitted lag to nothing here
SHRINK_GRID = np.linspace(0.0, 1.0, 11)
TAIL_FROM = 0.5          # band_growth tail: beta from the fitted lags at or beyond this share of the longest one ...
TAIL_BETA_MAX = 0.25     # ... at most this (legacy: 0.5, a random walk's square root)


def options(opts: dict | None) -> dict:
    """The v2 switches with their defaults filled in; an unknown key or value raises."""
    out = dict(DEFAULT_OPTS)
    for k, v in (opts or {}).items():
        if isinstance(v, bool):
            v = "on" if v else "off"                     # YAML reads a bare on/off as true/false
        if k not in OPT_VALUES:
            raise ValueError(f"forecast.v2: unknown switch {k!r} (known: {sorted(OPT_VALUES)})")
        if v not in OPT_VALUES[k]:
            raise ValueError(f"forecast.v2.{k} must be one of {OPT_VALUES[k]}, not {v!r}")
        out[k] = v
    return out


def _nanquiet(fn):
    def wrap(*a, **k):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            return fn(*a, **k)
    wrap.__doc__, wrap.__name__ = fn.__doc__, fn.__name__
    return wrap


def _rsum(x: np.ndarray, w: int) -> np.ndarray:
    """Trailing sum over `w` rows (fewer at the start); x has no NaN."""
    c = np.cumsum(np.vstack([np.zeros((1, x.shape[1])), x]), axis=0)
    i = np.arange(1, len(x) + 1)
    return c[i] - c[np.maximum(i - w, 0)]


def _roll(x: np.ndarray, w: int, how: str = "median", min_periods: int = 1, q: float | None = None) -> np.ndarray:
    r = pd.DataFrame(x).rolling(w, min_periods=min_periods)
    if how == "quantile":
        return r.quantile(q).to_numpy()
    return getattr(r, how)().to_numpy()


def _grid_matrix(df: pd.DataFrame, col: str, grid: pd.DatetimeIndex, items: pd.Index,
                 positive: bool = False) -> np.ndarray:
    """hour x item matrix of `col` on `grid` (snapshot times floored to the hour; the latest row of an hour wins;
    rows before the grid's first hour land on it, rows after its last hour are dropped)."""
    out = np.full((len(grid), len(items)), np.nan)
    if df is None or df.empty or col not in df:
        return out
    d = df[["ts", "item", col]].dropna(subset=["ts"])
    t = d["ts"].dt.floor("h")
    ri = grid.searchsorted(t, side="right") - 1
    ci = items.get_indexer(d["item"].astype("int64"))
    v = pd.to_numeric(d[col], errors="coerce").to_numpy(float)
    ok = (ci >= 0) & (t <= grid[-1]).to_numpy() & np.isfinite(v)
    if positive:
        ok &= v > 0
    ri, ci, v = np.maximum(ri[ok], 0), ci[ok], v[ok]
    ts = d["ts"].to_numpy(dtype="datetime64[ns]")[ok]
    order = np.argsort(ts, kind="stable")
    ri, ci, v = ri[order], ci[order], v[order]
    key = ri.astype(np.int64) * len(items) + ci
    _, last = np.unique(key[::-1], return_index=True)          # the latest row per (hour, item)
    keep = len(key) - 1 - last
    out[ri[keep], ci[keep]] = v[keep]
    return out


@dataclass
class LevelModel:
    """The fitted model at the last snapshot. Arrays are per item, aligned with `items`."""
    items: pd.Index
    last_ts: pd.Timestamp
    A: np.ndarray
    L: np.ndarray
    M: np.ndarray
    bucket: np.ndarray
    lb: np.ndarray
    vb: np.ndarray
    taus: np.ndarray                    # NB x 2 (column 0: spikes, 1: dips)
    maxlag: int = 0
    pairs: int = 0
    bands: dict = field(default_factory=dict)     # {lag_h: (q10[NLB, NVB], q90[NLB, NVB])}
    beta: float = 0.5
    beta_short: float | None = None              # band_growth tail: the legacy beta, used below the first fitted lag
    xgap: np.ndarray | None = None                # the clipped offset gap at the last snapshot (with `others`)
    xcoef: dict = field(default_factory=dict)     # {lag_h: (c_dear, c_cheap)}
    band_pool: dict = field(default_factory=dict)  # {lag_h: (pooled q10, pooled q90)}: the floor of a cell's width
    adjusted: bool = False                         # fitted on event-adjusted prices (median_log excludes the effect)
    last_raw: np.ndarray | None = None             # the last price as it was (L is net of the event effect when adjusted)
    shrink: dict = field(default_factory=dict)     # short_shrink: {lag_h: s} (the share of the way to the last price)
    opts: dict = field(default_factory=lambda: dict(DEFAULT_OPTS))
    info: dict = field(default_factory=dict)

    def ok(self) -> np.ndarray:
        """Items the model can forecast (a level and a last price)."""
        return np.isfinite(self.A) & np.isfinite(self.L)

    def median_log(self, k_h: float) -> np.ndarray:
        """log median at k_h hours after the last snapshot, per item (NaN where the model has no level)."""
        return _predict(self, float(k_h), self.A, self.L, self.M, self.bucket, self.xgap)

    def band(self, k_h: float) -> tuple[np.ndarray, np.ndarray] | None:
        """(log q10, log q90) of the residual at k_h hours per item, with the median inside the band (q10 <= 0 <= q90);
        None while no lag has enough residual pairs. A side is never narrower than BAND_FLOOR x the horizon's pooled
        quantile: a cell of flat-priced items (all residuals 0) would otherwise give a zero-width band."""
        q = _band_at(self, float(k_h))
        if q is None:
            return None
        lo, hi = q
        lo, hi = np.minimum(lo[self.lb, self.vb], 0.0), np.maximum(hi[self.lb, self.vb], 0.0)
        pool = _band_at(self, float(k_h), pooled=True)
        if pool is not None:
            lo = np.minimum(lo, BAND_FLOOR * min(float(pool[0]), 0.0))
            hi = np.maximum(hi, BAND_FLOOR * max(float(pool[1]), 0.0))
        return lo, hi


def _coef(m: LevelModel | dict, k: float, tau: np.ndarray) -> np.ndarray:
    maxlag = m.maxlag if isinstance(m, LevelModel) else m["maxlag"]
    if maxlag <= 0:
        return np.full(tau.shape, 1.0 if k <= PRIOR_LAST_H else 0.0)
    kk = min(k, float(maxlag))
    return np.exp(-kk / tau) * math.exp(-(k - kk) / TAU0_H)


def _xterm(xcoef: dict, k: float, g: np.ndarray | None):
    """The cross-house term at k hours: c(k) . (g+, g-), coefficients interpolated between the fitted lags."""
    if g is None or not xcoef:
        return 0.0
    lags = sorted(xcoef)
    if k <= lags[0]:
        cp, cm = (c * k / lags[0] for c in xcoef[lags[0]])
    elif k >= lags[-1]:
        cp, cm = xcoef[lags[-1]]
    else:
        hi = next(lg for lg in lags if lg >= k)
        lo = max(lg for lg in lags if lg <= k)
        f = 0.0 if hi == lo else (k - lo) / (hi - lo)
        cp = xcoef[lo][0] + f * (xcoef[hi][0] - xcoef[lo][0])
        cm = xcoef[lo][1] + f * (xcoef[hi][1] - xcoef[lo][1])
    gg = np.nan_to_num(g, nan=0.0)
    return cp * np.maximum(gg, 0.0) + cm * np.minimum(gg, 0.0)


def _predict(m: LevelModel, k: float, A, L, M, B, g=None, xcoef: dict | None = None) -> np.ndarray:
    e = L - A
    tau = m.taus[B, (e < 0).astype(int)]
    a = _coef(m, k, tau)
    w = LONG_W * min(max((k / 24.0 - LONG_FROM_D) / (LONG_FULL_D - LONG_FROM_D), 0.0), 1.0)
    C = A + w * np.where(np.isfinite(M), M - A, 0.0) if w > 0 else A
    out = C + np.where(np.isfinite(e), a * e, 0.0)
    sh = _shrink_at(m.shrink, k) if m.shrink else 0.0
    if sh > 0:
        out = out + np.where(np.isfinite(e), sh * (L - out), 0.0)
    return out + _xterm(m.xcoef if xcoef is None else xcoef, k, g)


def _shrink_at(shrink: dict, k: float) -> float:
    """short_shrink: the share of the way from the model's median to the last price at k hours (the first fitted lag's
    value below it, interpolated between the fitted lags, falling linearly to 0 at SHRINK_END_H beyond the last)."""
    lags = sorted(shrink)
    if k <= lags[0]:
        return shrink[lags[0]]
    if k >= SHRINK_END_H:
        return 0.0
    if k >= lags[-1]:
        return shrink[lags[-1]] * (SHRINK_END_H - k) / (SHRINK_END_H - lags[-1])
    hi = next(lg for lg in lags if lg >= k)
    lo = max(lg for lg in lags if lg <= k)
    f = 0.0 if hi == lo else (k - lo) / (hi - lo)
    return shrink[lo] + f * (shrink[hi] - shrink[lo])


# ------------------------------------------------------------------------------------------------ fit
@_nanquiet
def _states(hourly: pd.DataFrame, others: dict | None, effect=None, liquidity: str = "sold_lo"):
    ts = hourly["ts"]
    last_ts = ts.max()
    grid = pd.date_range(ts.min().floor("h"), last_ts.floor("h"), freq="h")
    items = pd.Index(np.sort(hourly["item"].astype("int64").unique()))
    x_raw = np.log(_grid_matrix(hourly, "mkt", grid, items, positive=True))
    eff = effect(grid, items) if effect is not None else None
    x = x_raw - np.nan_to_num(np.asarray(eff, float)) if eff is not None else x_raw
    sold = _grid_matrix(hourly[hourly["sold_lo"] >= 0], "sold_lo", grid, items) if "sold_lo" in hourly else \
        np.full(x.shape, np.nan)
    gaph = _grid_matrix(hourly[hourly["sold_lo"] >= 0], "gap_h", grid, items) if {"sold_lo", "gap_h"} <= set(hourly) \
        else np.full(x.shape, np.nan)
    A = _roll(x, ANCHOR_H)
    M = _roll(x, LONG_H)
    L = pd.DataFrame(x).ffill(limit=ANCHOR_H - 1).to_numpy()
    B, lb = _liquidity(sold, gaph)
    if liquidity != "sold_lo" and {"sold_lo", "sold_sure"} <= set(hourly):
        # the certain-sale count (units taken from listings still there): hourly sold_lo is mostly cancel-and-repost
        # churn on busy items. Where it is missing (rows before Nov 29, 2026) the sold_lo buckets stand.
        ok = hourly[(hourly["sold_lo"] >= 0) & (pd.to_numeric(hourly["sold_sure"], errors="coerce") >= 0)]
        sure = _grid_matrix(ok, "sold_sure", grid, items)
        if liquidity == "mix":
            sure = np.sqrt(np.maximum(sure, 0.0) * np.maximum(_grid_matrix(ok, "sold_lo", grid, items), 0.0))
        Bs, lbs = _liquidity(sure, gaph)
        have = _rsum(np.isfinite(sure).astype(float), 24) >= SURE_MIN_H
        B, lb = np.where(have, Bs, B), np.where(have, lbs, lb)
    d = np.vstack([np.full((1, x.shape[1]), np.nan), np.diff(x, axis=0)])
    vol = (_roll(d, 24, "quantile", 6, 0.75) - _roll(d, 24, "quantile", 6, 0.25)) / 1.349
    vb = np.searchsorted(VOL_EDGES, np.nan_to_num(vol, nan=-1.0), side="right")
    pad = np.vstack([np.full((1, x.shape[1]), np.nan), x, np.full((1, x.shape[1]), np.nan)])
    y = np.nanmedian(np.stack([pad[:-2], pad[1:-1], pad[2:]]), axis=0)     # the target: median of hours t-1, t, t+1
    G = _cross_gap(x_raw, grid, items, last_ts, others) if others else None
    Lr = L if eff is None else pd.DataFrame(x_raw[-ANCHOR_H:]).ffill(limit=ANCHOR_H - 1).to_numpy()[-1]
    return dict(grid=grid, items=items, last_ts=last_ts, x=x, A=A, M=M, L=L, B=B, lb=lb, vb=vb, y=y, G=G, Lraw=Lr)


def _liquidity(sold: np.ndarray, gaph: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(rate bucket B, sales-a-day bucket lb) per hour x item from an hourly sales count (NaN: not observed)."""
    obs = np.isfinite(sold)
    cnt = _rsum(obs.astype(float), 24)
    rate = np.where(cnt > 0, _rsum(((sold > 0) & obs).astype(float), 24) / np.maximum(cnt, 1), 0.0)
    B = np.searchsorted(RATE_EDGES, rate, side="left").clip(0, NB - 1)
    hrs = np.where(obs, np.where(gaph > 0, gaph, 1.0), 0.0)
    cov = _rsum(hrs, 24)
    per_day = np.where(cov >= 3, _rsum(np.where(obs, sold, 0.0), 24) / np.where(cov > 0, cov, 1) * 24, np.nan)
    lb = np.searchsorted(LIQ_EDGES, np.nan_to_num(per_day, nan=-1.0), side="right")
    return B, lb


@_nanquiet
def _cross_gap(x, grid, items, last_ts, others: dict) -> np.ndarray | None:
    """The offset gap (hour x item), clipped to +-1: own 24 h median minus the other houses' median of theirs, minus
    the item's usual gap up to 24 hours before. `others`: {house: rows (ts, item, mkt)} or {house: (rows, ffill_h)}."""
    meds = []
    for v in others.values():
        df, ff = v if isinstance(v, tuple) else (v, XH_FFILL_H)
        if df is None or df.empty:
            continue
        df = df[df["ts"] <= last_ts]                       # never a price from after the last snapshot
        o = np.log(_grid_matrix(df, "mkt", grid, items, positive=True))
        o = pd.DataFrame(o).ffill(limit=int(ff)).to_numpy() if ff else o
        meds.append(_roll(o, 24))
    if len(meds) < 2:
        return None
    st = np.stack(meds)
    ref = np.nanmedian(st, axis=0)
    ref[np.isfinite(st).sum(axis=0) < 2] = np.nan
    g = _roll(x, 24) - ref
    usual = pd.DataFrame(g).expanding(min_periods=XH_OFFSET_MIN).mean().shift(24).to_numpy()
    g = g - usual if XH_REQUIRE_OFFSET else g - np.nan_to_num(usual)
    return np.clip(g, -1.0, 1.0)


def _fit_taus(S: dict) -> tuple[np.ndarray, int, int]:
    """taus (NB x 2), maxlag, number of pairs: least absolute error on a grid, per (bucket, sign), shrunk to pooled."""
    L, A, B, y = S["L"], S["A"], S["B"], S["y"]
    n = len(A)
    now_i = n - 1
    loss = np.zeros((NB * 2, len(TAUS)))
    cnt = np.zeros(NB * 2)
    maxlag, pairs = 0, 0
    E = L - A
    for j in range(1, MAX_LAG_H + 1):
        s_hi = now_i - j - 1                       # the target window (s+j +- 1 h) has passed
        if s_hi < MIN_HIST_H - 1:
            break
        s_lo = max(MIN_HIST_H - 1, s_hi - FIT_ORIGINS_H + 1)
        e = E[s_lo:s_hi + 1]
        r = y[s_lo + j:s_hi + 1 + j] - A[s_lo:s_hi + 1]
        ok = np.isfinite(e) & np.isfinite(r)
        if ok.sum() >= MIN_PAIRS_LAG:
            maxlag = j
        nz = ok & (e != 0)
        e, r = e[nz], r[nz]
        cell = B[s_lo:s_hi + 1][nz] * 2 + (e < 0)
        pairs += len(e)
        cnt += np.bincount(cell, minlength=NB * 2)
        for k, tau in enumerate(TAUS):
            loss[:, k] += np.bincount(cell, weights=np.abs(r - math.exp(-j / tau) * e), minlength=NB * 2)
    taus = np.full((NB, 2), TAU0_H)
    if maxlag == 0:
        return taus, 0, pairs
    for col in (0, 1):
        rows = np.arange(col, NB * 2, 2)
        pool, npool = loss[rows].sum(0), cnt[rows].sum()
        if npool == 0:
            continue
        pool_tau = float(TAUS[np.argmin(pool)])
        for b, row in enumerate(rows):
            taus[b, col] = pool_tau if cnt[row] == 0 else float(TAUS[np.argmin(loss[row] + SHRINK_N * pool / npool)])
    return taus, maxlag, pairs


@_nanquiet
def _fit_shrink(S: dict, m: LevelModel) -> dict:
    """short_shrink: per short lag, the share s of the way from the model's median to the last price that minimises
    the MEDIAN absolute error on the house's own pseudo-origins (a grid 0..1; 0 where the model was the better
    forecast). The median, as the live scorecard's miss: on thin houses many prices do not move in 6 hours and the
    last price hits them exactly; minimising the summed error (as the tau fit does) left s near 0 and changed nothing."""
    out = {}
    n = len(S["A"])
    for j in SHRINK_LAGS_H:
        if j > m.maxlag:
            break
        w = _window(n, j, FIT_ORIGINS_H)
        if w is None:
            break
        lo, hi = w
        sl = slice(lo, hi + 1)
        p = _predict(m, float(j), S["A"][sl], S["L"][sl], S["M"][sl], S["B"][sl], None, {})
        y = S["y"][lo + j:hi + 1 + j]
        d = S["L"][sl] - p
        ok = np.isfinite(y) & np.isfinite(p) & np.isfinite(d)
        if ok.sum() < MIN_PAIRS_LAG:
            break
        r, d = (y - p)[ok], d[ok]
        loss = [float(np.median(np.abs(r - sv * d))) for sv in SHRINK_GRID]
        out[j] = float(SHRINK_GRID[int(np.argmin(loss))])
    return out


def _lad(X: np.ndarray, y: np.ndarray, it: int = 40) -> np.ndarray:
    """Least absolute deviations by iteratively reweighted least squares."""
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    for _ in range(it):
        sw = np.sqrt(1.0 / np.maximum(np.abs(y - X @ b), 1e-3))
        b = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)[0]
    return b


def _window(n: int, j: int, span: int) -> tuple[int, int] | None:
    s_hi = n - 1 - j - 1
    if s_hi < MIN_HIST_H - 1:
        return None
    return max(MIN_HIST_H - 1, s_hi - span + 1), s_hi


def _fit_cross(S: dict, m: LevelModel) -> dict:
    G = S["G"]
    out = {}
    n = len(S["A"])
    for j in XH_LAGS_H:
        w = _window(n, j, BAND_ORIGINS_H)
        if w is None:
            break
        lo, hi = w
        sl = slice(lo, hi + 1)
        res = S["y"][lo + j:hi + 1 + j] - _predict(m, float(j), S["A"][sl], S["L"][sl], S["M"][sl], S["B"][sl],
                                                   None, {})
        g = G[sl]
        ok = np.isfinite(res) & np.isfinite(g)
        if ok.sum() < XH_MIN_PAIRS:
            continue
        r, gg = res[ok], g[ok]
        if len(r) > XH_MAX_FIT:
            k = np.random.default_rng(0).choice(len(r), XH_MAX_FIT, replace=False)
            r, gg = r[k], gg[k]
        X = np.stack([np.maximum(gg, 0.0), np.minimum(gg, 0.0)], axis=1)
        c = _lad(X, r)
        out[j] = (float(c[0]), float(c[1]))
    return out


@_nanquiet
def _fit_bands(S: dict, m: LevelModel) -> tuple[dict, float]:
    n = len(S["A"])
    out = {}
    for j in BAND_LAGS_H:
        w = _window(n, j, BAND_ORIGINS_H)
        if w is None:
            break
        lo, hi = w
        sl = slice(lo, hi + 1)
        res = S["y"][lo + j:hi + 1 + j] - _predict(m, float(j), S["A"][sl], S["L"][sl], S["M"][sl], S["B"][sl],
                                                   None if S["G"] is None else S["G"][sl])
        ok = np.isfinite(res)
        if ok.sum() < BAND_MIN_PAIRS:
            continue
        r = res[ok]
        pq = (float(np.quantile(r, Q_LO)), float(np.quantile(r, Q_HI)))
        q10 = np.full((NLB, NVB), pq[0])
        q90 = np.full((NLB, NVB), pq[1])
        lbs, vbs = S["lb"][sl], S["vb"][sl]
        for b in range(NLB):
            for v in range(NVB):
                c = ok & (lbs == b) & (vbs == v)
                if not c.any():
                    continue
                n_items = int(c.any(axis=0).sum())
                rr = res[c]
                wt = n_items / (n_items + BAND_K)
                q10[b, v] = wt * float(np.quantile(rr, Q_LO)) + (1 - wt) * pq[0]
                q90[b, v] = wt * float(np.quantile(rr, Q_HI)) + (1 - wt) * pq[1]
        out[j] = (q10, q90, pq)
    m.band_pool = {k: v[2] for k, v in out.items()}
    beta_max = 0.5
    lags = sorted(out)
    tail = m.opts.get("band_growth") == "tail" and bool(lags)
    m.beta_short = _band_beta(out, lags, beta_max) if tail else None
    if tail:
        # beyond the longest fitted lag the band grows like the fitted lags near it, not like the 1-6 hour ones (it
        # grows fastest early), and at most as t^0.25: mean-reverting prices spread slower than a random walk. A slope
        # over every lag, capped at 0.5, carried the early growth into +2 d and over-covered (.89 for .80); once
        # 24-48 h misses exist, their own slope is 0.2-0.3 (docs/MODEL.md, "Forecast v2.1")
        # With a single lag at or past half the longest (e.g. fitted lags 1-6 h and 24 h) there is no slope to fit
        # and beta is the cap, 0.25. Below the first fitted lag (sub-hour horizons only) the band keeps the legacy
        # beta (`beta_short`): the tail's slope describes long lags, not the first minutes.
        lags = [k for k in lags if k >= TAIL_FROM * lags[-1]]
        beta_max = TAIL_BETA_MAX
    return {k: (v[0], v[1]) for k, v in out.items()}, _band_beta(out, lags, beta_max)


def _band_beta(out: dict, lags: list, beta_max: float) -> float:
    """The slope of log pooled band width on log lag over `lags`, clipped to 0..beta_max; beta_max itself with fewer
    than two lags or a non-positive width."""
    beta = beta_max
    if len(lags) >= 2:
        widths = [out[k][2][1] - out[k][2][0] for k in lags]
        if all(wd > 0 for wd in widths):
            beta = float(np.clip(np.polyfit(np.log(lags), np.log(widths), 1)[0], 0.0, beta_max))
    return beta


def _band_at(m: LevelModel, k: float, pooled: bool = False):
    bands = m.band_pool if pooled else m.bands
    if not bands:
        return None
    lags = sorted(bands)
    k = max(k, 0.25)
    if k in bands:
        return bands[k]
    if k > lags[-1]:
        s = (k / lags[-1]) ** m.beta
        return bands[lags[-1]][0] * s, bands[lags[-1]][1] * s
    if k < lags[0]:
        s = (k / lags[0]) ** (m.beta if m.beta_short is None else m.beta_short)
        return bands[lags[0]][0] * s, bands[lags[0]][1] * s
    hi = next(lg for lg in lags if lg >= k)
    lo = max(lg for lg in lags if lg <= k)
    f = (math.log(k) - math.log(lo)) / (math.log(hi) - math.log(lo))
    return tuple((1 - f) * a + f * b for a, b in zip(bands[lo], bands[hi]))


def fit(hourly: pd.DataFrame, others: dict | None = None, effect=None, opts: dict | None = None) -> LevelModel | None:
    """Fit the level model on an hourly frame (ts tz-aware, item, mkt; sold_lo and gap_h when there). `others`: the
    other houses' rows for the cross-house offset ({house: DataFrame ts, item, mkt} or {house: (DataFrame, ffill_h)}).
    `effect`: callable (hour grid, items) -> hour x item array of the log event effect at each hour (NaN or 0: none);
    the model is then fitted on the adjusted prices and `median_log` leaves the effect out (`adjusted`).
    `opts`: the v2 switches (DEFAULT_OPTS; settings forecast.v2). None when there is no hourly price at all."""
    opts = options(opts)
    t0 = time.time()
    if hourly is None or hourly.empty or "mkt" not in hourly or not (hourly["mkt"] > 0).any():
        return None
    S = _states(hourly, others, effect, opts["liquidity"])
    now = len(S["A"]) - 1
    taus, maxlag, pairs = _fit_taus(S)
    m = LevelModel(items=S["items"], last_ts=pd.Timestamp(S["last_ts"]), A=S["A"][now], L=S["L"][now], M=S["M"][now],
                   bucket=S["B"][now], lb=S["lb"][now], vb=S["vb"][now], taus=taus, maxlag=maxlag, pairs=pairs,
                   adjusted=effect is not None, last_raw=S["L"][now] if effect is None else S["Lraw"], opts=opts)
    if opts["short_shrink"] == "on":
        m.shrink = _fit_shrink(S, m)
    if S["G"] is not None:
        m.xcoef = _fit_cross(S, m)
        m.xgap = S["G"][now] if m.xcoef else None
    m.bands, m.beta = _fit_bands(S, m)
    m.info = {"hours": len(S["A"]), "items": len(m.items), "maxlag": maxlag, "pairs": pairs,
              "band_lags": sorted(m.bands), "beta": round(m.beta, 3), "cross_house": sorted(m.xcoef),
              "event_adjusted": bool(m.adjusted),
              **({"opts": {k: v for k, v in opts.items() if v != DEFAULT_OPTS[k]}} if opts != DEFAULT_OPTS else {}),
              **({"shrink": m.shrink} if m.shrink else {}),
              "seconds": round(time.time() - t0, 2)}
    return m


def others_from_daily(daily: pd.DataFrame, boundary_hour: int = 10) -> pd.DataFrame:
    """Daily rows (day, item, mkt_avg) as rows (ts, item, mkt) dated at the close of their market day, the first time
    the whole day's average is known; pass them with a ffill of 36 hours."""
    if daily is None or daily.empty or "mkt_avg" not in daily:
        return pd.DataFrame(columns=["ts", "item", "mkt"])
    d = daily[["day", "item", "mkt_avg"]].dropna()
    ts = pd.to_datetime(d["day"].astype(str), utc=True) + pd.Timedelta(days=1, hours=boundary_hour)
    return pd.DataFrame({"ts": ts.reset_index(drop=True), "item": d["item"].astype("int64").to_numpy(),
                         "mkt": pd.to_numeric(d["mkt_avg"], errors="coerce").to_numpy(float)})
