"""Calibrated 10-90% bands around any point forecast (a backtest variant; wowgold.backtest's interface).

Why: the engine's 10-90 band covers 52-67% of outcomes instead of 80% in the backtest. Its spread is
band_scale * sqrt(rw^2 h + noise^2) from `vol_daily`, which is NaN until an item has three UTC days of history and then
falls back to 0.08 for every item; and one width serves an item that sells 100 a day and one that sells 2 (the live
scorecard: coverage 79% for 50+/day, 51-55% for 1-50/day).

What it does: wraps a base point forecaster (the engine, naive_last, naive_med12, naive_med24) and replaces its p10/p90
with conformal-style empirical quantiles of that same base's own past residuals r = log(actual / point):

* past pairs come from PSEUDO-ORIGINS inside the history seen so far: every `step_h` hours since the first snapshot the
  base is re-run on the history up to that time (cached; the engine with its own view and market drift at that time)
  and its forecast for each horizon is paired with the outcome (the backtest's target: the median `mkt` over the
  snapshots within +-window hours of the target time) once the whole target window is <= now. Strictly causal.
* pairs are grouped by horizon and by liquidity bucket (sales a day at the pseudo-origin: <1 or unknown, 1-10, 10-50,
  50+), optionally also by price tier or by the item's own recent volatility tier; a group's 10th / 90th percentile is
  shrunk toward the pooled one by n_items / (n_items + k). Quantiles are kept asymmetric (upside misses get their own
  width) and the median stays inside the band.
* a horizon with no matured pairs yet borrows the longest matured horizon's quantiles scaled by (h / h')^beta
  (beta 0.5: sqrt-time; or fitted on the matured horizons, clipped to [0, 0.5]).
* with no matured pairs at all the base's own band is kept.

Also `engine_volfix`: the engine's own band formula with a better volatility where vol_daily is missing (the market's
typical volatility from the house's cross-section of 24-hour log changes of hourly prices, and each item's own when it
has enough of them): the measure of a small change to forecast.py.

Functions to register (file.py:function):
    bands_engine, bands_last, bands_med12, bands_med24          liquidity buckets, sqrt-time fallback
    bands_engine_tier, bands_last_tier, ...                     liquidity x price tier
    bands_engine_vol, bands_last_vol, ...                       liquidity x own-volatility tier
    bands_engine_fitb, ...                                      fitted fallback exponent
    engine_volfix                                               engine formula with the cross-section vol fallback
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from wowgold import backtest as bt

HORIZONS_ALL = (0.25, 0.5, 1.0, 2.0, 3.0)
HORIZONS_EXT = (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0)   # extra lags: a nearer source for the fallback
LIQ_EDGES = (1.0, 10.0, 50.0)            # sales a day: <1 (or unknown) | 1-10 | 10-50 | 50+
TIER_EDGES = (1000.0, 10000.0)          # copper: <10s | 10s-1g | 1g+
VOL_EDGES = (0.05, 0.15)                # robust sd of the item's hourly log changes, last 24 h
Q_LO, Q_HI = 0.1, 0.9


# ------------------------------------------------------------------------------------------------ features
def _liquidity(hist: pd.DataFrame, now: pd.Timestamp) -> pd.Series:
    """Sales a day over the last 24 h (market_view's rule: sold_lo over the hours they cover; under 3 h unknown)."""
    w = hist[(hist["ts"] > now - pd.Timedelta(hours=24)) & (hist["sold_lo"] >= 0)]
    if w.empty:
        return pd.Series(dtype=float)
    gap = pd.to_numeric(w["gap_h"], errors="coerce") if "gap_h" in w else pd.Series(np.nan, index=w.index)
    w = w.assign(_h=gap.where(gap > 0, 1.0).fillna(1.0))
    g = w.groupby("item")
    cov = g["_h"].sum()
    return (g["sold_lo"].sum() / cov.where(cov >= 3) * 24.0)


def _own_vol(hist: pd.DataFrame, now: pd.Timestamp) -> pd.Series:
    """Robust sd (IQR / 1.349) of the item's hour-to-hour log changes of mkt over the last 24 h."""
    w = hist[(hist["ts"] > now - pd.Timedelta(hours=25)) & (hist["mkt"] > 0)]
    if w.empty:
        return pd.Series(dtype=float)
    w = w.sort_values(["item", "ts"])
    d = np.log(w["mkt"].astype(float)).groupby(w["item"]).diff()
    d = d.groupby(w["item"])
    iqr = d.quantile(0.75) - d.quantile(0.25)
    return (iqr / 1.349).where(d.count() >= 6)


def _bucket(x: pd.Series, edges) -> pd.Series:
    return pd.Series(np.searchsorted(np.asarray(edges), x.fillna(-1).to_numpy(float), side="right"), index=x.index)


# ------------------------------------------------------------------------------------------------ bases
def _base_fn(base: str):
    return bt.REGISTRY[base]


def _run_base(base: str, hist: pd.DataFrame, now: pd.Timestamp, horizons, env, view=None) -> pd.DataFrame:
    if base == "engine":
        if view is None:
            view = env.build_view(hist)
        keep = env.drift
        try:
            env.drift = env.market_drift(now)
            return env.engine(view, hist, now, horizons)
        finally:
            env.drift = keep
    return _base_fn(base)(hist, view, now, horizons, env)


def _pseudo_origins(hist: pd.DataFrame, now: pd.Timestamp, step_h: float, warm_h: float) -> list[pd.Timestamp]:
    """The first snapshot of every step_h-hour bin since the first snapshot + warm_h (stable as history grows)."""
    ts = pd.Series(sorted(hist["ts"].unique()))
    first = ts.iloc[0]
    ts = ts[(ts >= first + pd.Timedelta(hours=warm_h) - pd.Timedelta(minutes=10)) & (ts <= now)]
    if ts.empty:
        return []
    b = ((ts - first) / pd.Timedelta(hours=step_h)).astype(int)
    return [pd.Timestamp(t) for t in ts.groupby(b.to_numpy()).min()]


def _actuals(hist: pd.DataFrame, targets: list[pd.Timestamp], window_h: float) -> pd.DataFrame:
    """The backtest's target (median mkt over snapshots within +-window_h(+5 min) of each target time)."""
    if not targets:
        return pd.DataFrame(columns=["t_target", "item", "actual"])
    f = hist[hist["mkt"] > 0]
    tol = pd.Timedelta(hours=window_h) + pd.Timedelta(minutes=5)
    out = []
    for t in targets:
        sub = f[(f["ts"] >= t - tol) & (f["ts"] <= t + tol)]
        if sub.empty:
            continue
        a = sub.groupby("item")["mkt"].median()
        out.append(pd.DataFrame({"t_target": t, "item": a.index.astype(int), "actual": a.to_numpy(float)}))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=["t_target", "item", "actual"])


