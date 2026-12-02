"""Cross-house gap variant for the forecast backtest (wowgold.backtest's variant interface).

Idea (public research H7): an item priced away from the same item on the other houses closes part of the gap
(~31% in 15 h, ~37% a day later), and the closing is asymmetric (dear houses fall, cheap houses rise little).

The forecaster sees one house's history; the other houses' prices come from the release archives
(``h<house>_<day>.csv.gz`` in ``$CROSSHOUSE_ARCHIVES``, default /tmp/arch), loaded once per process and cut strictly at
``now`` at every origin. All seven houses serve as reference prices (that is what the live system would see); the
coefficients are fitted only on the development houses' own (origin, target) pairs whose target time is <= now.

Model, per horizon h (log prices):
    base   = log med24 (median mkt of the last 24 h)
    y      = log target(t+h) - base(t)
    ylast  = log last(t) - base(t)                       level term (lets the fit move toward the last snapshot)
    g      = base(t) - ref(t)                            ref = median over the other houses of their own log med24
    g+     = max(g, 0),  g- = min(g, 0)                  asymmetric gap
    gate s = the house's share of all listings (sum of n over the seven houses, the last 24 h): computable live
    y ~ a*ylast + (c+ + d+*s)*g+ + (c- + d-*s)*g-        least absolute deviations (median regression), no
                                                         intercept, gaps clipped to +-1 (a factor of e)
The fit uses the (origin t0, target t0+h) pairs with t0+h+1 h <= now (the target is the median of the three hourly
values around t0+h, as the scorer's +-1 h window), t0 at least 6 hours into the archive, pooled over the development
houses (or the scored house alone, `own`). A horizon with no pairs yet borrows the longest fitted shorter horizon.
Bands: the 10th/90th percentiles of the fit's residuals on the scored house's own past pairs (the pooled ones while it
has under 200), scaled by sqrt(h / h_fit) when borrowed.

Variants (function names, all scored; see the bottom of the file): ch_level (no gap: the reference for the gap's
own value), ch_gap, ch_gated (gap x house share of listings), ch_own (fit on the scored house alone), ch_offset (the
gap minus the item's own usual gap on this house, an expanding mean that ends 24 h before and needs 12 values).
"""
from __future__ import annotations

import math
import os
from pathlib import Path

import numpy as np
import pandas as pd

HOUSES = (111, 113, 114, 116, 117, 120, 124)
DEV = (111, 113, 116, 117, 120)
TS_FORMAT = "%Y-%m-%dT%H:%MZ"
_STORE: dict = {}


def _archives() -> Path:
    return Path(os.environ.get("CROSSHOUSE_ARCHIVES", "/tmp/arch"))


def load_all(archives: Path | None = None) -> dict:
    """{'lp': {house: hour x item log mkt}, 'n': {house: hour x item listings}, 'tot': hour x house total listings}
    on one common hourly grid (snapshot times floored to the hour). Loaded once per process."""
    archives = Path(archives or _archives())
    key = str(archives)
    if key in _STORE:
        return _STORE[key]
    lp, nn, tot = {}, {}, {}
    for h in HOUSES:
        files = sorted(archives.glob(f"h{h}_*.csv.gz"))
        if not files:
            continue
        df = pd.concat([pd.read_csv(p, usecols=["ts", "item", "n", "mkt"]) for p in files], ignore_index=True)
        df["ts"] = pd.to_datetime(df["ts"], utc=True, format=TS_FORMAT, errors="coerce").dt.floor("h")
        df = df.dropna(subset=["ts"])
        tot[h] = df.groupby("ts")["n"].sum()
        df = df[df["mkt"] > 0]
        w = df.pivot_table(index="ts", columns="item", values="mkt", aggfunc="last")
        lp[h] = np.log(w.astype("float32"))
        nn[h] = df.pivot_table(index="ts", columns="item", values="n", aggfunc="last").astype("float32")
    grid = pd.date_range(min(x.index.min() for x in lp.values()), max(x.index.max() for x in lp.values()), freq="h")
    items = sorted(set().union(*[set(x.columns) for x in lp.values()]))
    for h in lp:
        lp[h] = lp[h].reindex(index=grid, columns=items)
        nn[h] = nn[h].reindex(index=grid, columns=items)
    T = pd.DataFrame(tot).reindex(grid)
    _STORE[key] = {"lp": lp, "n": nn, "tot": T, "grid": grid, "items": pd.Index(items)}
    return _STORE[key]


