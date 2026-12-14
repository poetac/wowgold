#!/usr/bin/env python3
"""A step-aware forecaster against no change, legacy, v2 and v3: a rolling-origin race on the seven Normal houses
(Dec 14, 2026). Write-up: research/studies/2026-12-14-step-engine.md (the pre-registered rule is there and in
PREREG below, written before the test split was scored).

The lifecycle study (2026-12-14-lifecycle-curves.md) found that prices on Forever move in steps (the raid unlock,
the Dec 1 / 8 / 11 hotfixes) and barely drift between them, and that no change was best or tied for 10 of 17
baskets. The step engine (`step_forecast` below) reads that literally:

  * x = log mkt on the hour grid, binned to 6-hour medians (bins ending 04:30, 10:30, 16:30, 22:30 UTC), the last
    `win_days` days up to the origin only;
  * the last level shift: binary segmentation of the bins (a split is kept when the two sides' medians differ by
    `tau` or more robust standard errors and by at least `min_shift` in log; the noise scale is the MAD of the bin
    to bin differences, which a step does not inflate); the regime is the bins after the last kept split;
  * the median: the regime's level L (median of its bins), shrunk to no change r (the 12-hour median): when the gap
    r - L is within `c_new` noise scales, m = L + (1 - w) (r - L); beyond it, the last hours are read as a step the
    test cannot see yet, and m = r;
  * the band: within-regime noise (the MAD of the regime's bins around L) plus the level's own error, and a step
    mixture: a step of a size drawn from the house's detected steps arrives within h days with probability
    1 - exp(-lambda h), lambda the house's detected step rate per good-day, times `k_event` over the days of a
    scheduled major calendar event (the event types of forecast_v3: hotfixes are not scheduled, so they are not
    read from the calendar); the 10 / 90 quantiles of that mixture, then (optionally, `cal`) calibrated on the
    engine's own resolved forecasts of the same house (v3's quantile calibration, shrunk to the prior by `k_cal`
    rows).

Every number at an origin is from rows at or before it; calibration rows are those whose target has passed.

The race, per house (forecast_v3_race's walk): one origin per market day (the first snapshot at or after 10:20
UTC), horizons +1, +3, +7 and +14 days, the actual = the median mkt within 3 hours of the target (the live scorer's
window). Engines on identical rows: legacy and v2 (forecast_items with today's calendar, priors and settings), v3
(forecast_v3.apply on v2 with its DEFAULT_OPTS, calibrated causally on its earlier resolved rows), no_change (the
12-hour median, the house's pooled 10/90 of past lag changes: backtest.naive_bands), no_change_spread (the same
median, +- the symmetric half-width of that band), and step. Score: WIS on log prices (backtest.wis), 80% band
coverage. Significance: the per-target-day mean WIS difference through research.forecast_day_blocks (blocks of
ceil(h) days, effective n from the blocks' lag-1 autocorrelation, t-interval at 90%).

Splits (by target market day and house; the target day of a row is the market day of origin + h):
  * dev: houses 111, 113, 116, targets to Dec 7 (the step engine's options are chosen here, nowhere else);
  * test: houses 114, 117, 120, 124, targets to Dec 7 (the pre-registered verdict, read first);
  * final: all seven houses, targets Dec 8 to 14 (the raid unlock and two hotfixes; scored once, at the end).

Usage (a copy of the data branch, never the branch itself; the hourly archives in their own directory):
  cp -r datastore /tmp/ds_steps
  PYTHONPATH=src python research/studies/step_engine.py /tmp/ds_steps --archives /tmp/arch_v3 \\
      --work /tmp/steps_work --stage 1 [--jobs 3]       # the engines at every origin, cached (about 20 min)
  ... --stage dev        # the choice of the step engine's options on the dev split (prints the trail)
  ... --stage dev2       # a second round on dev (the band's options), from round 1's choice: copy
                         # <work>/chosen.json to <work>/chosen_round1.json first
  ... --stage test       # the pre-registered comparison on the test split
  ... --stage final      # the held-out final week, once
Prints the tables of the write-up; --out writes aggregates only (no raw rows).
"""
from __future__ import annotations

import argparse
import json
import math
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HOUSES = (114, 111, 113, 116, 117, 120, 124)       # 114 first
DEV = (111, 113, 116)
HELD = (114, 117, 120, 124)
HORIZONS = (1.0, 3.0, 7.0, 14.0)
WINDOW_H = 3.0
# A resolved row's actual is the median within WINDOW_H hours (+5 min) of its target, so it reads snapshots up to that
# long after the target: a calibration at origin `now` may read only rows whose target is at or before now minus
# this lag (REDTEAM-2026-12-14c F1; before, `target <= now` let the newest rows read up to 3 h past the origin).
CAL_LAG = pd.Timedelta(hours=WINDOW_H, minutes=5)
FINAL_FROM = "2026-12-08"            # target market days from here on are the held-out final week
BIN_H = 6
ENGINES = ("no_change", "no_change_spread", "legacy", "v2", "v3", "step")