# ------------------------------------------------------------------------------------------------ the pool
def _pool(base: str, hist: pd.DataFrame, now: pd.Timestamp, env, step_h: float, warm_h: float,
          window_h: float, pool_h=HORIZONS_ALL) -> pd.DataFrame:
    """Every matured (pseudo-origin, item, h) pair of `base` up to now: columns h, r, liq, tier, vol, item."""
    c = env.cache.setdefault(("_bands", base, tuple(pool_h)), {"fc": {}, "act": {}})
    window = pd.Timedelta(hours=window_h) + pd.Timedelta(minutes=5)
    for t in _pseudo_origins(hist, now, step_h, warm_h):
        if t in c["fc"]:
            continue
        # a pseudo-origin is only worth running when some horizon could mature by the end of the data; run it now
        sub = hist[hist["ts"] <= t]
        fc = _run_base(base, sub, t, tuple(pool_h), env)
        if fc is None or fc.empty:
            c["fc"][t] = None
            continue
        fc = fc[["item", "h", "median"]].copy()
        fc["item"] = fc["item"].astype(int)
        liq, vol = _liquidity(sub, t), _own_vol(sub, t)
        fc["liq"] = fc["item"].map(liq).astype(float)
        fc["vol"] = fc["item"].map(vol).astype(float)
        fc["t0"] = t
        fc["t_target"] = t + pd.to_timedelta(fc["h"].astype(float), unit="D")
        c["fc"][t] = fc
    frames = [f for f in c["fc"].values() if f is not None]
    if not frames:
        return pd.DataFrame()
    fc = pd.concat(frames, ignore_index=True)
    fc = fc[fc["t_target"] + window <= now]
    if fc.empty:
        return pd.DataFrame()
    need = sorted(set(fc["t_target"]) - set(c["act"]))
    if need:
        a = _actuals(hist, need, window_h)
        for t in need:
            c["act"][t] = a[a["t_target"] == t]
    act = pd.concat([c["act"][t] for t in sorted(set(fc["t_target"]))], ignore_index=True)
    j = fc.merge(act, on=["t_target", "item"], how="inner")
    j = j[(j["actual"] > 0) & (j["median"] > 0)]
    j["r"] = np.log(j["actual"].astype(float) / j["median"].astype(float))
    return j


