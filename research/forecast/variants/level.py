"""level: a better point forecast (the median) from a fitted, horizon-dependent pull of the last price toward a level.

The model (per item, at the origin `now`, log prices):

    A   = median of the item's hourly mkt over the last min(48 h, the history there is)      (the level)
    L   = the last snapshot's mkt (forward-filled up to 48 h)                                 (the last price)
    e   = L - A                                                                               (the gap)
    median(+k hours) = A + a(k; bucket, sign(e)) * e,      a(k) = exp(-k / tau[bucket, sign])

so at short horizons the forecast is close to the last price and at long ones it relaxes to the level, at a speed
fitted separately for spikes (e > 0: a reseller's high listing, which fades) and dips (e < 0: low stays low), and for
four liquidity buckets: the share of the last 24 hours in which the item sold anything (sold_lo > 0): 0, up to 15 %,
15-40 %, over 40 %.

Fitting (strictly causal, per house): every past hour s with >= 12 h of history before it is a pseudo-origin; for
each lag j (1..48 h) whose target window (s+j +- 1 h, the backtest's target) ends by `now`, the pair (e_s, y_{s+j} -
A_s) is a training pair. tau is chosen per (bucket, sign) on a fixed grid by least absolute error (the scorecard
measures absolute misses), with the pooled-over-buckets loss added at the weight of 200 pairs (a ridge-like shrink
for thin cells; empty cells take the pooled tau, and tau = 24 h with no pairs at all). Beyond the longest lag that
has pairs (`maxlag`, e.g. 12 h on the first backtest origin) the model does not extrapolate the fitted curve: it
continues from a(maxlag) at a generic one-day decay, a(k) = a(maxlag) * exp(-(k - maxlag) / 24 h). With 24 h of
history this makes +1d close to the level (the brief's "med24 at >= 1 d") and +6 h close to the last price.

Optional cross-house term (`xhouse=True`, the variant `forecast_x`): X = the median over the OTHER development houses
of their own level A (each from their snapshots up to `now` only), G = X - A, and the median gets + g(k) * G with
g(k) = 1 - exp(-k / tau_g), one tau_g per house fitted the same way on the residuals of the pairs above (a gap to the
other houses closes slowly; research/AGENDA.md H7). Needs the archives of the other houses (LEVEL_ARCHIVES, default
/tmp/arch; LEVEL_DATA for the data branch's later hours).

Bands: the naive empirical band (wowgold.backtest.naive_bands: the 10th/90th percentile of the house's pooled log
change over the same lag), centred on this median. `make(bands="engine")` takes the engine's p10/p90 ratios instead.
Another agent works on bands; this variant is about the point.

Use: --variant research/forecast/variants/level.py:forecast=level
     --variant research/forecast/variants/level.py:forecast_x=level_x

Tried (dev houses 111 113 116 117 120 only; numbers in the scratchpad report level.md):
 1. in-sample LAD exploration of a(k) by bucket and sign, anchors M24 / M48 / + M12 term (structure only)
 2. causal simulation on hourly origins: direct per-horizon LAD (fallback last / level) | exp decay | exp + floor
 3. beyond maxlag: extrapolate the curve | continue at a 24 h decay (chosen) | at 48 h
 4. house-wide market factor (sd 0.3-2 % of the residual: nothing to gain), item-family factor (class/subclass of
    static/items.jsonl: not persistent, hurt), order-book flow (qty change, new_qty, turnover, min gap: <= 1.3 % in
    sample, not kept)
 5. backtest (tracked, and liquid --min-sold 3): level (kept), level_x (cross-house term: small gain at 1-2 d, kept
    as an option), level_l3 (L = median of the last 3 h: worse), level_b5 (a fifth bucket > 80 %: no change),
    level_direct (a(k) fitted at exactly lag k where it has pairs: no significant change).
Known weakness: at +6 h on very liquid items the median miss is worse than the last price (MAE and CRPS are better).
"""

from __future__ import annotations

import math
import os
import warnings

import numpy as np
import pandas as pd

ANCHOR_H = 48           # the level: median of the last this many hours (or all there is)
MIN_HIST_H = 12         # pseudo-origins need this much history
MAX_LAG_H = 48
TAU0_H = 24.0           # generic decay beyond the longest fitted lag
SHRINK_N = 200.0        # pooled loss added at the weight of this many pairs
MIN_PAIRS_LAG = 200     # a lag counts toward maxlag once it has this many pairs
RATE_EDGES = np.array([0.0, 0.15, 0.40])   # sales-hour share: 0 | (0, .15] | (.15, .4] | > .4
TAUS = np.array([2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 72, 96, 144, 1e9], float)
TAUS_G = np.array([12, 24, 48, 72, 96, 144, 200, 300, 500, 1000, 1e9], float)
NB = 5                  # bucket slots (RATE_EDGES uses 4; the 5-bucket try adds an edge at 0.8)
XHOUSES = (111, 113, 116, 117, 120)      # the development houses (never the holdout 114 / 124)


