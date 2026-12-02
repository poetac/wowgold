"""Pooled panel quantile-regression variant for the forecast backtest (wowgold.backtest's variant interface).

Idea: one model over the hourly panel of the five development houses instead of one fit per item. At each origin
``now`` the model is refitted on every (house, item, origin hour t0) pair of the five houses whose TARGET window ends
at or before ``now`` (target hours t0+H-1..t0+H+1, all <= the hour before now's hour), so the other houses' past
pairs inform the scored house's forecast causally. Per horizon H (hours) and quantile q in (0.1, 0.5, 0.9) a linear
quantile regression (iteratively reweighted least squares, numpy only) is fitted on

    y = log target(t0+H) - log last(t0)          target = median of the three hourly log mkt around t0+H

with features, all computed from rows <= t0 (the other houses' from rows <= t0 - 1 h):

    d1+ / d1-   max/min(log last - log A48, 0)       A48: median log mkt of the last 48 hourly rows
    d2          log A48 - log M_all                    M_all: median over every row so far (the longest median)
    g+ / g-     cross-house gap minus the item's usual gap, split by sign; gap = log A24 - median over the other
                dev houses of their log A24 (at least two others, one hour behind); usual gap = expanding mean of
                the gap, ending 24 h before, from >= 12 values
    ug          the usual gap itself
    liq, rate   share of the last 24 h with a sale (sold_lo > 0); log1p(sales per day, sold_lo, last 24 h)
    dq          log1p(qty) - median log1p(qty) of the previous 24 rows (supply change)
    vol         std of the hourly log change of last over the last 24 rows (lets the bands scale per item)
    tide        sin/cos of the origin's hour of day, 1st and 2nd harmonic (a daily tide; with the horizon fixed per fit
                the target's hour is a rotation of the origin's, so these carry both)
    tier        log10(A48 in copper) - 4 (log price tier; 1g = 0)
    hsize       (panel_hs only) log10 of the number of items priced on the house that hour - 3.5

Houses 114 and 124 are never read (not even as reference prices). The panel is the release archives in
``env.archives`` (one file per house and market day, loaded once per process).

A horizon with fewer than MIN_PAIRS pairs at an origin borrows the longest fitted shorter horizon: its median
coefficients, and its p10/p90 offsets from the median scaled by sqrt(H / H_fit).

Variants scored (the tried list; see the bottom): panel (all features, liquid items of the five houses),
panel_nox (no cross-house features), panel_items (all features, trained only on the items being scored),
panel_noliq (no liquidity / supply / vol features).
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd

DEV = (111, 113, 116, 117, 120)
TS_FORMAT = "%Y-%m-%dT%H:%MZ"
QS = (0.1, 0.5, 0.9)
MIN_T0 = 6            # an origin needs this many hourly rows before it
MIN_PAIRS = 3000      # pairs needed to fit a horizon (else borrow a shorter one)
MIN_HOURS = 6         # distinct origin hours needed to fit a horizon (else borrow a shorter one)
TIDE_HOURS = 24       # the hour-of-day terms enter only once the origins cover a whole day (else they extrapolate)
TIDE = ("s1", "c1", "s2", "c2")
MAX_FIT = 150_000     # rows per fit (fixed-seed subsample)
BAND_FLOOR = 0.02     # least half-width of the band (log)
PRESENCE = 0.8        # training items: priced in this share of the 24 rows before t0
_STORE: dict = {}

ALL_FEATURES = ("d1p", "d1n", "d2", "gp", "gn", "ug", "liq", "rate", "dq", "vol",
                "s1", "c1", "s2", "c2", "tier")
CROSS = ("gp", "gn", "ug")
LIQ = ("liq", "rate", "dq", "vol")


# ------------------------------------------------------------------------------------------------ the panel
def load_panel(archives: str | Path) -> dict:
    """Hour x item arrays of the five dev houses on one common hourly grid (snapshot times floored to the hour).
    Loaded once per process."""
    key = str(archives)
    if key in _STORE:
        return _STORE[key]
    raw = {}
    for h in DEV:
        files = sorted(Path(archives).glob(f"h{h}_*.csv.gz"))
        if not files:
            continue
        df = pd.concat([pd.read_csv(p, usecols=["ts", "item", "qty", "mkt", "sold_lo"]) for p in files],
                       ignore_index=True)
        df["t"] = pd.to_datetime(df["ts"], utc=True, format=TS_FORMAT, errors="coerce")
        df = df.dropna(subset=["t"])
        df["hr"] = df["t"].dt.floor("h")
        raw[h] = df
    if not raw:
        raise FileNotFoundError(f"no dev-house archive files in {archives}")
    lo = min(d["hr"].min() for d in raw.values())
    hi = max(d["hr"].max() for d in raw.values())
    grid = pd.date_range(lo, hi, freq="h")
    # items priced in at least 12 hours on some dev house (drops one-off junk)
    cnt = pd.concat([d[d["mkt"] > 0].groupby("item")["hr"].nunique() for d in raw.values()], axis=1).max(axis=1)
    items = pd.Index(sorted(int(i) for i in cnt.index[cnt >= 12]))
    P = {"grid": grid, "items": items, "lp": {}, "qty": {}, "sold": {}, "tsmax": {}}
    for h, df in raw.items():
        df = df[df["item"].isin(items)]
        P["tsmax"][h] = df.groupby("hr")["t"].max().reindex(grid)
        piv = lambda col: df.pivot_table(index="hr", columns="item", values=col, aggfunc="last") \
            .reindex(index=grid, columns=items).to_numpy(np.float64)
        m = piv("mkt")
        P["lp"][h] = np.log(np.where(m > 0, m, np.nan))
        P["qty"][h] = piv("qty")
        P["sold"][h] = piv("sold_lo")
    _STORE[key] = P
    return P


def _roll(a: np.ndarray, w: int, how: str, minp: int = 1) -> np.ndarray:
    r = pd.DataFrame(a).rolling(w, min_periods=minp)
    return getattr(r, how)().to_numpy()


def features(P: dict) -> dict:
    """Per house, hour x item feature arrays (row k uses rows <= k of that house and rows <= k-1 of the others)."""
    if "F" in P:
        return P["F"]
    F = {}
    a24 = {}
    for h, lp in P["lp"].items():
        last = pd.DataFrame(lp).ffill(limit=3).to_numpy()
        a48 = _roll(lp, 48, "median", 6)
        a24[h] = _roll(lp, 24, "median", 6)
        mall = pd.DataFrame(lp).expanding(min_periods=12).median().to_numpy()
        dl = np.diff(last, axis=0, prepend=np.nan)
        vol = _roll(dl, 24, "std", 6)
        sold = np.clip(np.nan_to_num(P["sold"][h]), 0, None)
        obs = np.isfinite(P["sold"][h]).astype(float)
        nobs = _roll(obs, 24, "sum")
        liq = _roll((sold > 0).astype(float), 24, "sum") / np.maximum(nobs, 1)
        rate = np.log1p(_roll(sold, 24, "sum") * 24.0 / np.maximum(nobs, 1))
        lq = np.log1p(P["qty"][h])
        dq = lq - pd.DataFrame(lq).shift(1).rolling(24, min_periods=6).median().to_numpy()
        pres = _roll(np.isfinite(lp).astype(float), 24, "sum")
        hs_ = np.log(np.maximum(np.isfinite(lp).sum(axis=1), 1)) / math.log(10) - 3.5   # log10 priced items on the house
        F[h] = {"hsize": np.repeat(hs_[:, None], lp.shape[1], axis=1), "last": last, "a48": a48, "mall": mall, "vol": vol, "liq": liq, "rate": rate, "dq": dq,
                "pres": pres}
    hs = list(P["lp"])
    for h in hs:
        others = [o for o in hs if o != h]
        st = np.stack([a24[o] for o in others])
        with np.errstate(all="ignore"):
            ref = np.nanmedian(st, axis=0)
        ref[np.isfinite(st).sum(axis=0) < 2] = np.nan
        ref = np.vstack([np.full((1, ref.shape[1]), np.nan), ref[:-1]])           # one hour behind
        gap = a24[h] - ref
        ug = pd.DataFrame(gap).expanding(min_periods=12).mean().shift(24).to_numpy()
        F[h]["gap"], F[h]["ug"] = gap, ug
    # the target: median log mkt of the three hours around each row (rows k-1..k+1)
    for h, lp in P["lp"].items():
        F[h]["tgt"] = pd.DataFrame(lp).rolling(3, center=True, min_periods=1).median().to_numpy()
    P["F"] = F
    return F


def _design(F: dict, P: dict, h: int, rows: np.ndarray, cols: np.ndarray, H: int, feats: tuple) -> tuple:
    """(X, base) for house h at hour rows x item cols (flattened row-major). base = log last at the origin."""
    f = F[h]
    ix = np.ix_(rows, cols)
    last, a48 = f["last"][ix], f["a48"][ix]
    d1 = np.clip(last - a48, -1.5, 1.5)
    hod_o = P["grid"][rows].hour.to_numpy()[:, None] * np.ones((1, len(cols)))
    gap = f["gap"][ix]
    ug = np.nan_to_num(f["ug"][ix], nan=0.0)
    gx = np.clip(np.nan_to_num(gap - ug, nan=0.0), -1.5, 1.5)
    vol = f["vol"][ix]
    cols_ = {
        "d1p": np.maximum(d1, 0), "d1n": np.minimum(d1, 0),
        "d2": np.clip(np.nan_to_num(a48 - f["mall"][ix], nan=0.0), -1.5, 1.5),
        "gp": np.maximum(gx, 0), "gn": np.minimum(gx, 0), "ug": np.clip(ug, -1.5, 1.5),
        "liq": np.nan_to_num(f["liq"][ix], nan=0.0), "rate": np.nan_to_num(f["rate"][ix], nan=0.0),
        "dq": np.clip(np.nan_to_num(f["dq"][ix], nan=0.0), -3, 3),
        "vol": np.clip(np.nan_to_num(vol, nan=0.05), 0, 1.0),
        "s1": np.sin(2 * np.pi * hod_o / 24), "c1": np.cos(2 * np.pi * hod_o / 24),
        "s2": np.sin(4 * np.pi * hod_o / 24), "c2": np.cos(4 * np.pi * hod_o / 24),
        "tier": np.clip(a48 / math.log(10) - 4, -4, 4),
        "hsize": f["hsize"][ix],
    }
    X = np.stack([np.ones(last.size)] + [cols_[k].ravel() for k in feats], axis=1)
    return X, last.ravel()


# ------------------------------------------------------------------------------------------------ the fit
def qreg(X: np.ndarray, y: np.ndarray, q: float, it: int = 60, eps: float = 1e-3, tol: float = 1e-7) -> np.ndarray:
    """Linear quantile regression (check loss at q) by iteratively reweighted least squares."""
    ridge = 1e-6 * np.eye(X.shape[1])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    prev = np.inf
    for _ in range(it):
        r = y - X @ b
        w = np.where(r >= 0, q, 1 - q) / np.maximum(np.abs(r), eps)
        Xw = X * w[:, None]
        b = np.linalg.solve(X.T @ Xw + ridge, Xw.T @ y)
        r = y - X @ b
        loss = float(np.mean(np.where(r >= 0, q * r, (q - 1) * r)))
        if prev - loss < tol * max(abs(prev), 1e-12):
            break
        prev = loss
    return b


def _pairs(F, P, h, H, i_end, cols, feats):
    """House h's training pairs: origins t0 with t0 + H + 1 <= i_end (target rows all <= i_end)."""
    hi = i_end - H - 1
    if hi < MIN_T0:
        return None
    rows = np.arange(MIN_T0, hi + 1)
    X, base = _design(F, P, h, rows, cols, H, feats)
    f = F[h]
    y = f["tgt"][np.ix_(rows + H, cols)].ravel() - base
    ok = (f["pres"][np.ix_(rows, cols)].ravel() >= PRESENCE * np.minimum(rows + 1, 24).repeat(len(cols))) \
        & np.isfinite(y) & np.isfinite(base) & np.isfinite(X).all(axis=1)
    return X[ok], np.clip(y[ok], -3, 3)