def _quantiles(r: np.ndarray) -> tuple[float, float]:
    return float(np.quantile(r, Q_LO)), float(np.quantile(r, Q_HI))


def fit_bands(pool: pd.DataFrame, horizons, by: str | None, k: float = 30.0, beta: float | str = 0.5,
              min_pairs: int = 200) -> dict:
    """{(h, liq_bucket, extra_bucket): (q10, q90)} plus {(h, None, None): pooled}. Groups shrink toward the horizon's
    pooled quantiles by n_items / (n_items + k). A horizon without `min_pairs` matured pairs borrows the longest
    matured one, scaled by (h / h')^beta."""
    out: dict = {}
    if pool is None or pool.empty:
        return out
    p = pool.copy()
    p["lb"] = _bucket(p["liq"], LIQ_EDGES)
    if by == "tier":
        p["xb"] = _bucket(p["median"].astype(float), TIER_EDGES)
    elif by == "vol":
        p["xb"] = _bucket(p["vol"], VOL_EDGES)
    else:
        p["xb"] = 0
    have = {}
    for h, g in p.groupby("h"):
        if len(g) < min_pairs:
            continue
        have[float(h)] = g
    if not have:
        return out
    groups_all = {}
    for h, g in have.items():
        pq = _quantiles(g["r"].to_numpy(float))
        out[(h, None, None)] = pq
        for (lb, xb), gg in g.groupby(["lb", "xb"]):
            n_items = gg["item"].nunique()
            gq = _quantiles(gg["r"].to_numpy(float))
            w = n_items / (n_items + k)
            out[(h, int(lb), int(xb))] = (w * gq[0] + (1 - w) * pq[0], w * gq[1] + (1 - w) * pq[1])
            groups_all.setdefault((int(lb), int(xb)), {})[h] = out[(h, int(lb), int(xb))]
    lags = sorted(have)
    b = beta
    if beta == "fit":
        if len(lags) >= 2:
            x = np.log(lags)
            y = np.log([out[(h, None, None)][1] - out[(h, None, None)][0] for h in lags])
            b = float(np.clip(np.polyfit(x, y, 1)[0], 0.0, 0.5))
        else:
            b = 0.5
    out["_beta"] = b
    out["_lags"] = lags
    for h in horizons:
        h = float(h)
        if h in have:
            continue
        src = max([l for l in lags if l < h], default=None)
        if src is None:
            continue
        s = (h / src) ** float(b)
        for key in [kk for kk in out if isinstance(kk, tuple) and kk[0] == src]:
            out[(h,) + key[1:]] = (out[key][0] * s, out[key][1] * s)
    return out