def _quiet(fn):
    def wrap(*a, **k):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            return fn(*a, **k)
    return wrap


def _wide(hist: pd.DataFrame, col: str, index=None, columns=None) -> pd.DataFrame:
    h = hist.assign(_t=hist["ts"].dt.floor("h"))
    w = h.pivot_table(index="_t", columns="item", values=col, aggfunc="last")
    if index is None:
        index = pd.date_range(w.index.min(), w.index.max(), freq="h") if len(w) else w.index
    return w.reindex(index=index, columns=columns if columns is not None else w.columns)


def _ffill_last(x: np.ndarray, limit: int = 48) -> np.ndarray:
    """Last finite value of each column within the last `limit` rows (NaN if none)."""
    sub = x[-limit:]
    ok = np.isfinite(sub)
    idx = np.where(ok, np.arange(len(sub))[:, None], -1).max(axis=0)
    out = np.full(x.shape[1], np.nan)
    has = idx >= 0
    out[has] = sub[idx[has], np.nonzero(has)[0]]
    return out


@_quiet
def _rolling_level(x: np.ndarray, upto: int) -> np.ndarray:
    """A for every row 0..upto: median of the last ANCHOR_H rows (or all there are)."""
    out = np.full((upto + 1, x.shape[1]), np.nan)
    for t in range(upto + 1):
        out[t] = np.nanmedian(x[max(0, t - ANCHOR_H + 1):t + 1], axis=0)
    return out


@_quiet
def _states(x: np.ndarray, sold: np.ndarray, upto: int, l_rows: int = 1, edges=RATE_EDGES):
    """L, A, bucket for every pseudo-origin row 0..upto (arrays rows x items). l_rows > 1: L is the median of the
    last l_rows hours instead of the last price (tried, not kept)."""
    n, I = upto + 1, x.shape[1]
    L = np.full((n, I), np.nan)
    B = np.zeros((n, I), int)
    A = _rolling_level(x, upto)
    for t in range(n):
        L[t] = _ffill_last(x[:t + 1])
        if l_rows > 1:
            sm = np.nanmedian(x[max(0, t - l_rows + 1):t + 1], axis=0)
            L[t] = np.where(np.isfinite(sm), sm, L[t])
        s = sold[max(0, t - 23):t + 1]
        obs = np.isfinite(s) & (s >= 0)
        cnt = obs.sum(0)
        rate = np.where(cnt > 0, ((s > 0) & obs).sum(0) / np.maximum(cnt, 1), 0.0)
        B[t] = np.searchsorted(edges, rate, side="left")
    return L, A, B


@_quiet
def _target(x: np.ndarray) -> np.ndarray:
    """The backtest's target at each row: median of the rows t-1, t, t+1."""
    I = x.shape[1]
    pad = np.vstack([np.full((1, I), np.nan), x, np.full((1, I), np.nan)])
    return np.nanmedian(np.stack([pad[:-2], pad[1:-1], pad[2:]]), axis=0)


# ------------------------------------------------------------------------------------------------ other houses
_XCACHE: dict = {}


def _other_houses(house: int, items, archives: str, data: str | None) -> dict:
    """{house: its rows (ts, item, mkt) for `items`} for the other development houses: ALL their rows (the caller
    keeps ts <= now before using any of it)."""
    key = (int(house), tuple(int(i) for i in items), archives, data)
    if key not in _XCACHE:
        from wowgold.backtest import load_house
        out = {}
        for h in XHOUSES:
            if h == int(house):
                continue
            try:
                df = load_house(h, archives, data)
            except FileNotFoundError:
                continue
            out[h] = df.loc[df["item"].isin(set(int(i) for i in items)) & (df["mkt"] > 0), ["ts", "item", "mkt"]]
        _XCACHE.clear()
        _XCACHE[key] = out
    return _XCACHE[key]