# The pre-registered rule (written before the test split was scored; the write-up repeats it):
PREREG = """\
The step engine is BETTER than no_change when, on the test split (houses 114, 117, 120, 124, targets to Dec 7):
  (a) at +1, +3 and +7 days the per-target-day mean WIS difference step - no_change, blocked by ceil(h) days with
      the effective n (research.forecast_day_blocks, 90% interval), is below 0 with its interval's upper end below 0
      at two of the three horizons at least, and the pooled WIS ratio step / no_change is no worse than 1.01 at any
      of them; and
  (b) its 80% band covers 72% to 88% of the test rows at each of +1, +3 and +7 days; and
  (c) on the final week (all seven houses, targets Dec 8 to 14, scored once at the end) the pooled ratio step /
      no_change is below 1.00 at two of +1, +3, +7 days and no worse than 1.02 at any of them.
+14 days is reported (final week only: no test row has a +14-day target before Dec 8) but does not vote.
Only then does the engine go in as a shadow (forecast.shadow: steps), off by default."""


# ------------------------------------------------------------------------------------------------ the step engine
STEP_DEFAULTS: dict = {
    "win_days": 14.0,     # history read at each origin
    "tau": 4.0,           # a split's robust t (difference of medians / its standard error)
    "min_shift": 0.05,    # ... and its size in log
    "min_seg": 4,         # bins (6 h each) on each side of a split
    "max_depth": 3,       # binary segmentation depth
    "w": 1.0,             # weight of the regime level against no change, when the gap is within c_new scales
    "c_new": 3.0,         # a gap r - L beyond this many noise scales is a step not yet testable: m = r
    "k_event": 3.0,       # step rate multiplier over a scheduled major event's days
    "event_days": 3.0,    # ... the days from its start that count
    "cal": True,          # calibrate the band's quantiles on the engine's own resolved rows
    "k_cal": 200.0,       # rows: shrinkage of the calibrated quantiles toward the mixture's own
    "cal_days": 10.0,     # calibration window (targets of the last this many days)
    "s_min": 0.01,
    "k_sig": 0.0,         # bins: shrinkage of a good's scales toward its price level's median (0: none)
    "cal_cells": False,   # calibrate per price level below each horizon
    "cal_min_bins": 0,    # calibration rows: goods with at least this many bins of history at the origin
}
LEVEL_EDGES = (1_000.0, 10_000.0, 100_000.0)     # copper: <10s | 10s-1g | 1-10g | >10g (forecast_v3's)
_STATE_CACHE: dict = {}     # each origin's segmentation, by the options that set it (the others reuse it)
MAJOR_TYPES = ("raid_unlock", "content_patch", "holiday", "hardcore_launch", "profession_update", "pvp_season")
Z90 = 1.2816


def bin_matrix(hourly: pd.DataFrame) -> pd.DataFrame:
    """6-hour bins x items: the median log mkt of the snapshots in (t - 6 h, t], t at 04:30, 10:30, 16:30, 22:30
    UTC (index: the bin's end). A bin is usable at an origin when its end is at or before the origin."""
    h = hourly[hourly["mkt"] > 0]
    off = pd.Timedelta(hours=4, minutes=30)
    end = ((h["ts"] - off - pd.Timedelta(microseconds=1)).dt.floor(f"{BIN_H}h") + off + pd.Timedelta(hours=BIN_H))
    w = h.assign(_b=end, _l=np.log(h["mkt"].astype(float))).pivot_table(index="_b", columns="item", values="_l",
                                                                        aggfunc="median")
    return w.reindex(pd.date_range(w.index.min(), w.index.max(), freq=f"{BIN_H}h"))


def _noise(y: np.ndarray) -> float:
    d = np.diff(y)
    return 1.4826 * float(np.median(np.abs(d - np.median(d)))) / math.sqrt(2.0) if len(d) >= 3 else float("nan")


def _best_split(y: np.ndarray, s: float, o: dict):
    n = len(y)
    m = int(o["min_seg"])
    if n < 2 * m or not (s > 0):
        return None
    ks = np.arange(m, n - m + 1)
    idx = np.arange(n)[None, :]
    with np.errstate(all="ignore"):
        pre = np.nanmedian(np.where(idx < ks[:, None], y[None, :], np.nan), axis=1)
        post = np.nanmedian(np.where(idx >= ks[:, None], y[None, :], np.nan), axis=1)
    d = post - pre
    se = s * 1.2533 * np.sqrt(1.0 / ks + 1.0 / (n - ks))      # the median's standard error under normal noise
    t = np.abs(d) / se
    j = int(np.argmax(t))
    best = (int(ks[j]), float(t[j]), float(d[j]))
    if best[1] >= float(o["tau"]) and abs(best[2]) >= float(o["min_shift"]):
        return best
    return None


def changepoints(y: np.ndarray, o: dict) -> list[tuple[int, float]]:
    """Binary segmentation: [(index of the first bin after the split, signed shift)], sorted."""
    s = max(_noise(y), float(o["s_min"]))
    out = []

    def rec(a, b, depth):
        if depth > int(o["max_depth"]):
            return
        r = _best_split(y[a:b], s, o)
        if r is None:
            return
        k = a + r[0]
        out.append((k, r[2]))
        rec(a, k, depth + 1)
        rec(k, b, depth + 1)
    rec(0, len(y), 1)
    return sorted(out)


def item_state(y: np.ndarray, o: dict) -> dict | None:
    """One good's bins (NaN-free, oldest first): its regime level, noise and the steps found."""
    if len(y) < 2 * int(o["min_seg"]):
        if len(y) == 0:
            return None
        return {"L": float(np.median(y)), "n": len(y), "nb": len(y), "sig": float("nan"), "noise": float("nan"),
                "cps": []}
    cps = changepoints(y, o)
    c = cps[-1][0] if cps else 0
    reg = y[c:]
    L = float(np.median(reg))
    sig = 1.4826 * float(np.median(np.abs(reg - L))) if len(reg) >= 3 else float("nan")
    return {"L": L, "n": len(reg), "nb": len(y), "sig": sig, "noise": max(_noise(y), float(o["s_min"])), "cps": cps}