# ------------------------------------------------------------------------------------------------ the wrapper
def make(base: str, by: str | None = None, k: float = 30.0, beta: float | str = 0.5, step_h: float | None = None,
         warm_h: float = 0.0, window_h: float = 1.0, pool_h=HORIZONS_ALL):
    step = step_h if step_h is not None else (3.0 if base == "engine" else 1.0)

    def fn(hist, view, now, horizons, env):
        fc = _run_base(base, hist, now, horizons, env, view)
        if fc is None or fc.empty:
            return fc
        fc = fc.copy()
        fc["item"] = fc["item"].astype(int)
        pool = _pool(base, hist, now, env, step, warm_h, window_h, pool_h)
        q = fit_bands(pool, horizons, by, k, beta)
        liq = _liquidity(hist, now)
        fc["liq"] = fc["item"].map(liq).astype(float)
        fc["lb"] = _bucket(fc["liq"], LIQ_EDGES).to_numpy()
        if by == "tier":
            fc["xb"] = _bucket(fc["median"].astype(float), TIER_EDGES).to_numpy()
        elif by == "vol":
            fc["xb"] = _bucket(fc["item"].map(_own_vol(hist, now)).astype(float), VOL_EDGES).to_numpy()
        else:
            fc["xb"] = 0
        lo = np.full(len(fc), np.nan)
        hi = np.full(len(fc), np.nan)
        for i, (h, lb, xb) in enumerate(zip(fc["h"].astype(float), fc["lb"], fc["xb"])):
            v = q.get((h, int(lb), int(xb))) or q.get((h, None, None))
            if v:
                lo[i], hi[i] = v
        has = np.isfinite(lo)
        med = fc["median"].astype(float).to_numpy()
        lo, hi = np.minimum(lo, 0.0), np.maximum(hi, 0.0)
        fc["p10"] = np.where(has, med * np.exp(lo), fc["p10"].astype(float))
        fc["p90"] = np.where(has, med * np.exp(hi), fc["p90"].astype(float))
        fc["band_src"] = np.where(has, "pool", "base")
        return fc.drop(columns=["lb", "xb"])

    fn.__doc__ = f"{base} point, empirical 10/90 residual quantiles by liquidity{' x ' + by if by else ''}"
    return fn


for _b, _n in (("engine", "engine"), ("naive_last", "last"), ("naive_med12", "med12"), ("naive_med24", "med24")):
    globals()[f"bands_{_n}"] = make(_b)
    globals()[f"bands_{_n}_tier"] = make(_b, by="tier")
    globals()[f"bands_{_n}_vol"] = make(_b, by="vol")
    globals()[f"bands_{_n}_fitb"] = make(_b, beta="fit")
    globals()[f"bands_{_n}_nob"] = make(_b, k=1e12)          # pooled only (no buckets): the bucket ablation


# ------------------------------------------------------------------------------------------------ engine_volfix
def _xsec_vol(hist: pd.DataFrame, now: pd.Timestamp, lag_h: int = 24, min_pairs: int = 12):
    """(house vol, per-item vol): robust sd ((q90 - q10) / 2.563) of log changes of hourly mkt over lag_h hours
    (over the longest lag the history allows, scaled by sqrt(lag_h / lag) when shorter)."""
    w = bt._wide(hist)
    lw = np.log(w)
    use = min(lag_h, len(lw) - 1)
    if use < 1:
        return None, pd.Series(dtype=float)
    d = lw - lw.shift(use)
    s = math.sqrt(lag_h / use)
    flat = d.to_numpy().ravel()
    flat = flat[np.isfinite(flat)]
    house = float((np.quantile(flat, 0.9) - np.quantile(flat, 0.1)) / 2.563) * s if len(flat) >= 50 else None
    q90, q10, cnt = d.quantile(0.9), d.quantile(0.1), d.count()
    item = ((q90 - q10) / 2.563 * s).where(cnt >= min_pairs)
    return house, item