def fit(P, F, H, i_end, cols, cfg) -> dict | None:
    fits = P.setdefault("fits", {})                         # per archive directory
    key = (cfg["name"], H, i_end, hash(cols.tobytes()))
    if key in fits:
        return fits[key]
    n_hours = i_end - H - 1 - MIN_T0 + 1
    if n_hours < cfg.get("min_hours", MIN_HOURS):
        fits[key] = None
        return None
    use = np.ones(len(cfg["feats"]) + 1, bool)
    if n_hours < TIDE_HOURS:
        use[1:] = [f not in TIDE for f in cfg["feats"]]
    Xs, ys = [], []
    for h in P["lp"]:
        p = _pairs(F, P, h, H, i_end, cols, cfg["feats"])
        if p is not None and len(p[1]):
            Xs.append(p[0]); ys.append(p[1])
    res = None
    n = sum(len(y) for y in ys)
    if n >= MIN_PAIRS:
        X, y = np.concatenate(Xs), np.concatenate(ys)
        if len(y) > MAX_FIT:
            k = np.random.default_rng(H * 1000 + i_end).choice(len(y), MAX_FIT, replace=False)
            X, y = X[k], y[k]
        res = {"H": H, "n": int(n), "hours": int(n_hours), "coef": {}}
        for q in QS:
            b = np.zeros(X.shape[1])
            b[use] = qreg(X[:, use], y, q)
            res["coef"][q] = b
    fits[key] = res
    return res