def event_days_in(calendar, now: pd.Timestamp, h: float, o: dict) -> float:
    """Days of (now, now + h] that fall within `event_days` of a scheduled major event's start."""
    if calendar is None:
        return 0.0
    a, b = now.to_pydatetime(), (now + pd.Timedelta(days=h)).to_pydatetime()
    tot = 0.0
    for e in calendar.occurrences(a - pd.Timedelta(days=float(o["event_days"])).to_pytimedelta(), b,
                                  include_recurring=False):
        if e.type not in MAJOR_TYPES:
            continue
        s = pd.Timestamp(e.start)
        t = s + pd.Timedelta(days=float(o["event_days"]))
        lo, hi = max(s, now), min(t, now + pd.Timedelta(days=h))
        tot += max(0.0, (hi - lo) / pd.Timedelta(days=1))
    return tot


def ndtr(x):
    """The standard normal CDF (Abramowitz and Stegun 7.1.26, |error| < 1.5e-7; numpy has no erf)."""
    x = np.asarray(x, dtype=float)
    z = np.abs(x) / math.sqrt(2.0)
    t = 1.0 / (1.0 + 0.3275911 * z)
    y = 1.0 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * np.exp(-z * z)
    return 0.5 * (1.0 + np.sign(x) * y)


def mixture_quantiles(m: np.ndarray, sd: np.ndarray, p: np.ndarray, steps: np.ndarray,
                      qs=(0.1, 0.9), iters: int = 30) -> tuple[np.ndarray, np.ndarray]:
    """Quantiles of Y = m + N(0, sd^2) + J S, J ~ Bernoulli(p), S drawn from `steps` (equal weights), per row, by
    bisection on the mixture's CDF."""
    st = steps if len(steps) else np.zeros(1)
    out = []
    for q in qs:
        lo = m - 6 * sd - np.abs(st).max() - 0.5
        hi = m + 6 * sd + np.abs(st).max() + 0.5
        for _ in range(iters):
            mid = (lo + hi) / 2
            z0 = ndtr((mid - m) / sd)
            zj = ndtr((mid[:, None] - m[:, None] - st[None, :]) / sd[:, None]).mean(axis=1)
            F = (1 - p) * z0 + p * zj
            lo = np.where(F < q, mid, lo)
            hi = np.where(F < q, hi, mid)
        out.append((lo + hi) / 2)
    return out[0], out[1]


def step_forecast(bins: pd.DataFrame, level12: pd.Series, now: pd.Timestamp, horizons, calendar=None,
                  opts: dict | None = None, calib: dict | None = None, items=None) -> pd.DataFrame:
    """The step engine at origin `now`: rows item, h, median, p10, p90 (copper) and lm / lq10 / lq90 / scale (log)
    for calibration. `bins`: bin_matrix rows (ends at or before `now` are read, the last `win_days`); `level12`:
    no change (the 12-hour median mkt, copper, by item); `calib`: {h: (q10, q90)} standardized quantiles from
    fit_step_calibration, None for the mixture's own."""
    o = dict(STEP_DEFAULTS, **(opts or {}))
    b = bins[(bins.index <= now) & (bins.index > now - pd.Timedelta(days=float(o["win_days"])))]
    items = list(level12.index if items is None else items)
    ck = (now, tuple(float(o[k]) for k in ("win_days", "tau", "min_shift", "min_seg", "max_depth", "s_min")))
    states = _STATE_CACHE.setdefault((id(bins), ck), {})     # one item list per house and origin (the race's)
    for i in items if not states else ():
        if int(i) in states:
            continue
        if i not in b.columns:
            continue
        y = b[i].to_numpy(float)
        y = y[np.isfinite(y)]
        st = item_state(y, o)
        if st is not None:
            states[int(i)] = st
    # the house's step rate and sizes, from the steps found in this window
    sizes = np.array([d for st in states.values() for _, d in st["cps"]], dtype=float)
    good_days = sum(st["nb"] for st in states.values()) * BIN_H / 24.0
    lam = len(sizes) / good_days if good_days > 0 else 0.0
    if len(sizes) > 100:     # the size distribution as 100 quantiles (the mixture's cost grows with them)
        sizes = np.quantile(sizes, (np.arange(100) + 0.5) / 100)
    rows = []
    ids = np.array(sorted(states), dtype=int)
    if not len(ids):
        return pd.DataFrame(columns=["item", "h", "lm", "scale", "median", "p10", "p90", "regime_n", "nb", "p_step",
                                     "new_step"])
    r = np.log(level12.reindex(ids).astype(float).clip(lower=1).to_numpy())
    L = np.array([states[i]["L"] for i in ids])
    n = np.array([states[i]["n"] for i in ids], dtype=float)
    nb = np.array([states[i]["nb"] for i in ids], dtype=float)
    sig = np.array([states[i]["sig"] for i in ids])
    noise = np.array([states[i]["noise"] for i in ids])
    sig = np.where(np.isfinite(sig), sig, noise)
    pool = float(np.nanmedian(sig)) if np.isfinite(sig).any() else 0.1
    sig = np.where(np.isfinite(sig), np.maximum(sig, float(o["s_min"])), pool)
    r = np.where(np.isfinite(r), r, L)
    noise = np.where(np.isfinite(noise), noise, sig)
    if float(o["k_sig"]) > 0:
        # a good's own scales are read on its regime's few bins (a flat listing reads 0): each is shrunk in log
        # toward the median of the goods at its price level, by k_sig bins of evidence
        lvl = np.searchsorted(LEVEL_EDGES, np.exp(r))
        wn = n / (n + float(o["k_sig"]))
        for v in ("sig", "noise"):
            a = sig if v == "sig" else noise
            pm = np.array([np.median(a[lvl == b]) if (lvl == b).sum() >= 5 else np.median(a) for b in lvl])
            a = np.exp(wn * np.log(a) + (1 - wn) * np.log(pm))
            if v == "sig":
                sig = a
            else:
                noise = a
    gap = r - L
    near = np.abs(gap) <= float(o["c_new"]) * np.maximum(noise, sig)
    m = np.where(near, L + (1.0 - float(o["w"])) * gap, r)
    for h in horizons:
        h = float(h)
        ev = event_days_in(calendar, now, h, o)
        p = 1.0 - math.exp(-lam * (h + (float(o["k_event"]) - 1.0) * ev))
        # the level's own error (regime median over n bins), the target's noise around the level; a gap read as a
        # new step keeps one noise scale of the level's error
        sd_lvl = np.where(near, 1.2533 * sig / np.sqrt(np.maximum(n, 1)), noise)
        sd = np.sqrt(sig ** 2 + sd_lvl ** 2)
        q10, q90 = mixture_quantiles(m, sd, np.full(len(m), p), sizes)
        scale = np.maximum((q90 - q10) / (2 * Z90), float(o["s_min"]))
        if calib and h in calib:
            c10, c90 = (np.full(len(m), calib[h][0]), np.full(len(m), calib[h][1]))
            if o.get("cal_cells"):
                lv = np.searchsorted(LEVEL_EDGES, np.exp(m))
                for b in np.unique(lv):
                    if (h, int(b)) in calib:
                        c10[lv == b], c90[lv == b] = calib[(h, int(b))]
            q10, q90 = m + c10 * scale, m + c90 * scale
        q10 = np.minimum(q10, m - 0.01)
        q90 = np.maximum(q90, m + 0.01)
        rows.append(pd.DataFrame({"item": ids, "h": h, "lm": m, "scale": scale, "median": np.exp(m),
                                  "p10": np.exp(q10), "p90": np.exp(q90), "regime_n": n, "nb": nb, "p_step": p,
                                  "new_step": (~near).astype(int)}))
    return pd.concat(rows, ignore_index=True)