@_quiet
def cross_level(index: pd.DatetimeIndex, items, now: pd.Timestamp, others: dict, upto: int) -> np.ndarray:
    """Median over the other houses of their level A at each row 0..upto of `index`; their snapshots after `now`
    are dropped before anything is computed."""
    levels = []
    for df in others.values():
        d = df[df["ts"] <= now]
        if d.empty:
            continue
        w = _wide(d, "mkt", index=index[:upto + 1], columns=items)
        levels.append(_rolling_level(np.log(w.where(w > 0).to_numpy(float)), upto))
    if not levels:
        return np.full((upto + 1, len(items)), np.nan)
    return np.nanmedian(np.stack(levels), axis=0)


# ------------------------------------------------------------------------------------------------ fit
def _pairs(L, A, B, y, now_i, X=None):
    es, rs, bs, js, gs = [], [], [], [], []
    maxlag = 0
    for j in range(1, MAX_LAG_H + 1):
        s_hi = now_i - j - 1             # the target window (s+j +- 1 h) ends by now
        if s_hi < MIN_HIST_H - 1:
            break
        ss = slice(MIN_HIST_H - 1, s_hi + 1)
        e = (L[ss] - A[ss]).ravel()
        r = (y[MIN_HIST_H - 1 + j:s_hi + 1 + j] - A[ss]).ravel()
        ok = np.isfinite(e) & np.isfinite(r)
        if ok.sum() >= MIN_PAIRS_LAG:
            maxlag = j
        es.append(e[ok]); rs.append(r[ok]); bs.append(B[ss].ravel()[ok]); js.append(np.full(ok.sum(), j, float))
        gs.append((X[ss] - A[ss]).ravel()[ok] if X is not None else np.zeros(ok.sum()))
    if not es:
        return None, 0
    cat = np.concatenate
    return (cat(es), cat(rs), cat(bs), cat(js), cat(gs)), maxlag