def engine_volfix(hist, view, now, horizons, env):
    """The engine's median and band formula; vol_daily missing -> the item's own 24 h change spread (when it has
    12+ pairs) else the house's cross-section, instead of the flat 0.08 fallback."""
    from wowgold.calendar import Calendar
    from wowgold.forecast import VOL_SHRINK, Priors, forecast_items

    hz = tuple(float(h) for h in horizons)
    _, pts = forecast_items(view, hist, env.calendar or Calendar([], []), env.priors or Priors({}),
                            pd.Timestamp(now).to_pydatetime(), env.launch or now.to_pydatetime(), env.drift,
                            horizons=hz, band_scale=env.band_scale, recurring=env.recurring)
    if pts is None or pts.empty:
        return bt._empty()
    lab = {f"+{h}d": h for h in hz}
    pts = pts[pts["label"].isin(lab)].copy()
    house, item_vol = _xsec_vol(hist, now)
    v = view.copy()
    vd = pd.to_numeric(v["vol_daily"], errors="coerce") if "vol_daily" in v else pd.Series(np.nan, index=v.index)
    vol_med = float(vd.clip(0.02, 0.8).median()) if vd.notna().any() else (house if house else 0.08)
    vol = vd.copy()
    miss = vol.isna()
    vol[miss] = item_vol.reindex(v.index[miss]).to_numpy()
    vol = vol.fillna(vol_med).clip(0.02, 0.8)
    own = np.where(pd.to_numeric(v.get("hours"), errors="coerce").fillna(0) >= 72, VOL_SHRINK, VOL_SHRINK / 2)
    vol = np.sqrt(own * vol ** 2 + (1 - own) * vol_med ** 2)
    rw = np.minimum(vol, 0.08)
    noise2 = np.maximum(vol ** 2 - rw ** 2, 0.0)
    thin2 = np.where(v.get("data_quality") == "thin", 0.15 ** 2, 0.0) if "data_quality" in v else 0.0
    per = pd.DataFrame({"rw2": rw ** 2, "noise2": noise2, "thin2": thin2}, index=v.index)
    j = per.reindex(pts["item"].astype(int).to_numpy())
    h = pts["label"].map(lab).to_numpy(float)
    bs = env.band_scale
    effsd = pts["eff_sd"].astype(float).to_numpy() / max(bs, 1e-9)
    sd = bs * np.sqrt(j["rw2"].to_numpy() * np.maximum(h, 0.25) + j["noise2"].to_numpy() + effsd ** 2
                      + j["thin2"].to_numpy())
    med = pts["median"].astype(float).to_numpy()
    p10, p90 = med * np.exp(-1.2816 * sd), med * np.exp(1.2816 * sd)
    ok = np.isfinite(sd)
    return pd.DataFrame({"item": pts["item"].astype(int).to_numpy(), "h": h, "median": med,
                         "p10": np.where(ok, p10, pts["p10"].astype(float)),
                         "p90": np.where(ok, p90, pts["p90"].astype(float))})


# the shrinkage strength and the combined setting (tried after the first run)
for _b, _n in (("engine", "engine"), ("naive_last", "last"), ("naive_med24", "med24")):
    globals()[f"bands_{_n}_k10"] = make(_b, k=10.0, beta="fit")
    globals()[f"bands_{_n}_k100"] = make(_b, k=100.0, beta="fit")
    globals()[f"bands_{_n}_volfit"] = make(_b, by="vol", beta="fit")


# fallback from the nearest matured lag (pairs also kept at 0.75, 1.25, 1.5, 1.75, 2.5 days)
for _b, _n in (("engine", "engine"), ("naive_last", "last"), ("naive_med24", "med24")):
    globals()[f"bands_{_n}_ext"] = make(_b, by="vol", beta="fit", pool_h=HORIZONS_EXT)
    globals()[f"bands_{_n}_extsq"] = make(_b, by="vol", beta=0.5, pool_h=HORIZONS_EXT)