def fit_step_calibration(resolved: pd.DataFrame | None, now: pd.Timestamp, o: dict) -> dict | None:
    """{h: (q10, q90)} of (log actual - lm) / scale over the engine's resolved rows of the last `cal_days`, shrunk
    toward the mixture's own (-1.2816, +1.2816) by `k_cal` rows. Only rows whose good had `cal_min_bins` bins of
    history at the origin count (a house's first days read scales on a few bins). A horizon with no resolved rows
    of its own keeps the mixture's quantiles."""
    if not o.get("cal") or resolved is None or resolved.empty:
        return None
    r = resolved[(resolved["target"] <= now) & (resolved["target"] > now - pd.Timedelta(days=float(o["cal_days"])))]
    if "nb" in r:
        r = r[r["nb"] >= float(o["cal_min_bins"])]
    if r.empty:
        return None
    out = {}
    k = float(o["k_cal"])
    prior = np.array([-Z90, Z90])
    def qs(g):
        z = ((g["la"] - g["lm"]) / g["scale"]).to_numpy()
        return len(z), np.array([np.quantile(z, 0.1), np.quantile(z, 0.9)])
    for h, g in r.groupby("h"):
        nz, q = qs(g)
        par = (nz * q + k * prior) / (nz + k)
        out[float(h)] = tuple(par)
        if o.get("cal_cells"):
            for b, gb in g.groupby(np.searchsorted(LEVEL_EDGES, np.exp(g["lm"].to_numpy()))):
                nb_, qb = qs(gb)
                out[(float(h), int(b))] = tuple((nb_ * qb + 4 * k * par) / (nb_ + 4 * k))
    return out