def _rolling_med(a: np.ndarray, w: int) -> np.ndarray:
    """Trailing rolling nan-median over `w` rows (hour x item), at least 1 value."""
    return pd.DataFrame(a).rolling(w, min_periods=1).median().to_numpy()


def features(S: dict, base_h: int = 24, ref: str = "median", offset: bool = False) -> dict:
    """Per house, hour x item arrays (all causal at each row: they use rows <= that hour):
    base (log med), last (log mkt, ffill <= 3 h), gap = base - ref, share (house share of all listings, 24 h)."""
    key = ("feat", base_h, ref, offset)
    if key in S:
        return S[key]
    lp = S["lp"]
    base = {h: _rolling_med(lp[h].to_numpy(), base_h) for h in lp}
    last = {h: lp[h].ffill(limit=3).to_numpy() for h in lp}
    nmean = {h: S["n"][h].rolling(24, min_periods=1).mean().to_numpy() for h in lp}
    T = S["tot"].rolling(24, min_periods=1).mean()
    share = T.div(T.sum(axis=1), axis=0)
    out = {"base": base, "last": last, "gap": {}, "share": {}, "nshare": {}}
    hs = list(lp)
    for h in hs:
        others = [o for o in hs if o != h]
        st = np.stack([base[o] for o in others])                     # houses x hour x item
        if ref == "median":
            r = np.nanmedian(st, axis=0)
        else:                                                        # depth weighted mean of the other houses
            wn = np.stack([np.nan_to_num(nmean[o]) for o in others]) * np.isfinite(st)
            r = np.nansum(st * wn, axis=0) / np.where(wn.sum(axis=0) > 0, wn.sum(axis=0), np.nan)
        cnt = np.isfinite(st).sum(axis=0)
        g = base[h] - r
        g[cnt < 2] = np.nan                                          # need two other houses at least
        if offset:                                                   # take out the item's usual gap on this house
            prev = pd.DataFrame(g).expanding(min_periods=12).mean().shift(24).to_numpy()
            g = g - np.nan_to_num(prev)
        out["gap"][h] = g
        out["share"][h] = np.broadcast_to(share[h].to_numpy()[:, None], g.shape)
        own = np.nan_to_num(nmean[h])
        allh = sum(np.nan_to_num(nmean[o]) for o in hs)
        out["nshare"][h] = np.where(allh > 0, own / np.where(allh > 0, allh, 1), np.nan)   # the item's own share
    S[key] = out
    return out


# ------------------------------------------------------------------------------------------------ the forecaster
MIN_T0 = 5          # base from >= 6 hourly values
MAX_FIT = 80_000    # rows per LAD fit (fixed-seed subsample)
_FITS: dict = {}


def lad(X: np.ndarray, y: np.ndarray, it: int = 40) -> np.ndarray:
    """Least absolute deviations by iteratively reweighted least squares."""
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    for _ in range(it):
        sw = np.sqrt(1.0 / np.maximum(np.abs(y - X @ b), 1e-3))
        b = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)[0]
    return b


def _design(F: dict, h: int, rows: np.ndarray, cols: np.ndarray, gap: bool, gate: bool) -> np.ndarray:
    """Feature columns for house h at hour rows x item cols (flattened, row-major)."""
    b = F["base"][h][np.ix_(rows, cols)]
    yl = F["last"][h][np.ix_(rows, cols)] - b
    X = [yl]
    if gap:
        g = np.clip(np.nan_to_num(F["gap"][h][np.ix_(rows, cols)], nan=0.0), -1, 1)
        gp, gm = np.maximum(g, 0), np.minimum(g, 0)
        X += [gp, gm]
        if gate:
            s = F["share"][h][np.ix_(rows, cols)]
            X += [gp * s, gm * s]
    return np.stack([x.ravel() for x in X], axis=1)


def _pairs(S, F, h, H, i_now, cols, gap, gate):
    """(X, y) of house h's pairs with target hour t0+H, t0+H+1 <= i_now (all rows <= now)."""
    hi = i_now - H - 1
    if hi < MIN_T0:
        return None
    rows = np.arange(MIN_T0, hi + 1)
    lp = S["lp"][h].to_numpy()[: i_now + 1][:, cols]
    tgt = pd.DataFrame(lp).rolling(3, center=True, min_periods=1).median().to_numpy()   # uses rows <= t0+H+1 <= now
    y = (tgt[rows + H] - F["base"][h][np.ix_(rows, cols)]).ravel()
    X = _design(F, h, rows, cols, gap, gate)
    m = np.isfinite(y) & np.isfinite(X).all(axis=1)
    return X[m], y[m]