def fit(x: np.ndarray, sold: np.ndarray, now_i: int, states=None, X=None, direct_lags=()) -> dict:
    """Fitted taus per (bucket, sign) (and tau_g with the cross-house level X) from the pairs whose target window
    ends by row `now_i`."""
    L, A, B = states if states is not None else _states(x, sold, now_i)
    taus = {(b, s): TAU0_H for b in range(NB) for s in (1, -1)}
    model = {"taus": taus, "maxlag": 0, "pairs": 0, "tau_g": None}
    P, maxlag = _pairs(L, A, B, _target(x), now_i, X)
    if P is None or maxlag == 0:
        return model
    e, r, b, j, g = P
    nz = e != 0
    sg = np.where(e > 0, 1, -1)
    cell = b * 2 + (sg < 0)
    loss = np.zeros((NB * 2, len(TAUS)))
    for k, tau in enumerate(TAUS):
        loss[:, k] = np.bincount(cell[nz], weights=np.abs(r - np.exp(-j / tau) * e)[nz], minlength=NB * 2)
    cnt = np.bincount(cell[nz], minlength=NB * 2).astype(float)
    for s, off in ((1, 0), (-1, 1)):
        rows = np.arange(off, NB * 2, 2)
        pool, npool = loss[rows].sum(0), cnt[rows].sum()
        if npool == 0:
            continue
        pool_tau = float(TAUS[np.argmin(pool)])
        for bb, row in enumerate(rows):
            taus[(bb, s)] = pool_tau if cnt[row] == 0 else float(TAUS[np.argmin(loss[row] + SHRINK_N * pool / npool)])
    model.update(maxlag=maxlag, pairs=int(nz.sum()))
    grid = np.linspace(0.0, 1.2, 25)
    model["direct"] = {}
    for lag in direct_lags:                     # tried: a per cell fitted at exactly this lag
        if lag > maxlag:
            continue
        m = nz & (j == lag)
        for c in range(NB * 2):
            mc = m & (cell == c)
            if mc.sum() >= 300:
                lg = np.abs(r[mc][:, None] - grid[None, :] * e[mc][:, None]).sum(0)
                model["direct"][(lag, c // 2, 1 if c % 2 == 0 else -1)] = float(grid[int(np.argmin(lg))])
    if X is not None:
        ok = np.isfinite(g)
        if ok.sum() >= MIN_PAIRS_LAG:
            a = np.exp(-j / np.array([taus[(int(bb), int(ss))] for bb, ss in zip(b, sg)]))
            res = (r - a * e)[ok]
            gg, jj = g[ok], j[ok]
            lg = [np.abs(res - (1 - np.exp(-jj / tg)) * gg).sum() for tg in TAUS_G]
            model["tau_g"] = float(TAUS_G[int(np.argmin(lg))])
    return model


def coef(model: dict, bucket: np.ndarray, sign: np.ndarray, k_h: float) -> np.ndarray:
    """a(k) per item: the fitted curve up to maxlag, then a generic 24 h decay."""
    tau = np.array([model["taus"][(int(b), 1 if s > 0 else -1)] for b, s in zip(bucket, sign)])
    kk = min(k_h, float(model["maxlag"]))
    a = np.exp(-kk / tau) * math.exp(-(k_h - kk) / TAU0_H)
    d = model.get("direct") or {}
    lag = int(round(k_h))
    if d:
        a = np.array([d.get((lag, int(b), 1 if s > 0 else -1), v) for b, s, v in zip(bucket, sign, a)])
    return a


# ------------------------------------------------------------------------------------------------ forecast
def point(hist: pd.DataFrame, horizons, now=None, house: int | None = None, xhouse: bool = False,
          cache: dict | None = None, l_rows: int = 1, edges=RATE_EDGES, direct: bool = False):
    """(items, {h: median array}, model) for the items in `hist`."""
    wm = _wide(hist, "mkt")
    items = wm.columns
    ws = _wide(hist, "sold_lo", index=wm.index, columns=items) if "sold_lo" in hist else None
    x = np.log(wm.where(wm > 0).to_numpy(float))
    sold = ws.to_numpy(float) if ws is not None else np.full(x.shape, -1.0)
    now_i = len(x) - 1
    st = _states(x, sold, now_i, l_rows, edges)
    X = None
    if xhouse and house is not None:
        others = _other_houses(house, items, os.environ.get("LEVEL_ARCHIVES", "/tmp/arch"),
                               os.environ.get("LEVEL_DATA", "/tmp/datastore"))
        X = cross_level(wm.index, items, now if now is not None else hist["ts"].max(), others, now_i)
    model = fit(x, sold, now_i, st, X, tuple(int(round(float(h) * 24)) for h in horizons) if direct else ())
    L, A, B = st[0][now_i], st[1][now_i], st[2][now_i]
    e = L - A
    out = {}
    for h in horizons:
        k_h = float(h) * 24.0
        m = A + np.where(np.isfinite(e), coef(model, B, np.sign(e), k_h) * e, 0.0)
        if X is not None and model["tau_g"] is not None:
            G = X[now_i] - A
            m = m + np.where(np.isfinite(G), (1 - math.exp(-k_h / model["tau_g"])) * G, 0.0)
        out[float(h)] = np.exp(m)
    if cache is not None:
        cache.setdefault("_level_models", []).append({"now": str(hist["ts"].max()), **{k: v for k, v in model.items()}})
    return items.to_numpy(int), out, model


def make(bands: str = "naive", xhouse: bool = False, l_rows: int = 1, edges=RATE_EDGES, direct: bool = False):
    def forecast(hist, view, now, horizons, env):
        items, pts, _ = point(hist, horizons, now, getattr(env, "house", None), xhouse,
                              env.cache if env is not None else None, l_rows, edges, direct)
        frames = []
        if bands == "engine":
            eng = env.engine(view, hist, now, horizons).set_index(["item", "h"])
        else:
            from wowgold.backtest import naive_bands
            nb = naive_bands(hist, horizons, env)
        for h in horizons:
            med = pts[float(h)]
            ok = np.isfinite(med) & (med > 0)
            f = pd.DataFrame({"item": items[ok], "h": float(h), "median": med[ok]})
            if bands == "engine":
                ef = eng.reindex(pd.MultiIndex.from_arrays([f["item"], f["h"]]))
                f["p10"] = f["median"].to_numpy() * (ef["p10"] / ef["median"]).to_numpy(float)
                f["p90"] = f["median"].to_numpy() * (ef["p90"] / ef["median"]).to_numpy(float)
            else:
                lo, hi = nb.get(float(h), (np.nan, np.nan))
                f["p10"] = f["median"] * math.exp(lo) if np.isfinite(lo) else np.nan
                f["p90"] = f["median"] * math.exp(hi) if np.isfinite(hi) else np.nan
            frames.append(f)
        return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(
            columns=["item", "h", "median", "p10", "p90"])
    return forecast


forecast = make("naive")
forecast_x = make("naive", xhouse=True)
forecast_engine_bands = make("engine")
forecast_l3 = make("naive", l_rows=3)     # tried: L = median of the last 3 hours
forecast_b5 = make("naive", edges=np.array([0.0, 0.15, 0.40, 0.80]))   # tried: a fifth bucket, sold in > 80 % of hours
forecast_direct = make("naive", direct=True)   # tried: a(k) fitted at exactly lag k where it has pairs