# ------------------------------------------------------------------------------------------------ stage 1
def stage1_house(house: int, data: str, archives: str, work: str) -> str:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from forecast_v3_race import race_origins
    from wowgold import backtest as bt
    from wowgold import forecast_v3 as v3
    from wowgold.forecast import forecast_items

    out = Path(work) / f"stage1_h{house}.pkl"
    if out.exists():
        return str(out)
    t0 = time.time()
    env = bt.live_env(house, data=data, cache=str(Path(work) / f"cache_{house}"))
    tracked = {int(i) for i in json.loads((Path(data) / "state" / "tracked.json").read_text(encoding="utf-8"))["items"]}
    full = bt.load_house(house, archives, data, items=tracked)
    last_ts = full["ts"].max()
    tmat = bt.target_matrix(full, "mkt")
    v2_opts = env.setting("forecast.v2") or None
    recs = []
    for now in race_origins(full):
        hz = tuple(h for h in HORIZONS if now + pd.Timedelta(days=h) <= last_ts + pd.Timedelta(hours=WINDOW_H))
        if not hz:
            continue
        hist = full[full["ts"] <= now]
        view = env.build_view(hist)
        if view.empty:
            continue
        drift = env.market_drift(now)
        kw = dict(horizons=hz, band_scale=env.band_scale, recurring=env.recurring,
                  drift_mode=str(env.setting("forecast.drift_mode", "legacy")),
                  best_target=str(env.setting("forecast.best_target", "legacy")),
                  best_max_days=float(env.setting("forecast.best_max_days", 14)))
        summ, pts = forecast_items(view, hist, env.calendar, env.priors, now.to_pydatetime(), env.launch, drift,
                                   model="v2", v2_opts=v2_opts, **kw)
        if pts is None or pts.empty:
            continue
        labs = {f"+{h}d" for h in hz}
        pts = pts[pts["label"].isin(labs)].reset_index(drop=True)
        _, lpts = forecast_items(view, hist, env.calendar, env.priors, now.to_pydatetime(), env.launch, drift,
                                 model="legacy", **kw)
        lpts = lpts[lpts["label"].isin(labs)][["item", "label", "median", "p10", "p90"]].reset_index(drop=True)
        o3 = v3.options(None)
        grid = v3.smoothed_grid(hist, now, int(o3["smooth_h"]))
        scales = v3.realized_scale(hist, now, hz, levels=summ["level"].astype(float), opts=o3, grid=grid)
        rec12 = hist[(hist["ts"] >= now - pd.Timedelta(hours=12)) & (hist["mkt"] > 0)]
        level12 = rec12.groupby("item")["mkt"].median()
        nb = bt.naive_bands(hist, hz)
        tgt = {h: now + pd.Timedelta(days=h) for h in hz}
        act = bt.actuals(tmat, list(tgt.values()), WINDOW_H)
        when = [tgt[min(tgt, key=lambda x, d=d: abs(x - d))] for d in pts["h_days"].astype(float)]
        key = pd.MultiIndex.from_arrays([np.array(when, dtype=object), pts["item"].astype(int).to_numpy()])
        pts["actual"] = act.reindex(key).to_numpy(float)
        vcols = [c for c in ("tags", "cap") if c in view]
        recs.append({"origin": now, "summary": summ, "points": pts, "legacy": lpts, "view": view[vcols].copy(),
                     "scales": scales, "level12": level12, "naive_bands": nb})
        print(f"  h{house} {now:%m-%d %H:%M} {time.time() - t0:.0f}s", file=sys.stderr, flush=True)
    bins = bin_matrix(full)
    with open(out, "wb") as f:
        pickle.dump({"house": house, "recs": recs, "bins": bins, "seconds": round(time.time() - t0, 1),
                     "items": int(full["item"].nunique()), "data_end": str(last_ts)}, f)
    print(f"stage 1 house {house}: {len(recs)} origins, {time.time() - t0:.0f} s", file=sys.stderr, flush=True)
    return str(out)


# ------------------------------------------------------------------------------------------------ stage 2
def load_stages(work: Path) -> dict:
    st = {}
    for h in HOUSES:
        with open(work / f"stage1_h{h}.pkl", "rb") as f:
            st[h] = pickle.load(f)
    return st


def run_v3(st: dict, env) -> dict:
    """v3 (DEFAULT_OPTS) at every origin, calibrated on earlier origins' resolved rows: {origin: points}."""
    from wowgold import forecast_v3 as v3
    o = v3.options(None)
    past, out = [], {}
    for rec in st["recs"]:
        now = rec["origin"]
        res = pd.concat(past, ignore_index=True) if past else None
        cal = v3.fit_calibration(res, now - CAL_LAG, o)
        _, p = v3.apply(rec["view"], None, env.calendar, env.priors, now.to_pydatetime(), rec["summary"],
                        rec["points"], opts=o, calib=cal, recurring=env.recurring, scales=rec["scales"])
        out[now] = p
        ok = p["actual"] > 0
        past.append(pd.DataFrame({
            "target": pd.to_datetime(p.loc[ok, "target"], utc=True), "h": p.loc[ok, "h_days"].astype(float),
            "lmed_v2": np.log(p.loc[ok, "median_v2"].astype(float).clip(lower=1)), "move": p.loc[ok, "move"],
            "scale": p.loc[ok, "scale"], "scale_n": p.loc[ok, "scale_n"], "event": p.loc[ok, "event"],
            "slow": p.loc[ok, "slow"], "median": p.loc[ok, "median"], "la": np.log(p.loc[ok, "actual"].astype(float))}))
    return out


def run_step(st: dict, env, opts: dict) -> dict:
    """The step engine at every origin of one house, calibrated on its own earlier resolved rows: {origin: frame}."""
    o = dict(STEP_DEFAULTS, **(opts or {}))
    past, out = [], {}
    for rec in st["recs"]:
        now = rec["origin"]
        pts = rec["points"]
        hz = sorted({float(h) for h in pts["h_days"]})
        res = pd.concat(past, ignore_index=True) if past else None
        cal = fit_step_calibration(res, now - CAL_LAG, o)
        f = step_forecast(st["bins"], rec["level12"], now, hz, env.calendar, o, cal,
                          items=sorted(set(pts["item"].astype(int))))
        f = f.merge(pts[["item", "h_days", "actual"]].rename(columns={"h_days": "h"}), on=["item", "h"], how="left")
        out[now] = f
        ok = f["actual"] > 0
        past.append(pd.DataFrame({"target": now + pd.to_timedelta(f.loc[ok, "h"], unit="D"),
                                  "h": f.loc[ok, "h"], "lm": f.loc[ok, "lm"], "scale": f.loc[ok, "scale"],
                                  "nb": f.loc[ok, "nb"],
                                  "la": np.log(f.loc[ok, "actual"].astype(float))}))
    return out