def _fit(S, F, house, H, i_now, cols, cfg):
    key = (cfg["name"], house if cfg["own"] else "dev", H, i_now, hash(cols.tobytes()))
    if key in _FITS:
        return _FITS[key]
    fit_houses = [house] if cfg["own"] else [h for h in DEV if h in S["lp"]]
    Xs, ys = [], []
    for h in fit_houses:
        p = _pairs(S, F, h, H, i_now, cols, cfg["gap"], cfg["gate"])
        if p is not None and len(p[1]):
            Xs.append(p[0]); ys.append(p[1])
    res = None
    if Xs and sum(len(y) for y in ys) >= 200:
        X, y = np.concatenate(Xs), np.concatenate(ys)
        if len(y) > MAX_FIT:
            k = np.random.default_rng(0).choice(len(y), MAX_FIT, replace=False)
            X, y = X[k], y[k]
        coef = lad(X, y)
        own = _pairs(S, F, house, H, i_now, cols, cfg["gap"], cfg["gate"])
        r = (own[1] - own[0] @ coef) if own is not None and len(own[1]) >= 200 else (y - X @ coef)
        res = {"coef": coef, "q10": float(np.quantile(r, 0.1)), "q90": float(np.quantile(r, 0.9)), "H": H}
    _FITS[key] = res
    return res


def make(name: str, gap: bool = True, gate: bool = False, own: bool = False, offset: bool = False,
         ref: str = "median"):
    cfg = {"name": name, "gap": gap, "gate": gate, "own": own}

    def fn(hist, view, now, horizons, env):
        S = load_all()
        F = features(S, ref=ref, offset=offset)
        house = int(env.house)
        now = pd.Timestamp(now)
        i_now = int(S["grid"].searchsorted(now.floor("h"), side="right")) - 1
        if i_now < MIN_T0 or house not in S["lp"]:
            return pd.DataFrame(columns=["item", "h", "median", "p10", "p90"])
        # the scored items; those the archive lacks get the plain base (no gap) from hist
        rec = hist[(hist["ts"] > now - pd.Timedelta(hours=24)) & (hist["mkt"] > 0)]
        med24 = rec.groupby("item")["mkt"].median()
        last = hist[hist["ts"] == hist["ts"].max()].set_index("item")["mkt"]
        items = med24.index.astype(int)
        pos = S["items"].get_indexer(items)
        known = pos >= 0
        cols = np.sort(pos[known])
        lb = np.log(med24.to_numpy(float))
        ll = np.log(last.reindex(med24.index).where(lambda x: x > 0).to_numpy(float))
        ll = np.where(np.isfinite(ll), ll, lb)
        g = np.zeros(len(items))
        s = np.zeros(len(items))
        if cfg["gap"] and known.any():
            row = F["gap"][house][i_now]
            gg = row[pos[known]]
            g[known] = np.clip(np.nan_to_num(gg, nan=0.0), -1, 1)
            s[known] = F["share"][house][i_now, 0]
        gp, gm = np.maximum(g, 0), np.minimum(g, 0)
        X = [ll - lb]
        if cfg["gap"]:
            X += [gp, gm]
            if cfg["gate"]:
                X += [gp * s, gm * s]
        X = np.stack(X, axis=1)
        out = []
        prev = None
        for hz in horizons:
            H = max(int(round(float(hz) * 24)), 1)
            f = _fit(S, F, house, H, i_now, cols, cfg)
            scale = 1.0
            if f is None:
                f = prev
                if f is None:
                    continue
                scale = math.sqrt(H / f["H"])
            prev = f if f is not None and f["H"] <= H else prev
            mu = lb + X @ f["coef"]
            out.append(pd.DataFrame({"item": items, "h": float(hz), "median": np.exp(mu),
                                     "p10": np.exp(mu + f["q10"] * scale), "p90": np.exp(mu + f["q90"] * scale)}))
        return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=["item", "h", "median", "p10", "p90"])

    fn.__name__ = name
    return fn


# The scored variants (the "tried" list in the report)
ch_level = make("ch_level", gap=False)                    # base med24 + fitted pull toward the last snapshot
ch_gap = make("ch_gap", gap=True)                         # + asymmetric cross-house gap, pooled dev fit
ch_gated = make("ch_gated", gap=True, gate=True)          # + gap x house share of listings
ch_own = make("ch_own", gap=True, own=True)               # gap, fitted on the scored house's own pairs only
ch_offset = make("ch_offset", gap=True, offset=True)      # gap minus the item's usual gap on this house (>= 36 h)