# ------------------------------------------------------------------------------------------------ the forecaster
def _empty():
    return pd.DataFrame(columns=["item", "h", "median", "p10", "p90"])


def make(name: str, drop: tuple = (), train_on: str = "liquid", min_hours: int = MIN_HOURS, extra: tuple = ()):
    feats = tuple(f for f in ALL_FEATURES if f not in drop) + tuple(extra)
    cfg = {"name": name, "feats": feats, "min_hours": min_hours}

    def fn(hist, view, now, horizons, env):
        house = int(env.house)
        if house not in DEV:
            raise ValueError(f"panel: house {house} is not a development house")
        P = load_panel(env.archives)
        F = features(P)
        now = pd.Timestamp(now)
        i_now = int(P["grid"].searchsorted(now.floor("h"), side="right")) - 1
        ts = P["tsmax"][house]
        if i_now >= 0 and pd.notna(ts.iloc[i_now]) and ts.iloc[i_now] > now:
            i_now -= 1                                       # never a snapshot after now
        if i_now < MIN_T0:
            return _empty()
        i_end = i_now - 1                                    # training targets: rows <= the hour before now's
        last_h = hist[hist["mkt"] > 0].sort_values("ts").groupby("item")["mkt"].last()
        items = last_h.index.astype(int)
        pos = P["items"].get_indexer(items)
        known = pos >= 0
        if train_on == "items":
            tcols = np.unique(pos[known])
        else:
            tcols = np.arange(len(P["items"]))
        X = np.zeros((len(items), len(feats) + 1))
        X[:, 0] = 1.0
        base = np.log(last_h.to_numpy(float))
        res = []
        prev = None
        for hz in horizons:
            H = max(int(round(float(hz) * 24)), 1)
            Xh = X.copy()
            if known.any():
                Xk, bk = _design(F, P, house, np.array([i_now]), pos[known], H, feats)
                Xk = np.where(np.isfinite(Xk), Xk, 0.0)
                Xh[known] = Xk
                b = base.copy()
                b[known] = np.where(np.isfinite(bk), bk, base[known])
            else:
                b = base
            f = fit(P, F, H, i_end, tcols, cfg)
            scale = 1.0
            if f is None:
                if prev is None:
                    continue
                f, scale = prev, math.sqrt(H / prev["H"])
            else:
                prev = f
            m = b + Xh @ f["coef"][0.5]
            lo = b + Xh @ f["coef"][0.1]
            hi = b + Xh @ f["coef"][0.9]
            lo = m - np.maximum(m - lo, BAND_FLOOR) * scale     # quantile crossing: a thin floor, never a 0 band
            hi = m + np.maximum(hi - m, BAND_FLOOR) * scale
            res.append(pd.DataFrame({"item": items, "h": float(hz), "median": np.exp(m),
                                     "p10": np.exp(lo), "p90": np.exp(hi)}))
        return pd.concat(res, ignore_index=True) if res else _empty()

    fn.__name__ = name
    return fn


# round 1 (no hour floor, tide terms always on, a 0 floor on the band): panel, panel_nox, panel_items, panel_noliq.
# Its early fits (a few origin hours) extrapolated the hour-of-day terms: bands collapsed on the first origin day.
panel = make("panel")
panel_nox = make("panel_nox", drop=CROSS)
panel_items = make("panel_items", train_on="items")
panel_noliq = make("panel_noliq", drop=LIQ)
panel_h12 = make("panel_h12", min_hours=12)
# round 3: the pooled bands over-covered the big houses and under-covered the small ones; a house-size term
# (log10 of the items priced on the house that hour; the same for every item) lets the fit tell them apart
panel_hs = make("panel_hs", extra=("hsize",))