def scored(st: dict, v3pts: dict, steppts: dict, house: int) -> pd.DataFrame:
    """One row per (origin, item, horizon) that every engine forecast and that resolved: each engine's WIS,
    coverage and |log error|."""
    from wowgold.backtest import wis
    parts = []
    for rec in st["recs"]:
        now = rec["origin"]
        p = rec["points"][["item", "label", "h_days", "median", "p10", "p90", "actual"]].rename(
            columns={"median": "m_v2", "p10": "lo_v2", "p90": "hi_v2"})
        lg = rec["legacy"].rename(columns={"median": "m_legacy", "p10": "lo_legacy", "p90": "hi_legacy"})
        p = p.merge(lg, on=["item", "label"], how="inner")
        v3p = v3pts[now][["item", "label", "median", "p10", "p90"]].rename(
            columns={"median": "m_v3", "p10": "lo_v3", "p90": "hi_v3"})
        p = p.merge(v3p, on=["item", "label"], how="inner")
        sp = steppts[now][["item", "h", "median", "p10", "p90", "new_step", "regime_n"]].rename(
            columns={"h": "h_days", "median": "m_step", "p10": "lo_step", "p90": "hi_step"})
        p = p.merge(sp, on=["item", "h_days"], how="inner")
        lv = rec["level12"].reindex(p["item"].astype(int)).to_numpy(float)
        p["m_no_change"] = lv
        p["m_no_change_spread"] = lv
        nb = rec["naive_bands"]
        lo_q = p["h_days"].map(lambda h, nb=nb: nb.get(float(h), (np.nan, np.nan))[0]).astype(float)
        hi_q = p["h_days"].map(lambda h, nb=nb: nb.get(float(h), (np.nan, np.nan))[1]).astype(float)
        p["lo_no_change"], p["hi_no_change"] = lv * np.exp(lo_q), lv * np.exp(hi_q)
        hw = (hi_q - lo_q) / 2
        p["lo_no_change_spread"], p["hi_no_change_spread"] = lv * np.exp(-hw), lv * np.exp(hw)
        p["origin"] = now
        parts.append(p)
    j = pd.concat(parts, ignore_index=True)
    need = [f"{k}_{e}" for e in ENGINES for k in ("m", "lo", "hi")]
    j = j[(j["actual"] > 0) & np.isfinite(j[need].astype(float)).all(axis=1) & (j[need] > 0).all(axis=1)].copy()
    la = np.log(j["actual"].astype(float))
    for e in ENGINES:
        lo, md, hi = (np.log(j[f"{k}_{e}"].astype(float).clip(lower=1)) for k in ("lo", "m", "hi"))
        j[f"wis_{e}"] = wis(lo, md, hi, la)
        j[f"cov_{e}"] = ((la >= lo) & (la <= hi)).astype(float)
        j[f"ae_{e}"] = (md - la).abs()
        j[f"w_{e}"] = hi - lo
    # ablation: no change's median with the step engine's band (the band's part of any gain)
    lm_s = np.log(j["m_step"].astype(float))
    lr = np.log(j["m_no_change"].astype(float))
    j["wis_nc_stepband"] = wis(np.log(j["lo_step"].astype(float)) - lm_s + lr, lr,
                               np.log(j["hi_step"].astype(float)) - lm_s + lr, la)
    j["house"] = house
    j["h"] = j["h_days"].round().astype(int)
    j["tday"] = (pd.to_datetime(j["origin"], utc=True) + pd.to_timedelta(j["h"], unit="D")
                 - pd.Timedelta(hours=10)).dt.strftime("%Y-%m-%d")
    keep = ["house", "origin", "item", "h", "tday", "new_step", "regime_n", "wis_nc_stepband"] + \
        [f"{k}_{e}" for e in ENGINES for k in ("wis", "cov", "ae", "w")]
    return j[keep].reset_index(drop=True)


def all_rows(stages: dict, envs: dict, opts: dict, houses, v3cache: dict) -> pd.DataFrame:
    parts = []
    for h in houses:
        if h not in v3cache:
            v3cache[h] = run_v3(stages[h], envs[h])
        parts.append(scored(stages[h], v3cache[h], run_step(stages[h], envs[h], opts), h))
    return pd.concat(parts, ignore_index=True)


def split(rows: pd.DataFrame, name: str) -> pd.DataFrame:
    if name == "dev":
        return rows[rows["house"].isin(DEV) & (rows["tday"] < FINAL_FROM)]
    if name == "test":
        return rows[rows["house"].isin(HELD) & (rows["tday"] < FINAL_FROM)]
    if name == "final":
        return rows[rows["tday"] >= FINAL_FROM]
    raise ValueError(name)


# ------------------------------------------------------------------------------------------------ the reports
def day_blocks(g: pd.DataFrame, a: str, b: str, h: int) -> dict:
    """forecast_day_blocks on the per-target-day mean of wis_a - wis_b (houses pooled within a day)."""
    from wowgold.research import forecast_day_blocks
    per_day = (g[f"wis_{a}"] - g[f"wis_{b}"]).groupby(g["tday"]).mean()
    return forecast_day_blocks(per_day, float(h))


