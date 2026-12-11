#!/usr/bin/env python3
"""Synthetic markets in the archive format, with a known edge (or none), and ablation (SPEC.md, `planted.py`).

Nothing written here is real data. A seeded generator writes `h<house>_<day>.csv.gz` files with the columns of the
real hourly archives (`harness.COLS`), whose texture is fitted to the real houses and stored as aggregate numbers
only in `texture.json` (quantile tables, rates, dynamics parameters: no rows, no item, no price of a real good).
The replay is then run on a market whose answer is known: nothing beyond the known effects, a planted edge of chosen
size, a look-ahead trap, or an edge that flips on a chosen day.

The model, per house h, item i and hour k (log market value):

    x = level_i + house_h + house walk_h,k + rhythm(hour) + s_i W_i,k + s_h,i (F_h,i,k + G_h,i,k) + e_h,i,k
        - beta * supply_h,i,k + planted edges

`W` is the item's walk on every house (with a trend of its own that lasts a day or two and a pull back to its
level), `F` a slowly closing offset of the item on the house, `G` a gap that closes at the fitted hourly rate with
Student-t steps (moves come in jumps), `e` one-hour blips that come back by themselves, `supply` the persistent
part of the pair's listed units (smoothed: a swollen book weighs on the price). `s` scales the slow parts by the
pair's depth (deeper pairs sit closer to the other houses). The observed row is then stale (the same as the hour
before) with the fitted probability for its depth, as most thin goods are. The dynamics are fitted per liquidity
bucket of the item (thin, low, mid, deep: by its median listed units), by simulation with the same code that
generates, against the cross-house deviation's autocovariance and robust spread, the hourly move's spread, tails and
lag-1 autocorrelation, the common move, and the gap and rev rank correlations; then, on the whole generator, the
depth scales against the gap's spread by depth, and four knobs against the four known effects on liquid rows as
the harness measures them (gap, rev, usual, and the supply effect). The book (n, qty, min, p10, p25, p50, d5, d10,
d25, cost10) comes from fitted quantile tables of its ratios to `mkt` and `qty` by the row's depth, the flows
(sold_lo, sold_hi, new_qty) from fitted rates and tables with the daily rhythm, and the snapshot outages (about 7%
of hours, every house at once) from a fitted run process.

API (all deterministic by seed):

    tex = load_texture()                                   # texture.json
    m = make_market(days=5, n_items=600, seed=0, edges=[Edge("new_qty", size=0.05)], trap=Trap("hint"))
    m.frame()                                              # the rows as harness.load returns them
    m.write(directory)                                     # h<house>_<day>.csv.gz files
    m.events, m.static()                                   # the planted truth; a static dict for traders
    texture_stats(df), compare(stats_a, stats_b)           # the texture table (real vs synthetic)
    leak_screen(df, horizon=6)                             # which column knows the future better than the past
    ablate(trader, "new_qty", "shuffle")                   # the trader with one input taken away

    python research/swarm/replay/planted.py fit --dev /tmp/swarm/replay_dev       # refit texture.json
    python research/swarm/replay/planted.py make --out DIR --days 5 --items 600 --edge new_qty:0.05
    python research/swarm/replay/planted.py compare --dev /tmp/swarm/replay_dev   # the real vs synthetic table
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import sys
import types
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))
import harness as H  # noqa: E402

COLS = list(H.COLS)
NUM = [c for c in COLS if c != "ts"]
HOUSES = (111, 113, 114, 116, 117, 120, 124)
EPOCH = H.EPOCH
TEXTURE_PATH = HERE / "texture.json"
BUCKETS = ("thin", "low", "mid", "deep")
BUCKET_QTY = (4.0, 20.0, 100.0)               # item's median listed units (geometric mean over houses): bucket edges
QBINS = (2.0, 4.0, 10.0, 30.0, 100.0, 300.0)   # a row's (or a pair's) listed units: bin edges for the book and flows
QGRID = np.r_[0.005, np.linspace(0.025, 0.975, 39), 0.995]   # quantile tables: these probabilities (no extremes)
PRICE_COLS = ("min", "mkt", "p10", "p25", "p50", "cost10")
BOOK_COLS = ("n", "qty", "d5", "d10", "d25")
FLOW_COLS = ("sold_lo", "sold_hi", "new_qty")
GROUPS = {"price": PRICE_COLS, "book": BOOK_COLS, "flow": FLOW_COLS}
FIRST_ID = 1_000_000                          # synthetic item ids: no real good has one this high
LAGS = (0, 1, 3, 6, 12, 24)
QTY_SLOW = 0.9                                # the supply part of a pair's listed units: its hourly persistence


# ================================================================================================ small numerics
def _phi(z: np.ndarray) -> np.ndarray:
    """Standard normal cdf (Abramowitz-Stegun 7.1.26 for erf, error under 2e-7)."""
    x = np.abs(z) / math.sqrt(2.0)
    t = 1.0 / (1.0 + 0.3275911 * x)
    y = 1.0 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * np.exp(-x * x)
    return 0.5 * (1.0 + np.sign(z) * y)


def _qtable(x, q=QGRID) -> list[float]:
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return [0.0] * len(q)
    return [round(float(v), 5) for v in np.quantile(x, q)]


def _qdraw(table, u: np.ndarray) -> np.ndarray:
    """The quantile table read at probabilities u (linear between the stored points)."""
    return np.interp(u, QGRID, np.asarray(table, dtype=float))


def _clipcorr(a: np.ndarray, b: np.ndarray, clip: float) -> float:
    a, b = np.clip(a, -clip, clip), np.clip(b, -clip, clip)
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 10:
        return float("nan")
    return float(np.corrcoef(a[ok], b[ok])[0, 1])


def _nelder_mead(f, x0, step=0.3, iters=160, tol=1e-6):
    """Plain Nelder-Mead (no scipy in this repository)."""
    n = len(x0)
    pts = [np.asarray(x0, float)] + [np.asarray(x0, float) + step * np.eye(n)[j] for j in range(n)]
    vals = [f(p) for p in pts]
    for _ in range(iters):
        o = np.argsort(vals)
        pts, vals = [pts[j] for j in o], [vals[j] for j in o]
        if abs(vals[-1] - vals[0]) < tol:
            break
        c = np.mean(pts[:-1], axis=0)
        xr = c + (c - pts[-1])
        fr = f(xr)
        if fr < vals[0]:
            xe = c + 2 * (c - pts[-1])
            fe = f(xe)
            pts[-1], vals[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < vals[-2]:
            pts[-1], vals[-1] = xr, fr
        else:
            xc = c + 0.5 * (pts[-1] - c)
            fc = f(xc)
            if fc < vals[-1]:
                pts[-1], vals[-1] = xc, fc
            else:
                pts = [pts[0]] + [pts[0] + 0.5 * (p - pts[0]) for p in pts[1:]]
                vals = [vals[0]] + [f(p) for p in pts[1:]]
    j = int(np.argmin(vals))
    return pts[j], vals[j]


# ================================================================================================ panels
def _panel(df: pd.DataFrame, col: str, houses, items, t0: int, T: int) -> np.ndarray:
    """[house, item, hour] array of one column (NaN where there is no row)."""
    a = np.full((len(houses), len(items), T), np.nan)
    hi = pd.Index(houses).get_indexer(df["house"].to_numpy())
    ii = pd.Index(items).get_indexer(df["item"].to_numpy())
    kk = df["t"].to_numpy() - t0
    ok = (hi >= 0) & (ii >= 0) & (kk >= 0) & (kk < T)
    a[hi[ok], ii[ok], kk[ok]] = df[col].to_numpy(dtype=float)[ok]
    return a


def _dev(X: np.ndarray) -> np.ndarray:
    """Cross-house deviation: log price less the house-hour median, less the item-hour median over houses."""
    with np.errstate(all="ignore"), _quiet():
        D = X - np.nanmedian(X, axis=1, keepdims=True)
        return D - np.nanmedian(D, axis=0, keepdims=True)


class _quiet:
    def __enter__(self):
        import warnings
        self._w = warnings.catch_warnings()
        self._w.__enter__()
        warnings.simplefilter("ignore")

    def __exit__(self, *a):
        self._w.__exit__(*a)


def _moments(X: np.ndarray) -> np.ndarray:
    """The dynamics' target: autocovariance of the cross-house deviation at LAGS, the hourly move's spread, its
    lag-1 autocorrelation, its tail (q99 / q75 of the non-zero moves), the spread of the common move, and the
    deviation's robust spread (1.4826 x median absolute), and two rank correlations with the next 6 hours' move, per
    house and hour: of the gap (minus the deviation) and of the last 6 hours' fall (the harness's gap and rev)."""
    D = np.clip(_dev(X), -1.5, 1.5)
    out = []
    for L in LAGS:
        a, b = D[:, :, : D.shape[2] - L], D[:, :, L:]
        ok = np.isfinite(a) & np.isfinite(b)
        out.append(float(np.mean(a[ok] * b[ok])) if ok.any() else 0.0)
    r = np.clip(X[:, :, 1:] - X[:, :, :-1], -1.0, 1.0)
    ok = np.isfinite(r)
    out.append(float(np.std(r[ok])) if ok.any() else 0.0)
    out.append(_clipcorr(r[:, :, :-1].ravel(), r[:, :, 1:].ravel(), 1.0))
    nz = np.abs(r[ok])
    nz = nz[nz > 1e-9]
    out.append(float(np.quantile(nz, 0.99) / max(np.quantile(nz, 0.75), 1e-9)) if len(nz) > 50 else 0.0)
    with _quiet():
        C = np.nanmedian(X, axis=0)
    rc = np.clip(C[:, 1:] - C[:, :-1], -1.0, 1.0)
    out.append(float(np.std(rc[np.isfinite(rc)])) if np.isfinite(rc).any() else 0.0)
    dd = D[np.isfinite(D)]
    out.append(float(1.4826 * np.median(np.abs(dd))) if len(dd) else 0.0)
    h = 6
    fw = X[:, :, 2 * h:] - X[:, :, h:-h]
    bw = X[:, :, h:-h] - X[:, :, :-2 * h]
    out.append(_rank_ic(-D[:, :, h:-h], fw))       # the gap closes (as the harness's gap ic, every row of the panel)
    out.append(_rank_ic(-bw, fw))                  # an own move comes back (or not): the harness's rev ic
    return np.array(out)


def _rank_ic(a: np.ndarray, b: np.ndarray, min_n: int = 10) -> float:
    """Mean over (house, hour) of the Spearman correlation across items of two [H, I, T] arrays."""
    ok = np.isfinite(a) & np.isfinite(b)
    a, b = np.where(ok, a, np.inf), np.where(ok, b, np.inf)
    ra = np.argsort(np.argsort(a, axis=1), axis=1).astype(float)
    rb = np.argsort(np.argsort(b, axis=1), axis=1).astype(float)
    n = ok.sum(axis=1, keepdims=True).astype(float)
    ra, rb = np.where(ok, ra, np.nan), np.where(ok, rb, np.nan)
    with _quiet(), np.errstate(all="ignore"):
        ra -= (n - 1) / 2
        rb -= (n - 1) / 2
        c = np.nansum(ra * rb, axis=1) / np.sqrt(np.nansum(ra * ra, axis=1) * np.nansum(rb * rb, axis=1))
    c = c[(n[:, 0, :] >= min_n) & np.isfinite(c)]
    return float(np.mean(c)) if len(c) else 0.0


# ================================================================================================ the generator's core
def _outages(rng, T: int, p_start: float, mean_len: float) -> np.ndarray:
    """live[k]: the snapshot of hour k exists (common to every house, as the collector's outages are)."""
    live = np.ones(T, dtype=bool)
    k = 1
    while k < T:
        if rng.random() < p_start:
            n = 1 + rng.geometric(1.0 / max(mean_len, 1.0)) - 1
            live[k:k + n] = False
            k += n
        k += 1
    return live


def _presence(rng, on: np.ndarray, pi: np.ndarray, enter: np.ndarray, live: np.ndarray) -> np.ndarray:
    """[H, I, T] listed or not: a two-state chain per (house, item) at the bucket's stationary share and entry rate."""
    Hn, In = on.shape
    T = len(live)
    pi = np.broadcast_to(np.clip(pi, 1e-3, 1.0), (Hn, In))
    enter = np.broadcast_to(enter, (Hn, In))
    leave = np.clip(enter * (1 - pi) / pi, 0.0, 1.0)
    p = np.zeros((Hn, In, T), dtype=bool)
    cur = rng.random((Hn, In)) < pi
    for k in range(T):
        if k:
            u = rng.random((Hn, In))
            cur = np.where(cur, u >= leave, u < enter)
        p[:, :, k] = cur & on & live[k]
    return p


def _stale_carry(lat: np.ndarray, stale: np.ndarray, present: np.ndarray) -> np.ndarray:
    """Observed = the latent, except on a stale row (listed the hour before, too) where it is last hour's observed."""
    obs = lat.copy()
    for k in range(1, lat.shape[2]):
        keep = stale[:, :, k] & present[:, :, k - 1]
        obs[:, :, k] = np.where(keep, obs[:, :, k - 1], lat[:, :, k])
    return obs


def _price_latent(rng, Hn: int, In: int, T: int, p: dict) -> dict:
    """The parts of the log price that the dynamics fit sets: the item's common walk W (normal steps, sw, around a
    trend of its own with spread mu that lasts (rho_d per hour) and a pull kappa back to the item's level: some goods
    fall for a day or two, some climb, and both come back), a slow
    offset F of the item on the house (AR(1), sF and rhoF, Student-t with nuF: the gap that hardly closes), a closing gap G (AR(1), sG and
    rho, Student-t steps with nuG: moves come in jumps), and blips e (with probability pb an hour, Student-t of scale
    se, gone the next hour: the noise that comes back by itself; the hour after a blip is never stale)."""
    rd, kw = p.get("rho_d", 1.0), p.get("kappa", 0.0)
    d = rng.normal(0, p.get("mu", 0.0), In)                         # the item's own trend (log per hour)
    dsh = rng.normal(0, p.get("mu", 0.0) * math.sqrt(max(1 - rd ** 2, 0.0)), (In, T))
    eps = rng.normal(0, p["sw"], (In, T))
    W = np.empty((In, T))
    w = np.zeros(In)
    for k in range(T):
        d = rd * d + dsh[:, k] if k else d
        w = (1 - kw) * w + d + eps[:, k]
        W[:, k] = w

    def ar(sd, rho, nu):
        x = np.empty((Hn, In, T))
        tn = lambda shape: rng.standard_t(nu, shape) / math.sqrt(nu / (nu - 2.0))     # noqa: E731
        x[:, :, 0] = sd * tn((Hn, In))
        sh = sd * math.sqrt(max(1 - rho ** 2, 1e-9)) * tn((Hn, In, T))
        for k in range(1, T):
            x[:, :, k] = rho * x[:, :, k - 1] + sh[:, :, k]
        return x

    F = ar(p["sF"], p["rhoF"], p["nuF"])
    G = ar(p["sG"], p["rho"], p["nuG"])
    blip = rng.random((Hn, In, T)) < p["pb"]
    e = np.where(blip, p["se"] * rng.standard_t(3.0, (Hn, In, T)) / math.sqrt(3.0), 0.0)
    after = np.zeros_like(blip)
    after[:, :, 1:] = blip[:, :, :-1]
    return {"W": W, "F": F, "G": G, "e": e, "after_blip": after}


DYN = ("sF", "rhoF", "sG", "rho", "nuG", "se", "pb", "sw", "nuF", "mu")


def _dyn_params(theta) -> dict:
    th = dict(zip(DYN, theta))
    sig = lambda v: 1 / (1 + math.exp(-v))     # noqa: E731
    return {"sF": math.exp(th["sF"]), "rhoF": 0.95 + 0.05 * sig(th["rhoF"]), "sG": math.exp(th["sG"]),
            "rho": sig(th["rho"]), "nuG": 2.2 + math.exp(th["nuG"]), "se": math.exp(th["se"]), "pb": sig(th["pb"]),
            "sw": math.exp(th["sw"]), "nuF": 2.2 + math.exp(th["nuF"]), "mu": math.exp(th["mu"])}


def _theta(p: dict) -> np.ndarray:
    lg = lambda v: math.log(v / (1 - v))     # noqa: E731
    return np.array([math.log(p["sF"]), lg((p["rhoF"] - 0.95) / 0.05), math.log(p["sG"]), lg(p["rho"]),
                     math.log(max(p["nuG"] - 2.2, 1e-3)), math.log(p["se"]), lg(p["pb"]), math.log(p["sw"]),
                     math.log(max(p["nuF"] - 2.2, 1e-3)), math.log(p["mu"])])


def _sim_bucket(p: dict, b: dict, Hn: int, In: int, live: np.ndarray, seed: int, level_sd: float = 1.0) -> np.ndarray:
    """A bucket's observed log prices alone (for the dynamics fit): presence, staleness and the fitted parts."""
    rng = np.random.default_rng(seed)
    T = len(live)
    on = rng.random((Hn, In)) < b["p_on"]
    on[0] |= ~on.any(axis=0)
    pres = _presence(rng, on, np.full(In, b["presence"]), np.full(In, b["enter"]), live)
    lat = _price_latent(rng, Hn, In, T, p)
    X = rng.normal(0, level_sd, In)[None, :, None] + lat["W"][None] + lat["F"] + lat["G"] + lat["e"]
    stale = (rng.random((Hn, In, T)) < b["stale_px"]) & ~lat["after_blip"]
    obs = _stale_carry(X, stale, pres)
    return np.where(pres, obs, np.nan)


# ================================================================================================ fitting
def _buckets_of(lq: np.ndarray) -> np.ndarray:
    return np.searchsorted(np.log(BUCKET_QTY), lq, side="right")


def _presence_fit(d: pd.DataFrame, hb: pd.DataFrame, live_t: np.ndarray, t0: int) -> dict:
    if len(hb) == 0:
        return {"presence": 0.5, "enter": 0.1}
    c = d[d["t"] > t0]
    trans_in = int((~c["cont"]).sum())
    absent_hours = (live_t.sum() - 1) * len(hb) - c["cont"].sum() - trans_in
    return {"presence": float(hb["rows"].mean() / live_t.sum()),
            "enter": float(min(max(trans_in / max(absent_hours, 1), 1e-3), 1.0))}


def fit_texture(df: pd.DataFrame, sim_items: int = 300, seed: int = 0, verbose: bool = False) -> dict:
    """Every parameter of the generator, from the real archives (harness.load's frame). Aggregates only."""
    df = df[(df["mkt"] > 0) & (df["mkt"] < 1e9)].copy()
    houses = sorted(int(h) for h in df["house"].unique())
    t0, t1 = int(df["t"].min()), int(df["t"].max())
    T = t1 - t0 + 1
    live_t = np.zeros(T, dtype=bool)
    live_t[np.unique(df["t"].to_numpy()) - t0] = True
    runs = np.diff(np.r_[0, (~live_t).astype(int), 0])
    n_runs = int((runs == 1).sum())
    tex: dict = {"version": 1, "fitted_on": {"houses": len(houses), "hours": int(T), "live_hours": int(live_t.sum())},
                 "outage": {"p_start": n_runs / max(int(live_t.sum()), 1),
                            "mean_len": float((~live_t).sum() / max(n_runs, 1))}}

    df["lq"] = np.log(df["qty"].clip(lower=1))
    df["lp"] = np.log(df["mkt"].astype(float))
    hi = df.groupby(["house", "item"]).agg(lq=("lq", "median"), lp=("lp", "median"), rows=("t", "size"))
    item_lq = hi["lq"].groupby("item").mean()
    item_lp = hi["lp"].groupby("item").mean()
    tex["liquidity"] = {"item_lq": _qtable(item_lq)}
    res_q = hi["lq"] - item_lq.reindex(hi.index.get_level_values("item")).to_numpy()
    house_q = res_q.groupby("house").median()
    tex["liquidity"]["house_offset"] = {str(h): round(float(v), 4) for h, v in house_q.items()}
    r2 = res_q - house_q.reindex(res_q.index.get_level_values("house")).to_numpy()
    tex["liquidity"]["pair_sd"] = float(1.4826 * np.median(np.abs(r2)))
    res_p = hi["lp"] - item_lp.reindex(hi.index.get_level_values("item")).to_numpy()
    tex["house_level"] = {str(h): round(float(v), 4) for h, v in res_p.groupby("house").median().items()}

    bucket = pd.Series(_buckets_of(item_lq.to_numpy()), index=item_lq.index)
    df["b"] = bucket.reindex(df["item"]).to_numpy()
    hi["b"] = bucket.reindex(hi.index.get_level_values("item")).to_numpy()
    df = df.sort_values(["house", "item", "t"]).reset_index(drop=True)
    g = df.groupby(["house", "item"], sort=False)
    prev_t = g["t"].shift(1)
    live_list = np.flatnonzero(live_t) + t0
    prev_live = pd.Series(np.r_[-10**6, live_list[:-1]], index=live_list)
    df["cont"] = (prev_t == df["t"].map(prev_live)).to_numpy()
    for c in ("lq", "lp", "n", "qty", "mkt"):
        df[c + "_prev"] = g[c].shift(1)
    df["row_same"] = df["cont"] & (df["qty"] == df["qty_prev"]) & (df["n"] == df["n_prev"]) & (df["mkt"] == df["mkt_prev"])
    df["px_same"] = df["cont"] & (df["mkt"] == df["mkt_prev"])

    # the daily rhythm: price (deep and mid goods), sales and new listings, by UTC hour
    hod = (df["t"] % 24).to_numpy()
    df["hod"] = hod
    liqb = df["b"] >= 2
    dd = df.loc[liqb, ["house", "item", "t", "hod", "lp"]]
    dd = dd.assign(x=dd["lp"] - dd.groupby(["house", "item"])["lp"].transform("mean"))
    hh = dd.groupby(["house", "t", "hod"])["x"].median().reset_index()
    prof = hh.groupby("hod")["x"].mean()
    prof = prof - prof.mean()
    act = {}
    for c in ("sold_lo", "new_qty"):
        s = df[df[c] >= 0].groupby(["house", "t", "hod"])[c].sum().reset_index()
        s[c] = s[c] / s.groupby("house")[c].transform("mean")
        a = s.groupby("hod")[c].mean()
        act[c] = [round(float(v), 4) for v in (a / a.mean()).reindex(range(24)).fillna(1.0)]
    tex["rhythm"] = {"price": [round(float(v), 5) for v in prof.reindex(range(24)).fillna(0.0)],
                     "sold": act["sold_lo"], "new": act["new_qty"]}
    hm = hh.groupby(["house", "t"])["x"].first().reset_index()
    hm = hm.sort_values(["house", "t"])
    dh = hm.groupby("house")["x"].diff()
    dprof = (prof.reindex(hm["t"] % 24).to_numpy() - prof.reindex((hm["t"] - 1) % 24).to_numpy())
    resid = (dh - dprof).dropna()
    tex["house_walk"] = {"sd": float(max(1.4826 * np.median(np.abs(resid - resid.median())), 1e-4)),
                         "drift": float(resid.mean())}

    # rows by their listed units: staleness, the book's shape, the flows
    df["qb"] = np.searchsorted(np.log(QBINS), df["lq"].to_numpy(), side="right")
    df["qb_prev"] = np.searchsorted(np.log(QBINS), df["lq_prev"].fillna(0).to_numpy(), side="right")
    tex["rows"] = []
    for qb in range(len(QBINS) + 1):
        d = df[df["qb"] == qb]
        cc = d[d["cont"]]
        r: dict = {"stale_row": float(cc["row_same"].mean()), "stale_px": float(cc["px_same"].mean())}
        mk = d["mkt"].astype(float)
        ratios = {"min": np.log(d["min"] / mk), "p10": np.log(d["p10"] / mk), "p25": np.log(d["p25"] / mk),
                  "p50": np.log(d["p50"] / mk), "d5": d["d5"] / d["qty"], "d10": d["d10"] / d["qty"],
                  "d25": d["d25"] / d["qty"], "cost10": np.log(d["cost10"] / (d["d10"].clip(lower=1) * d["min"]))}
        r["book"] = {k: _qtable(v.clip(-3, 3)) for k, v in ratios.items()}
        sp = ratios["p50"].rank(pct=True)
        dp = ratios["d10"].rank(pct=True)
        r["book_icc"] = float(np.var(sp.groupby([d["house"], d["item"]]).transform("mean")) / max(np.var(sp), 1e-9))
        r["book_corr"] = float(np.nan_to_num(np.corrcoef(sp, dp)[0, 1])) if len(d) > 10 else 0.0
        f = d[(d["sold_lo"] >= 0) & d["cont"] & ~d["row_same"]]
        sf = cc[cc["row_same"] & (cc["sold_lo"] >= 0)]
        r["stale_flows"] = {"p_sold": float((sf["sold_lo"] > 0).mean()), "p_new": float((sf["new_qty"] > 0).mean()),
                            "p_hi": float((sf["sold_hi"] > sf["sold_lo"]).mean())}
        s_pos = f[f["sold_lo"] > 0]
        hi_pos = f[f["sold_hi"] > f["sold_lo"]]
        r["sold"] = {"p": float((f["sold_lo"] > 0).mean()),
                     "frac": _qtable(np.log(s_pos["sold_lo"] / (s_pos["qty_prev"].clip(lower=1)))),
                     "p_hi": float((f["sold_hi"] > f["sold_lo"]).mean()),
                     "hi_frac": _qtable(np.log((hi_pos["sold_hi"] - hi_pos["sold_lo"]) / hi_pos["qty_prev"].clip(lower=1)))}
        n_pos = f[f["new_qty"] > 0]
        r["new"] = {"p": float((f["new_qty"] > 0).mean()), "frac": _qtable(np.log(n_pos["new_qty"] / n_pos["qty"].clip(lower=1)))}
        tex["rows"].append(r)

    # (house, item) pairs by their median listed units: how often listed, how fast an absent one comes back
    hi["pb"] = np.searchsorted(np.log(QBINS), hi["lq"].to_numpy(), side="right")
    df["pb"] = hi["pb"].reindex(pd.MultiIndex.from_frame(df[["house", "item"]])).to_numpy()
    tex["pairs"] = [_presence_fit(df[df["pb"] == j], hi[hi["pb"] == j], live_t, t0) for j in range(len(QBINS) + 1)]

    tex["buckets"] = {}
    n_items_total = len(item_lq)
    for bi, name in enumerate(BUCKETS):
        d = df[df["b"] == bi]
        hb = hi[hi["b"] == bi]
        items_b = np.sort(hb.index.get_level_values("item").unique())
        if len(items_b) == 0:
            continue
        b: dict = {"share": len(items_b) / n_items_total,
                   "p_on": len(hb) / (len(items_b) * len(houses)),
                   "level": _qtable(item_lp.reindex(items_b))}
        b.update(_presence_fit(d, hb, live_t, t0))
        cc = d[d["cont"]]
        b["stale_px"] = float(cc["px_same"].mean())
        dq = d["lq"] - d.groupby(["house", "item"])["lq"].transform("mean")
        dqp = dq.groupby([d["house"], d["item"]]).shift(1)
        ok = d["cont"]
        sdq = float(np.std(dq))
        obs_ac = float(np.corrcoef(dq[ok], dqp[ok])[0, 1]) if ok.sum() > 10 else 0.5
        st_ = float(cc["row_same"].mean())
        lo, hi_ = 0.0, 0.999                 # the latent AR(1) whose stale-held reading has the observed lag-1 corr
        for _ in range(40):
            mid = (lo + hi_) / 2
            v = st_ + (1 - st_) * mid * (1 - st_) / (1 - st_ * mid)
            lo, hi_ = (mid, hi_) if v < obs_ac else (lo, mid)
        ac1 = (lo + hi_) / 2
        # supply (an AR(1) of QTY_SLOW an hour, what the price answers to) and churn (gone the next hour: listings
        # cancelled and posted again), mixed to the lag-1 correlation; the lag-24 one is kept for the record
        q24 = d[["house", "item", "t"]].assign(v=dq.to_numpy())
        j24 = q24.merge(q24.assign(t=q24["t"] + 24), on=["house", "item", "t"], suffixes=("", "_b"))
        ac24 = float(np.corrcoef(j24["v"], j24["v_b"])[0, 1]) if len(j24) > 10 else 0.0
        w_slow = float(np.clip(ac1 / QTY_SLOW, 0.0, 1.0))
        b["qty"] = {"sd": sdq, "ac1": round(ac1, 4), "ac1_observed": obs_ac, "ac24_observed": round(ac24, 4),
                    "w_slow": round(w_slow, 4), "rho_fast": 0.0}
        ln, lq = np.log(d["n"].clip(lower=1)), d["lq"]
        A = np.vstack([np.ones(len(d)), lq]).T
        coef, *_ = np.linalg.lstsq(A, ln, rcond=None)
        b["n"] = {"a": float(coef[0]), "b": float(coef[1]), "sd": float(np.std(ln - A @ coef))}
        tex["buckets"][name] = b

        # the price dynamics, by simulation: the bucket's own items on their own panel against the same moments
        X = _panel(d, "lp", houses, items_b, t0, T)
        target = _moments(X)
        b["moments_real"] = [round(float(v), 6) for v in target]
        Hn = len(houses)
        In = min(len(items_b), sim_items)
        lv = live_t.copy()
        p0 = {"sF": math.sqrt(max(target[5] * 0.8, 1e-6)), "rhoF": 0.99, "sG": math.sqrt(max(target[0] * 0.5, 1e-6)),
              "rho": 0.9, "nuG": 3.0, "se": max(target[6], 1e-3), "pb": 0.05, "sw": max(target[9] / 4, 1e-4),
              "nuF": 3.0, "mu": 0.003}
        wts = np.r_[np.full(len(LAGS), 1.0 / max(target[0], 1e-6)), 1.0 / max(target[6], 1e-6), 3.0,
                    1.0 / max(target[8], 1e-6), 1.0 / max(target[9], 1e-6), 2.0 / max(target[10], 1e-6), 30.0, 30.0]

        def loss(th, _lv=lv, _b=b, _Hn=Hn, _In=In, _target=target, _w=wts):
            try:
                pm = _dyn_params(th)
            except OverflowError:
                return 1e9
            m = _moments(_sim_bucket(pm, _b, _Hn, _In, _lv, seed + 17))
            return float(np.sum(((m - _target) * _w) ** 2))

        th, val = _nelder_mead(loss, _theta(p0), step=0.6, iters=400)
        b["dyn"] = {k: round(v, 6) for k, v in _dyn_params(th).items()}
        b["moments_sim"] = [round(float(v), 6) for v in _moments(_sim_bucket(b["dyn"], b, Hn, In, lv, seed + 99))]
        b["fit_loss"] = round(val, 6)
        if verbose:
            print(name, len(items_b), b["dyn"], "\n  real", b["moments_real"], "\n  sim ", b["moments_sim"], file=sys.stderr)
    for b in tex["buckets"].values():
        b["dyn_fit"] = dict(b["dyn"])
    calibrate(tex, df, seed=seed, verbose=verbose)
    return tex


def calibrate(tex: dict, df: pd.DataFrame, seed: int = 0, verbose: bool = False) -> dict:
    """The whole-generator stages of the fit (from each bucket's own fit, `dyn_fit`): the depth scales against the
    gap's spread by depth, then the four knobs against the known effects, in turn."""
    for b in tex["buckets"].values():
        b["dyn"] = dict(b["dyn_fit"])
    tex["gap_scale"] = [1.0] * (len(QBINS) + 1)
    _calibrate_gap_scale(tex, df, seed=seed, verbose=verbose)
    known = _known_stats(df)
    base = {b: dict(tex["buckets"][b]["dyn_fit"]) for b in tex["buckets"]}
    x = np.zeros(len(KNOWN_TARGETS))
    for rounds, iters in ((2, 35), (3, 20)):          # the known effects and the gap's spread, in turn
        x = _calibrate_known(tex, known, base, x, seed=seed, iters=iters, verbose=verbose)
        _calibrate_gap_scale(tex, df, seed=seed, rounds=rounds, verbose=verbose)
    tex["known_fit"] = {k: round(float(v), 4) for k, v in
                        _known_stats(make_market(days=5, n_items=1000, seed=seed + 777, texture=tex).frame()).items()}
    return tex


KNOWN_TARGETS = ("gap_ic6", "rev_ic6", "usual_ic6", "qty_ic6")


def _calibrate_known(tex: dict, real: dict, base: dict, x0: np.ndarray, seed: int = 0, iters: int = 5,
                     verbose: bool = False) -> np.ndarray:
    """The known effects on liquid rows, as the harness measures them at 6 h (gap, rev, usual) and the supply
    effect (units above their own past mean: the price falls), by four knobs on the whole generator: the closing
    gap's speed (1 - rho, mid and deep goods), the spread of the items' own trends (mu, mid and deep), the pull of an
    item back to its level (kappa) and the price's response to its own units (beta). The bucket fit reads every row
    of a bucket; the trade happens on the liquid ones, where the real gap closes, a price under its own past comes
    back, a good's last six hours say nothing (they trend as much as they revert), and a swollen book weighs on the
    price. Nelder-Mead on the whole generator (one seed, so the same knobs give the same numbers); trends here last
    about two days (rho_d)."""
    target = np.array([real[k] for k in KNOWN_TARGETS])
    tex["rho_d"] = 0.98

    def knobs(x):
        """closing-speed and trend multipliers within 1/8 .. 8, kappa within 0 .. 0.1 an hour, beta within 0 .. 2"""
        c = np.clip(x, -2.08, 2.08)
        return (math.exp(c[0]), math.exp(c[1]), 0.1 / (1 + math.exp(-(x[2] - 2.944))), 2.0 / (1 + math.exp(-(x[3] - 2.2))))

    def setx(x):
        cs, tr, kap, beta = knobs(x)
        for b, d in base.items():
            liq = b in ("mid", "deep")
            tex["buckets"][b]["dyn"] = {**d, "rho": max(1 - (1 - d["rho"]) * (cs if liq else 1.0), 0.0),
                                        "mu": d["mu"] * (tr if liq else 1.0), "rho_d": tex["rho_d"], "kappa": kap}
        tex["beta"] = beta

    def run(x):
        setx(x)
        st = _known_stats(make_market(days=5, n_items=1000, seed=seed + 777, texture=tex).frame())
        return np.array([st[k] for k in KNOWN_TARGETS])

    def loss(x):
        f = run(x)
        err = float(np.sum((f - target) ** 2))
        if verbose:
            print("known", np.round(knobs(x), 4), np.round(f, 4), round(err, 5), file=sys.stderr)
        return err

    x, _ = _nelder_mead(loss, np.array(x0, dtype=float), step=0.5, iters=iters, tol=2e-5)
    setx(x)
    cs, tr, kap, beta = knobs(x)
    tex["known_calibration"] = {"closing_speed": round(cs, 4), "trend_spread": round(tr, 4), "kappa": round(kap, 5),
                                "beta": round(beta, 4)}
    return x


def _known_stats(df: pd.DataFrame, horizon: int = 6) -> dict:
    """gap, rev, usual and qty ic at `horizon` on liquid rows (the four known effects the generator is tuned to)."""
    df = df[(df["mkt"] > 0) & (df["mkt"] < 1e9)].sort_values(["house", "item", "t"]).reset_index(drop=True)
    keys = ["house", "item", "t"]
    y = _y(df, horizon)
    out = {}
    lp = np.log(df["mkt"].astype(float))
    out[f"gap_ic{horizon}"] = _ic(y.merge(df[keys].assign(s=_gap_all(df).to_numpy()), on=keys))
    b = df[keys].assign(lp=lp.to_numpy())
    pj = b.merge(b.assign(t=b["t"] + horizon).rename(columns={"lp": "lpb"}), on=keys)
    out[f"rev_ic{horizon}"] = _ic(y.merge(pj[keys].assign(s=(pj["lpb"] - pj["lp"]).to_numpy()), on=keys))
    out[f"usual_ic{horizon}"] = _ic(y.merge(H.usual_table(df).rename(columns={"usual": "s"}), on=keys))
    lq = np.log1p(df["qty"].astype(float))
    out[f"qty_ic{horizon}"] = _ic(y.merge(df[keys].assign(s=(lq - _past_mean(lq, df)).to_numpy()), on=keys))
    return out


def _gap_sd_by_pair_bin(df: pd.DataFrame) -> np.ndarray:
    """Robust spread (1.4826 x median absolute) of the harness's gap, by the pair's median-units bin."""
    d = df[(df["mkt"] > 0) & (df["mkt"] < 1e9)].sort_values(["house", "t", "item"]).reset_index(drop=True)
    g = _gap_all(d)
    lq = np.log(d.groupby(["house", "item"])["qty"].transform("median").clip(lower=1))
    pb = np.searchsorted(np.log(QBINS), lq.to_numpy(), side="right")
    out = np.full(len(QBINS) + 1, np.nan)
    for j in range(len(out)):
        x = g[(pb == j)].dropna()
        if len(x) > 100:
            out[j] = 1.4826 * float(np.median(np.abs(x)))
    return out


def _calibrate_gap_scale(tex: dict, df: pd.DataFrame, seed: int = 0, rounds: int = 3, verbose: bool = False) -> None:
    """The price's slow parts scaled per pair bin (F and G by the pair's bin, the item's walk by the mean over its
    houses; the blips e are not) so that the gap's robust spread by pair depth is the real one (deeper pairs sit closer to the other houses
    and move less): measured on the whole generator, a few rounds."""
    real = _gap_sd_by_pair_bin(df)
    for _ in range(rounds):
        m = make_market(days=5, n_items=1500, seed=seed + 4242, texture=tex)
        syn = _gap_sd_by_pair_bin(m.frame())
        ratio = np.where(np.isfinite(real) & np.isfinite(syn) & (syn > 0), real / syn, 1.0)
        tex["gap_scale"] = [round(float(a * r), 4) for a, r in zip(tex["gap_scale"], ratio)]
        if verbose:
            print("gap scale", tex["gap_scale"], "real", np.round(real, 3), "synthetic", np.round(syn, 3), file=sys.stderr)


def load_texture(path: str | Path | None = None) -> dict:
    return json.loads(Path(path or TEXTURE_PATH).read_text(encoding="utf-8"))


# ================================================================================================ planting
@dataclass
class Edge:
    """A planted edge: on a share `rate` of liquid-enough (house, item, hour) rows the `signal` fires at hour k and the
    item's price on that house rises by `size` (log) over the next `horizon` hours, then fades with `half_life`.
    signal: "new_qty" (a burst of new listings, `mult` x the book), "sold" (a burst of sales), "qty_drop" (the book
    thins by `mult`), "none" (the price moves with no visible cause: an edge nobody can see, for the null checks).
    From market day `break_day` on (YYYY-MM-DD) the response is multiplied by `after` (-1: the edge flips)."""
    signal: str = "new_qty"
    size: float = 0.05
    horizon: int = 6
    rate: float = 0.01
    mult: float = 1.0
    half_life: float = 12.0
    min_bucket: int = 2
    break_day: str | None = None
    after: float = -1.0
    name: str = ""


@dataclass
class Trap:
    """A look-ahead trap: a column whose value at hour k carries the price move from k to k + horizon.
    column "hint" (default) is an extra column (the archives' readers that keep to harness.COLS drop it; m.frame()
    keeps it when asked); any column of harness.COLS is overwritten in place (counts keep their order:
    sold_hi >= sold_lo, d25 >= d10 ...). `strength` 1: the hint is the move itself plus noise of the same size."""
    column: str = "hint"
    horizon: int = 6
    strength: float = 1.0


@dataclass
class Market:
    houses: list
    items: np.ndarray
    buckets: np.ndarray
    start: pd.Timestamp
    t0: int
    rows: pd.DataFrame                    # harness.load's form (+ "hint" when a trap adds it)
    latent: np.ndarray                    # [H, I, T] log price before staleness (the truth)
    events: pd.DataFrame                  # planted edge events: house, item, t, edge, size (signed, after a break)
    params: dict = field(default_factory=dict)

    def frame(self, trap: bool = True) -> pd.DataFrame:
        f = self.rows
        if not trap and "hint" in f.columns:
            f = f.drop(columns="hint")
        return f.copy()

    def static(self) -> dict:
        rng = np.random.default_rng(self.params.get("seed", 0) + 5)
        med = self.rows.groupby("item")["mkt"].median()
        vend = {int(i): float(round(v * 0.25)) for i, v in med.items() if rng.random() < 0.1}
        meta = {int(i): {"id": int(i), "name": f"synthetic {BUCKETS[b]} {int(i)}", "class": "synthetic"}
                for i, b in zip(self.items, self.buckets)}
        return {"recipes": [], "vendor": vend, "meta": meta}

    def write(self, directory, extra: bool = True) -> list[Path]:
        """One `h<house>_<market day>.csv.gz` per house and day, stamped :26 past the hour as the collector's are.
        Extra columns (the trap's `hint`) are written after harness.COLS when `extra`."""
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        f = self.rows.copy()
        ts = EPOCH + pd.to_timedelta(f["t"].astype(np.int64), unit="h")
        f["ts"] = (ts + pd.Timedelta(minutes=26)).dt.strftime("%Y-%m-%dT%H:%MZ")
        f["day"] = (ts - pd.Timedelta(hours=10)).dt.strftime("%Y-%m-%d")
        cols = COLS + ([c for c in f.columns if c == "hint"] if extra else [])
        ints = [c for c in NUM if c != "item"]
        out = []
        for (house, day), g in f.groupby(["house", "day"]):
            g = g.sort_values(["t", "item"])[cols].copy()
            for c in ints:
                g[c] = g[c].round().astype(np.int64)
            p = directory / f"h{int(house)}_{day}.csv.gz"
            with open(p, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
                gz.write(g.to_csv(index=False).encode("utf-8"))     # mtime 0: the same market, the same bytes
            out.append(p)
        return out


def make_market(days: int = 5, n_items: int = 600, seed: int = 0, houses=HOUSES, start: str = "2026-11-27 10:00",
                texture: dict | None = None, edges=(), trap: Trap | None = None, liquid_share: float | None = None,
                known: float = 1.0) -> Market:
    """A synthetic market. `liquid_share`: the share of items drawn from the mid and deep buckets (None: as fitted).
    `known`: multiplies every known effect (the gaps' closing rates, the items' trends and their pull back to their
    level, the blips, the price's response to its own units); 0: a null market, the gaps are there but never close
    and every price is a plain random walk: nothing in the rows says anything about the next hours."""
    tex = texture or load_texture()
    rng = np.random.default_rng(seed)
    houses = list(houses)
    Hn, In, T = len(houses), int(n_items), 24 * int(days)
    t0 = int((pd.Timestamp(start) - EPOCH).total_seconds() // 3600)
    hod = (t0 + np.arange(T)) % 24
    items = np.arange(FIRST_ID, FIRST_ID + In)

    # items: liquidity, bucket, level
    if liquid_share is None:
        u = rng.random(In)
    else:
        thr = float(np.interp(math.log(BUCKET_QTY[1]), tex["liquidity"]["item_lq"], QGRID))
        deep = rng.random(In) < liquid_share
        u = np.where(deep, thr + (1 - thr) * rng.random(In), thr * rng.random(In))
    lq_item = _qdraw(tex["liquidity"]["item_lq"], u)
    present_b = [b for b in BUCKETS if b in tex["buckets"]]
    bk = np.clip(_buckets_of(lq_item), 0, len(present_b) - 1)
    B = [tex["buckets"][present_b[j]] for j in range(len(present_b))]
    R, P_ = tex["rows"], tex["pairs"]
    nb = len(R)
    bv = lambda f: np.array([f(B[j]) for j in bk], dtype=float)    # noqa: E731
    level = np.array([_qdraw(B[j]["level"], rng.random()) for j in bk])
    lq_pair = (lq_item[None, :] + np.array([tex["liquidity"]["house_offset"].get(str(h), 0.0) for h in houses])[:, None]
               + rng.normal(0, tex["liquidity"]["pair_sd"], (Hn, In)))
    pbin = np.searchsorted(np.log(QBINS), lq_pair, side="right")

    live = _outages(rng, T, tex["outage"]["p_start"], tex["outage"]["mean_len"])
    on = rng.random((Hn, In)) < bv(lambda b: b["p_on"])[None, :]
    on[rng.integers(0, Hn, In), np.arange(In)] = True
    pres = _presence(rng, on, np.array([P_[j]["presence"] for j in range(nb)])[pbin],
                     np.array([P_[j]["enter"] for j in range(nb)])[pbin], live)
    # a row is "continued" when its house's previous snapshot listed it (outage hours skipped, as the collector's diff)
    cont = np.zeros_like(pres)
    last = np.zeros((Hn, In), dtype=bool)
    gaph = np.zeros(T, dtype=int)
    lastlive = -10**6
    for k in range(T):
        if live[k]:
            cont[:, :, k] = last & pres[:, :, k]
            last = pres[:, :, k].copy()
            gaph[k] = k - lastlive
            lastlive = k
    unknown = (gaph > 6) | (np.arange(T) == np.flatnonzero(live)[0])     # the collector's diff needs a snapshot <= 6 h back

    # price: the latent log value
    hl = np.array([tex["house_level"].get(str(h), 0.0) for h in houses])
    hw = np.cumsum(rng.normal(tex["house_walk"]["drift"], tex["house_walk"]["sd"], (Hn, T)), axis=1)
    rhythm = np.asarray(tex["rhythm"]["price"])[hod]
    lat = np.empty((Hn, In, T))
    after_blip = np.zeros((Hn, In, T), dtype=bool)
    for j in range(len(B)):
        sel = np.flatnonzero(bk == j)
        if not len(sel):
            continue
        dyn = dict(B[j]["dyn"])
        for key in ("rho", "rhoF"):
            dyn[key] = 1 - known * (1 - dyn[key])
        dyn["kappa"] = known * dyn.get("kappa", 0.0)
        dyn["mu"] = known * dyn.get("mu", 0.0)
        part = _price_latent(rng, Hn, len(sel), T, dyn)
        sc = np.asarray(tex.get("gap_scale", [1.0] * nb))[pbin[:, sel]][:, :, None]
        sci = np.exp(np.log(sc).mean(axis=0))[None]                 # the item's common walk: the houses' mean scale
        lat[:, sel, :] = sci * part["W"][None] + sc * (part["F"] + part["G"]) + known * part["e"]
        after_blip[:, sel, :] = part["after_blip"]
    lat += level[None, :, None] + hl[:, None, None] + hw[:, None, :] + rhythm[None, None, :]

    # quantity: the latent log units around the pair's level, supply (persistent, what the price answers to) and churn
    # (the hour's cancels and reposts)
    qsd = bv(lambda b: b["qty"]["sd"])
    ws = bv(lambda b: b["qty"].get("w_slow", 0.0))
    rf = np.clip(bv(lambda b: b["qty"].get("rho_fast", b["qty"]["ac1"])), 0.0, 0.995)

    def ar1(rho):
        x = np.empty((Hn, In, T))
        x[:, :, 0] = rng.normal(0, 1, (Hn, In))
        inn = rng.normal(0, 1, (Hn, In, T)) * np.sqrt(1 - np.asarray(rho) ** 2)[None, :, None]
        for k in range(1, T):
            x[:, :, k] = rho * x[:, :, k - 1] + inn[:, :, k]
        return x

    slow = np.sqrt(ws)[None, :, None] * ar1(np.full(In, QTY_SLOW))
    logq = lq_pair[:, :, None] + qsd[None, :, None] * (slow + np.sqrt(1 - ws)[None, :, None] * ar1(rf))
    # supply weighs on the price: the supply part of the units' deviation, smoothed (half-life beta_half_life hours)
    beta = tex.get("beta", 0.0) * known
    if beta:
        a_ = 0.5 ** (1 / max(tex.get("beta_half_life", 6.0), 1e-3))
        ema = np.zeros((Hn, In))
        qd = qsd[None, :, None] * slow
        for k in range(T):
            ema = a_ * ema + (1 - a_) * qd[:, :, k]
            lat[:, :, k] -= beta * ema

    # edges: the price response goes into the latent, the signal into the book
    ev_rows, sig = [], []
    moving = np.zeros((Hn, In, T), dtype=bool)          # rows inside a planted response: the price is re-read
    day_of = pd.to_datetime(EPOCH + pd.to_timedelta(t0 + np.arange(T) - 10, unit="h")).normalize()
    u_ev = rng.random((len(edges), Hn, In, T)) if edges else None
    for ei, e in enumerate(edges):
        if e.signal not in ("new_qty", "sold", "qty_drop", "none") or not 1 <= e.horizon < T:
            raise ValueError(f"edge {e}: signal is new_qty, sold, qty_drop or none; horizon 1 .. {T - 1} hours")
        nm = e.name or f"{e.signal}:{e.size:+g}/{e.horizon}h"
        ok = cont & (bk >= e.min_bucket)[None, :, None]
        ok[:, :, T - 1:] = False
        fire = ok & (u_ev[ei] < e.rate)
        hh, ii, kk = np.nonzero(fire)
        sz = np.full(len(kk), float(e.size))
        if e.break_day:
            sz = np.where(day_of[kk] >= pd.Timestamp(e.break_day), e.size * e.after, sz)
        j = np.arange(T)
        for a, b2, k, s_ in zip(hh, ii, kk, sz):
            dt = j[k + 1:] - k
            lat[a, b2, k + 1:] += s_ * np.minimum(dt, e.horizon) / e.horizon * np.where(
                dt > e.horizon, 0.5 ** ((dt - e.horizon) / e.half_life), 1.0)
            if e.signal in ("new_qty", "qty_drop"):
                sgn = 1.0 if e.signal == "new_qty" else -1.0
                logq[a, b2, k:] += sgn * math.log1p(e.mult) * 0.5 ** ((j[k:] - k) / 6.0)
            moving[a, b2, k:k + e.horizon + 1] = True
            ev_rows.append((houses[a], int(items[b2]), t0 + int(k), nm, float(s_)))
        sig.append((e, fire))
    events = pd.DataFrame(ev_rows, columns=["house", "item", "t", "edge", "size"])

    # staleness (by the row's listed units): the whole row, or the price alone; never on an event's row or on the
    # rows of its response (a price that moves is re-read)
    qbin_lat = np.searchsorted(np.log(QBINS), logq, side="right")
    s_row = np.array([r["stale_row"] for r in R])[qbin_lat]
    s_px = np.array([r["stale_px"] for r in R])[qbin_lat]
    s_px = np.clip((s_px - s_row) / np.clip(1 - s_row, 1e-6, None), 0, 1)
    fired = moving.copy()
    row_stale = (rng.random((Hn, In, T)) < s_row) & cont & ~after_blip & ~fired
    px_stale = (row_stale | (rng.random((Hn, In, T)) < s_px)) & cont & ~after_blip & ~fired
    x_obs = _stale_carry(lat, px_stale, cont)
    logq = _stale_carry(logq, row_stale, cont)
    qty = np.maximum(np.round(np.exp(logq)), 1.0)
    qbin = np.searchsorted(np.log(QBINS), np.log(qty), side="right")

    na, nbb, nsd = (bv(lambda b, k=k: b["n"][k]) for k in ("a", "b", "sd"))
    ln = na[None, :, None] + nbb[None, :, None] * np.log(qty) + nsd[None, :, None] * rng.normal(0, 1, (Hn, In, T))
    n = np.clip(np.round(np.exp(_stale_carry(ln, row_stale, cont))), 1, qty)

    # the book's shape: two latent uniforms (spread, depth) per row, part fixed per pair, read through the tables
    def by_bin(vals, binarr):
        return np.asarray(vals, dtype=float)[binarr]

    icc = np.clip(by_bin([r["book_icc"] for r in R], qbin), 0.0, 0.99)
    bc = np.clip(by_bin([r["book_corr"] for r in R], qbin), -0.99, 0.99)
    zs_hi, zs_k = rng.normal(0, 1, (Hn, In))[:, :, None], rng.normal(0, 1, (Hn, In, T))
    zd_hi, zd_k = rng.normal(0, 1, (Hn, In))[:, :, None], rng.normal(0, 1, (Hn, In, T))
    zs = np.sqrt(icc) * zs_hi + np.sqrt(1 - icc) * zs_k
    zd = np.sqrt(icc) * zd_hi + np.sqrt(1 - icc) * zd_k
    us = _stale_carry(_phi(zs), row_stale, cont)
    ud = _stale_carry(_phi(bc * zs + np.sqrt(1 - bc ** 2) * zd), row_stale, cont)

    def table(group, key, u, binarr):
        out = np.empty(u.shape)
        for j in range(nb):
            sel = binarr == j
            if sel.any():
                out[sel] = _qdraw(R[j][group][key] if key else R[j][group], u[sel])
        return out

    mkt = np.maximum(np.round(np.exp(x_obs)), 1.0)
    mn = np.minimum(np.maximum(np.round(mkt * np.exp(table("book", "min", 1 - us, qbin))), 1.0), mkt)
    p10 = np.maximum(np.round(mkt * np.exp(table("book", "p10", us, qbin))), mn)
    p25 = np.maximum(np.round(mkt * np.exp(table("book", "p25", us, qbin))), p10)
    p50 = np.maximum(np.round(mkt * np.exp(table("book", "p50", us, qbin))), p25)
    d5 = np.clip(np.round(qty * table("book", "d5", ud, qbin)), 1, qty)
    d10 = np.clip(np.round(qty * table("book", "d10", ud, qbin)), d5, qty)
    d25 = np.clip(np.round(qty * table("book", "d25", ud, qbin)), d10, qty)
    cost10 = np.round(d10 * mn * np.exp(table("book", "cost10", us, qbin)))

    # flows: sales against the previous snapshot's book, new listings from the change in units plus churn
    qprev = np.ones_like(qty)
    for k in range(1, T):
        qprev[:, :, k] = qty[:, :, k - 1] if live[k - 1] else qprev[:, :, k - 1]
    pbin_prev = np.searchsorted(np.log(QBINS), np.log(qprev), side="right")
    ms, mnw = np.asarray(tex["rhythm"]["sold"])[hod], np.asarray(tex["rhythm"]["new"])[hod]
    p_sold = np.where(row_stale, by_bin([r["stale_flows"]["p_sold"] for r in R], pbin_prev),
                      by_bin([r["sold"]["p"] for r in R], pbin_prev)) * ms[None, None, :]
    hit = (rng.random((Hn, In, T)) < np.clip(p_sold, 0, 0.98)) & cont
    sold = np.where(hit, np.maximum(np.round(qprev * np.exp(table("sold", "frac", rng.random((Hn, In, T)), pbin_prev))), 1), 0)
    for e, fire in sig:
        if e.signal == "sold":
            sold = np.where(fire, np.maximum(sold, np.round(qprev * min(e.mult, 1.0) * 0.5) + 1), sold)
    p_hi = np.where(row_stale, by_bin([r["stale_flows"]["p_hi"] for r in R], pbin_prev),
                    by_bin([r["sold"]["p_hi"] for r in R], pbin_prev))
    hi_hit = cont & (rng.random((Hn, In, T)) < p_hi)
    sold_hi = sold + np.where(hi_hit, np.maximum(np.round(qprev * np.exp(table("sold", "hi_frac", rng.random((Hn, In, T)), pbin_prev))), 1), 0)

    base = np.where(cont, np.maximum(qty - qprev + sold, 0), qty)
    pnew = np.where(row_stale, by_bin([r["stale_flows"]["p_new"] for r in R], qbin),
                    by_bin([r["new"]["p"] for r in R], qbin)) * mnw[None, None, :]
    pnew = np.clip(pnew, 0, 0.98)
    have = base > 0
    cnt_ = cont & ~have
    # churn only where the change in units shows none: topped up to the fitted share of rows with new listings
    share_have = np.array([have[cont & (qbin == j)].mean() if (cont & (qbin == j)).any() else 0.0 for j in range(nb)])[qbin]
    pc = np.clip((pnew - share_have) / np.clip(1 - share_have, 1e-6, None), 0, 1)
    churn = cnt_ & (rng.random((Hn, In, T)) < pc)
    newq = np.where(churn, np.maximum(np.round(qty * np.exp(table("new", "frac", rng.random((Hn, In, T)), qbin))), 1), base)
    for e, fire in sig:
        if e.signal == "new_qty":
            newq = np.where(fire, newq + np.round(qty * e.mult / (1 + e.mult)), newq)
    unk = unknown[None, None, :] & pres
    sold, sold_hi, newq = (np.where(unk, -1, a) for a in (sold, sold_hi, newq))

    cols = {"n": n, "qty": qty, "min": mn, "mkt": mkt, "p10": p10, "p25": p25, "p50": p50, "d5": d5, "d10": d10,
            "d25": d25, "cost10": cost10, "sold_lo": sold, "sold_hi": sold_hi, "new_qty": newq}

    if trap is not None:
        h = trap.horizon
        fut = np.full((Hn, In, T), np.nan)
        fut[:, :, :T - h] = x_obs[:, :, h:] - x_obs[:, :, :T - h]
        with _quiet():
            fut = fut - np.nanmedian(np.where(pres, fut, np.nan), axis=1, keepdims=True)
        sd = float(np.nanstd(fut)) or 0.01
        hint = np.nan_to_num(fut, nan=0.0) + rng.normal(0, sd / max(trap.strength, 1e-6), fut.shape)
        if trap.column == "hint":
            cols["hint"] = hint
        else:
            # the column's usual value on the pair (for a price: its usual ratio to mkt, times this hour's mkt),
            # moved by the coming move: what it said of its own hour is gone, what it says of the future is strong
            c = trap.column
            zc = np.clip(hint / sd, -3, 3)
            v = np.where(pres, cols[c], np.nan)
            with _quiet():
                if c in PRICE_COLS and c != "mkt":
                    typ = mkt * np.exp(np.nanmedian(np.log(np.maximum(v, 1) / mkt), axis=2, keepdims=True))
                    new = typ * np.exp(0.1 * zc)
                elif c == "mkt":
                    new = mkt * np.exp(0.02 * zc)
                else:
                    typ = np.nanmedian(np.maximum(v, 0), axis=2, keepdims=True)
                    new = (np.nan_to_num(typ) + 1) * np.exp(0.5 * zc)
            new = np.maximum(np.round(np.nan_to_num(new, nan=1.0)), 0 if c in FLOW_COLS else 1)
            cols[c] = np.where(cols[c] < 0, cols[c], new)
        _order(cols)

    hh, ii, kk = np.nonzero(pres)
    rows = pd.DataFrame({"item": items[ii].astype(np.int32)})
    for c in NUM[1:]:
        rows[c] = cols[c][hh, ii, kk].astype(np.float32)
    if "hint" in cols:
        rows["hint"] = cols["hint"][hh, ii, kk].astype(np.float32)
    rows["house"] = np.array(houses, dtype=np.int16)[hh]
    rows["t"] = (t0 + kk).astype(np.int32)
    rows = rows.sort_values(["house", "t", "item"]).reset_index(drop=True)
    params = {"days": days, "n_items": n_items, "seed": seed, "houses": houses, "start": start, "known": known,
              "edges": [asdict(e) for e in edges], "trap": asdict(trap) if trap else None,
              "live_hours": int(live.sum()), "liquid_share": liquid_share}
    latent = np.where(pres, lat, np.nan)
    return Market(houses, items, bk, pd.Timestamp(start), t0, rows, latent, events, params)


def _order(c: dict) -> None:
    """The archive's own orderings, after a trap rewrote a column: min <= mkt, min <= p10 <= p25 <= p50,
    1 <= d5 <= d10 <= d25 <= qty, n <= qty, sold_hi >= sold_lo (where known)."""
    c["min"] = np.minimum(c["min"], c["mkt"])
    c["p10"] = np.maximum(c["p10"], c["min"])
    c["p25"] = np.maximum(c["p25"], c["p10"])
    c["p50"] = np.maximum(c["p50"], c["p25"])
    c["qty"] = np.maximum(c["qty"], 1)
    c["d5"] = np.clip(c["d5"], 1, c["qty"])
    c["d10"] = np.clip(c["d10"], c["d5"], c["qty"])
    c["d25"] = np.clip(c["d25"], c["d10"], c["qty"])
    c["n"] = np.clip(c["n"], 1, c["qty"])
    c["sold_hi"] = np.where(c["sold_lo"] >= 0, np.maximum(c["sold_hi"], c["sold_lo"]), c["sold_hi"])


# ================================================================================================ texture statistics
def _consecutive(d: pd.DataFrame) -> pd.Series:
    """Rows whose (house, item) had a row at the house's previous live hour."""
    live = np.sort(d["t"].unique())
    prev_live = pd.Series(np.r_[-10**6, live[:-1]], index=live)
    pt = d.groupby(["house", "item"], sort=False)["t"].shift(1)
    return pt == d["t"].map(prev_live)


def _y(df: pd.DataFrame, h: int) -> pd.DataFrame:
    keys = ["house", "item", "t"]
    cur = df.loc[(df["n"] >= H.MIN_N) & (df["qty"] >= H.MIN_QTY), keys + ["mkt"]]
    fw = df[keys + ["mkt"]].rename(columns={"mkt": "fwd"})
    o = cur.merge(fw.assign(t=fw["t"] - h), on=keys)
    o["raw"] = np.log(o["fwd"].astype(float) / o["mkt"].astype(float))
    o["y"] = o["raw"] - o.groupby(["house", "t"])["raw"].transform("median")
    return o[keys + ["y"]]


def _gap_all(df: pd.DataFrame) -> pd.Series:
    """harness.gap_score at every hour at once (rows of the frame's index)."""
    lp = np.log(df["mkt"].astype(float))
    lp = lp - lp.groupby([df["house"], df["t"]]).transform("median")
    others = lp.groupby([df["item"], df["t"]]).transform("median")
    cnt = lp.groupby([df["item"], df["t"]]).transform("count")
    return (others - lp).where(cnt >= 3)


def _ic(j: pd.DataFrame, s: str = "s", y: str = "y") -> float:
    j = j.dropna(subset=[s, y])
    g = j.groupby(["house", "t"])
    j = j[g[s].transform("size") >= H.MIN_GROUP]
    if j.empty:
        return float("nan")
    g = j.groupby(["house", "t"])
    a, b = g[s].rank(), g[y].rank()
    a = a - a.groupby([j["house"], j["t"]]).transform("mean")
    b = b - b.groupby([j["house"], j["t"]]).transform("mean")
    num = (a * b).groupby([j["house"], j["t"]]).sum()
    den = np.sqrt((a * a).groupby([j["house"], j["t"]]).sum() * (b * b).groupby([j["house"], j["t"]]).sum())
    return float((num / den).replace([np.inf, -np.inf], np.nan).mean())


def texture_stats(df: pd.DataFrame, horizon: int = 6) -> dict:
    """The texture table's numbers for any frame in harness.load's form (real or synthetic)."""
    df = df[(df["mkt"] > 0) & (df["mkt"] < 1e9)].sort_values(["house", "item", "t"]).reset_index(drop=True)
    st: dict = {}
    t0, t1 = int(df["t"].min()), int(df["t"].max())
    live = np.zeros(t1 - t0 + 1, dtype=bool)
    live[np.unique(df["t"]) - t0] = True
    st["hours_missing"] = float(1 - live.mean())
    hi = df.groupby(["house", "item"]).agg(q=("qty", "median"), n=("n", "median"), p=("mkt", "median"), rows=("t", "size"))
    liq = (hi["n"] >= H.MIN_N) & (hi["q"] >= H.MIN_QTY)
    st["liquid_pairs"] = float(liq.mean())
    pres = hi["rows"] / live.sum()
    st["presence_liquid"] = float(pres[liq].mean())
    st["presence_other"] = float(pres[~liq].mean())
    lp10 = np.log10(hi["p"].astype(float))
    for q in (0.1, 0.5, 0.9):
        st[f"level_q{int(q * 100)}"] = float(lp10.quantile(q))
    st["level_q50_liquid"] = float(lp10[liq].median())
    st["level_vs_qty_rank"] = float(hi["p"].rank().corr(hi["q"].rank()))

    df["lp"] = np.log(df["mkt"].astype(float))
    rl = (df["n"] >= H.MIN_N) & (df["qty"] >= H.MIN_QTY)
    df["rl"] = rl
    cont = _consecutive(df)
    g = df.groupby(["house", "item"], sort=False)
    r = (df["lp"] - g["lp"].shift(1)).where(cont)
    rprev = r.groupby([df["house"], df["item"]]).shift(1)
    for nm, sel in (("liquid", rl), ("all", pd.Series(True, index=df.index))):
        rr = r[sel].dropna()
        st[f"ret_zero_{nm}"] = float((rr.abs() < 1e-9).mean())
        st[f"ret_sd_{nm}"] = float(np.clip(rr, -1, 1).std())
        st[f"ret_ac1_{nm}"] = _clipcorr(r[sel].to_numpy(), rprev[sel].to_numpy(), 1.0)
    nz = r[rl].dropna().abs()
    nz = nz[nz > 1e-9]
    st["ret_tail_liquid"] = float(nz.quantile(0.99) / nz.quantile(0.75))
    gap = _gap_all(df)
    df["gap"] = gap
    st["gap_sd_liquid"] = float(1.4826 * (gap[rl].dropna()).abs().median())
    gl = df.loc[rl, ["house", "item", "t", "gap"]]
    for L in (1, 6, 24):
        j = gl.merge(gl.assign(t=gl["t"] - L), on=["house", "item", "t"], suffixes=("", "_f"))
        st[f"gap_ac{L}_liquid"] = _clipcorr(j["gap"].to_numpy(), j["gap_f"].to_numpy(), 1.5)
    y = _y(df, horizon)
    j = y.merge(df[["house", "item", "t", "gap"]].rename(columns={"gap": "s"}), on=["house", "item", "t"])
    st[f"gap_ic{horizon}"] = _ic(j)
    past = df[["house", "item", "t", "lp"]]
    pj = past.merge(past.assign(t=past["t"] + horizon).rename(columns={"lp": "lp_b"}), on=["house", "item", "t"])
    pj["s"] = pj["lp_b"] - pj["lp"]
    st[f"rev_ic{horizon}"] = _ic(y.merge(pj[["house", "item", "t", "s"]], on=["house", "item", "t"]))
    ks = _known_stats(df, horizon)
    st[f"usual_ic{horizon}"] = ks[f"usual_ic{horizon}"]
    st[f"qty_ic{horizon}"] = ks[f"qty_ic{horizon}"]

    for c, nm in (("sold_lo", "sold"), ("new_qty", "new")):
        s = df[df[c] >= 0].groupby(["house", "t"])[c].sum().reset_index()
        s[c] = s[c] / s.groupby("house")[c].transform("mean")
        prof = s.groupby(s["t"] % 24)[c].mean()
        st[f"rhythm_{nm}_amp"] = float((prof.max() - prof.min()) / prof.mean())
        st[f"_rhythm_{nm}"] = [float(v) for v in prof.reindex(range(24))]
    x = df[rl]
    for c in ("d5", "d10", "d25", "n"):
        st[f"{c}_over_qty_liquid"] = float((x[c] / x["qty"]).median())
    for c in ("min", "p25", "p50"):
        v = np.log(x[c] / x["mkt"])
        st[f"{c}_mkt_med_liquid"] = float(v.median())
        st[f"{c}_mkt_q90_liquid"] = float(v.quantile(0.9 if c != "min" else 0.1))
    st["cost10_ratio_liquid"] = float((x["cost10"] / (x["d10"] * x["min"])).median())
    known = df["sold_lo"] >= 0
    st["unknown_sales"] = float((~known).mean())
    for nm, sel in (("liquid", rl & known & cont), ("all", known & cont)):
        f = df[sel]
        st[f"p_sold_{nm}"] = float((f["sold_lo"] > 0).mean())
        st[f"p_new_{nm}"] = float((f["new_qty"] > 0).mean())
    f = df[rl & known & cont]
    fp = f[f["sold_lo"] > 0]
    st["sold_over_qty_liquid"] = float((fp["sold_lo"] / (fp["qty"] + fp["sold_lo"])).median())
    st["p_hi_gt_lo"] = float((df.loc[known, "sold_hi"] > df.loc[known, "sold_lo"]).mean())
    fn = f[f["new_qty"] > 0]
    st["new_over_qty_liquid"] = float((fn["new_qty"] / fn["qty"]).median())
    dq = np.log(df["qty"]) - g["qty"].transform(lambda s: np.log(s).mean())
    dqp = dq.groupby([df["house"], df["item"]]).shift(1)
    st["qty_ac1_liquid"] = _clipcorr(dq[rl & cont].to_numpy(), dqp[rl & cont].to_numpy(), 5)
    st["qty_same_all"] = float((df["qty"] == g["qty"].shift(1))[cont].mean())
    return st


# stat: (kind, tolerance): "abs" |synth - real| <= tol; "rel" |synth / real - 1| <= tol
TOL = {
    "hours_missing": ("abs", 0.05), "liquid_pairs": ("abs", 0.05), "presence_liquid": ("abs", 0.05),
    "presence_other": ("abs", 0.08), "level_q10": ("abs", 0.3), "level_q50": ("abs", 0.3), "level_q90": ("abs", 0.3),
    "level_q50_liquid": ("abs", 0.4), "level_vs_qty_rank": ("abs", 0.25),
    "ret_zero_liquid": ("abs", 0.08), "ret_zero_all": ("abs", 0.08), "ret_sd_liquid": ("rel", 0.35),
    "ret_sd_all": ("rel", 0.35), "ret_ac1_liquid": ("abs", 0.12), "ret_ac1_all": ("abs", 0.12),
    "ret_tail_liquid": ("rel", 0.6), "gap_sd_liquid": ("rel", 0.35), "gap_ac1_liquid": ("abs", 0.12),
    "gap_ac6_liquid": ("abs", 0.15), "gap_ac24_liquid": ("abs", 0.2), "gap_ic6": ("abs", 0.08), "rev_ic6": ("abs", 0.1),
    "usual_ic6": ("abs", 0.1), "qty_ic6": ("abs", 0.08),
    "rhythm_sold_amp": ("rel", 0.6), "rhythm_new_amp": ("rel", 0.6),
    "d5_over_qty_liquid": ("abs", 0.12), "d10_over_qty_liquid": ("abs", 0.12), "d25_over_qty_liquid": ("abs", 0.12),
    "n_over_qty_liquid": ("abs", 0.12), "min_mkt_med_liquid": ("abs", 0.03), "min_mkt_q90_liquid": ("abs", 0.08),
    "p25_mkt_med_liquid": ("abs", 0.05), "p25_mkt_q90_liquid": ("abs", 0.3), "p50_mkt_med_liquid": ("abs", 0.08),
    "p50_mkt_q90_liquid": ("abs", 0.4), "cost10_ratio_liquid": ("abs", 0.05), "unknown_sales": ("abs", 0.03),
    "p_sold_liquid": ("abs", 0.12), "p_sold_all": ("abs", 0.08), "p_new_liquid": ("abs", 0.12), "p_new_all": ("abs", 0.12),
    "sold_over_qty_liquid": ("rel", 0.6), "p_hi_gt_lo": ("abs", 0.08), "new_over_qty_liquid": ("rel", 0.6),
    "qty_ac1_liquid": ("abs", 0.15), "qty_same_all": ("abs", 0.1),
}


def compare(real: dict, synth: dict) -> pd.DataFrame:
    """The texture table: one row per statistic, real (target), synthetic, the tolerance and whether it holds."""
    rows = []
    for k, (kind, tol) in TOL.items():
        a, b = real.get(k, float("nan")), synth.get(k, float("nan"))
        if kind == "abs":
            ok = abs(b - a) <= tol
        else:
            ok = abs(b / a - 1) <= tol if a else abs(b) <= tol
        rows.append({"stat": k, "real": round(a, 4), "synthetic": round(b, 4), "tol": f"{kind} {tol}", "ok": bool(ok)})
    for nm in ("sold", "new"):
        a, b = real.get(f"_rhythm_{nm}"), synth.get(f"_rhythm_{nm}")
        if a and b:
            c = float(np.corrcoef(a, b)[0, 1])
            rows.append({"stat": f"rhythm_{nm}_shape_corr", "real": 1.0, "synthetic": round(c, 4), "tol": "min 0.5",
                         "ok": c >= 0.5})
    return pd.DataFrame(rows)


# ================================================================================================ leakage screen
def _past_mean(v: pd.Series, d: pd.DataFrame) -> pd.Series:
    """The mean of the pair's earlier rows (rows sorted by house, item, t): nothing from the row's own hour or later."""
    g = [d["house"], d["item"]]
    s = v.groupby(g).cumsum() - v
    n = v.groupby(g).cumcount()
    return (s / n).where(n >= 3)


def leak_screen(df: pd.DataFrame, horizon: int = 6, columns=None, flag_ic: float = 0.2, ratio: float = 2.0) -> pd.DataFrame:
    """For each column: the rank correlation (per house and hour, liquid rows, as the harness's ic) of the column's
    level against the mean of its own earlier rows on the house, and of its last-hour change, with the move over the NEXT `horizon`
    hours and with the move over the LAST `horizon` hours. A row is written at its hour: what it knows of the
    future it knows through the past (the gap comes back, a fall reverts), so a real column's link to the future is
    no stronger than its link to the past. A column far better at the future than at the past (|future| >= flag_ic
    and >= ratio x |past|) is flagged: it carries something written after its hour."""
    d = df[(df["mkt"] > 0) & (df["mkt"] < 1e9)].sort_values(["house", "item", "t"]).reset_index(drop=True)
    columns = columns or [c for c in d.columns if c not in ("house", "item", "t", "ts")]
    keys = ["house", "item", "t"]
    yf = _y(d, horizon)
    lp = d[keys].assign(lp=np.log(d["mkt"].astype(float)))
    back = lp.merge(lp.assign(t=lp["t"] + horizon).rename(columns={"lp": "lpb"}), on=keys)
    back["yb"] = back["lp"] - back["lpb"]
    back["yb"] = back["yb"] - back.groupby(["house", "t"])["yb"].transform("median")
    g = d.groupby(["house", "item"], sort=False)
    out = []
    for c in columns:
        v = np.log1p(d[c].astype(float).clip(lower=0)) if c not in ("hint",) else d[c].astype(float)
        feats = {"level": v - _past_mean(v, d), "change": v - v.groupby([d["house"], d["item"]]).shift(1)}
        if c in PRICE_COLS and c != "mkt":
            r = np.log(d[c].astype(float).clip(lower=1) / d["mkt"].astype(float))
            feats["vs_mkt"] = r - _past_mean(r, d)
        for fn, s in feats.items():
            fr = d[keys].assign(s=s.to_numpy())
            icf = _ic(yf.merge(fr, on=keys))
            icb = _ic(back[keys + ["yb"]].rename(columns={"yb": "y"}).merge(fr, on=keys))
            flag = (abs(icf) >= flag_ic) and (abs(icf) >= ratio * max(abs(icb), 0.02))
            out.append({"column": c, "feature": fn, "ic_future": round(icf, 4), "ic_past": round(icb, 4), "flag": bool(flag)})
    del g
    return pd.DataFrame(out)


# ================================================================================================ ablation
def _columns(what) -> list[str]:
    if isinstance(what, (list, tuple)):
        out = []
        for w in what:
            out += _columns(w)
        return out
    if what in GROUPS:
        return list(GROUPS[what])
    if what == "gap":
        return ["gap"]
    return [what]


def _mix(*cols: np.ndarray) -> np.ndarray:
    """A splitmix64 hash of integer columns, as floats in [0, 1): the same row always draws the same number."""
    x = np.zeros(len(cols[0]), dtype=np.uint64)
    with np.errstate(over="ignore"):
        for c in cols:
            x = x ^ np.asarray(c).astype(np.int64).astype(np.uint64)
            x = x + np.uint64(0x9E3779B97F4A7C15)
            x = (x ^ (x >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
            x = (x ^ (x >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
            x = x ^ (x >> np.uint64(31))
    return (x >> np.uint64(11)).astype(np.float64) / float(1 << 53)


def _transform(frame: pd.DataFrame, cols: list[str], mode: str, k: int, seed: int) -> pd.DataFrame:
    """`frame` with `cols` neutralised, as a new frame (the original's numbers are never written: a shallow copy
    whose changed columns are new arrays). Uses the frame's own rows only (nothing later than its last hour)."""
    if frame is None or len(frame) == 0:
        return frame
    f = frame.copy(deep=False)
    g = [f["house"], f["item"]]
    if "gap" in cols:
        # every house's prices moved onto the item's cross-house level at the hour: the gap is gone, the moves stay
        lp0 = np.log(f["mkt"].astype(float).clip(lower=1))
        lp = lp0.copy()
        for _ in range(6):                # the house's own level moves with its goods: a few rounds to the fixed point
            dev = lp - lp.groupby([f["house"], f["t"]]).transform("median")
            lp = lp + dev.groupby([f["item"], f["t"]]).transform("median") - dev
        mult = np.exp(lp - lp0).to_numpy()
        for c in PRICE_COLS:
            if c in f.columns:
                f[c] = (f[c].to_numpy(dtype=float) * mult).astype(frame[c].dtype)
        cols = [c for c in cols if c != "gap"]
    for c in cols:
        if c not in f.columns:
            raise KeyError(f"ablate: no column {c!r} in the rows")
        v = f[c].astype(float)
        if mode == "constant":
            nv = v.groupby(g).transform("median").to_numpy()
        elif mode == "shuffle":
            base = v.groupby(g).transform("median").to_numpy()
            ok = base != 0
            rel = np.where(ok, v.to_numpy() / np.where(ok, base, 1.0), v.to_numpy())
            hs, ts = f["house"].to_numpy(), f["t"].to_numpy()
            r = _mix(np.full(len(f), seed), hs, ts, f["item"].to_numpy())
            p1 = np.lexsort((np.arange(len(f)), ts, hs))            # rows grouped by (house, hour)
            p2 = np.lexsort((r, ts, hs))                            # the same groups, rows in a seeded order
            src = np.empty(len(f), dtype=np.int64)
            src[p1] = p2
            nv = np.where(ok, base * rel[src], rel[src])
        elif mode == "lag":
            s_ = f[["house", "item", "t"]].assign(_v=v.to_numpy()).reset_index(drop=True)
            q = f[["house", "item", "t"]].assign(t=f["t"] - k).reset_index(drop=True)
            q["_i"] = np.arange(len(q))
            a = pd.merge_asof(q.sort_values("t"), s_.sort_values("t"), on="t", by=["house", "item"],
                              direction="backward").sort_values("_i")["_v"].to_numpy()
            first = v.groupby(g).transform("first").to_numpy()
            nv = np.where(np.isnan(a), first, a)
        else:
            raise ValueError(f"mode {mode!r}: constant, shuffle or lag")
        dt = frame[c].dtype
        f[c] = nv.astype(dt) if dt.kind == "f" else np.round(nv).astype(dt)
    return f


def ablate(trader, what, mode: str = "shuffle", k: int = 1, seed: int = 0):
    """The trader with one input (a column, a group "price" / "book" / "flow", a list of them, or the feature "gap")
    replaced by a neutral value before it sees `past` or `history`:
      constant  the (house, item) median over the rows it is handed (no change over time, no hour's news)
      shuffle   each value's ratio to its (house, item) median, shuffled across the items of the same house and hour
                (the shuffle of a given row is fixed by the seed and the row's house, hour and item, so a refit and
                every later decision see the same hour shuffled the same way)
      lag       the value k hours earlier (the last one at or before t - k; the pair's first row before that)
    "gap" moves every house's price columns onto the item's cross-house level at each hour (the moves stay, the gap
    between houses is gone: what is left of harness.gap_score is about one number per house and hour, a few
    hundredths across the house's goods against tenths before, so it ranks nothing). The originals are never
    written: each call hands the trader a new frame.
    Takes a trader module (NAME, decide, ...), a harness model (score) or a trader.Trader; returns the same kind
    (a Trader with spec None: it runs in the parent process or forked workers)."""
    cols = _columns(what)
    if mode not in ("constant", "shuffle", "lag"):
        raise ValueError(f"mode {mode!r}: constant, shuffle or lag")
    tag = f"~{'+'.join(cols)}:{mode}{k if mode == 'lag' else ''}"

    def tf(frame):
        return _transform(frame, cols, mode, k, seed)

    if hasattr(trader, "name") and hasattr(trader, "decide") and not hasattr(trader, "NAME"):
        import dataclasses
        fit = trader.fit
        dec = trader.decide
        return dataclasses.replace(
            trader, name=trader.name + tag, decide=lambda past, static, state: dec(tf(past), static, state),
            fit=None if fit is None else (lambda history, static: fit(tf(history), static)), spec=None)
    w = types.SimpleNamespace()
    for a in ("FAMILY", "HOLD", "REFIT", "WINDOW", "HORIZONS"):
        if hasattr(trader, a):
            setattr(w, a, getattr(trader, a))
    w.NAME = f"{getattr(trader, 'NAME', 'trader')}{tag}"
    w.ABLATED = {"columns": cols, "mode": mode, "k": k, "seed": seed, "of": getattr(trader, "NAME", None)}
    w.base = trader
    if hasattr(trader, "fit"):
        w.fit = lambda history, static: trader.fit(tf(history), static)
    if hasattr(trader, "decide"):
        w.decide = lambda past, static, state: trader.decide(tf(past), static, state)
    if hasattr(trader, "score"):
        w.score = lambda past, static, state: trader.score(tf(past), static, state)
    return w


# ================================================================================================ command line
def _edge_arg(s: str) -> Edge:
    """signal:size[:horizon[:rate[:break_day]]], e.g. new_qty:0.05:6:0.01:2026-11-30"""
    p = s.split(":")
    e = Edge(signal=p[0], size=float(p[1]) if len(p) > 1 else 0.05)
    if len(p) > 2:
        e.horizon = int(p[2])
    if len(p) > 3:
        e.rate = float(p[3])
    if len(p) > 4:
        e.break_day = p[4]
    return e


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fit")
    f.add_argument("--dev", required=True)
    f.add_argument("--out", default=str(TEXTURE_PATH))
    m = sub.add_parser("make")
    m.add_argument("--out", required=True)
    m.add_argument("--days", type=int, default=5)
    m.add_argument("--items", type=int, default=600)
    m.add_argument("--seed", type=int, default=0)
    m.add_argument("--start", default="2026-11-27 10:00")
    m.add_argument("--edge", action="append", default=[], help="signal:size[:horizon[:rate[:break_day]]]")
    m.add_argument("--trap", default=None, help="a column name (or hint)")
    m.add_argument("--liquid-share", type=float, default=None)
    c = sub.add_parser("compare")
    c.add_argument("--dev", required=True)
    c.add_argument("--days", type=int, default=5)
    c.add_argument("--items", type=int, default=1500)
    c.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    if a.cmd == "fit":
        df = H.load(a.dev)
        tex = fit_texture(df, verbose=True)
        tex["targets"] = {k: (round(v, 6) if isinstance(v, float) else [round(x, 5) for x in v])
                          for k, v in texture_stats(df).items()}
        Path(a.out).write_text(json.dumps(tex, indent=1) + "\n", encoding="utf-8")
        print(f"wrote {a.out}")
    elif a.cmd == "make":
        mk = make_market(days=a.days, n_items=a.items, seed=a.seed, start=a.start, edges=[_edge_arg(e) for e in a.edge],
                         trap=Trap(a.trap) if a.trap else None, liquid_share=a.liquid_share)
        paths = mk.write(a.out)
        mk.events.to_csv(Path(a.out) / "planted_events.csv", index=False)
        print(f"wrote {len(paths)} files, {len(mk.rows)} rows, {len(mk.events)} planted events to {a.out}")
    elif a.cmd == "compare":
        real = texture_stats(H.load(a.dev))
        mk = make_market(days=a.days, n_items=a.items, seed=a.seed)
        pd.set_option("display.width", 200)
        print(compare(real, texture_stats(mk.frame())).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