def table(rows: pd.DataFrame, title: str, ref: str = "no_change") -> list[dict]:
    print(f"\n### {title}\n")
    others = [e for e in ENGINES if e != ref]
    print("| horizon | n | target days | WIS " + ref + " | " + " | ".join(f"{e}/{ref}" for e in others) +
          " | step - no_change per day (90%, n_eff) | inside: " + ", ".join(ENGINES) + " |")
    print("|---|---|---|---|" + "---|" * len(others) + "---|---|")
    out = []
    for h, g in rows.groupby("h"):
        rat = {e: float(g[f"wis_{e}"].sum() / g[f"wis_{ref}"].sum()) for e in others}
        db = day_blocks(g, "step", ref, h)
        cov = {e: float(g[f"cov_{e}"].mean()) for e in ENGINES}
        d = {"h": int(h), "n": int(len(g)), "days": int(g["tday"].nunique()), "wis_ref": float(g[f"wis_{ref}"].mean()),
             "ratio": rat, "step_minus_ref": db, "coverage": cov,
             "wis": {e: float(g[f"wis_{e}"].mean()) for e in ENGINES},
             "mae": {e: float(g[f"ae_{e}"].mean()) for e in ENGINES},
             "width": {e: float(g[f"w_{e}"].median()) for e in ENGINES},
             "nc_stepband_ratio": float(g["wis_nc_stepband"].sum() / g[f"wis_{ref}"].sum())}
        out.append(d)
        ci = (f"{db['mean']:+.4f} ({db['lo']:+.4f} to {db['hi']:+.4f}, {db['n_eff']:g})" if db["lo"] is not None
              else f"{db['mean']:+.4f} (no interval, {db['blocks']} blocks)")
        print(f"| +{int(h)}d | {d['n']} | {d['days']} | {d['wis_ref']:.4f} | " +
              " | ".join(f"{rat[e]:.3f}" for e in others) + f" | {ci} | " +
              ", ".join(f"{100 * cov[e]:.0f}%" for e in ENGINES) + " |")
    print("\n| horizon | mean abs log error: " + ", ".join(ENGINES) + " | median width: " + ", ".join(ENGINES) +
          " | no_change median + step band / no_change |")
    print("|---|---|---|---|")
    for d in out:
        print(f"| +{d['h']}d | " + ", ".join(f"{d['mae'][e]:.4f}" for e in ENGINES) + " | " +
              ", ".join(f"{d['width'][e]:.2f}" for e in ENGINES) + f" | {d['nc_stepband_ratio']:.3f} |")
    return out


def by_house(rows: pd.DataFrame, title: str) -> dict:
    print(f"\n### {title}\n")
    print("| house | " + " | ".join(f"+{h}d step/nc (v3/nc), inside step" for h in sorted(rows["h"].unique())) + " |")
    print("|---|" + "---|" * rows["h"].nunique())
    res = {}
    for hs in HOUSES:
        g = rows[rows["house"] == hs]
        if g.empty:
            continue
        cells = []
        res[hs] = {}
        for h in sorted(rows["h"].unique()):
            x = g[g["h"] == h]
            if x.empty:
                cells.append("-")
                continue
            r = float(x["wis_step"].sum() / x["wis_no_change"].sum())
            r3 = float(x["wis_v3"].sum() / x["wis_no_change"].sum())
            c = float(x["cov_step"].mean())
            res[hs][int(h)] = {"step": r, "v3": r3, "cov_step": c, "n": int(len(x))}
            cells.append(f"{r:.3f} ({r3:.3f}), {100 * c:.0f}%")
        print(f"| {hs} | " + " | ".join(cells) + " |")
    return res


def verdict(test: list[dict], final: list[dict] | None) -> dict:
    t = {d["h"]: d for d in test}
    hz = [h for h in (1, 3, 7) if h in t]
    a_sig = sum(1 for h in hz if t[h]["step_minus_ref"]["hi"] is not None and t[h]["step_minus_ref"]["hi"] < 0)
    a_pt = all(t[h]["step_minus_ref"]["mean"] < 0 for h in hz)
    a_worst = all(t[h]["ratio"]["step"] <= 1.01 for h in hz)
    b = all(0.72 <= t[h]["coverage"]["step"] <= 0.88 for h in hz)
    out = {"a": bool(a_sig >= 2 and a_pt and a_worst), "a_significant_horizons": a_sig, "b": bool(b)}
    if final is not None:
        f = {d["h"]: d for d in final}
        fz = [h for h in (1, 3, 7) if h in f]
        below = sum(1 for h in fz if f[h]["ratio"]["step"] < 1.0)
        worst = all(f[h]["ratio"]["step"] <= 1.02 for h in fz)
        out["c"] = bool(below >= 2 and worst)
        out["better"] = bool(out["a"] and out["b"] and out["c"])
    return out


# the choice on dev: each step tries its values with the others at the best so far
SEARCH = [
    ("tau", [3.0, 4.0, 5.0, 6.0]),
    ("w", [0.0, 0.25, 0.5, 0.75, 1.0]),
    ("c_new", [2.0, 3.0, 5.0]),
    ("min_shift", [0.03, 0.05, 0.1]),
    ("win_days", [7.0, 14.0]),
    ("cal", [False, True]),
]


# the second round (dev only, after round 1's dev table showed the bands too narrow and the calibration hurting)
SEARCH2 = [
    ("k_sig", [0.0, 8.0, 24.0]),
    ("cal_min_bins", [0, 16, 32]),
    ("cal", [False, True]),
    ("cal_cells", [False, True]),
    ("cal_days", [5.0, 10.0]),
]


def objective(rows: pd.DataFrame) -> float:
    return float(rows[rows["h"] <= 7].groupby("h")["wis_step"].mean().mean())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("data", type=Path)
    ap.add_argument("--archives", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--stage", choices=["1", "dev", "dev2", "test", "final"], required=True)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    a.work.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    if a.stage == "1":
        with ProcessPoolExecutor(max_workers=a.jobs) as ex:
            list(ex.map(stage1_house, HOUSES, [str(a.data)] * 7, [str(a.archives)] * 7, [str(a.work)] * 7))
        print(f"stage 1 done in {time.time() - t0:.0f} s", file=sys.stderr)
        return 0
    from wowgold import backtest as bt
    stages = load_stages(a.work)
    envs = {h: bt.live_env(h, data=str(a.data), cache=str(a.work / f"cache_{h}")) for h in HOUSES}
    v3cache: dict = {}
    chosen_p = a.work / "chosen.json"
    res: dict = {}
    if a.stage in ("dev", "dev2"):
        best = {k: STEP_DEFAULTS[k] for k, _ in SEARCH}
        search = SEARCH
        if a.stage == "dev2":     # the second round on dev: the scale's shrinkage and the calibration's cells
            best = json.loads((a.work / "chosen_round1.json").read_text(encoding="utf-8"))
            search = SEARCH2
        cache = {}

        def score(o):
            k = json.dumps(o, sort_keys=True)
            if k not in cache:
                cache[k] = objective(split(all_rows(stages, envs, o, DEV, v3cache), "dev"))
            return cache[k]
        trail = [("start", None, round(score(best), 5))]
        for name, vals in search:
            sc = {json.dumps(v): score(dict(best, **{name: v})) for v in vals}
            best[name] = min(vals, key=lambda v: sc[json.dumps(v)])
            trail.append((name, best[name], {k: round(x, 5) for k, x in sc.items()}))
            print(f"  {name}: {best[name]}  {trail[-1][2]}", file=sys.stderr, flush=True)
        chosen_p.write_text(json.dumps(best, indent=1), encoding="utf-8")
        print("\n## The step engine's options, chosen on dev\n")
        print("```\n" + json.dumps(best) + "\n```\n")
        print("| step | value | objective (mean over +1/+3/+7 d of mean WIS) by value |")
        print("|---|---|---|")
        for t in trail:
            print(f"| {t[0]} | {t[1]} | {t[2]} |")
        rows = split(all_rows(stages, envs, best, DEV, v3cache), "dev")
        res = {"chosen": best, "trail": trail, "dev": table(rows, "Dev: houses 111, 113, 116, targets to Dec 7")}
    else:
        best = json.loads(chosen_p.read_text(encoding="utf-8"))
        print(PREREG)
        houses = HELD if a.stage == "test" else HOUSES
        rows_all = all_rows(stages, envs, best, houses, v3cache)
        test = table(split(rows_all, "test"), "Test: houses 114, 117, 120, 124, targets to Dec 7")
        res = {"chosen": best, "test": test, "test_by_house": by_house(split(rows_all, "test"), "Test, by house")}
        # ablations on test (the pre-registered verdict reads the chosen options only)
        for nm, o in ((("with calibration" if not best["cal"] else "without calibration"), dict(best, cal=not best["cal"])),
                      ("w = 0 (no-change median, step band)", dict(best, w=0.0))):
            r = split(all_rows(stages, envs, o, HELD, v3cache), "test")
            res[f"test_{nm}"] = table(r, f"Test, ablation: {nm}")
        final = None
        if a.stage == "final":
            fr = split(rows_all, "final")
            final = table(fr, "Final week: all seven houses, targets Dec 8 to 14 (held out until now)")
            res["final"] = final
            res["final_by_house"] = by_house(fr, "Final week, by house")
            res["final_by_day"] = {}
            print("\n### Final week, +1 day, by target day (step / no_change, v3 / no_change, inside step)\n")
            print("| target day | n | step/nc | v3/nc | v2/nc | inside step | inside nc | inside v3 |")
            print("|---|---|---|---|---|---|---|---|")
            for dday, g in fr[fr["h"] == 1].groupby("tday"):
                d = {e: float(g[f"wis_{e}"].sum() / g["wis_no_change"].sum()) for e in ("step", "v3", "v2")}
                res["final_by_day"][dday] = d
                print(f"| {dday} | {len(g)} | {d['step']:.3f} | {d['v3']:.3f} | {d['v2']:.3f} | "
                      f"{100 * g['cov_step'].mean():.0f}% | {100 * g['cov_no_change'].mean():.0f}% | "
                      f"{100 * g['cov_v3'].mean():.0f}% |")
            # step engine's median read as a new step vs a regime level
            print("\n### Final week, by the engine's own reading (gap read as a new step or not)\n")
            print("| reading | h | n | step/nc | inside step |")
            print("|---|---|---|---|---|")
            for (ns, h), g in fr.groupby(["new_step", "h"]):
                print(f"| {'new step (m = no change)' if ns else 'regime level'} | +{h}d | {len(g)} | "
                      f"{g['wis_step'].sum() / g['wis_no_change'].sum():.3f} | {100 * g['cov_step'].mean():.0f}% |")
            for nm, o in ((("with calibration" if not best["cal"] else "without calibration"), dict(best, cal=not best["cal"])),
                          ("no event bump", dict(best, k_event=1.0)), ("w = 0 (no-change median, step band)", dict(best, w=0.0))):
                r = split(all_rows(stages, envs, o, HOUSES, v3cache), "final")
                res[f"final_{nm}"] = table(r, f"Final week, ablation: {nm}")
        res["verdict"] = verdict(test, final)
        print("\nverdict: " + json.dumps(res["verdict"]))
    print(f"\n{time.time() - t0:.0f} s", file=sys.stderr)
    if a.out:
        a.out.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
