"""Forecast v3, a CANDIDATE (not switched on): v2's median, bands from each good's own realized volatility.

The audit of Dec 14, 2026 (research/studies/2026-12-14-forecast-calibration.md) found v2's median unbiased at 1-7
days but its 10%-90% band holding 73-77% of outcomes: on target on calm days, 70-75% around the raid unlock, 65% for
goods at 1-10g and 86% over 10g, 55-59% for the event-touched tags and 90-96% (too wide) for gear, epics and bags.
The priors retro (2026-12-14-priors-retro.md) found that the event and drift priors tie or lose to no-change out of
sample. v3 changes two things and keeps the rest of v2:

1. **The band.** Each good's scale is the realized change of its own smoothed log price over the forecast's lag in
   the last `vol_days` days (`realized_scale`: a robust spread of x(t) - x(t - L), with x the trailing `smooth_h`
   hour median of log mkt), extrapolated as (H / L) ** `beta` when the history is shorter than the horizon, shrunk in
   log toward the median scale of goods at the same price level by `k_items` days of evidence, optionally mixed with
   v2's own band (`mix_v2`) and with the priors' sd of the event effect's change (`event_sd`). The band is then
   `median * exp(q10 * scale)` .. `median * exp(q90 * scale)`, where q10 / q90 are the 10% / 90% quantiles of the
   standardized residuals (log actual - log median) / scale of v3's OWN resolved past forecasts (`fit_calibration`):
   a horizon cell shrunk toward all horizons and, below it, the `cells` chosen: price level (the default), an event
   cell (`event_cells`: calm / near a major calendar event / near it and touched by its priors) and slow goods
   (gear, epics, world drops, bags). The event cell is an option, off by default: in the race it changed nothing
   (one event, learned only once its days had resolved). Before any
   forecast has resolved the quantiles are the prior's, +-1.2816 * `c0`. Every number a band uses is from before
   the origin: the scale from hourly rows up to `now`, the calibration from forecasts whose target has passed.
2. **The median (optional).** `shrink` keeps that share of the event and drift move v2 adds to its level model's
   median (1 = v2's median; 0 = the level model's no-event median). With `shrink_mode` "online" the share is chosen
   at each origin from the resolved forecasts (the grid value with the smallest absolute error, shrunk toward
   `shrink` by `k_shrink` rows).

How it is called: `forecast.forecast_items(..., model="v3", v3_opts=..., v3_calib=...)` runs v2 and passes its
output through `apply`. `v3_calib` is a `Calibration` (`fit_calibration` on resolved rows; None: the prior's).
The live pipeline runs it only as a shadow (settings `forecast.shadow: v3`, off by default; `forecast.model` accepts
legacy / v2 only): pipeline.shadow_forecast, calibrated on the last `cal_days` of its own scored shadow rows
(learn/scores_v3, `resolved_from_scores`), the prior's band before any has resolved.
The race against v2: research/studies/forecast_v3_race.py and 2026-12-14-forecast-v3-race.md.
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass, field
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

Z90 = 1.2816

# The defaults are the options chosen on the dev houses 111, 113 and 116 in the race of Dec 14, 2026
# (research/studies/2026-12-14-forecast-v3-race.md; its search starts from forecast_v3_race.UNTUNED).
DEFAULT_OPTS: dict = {
    "vol_days": 14.0,       # realized scale: the last this many days of lag changes
    "smooth_h": 6,          # ... of the trailing this-many-hour median of log mkt (one odd snapshot is not a move)
    "lags_h": (6, 12, 24, 48, 72, 120, 168),
    "min_obs": 24,          # a lag counts for an item with this many changes measured
    "beta": 0.2,            # scale beyond the longest measured lag: x (H / L) ** beta (0.5: a random walk)
    "estimator": "mean_abs",    # "mean_abs" (1.2533 mean |d|) or "mad" (1.4826 median |d|)
    "k_items": 3.0,         # shrinkage of an item's log scale toward its price level's median, in days of evidence
    "s_min": 0.01,          # the scale's floor (log)
    "mix_v2": 0.0,          # share of v2's own band (half-width / 1.2816, squared) in the scale
    "event_sd": 0.0,        # weight of the priors' sd of the event effect's change (squared) in the scale
    "c0": 1.0,              # the prior's band before any forecast has resolved: +-1.2816 * c0 scales
    "k0": 200.0,            # rows: the pooled quantile's shrinkage toward the prior
    "k_cell": 800.0,        # rows: each finer cell's shrinkage toward its parent
    "cal_days": 10.0,       # calibration window: forecasts whose target fell in the last this many days
    "min_cal_n": 24,        # ... and whose scale was measured on at least this many lag changes (a house's first
                            # days measure scales on a few hours: their residuals would widen every later band)
    "cells": ("level",),    # cells below the horizon: any of "event", "level", "slow"
    "near_before_d": 3.0,   # "near an event": a major event starts within this many days after the target ...
    "near_after_d": 4.0,    # ... or started at most this many days before the origin
    "major_types": ("raid_unlock", "content_patch", "holiday", "hardcore_launch", "profession_update",
                    "pvp_season"),
    "shrink": 1.0,          # share of v2's event + drift move kept in the median (1 = v2's median)
    "shrink_mode": "online",    # or "fixed"
    "shrink_grid": (0.0, 0.25, 0.5, 0.75, 1.0),
    "k_shrink": 2000.0,     # rows: the online share's shrinkage toward `shrink`
}

LEVEL_EDGES = (1_000.0, 10_000.0, 100_000.0)     # copper: <10s | 10s-1g | 1-10g | >10g
SLOW_TAGS = frozenset({"gear", "epic", "world_drop", "bag"})


def options(opts: dict | None) -> dict:
    o = dict(DEFAULT_OPTS)
    for k, v in (opts or {}).items():
        if k not in DEFAULT_OPTS:
            raise ValueError(f"forecast v3: unknown option {k!r}")
        o[k] = v
    if o["shrink_mode"] not in ("fixed", "online"):
        raise ValueError(f"forecast v3: shrink_mode must be fixed or online, not {o['shrink_mode']!r}")
    if o["estimator"] not in ("mad", "mean_abs"):
        raise ValueError(f"forecast v3: estimator must be mad or mean_abs, not {o['estimator']!r}")
    for c in o["cells"]:
        if c not in ("event", "level", "slow"):
            raise ValueError(f"forecast v3: unknown cell {c!r}")
    return o


# ------------------------------------------------------------------------------------------------ the scale
def _log_grid(hourly: pd.DataFrame, now) -> pd.DataFrame:
    """Hour grid x item matrix of log mkt from rows with ts <= now (NaN where missing or not > 0)."""
    h = hourly[(hourly["ts"] <= pd.Timestamp(now)) & (hourly["mkt"] > 0)]
    if h.empty:
        return pd.DataFrame()
    w = h.assign(_t=h["ts"].dt.floor("h")).pivot_table(index="_t", columns="item", values="mkt", aggfunc="last")
    w = w.reindex(pd.date_range(w.index.min(), w.index.max(), freq="h"))
    return np.log(w.astype(float))


def smoothed_grid(hourly: pd.DataFrame, now, smooth_h: int = DEFAULT_OPTS["smooth_h"]) -> pd.DataFrame:
    """The trailing `smooth_h`-hour median of log mkt on the hour grid, from rows with ts <= now only."""
    x = _log_grid(hourly, now)
    return x.rolling(int(smooth_h), min_periods=1).median() if not x.empty else x


def realized_scale(hourly: pd.DataFrame, now, horizons_d, levels: pd.Series | None = None,
                   opts: dict | None = None, grid: pd.DataFrame | None = None) -> pd.DataFrame:
    """Each item's scale (log) at each horizon (days), from its own hourly prices up to `now` only.

    Returns a frame indexed by item with one column per horizon (`float(h)`) and `n_<h>` (changes measured at the lag
    used). `levels` (copper, by item) sets the price-level pools; items in `levels` without enough history get their
    pool's scale. Causal by construction: rows after `now` are dropped first. `grid`: smoothed_grid's frame for the
    same rows, `now` and smooth_h, to compute it once for several options (rows after `now` in it are dropped)."""
    o = options(opts)
    horizons_d = [float(h) for h in horizons_d]
    if grid is None:
        x = smoothed_grid(hourly, now, int(o["smooth_h"]))
    else:
        x = grid[grid.index <= pd.Timestamp(now)] if len(grid) else grid
    items = pd.Index(sorted(set(x.columns) | set(levels.index if levels is not None else [])), name="item")
    out = pd.DataFrame(index=items)
    if x.empty:
        for h in horizons_d:
            out[h], out[f"n_{h}"] = np.nan, 0
        return out
    xs = x.to_numpy()
    T = xs.shape[0]
    first = max(0, T - int(round(float(o["vol_days"]) * 24)))
    lag_s, lag_n = {}, {}
    for L in o["lags_h"]:
        L = int(L)
        if T - L <= 0:
            continue
        a = max(first, L)
        d = xs[a:] - xs[a - L:T - L]
        n = np.sum(~np.isnan(d), axis=0)
        with np.errstate(all="ignore"), warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            if o["estimator"] == "mad":
                s = 1.4826 * np.nanmedian(np.abs(d), axis=0) if len(d) else np.full(xs.shape[1], np.nan)
            else:
                s = 1.2533 * np.nanmean(np.abs(d), axis=0) if len(d) else np.full(xs.shape[1], np.nan)
        lag_s[L], lag_n[L] = s, n
    cols = x.columns
    lv = levels.reindex(items) if levels is not None else pd.Series(np.nan, index=items)
    if levels is None:
        lv = pd.Series(np.exp(np.nanmedian(x.to_numpy()[-12:], axis=0)), index=cols).reindex(items)
    lbin = pd.Series(np.searchsorted(LEVEL_EDGES, lv.fillna(0).to_numpy()), index=items)
    for h in horizons_d:
        H = h * 24.0
        s_it = np.full(len(cols), np.nan)
        n_it = np.zeros(len(cols))
        # the longest measured lag up to H (else the shortest above it), scaled by (H / L) ** beta
        cands = sorted(lag_s)
        below = [L for L in cands if L <= H] or cands[:1]
        for L in reversed(below):
            ok = np.isnan(s_it) & (lag_n[L] >= int(o["min_obs"])) & ~np.isnan(lag_s[L])
            s_it[ok] = lag_s[L][ok] * (H / L) ** float(o["beta"])
            n_it[ok] = lag_n[L][ok]
        s_ser = pd.Series(s_it, index=cols).reindex(items)
        n_ser = pd.Series(n_it, index=cols).reindex(items).fillna(0)
        s_ser = s_ser.clip(lower=float(o["s_min"]))
        # pools: the median scale of the measured items at the same price level (all measured items when a level has
        # fewer than 5)
        meas = s_ser.notna()
        allmed = float(np.nanmedian(s_ser[meas])) if meas.sum() >= 5 else np.nan
        pool = {}
        for b in range(len(LEVEL_EDGES) + 1):
            m = meas & (lbin == b)
            pool[b] = float(np.median(s_ser[m])) if m.sum() >= 5 else allmed
        ps = lbin.map(pool).astype(float).fillna(s_ser)    # no pool: a measured item keeps its own
        w = n_ser / 24.0
        k = float(o["k_items"])
        ls = np.where(meas, (w * np.log(s_ser.fillna(1.0)) + k * np.log(ps)) / (w + k).where(w + k > 0, 1.0), np.log(ps))
        out[h] = np.maximum(np.exp(ls), float(o["s_min"]))     # NaN (no pool at all): apply takes v2's band
        out[f"n_{h}"] = n_ser.astype(int)
    return out


# ------------------------------------------------------------------------------------------------ events
def event_cells(view: pd.DataFrame, calendar, priors, now: datetime, targets: dict, opts: dict | None = None,
                recurring: bool = False) -> dict:
    """{label: Series by item of 0 (calm), 1 (near a major calendar event), 2 (near one and touched: a tag with a
    prior for the event's type)}. "Near": a major event (`major_types`) starts between `near_after_d` days before the
    origin and `near_before_d` days after the target. Only the calendar and the priors: nothing after `now`."""
    from .forecast import event_types_of
    o = options(opts)
    major = set(o["major_types"])
    lo = now - timedelta(days=float(o["near_after_d"]))
    span = max((t for t in targets.values()), default=now)
    evs = [e for e in calendar.occurrences(lo, span + timedelta(days=float(o["near_before_d"])),
                                           include_recurring=recurring)
           if any(t in major for t in event_types_of(e))]
    tags = view["tags"] if "tags" in view else pd.Series([[]] * len(view), index=view.index)
    out = {}
    for label, t in targets.items():
        hi = t + timedelta(days=float(o["near_before_d"]))
        near = [e for e in evs if lo <= e.start <= hi]
        if not near:
            out[label] = pd.Series(0, index=view.index)
            continue
        prof: set = set()
        for e in near:
            for et in event_types_of(e):
                prof |= set(priors.tag_profiles(et))
        out[label] = pd.Series([2 if set(tg or []) & prof else 1 for tg in tags], index=view.index)
    return out


# ------------------------------------------------------------------------------------------------ calibration
@dataclass
class Calibration:
    """Standardized-residual quantiles by cell, and the median's share of the event + drift move.
    `q` maps a cell key (horizon bin, then the opts' cells in order, None for "any") to (q10, q90)."""
    q: dict = field(default_factory=dict)
    shrink: float | None = None
    n: int = 0

    def quantiles(self, hbin: int, extra: tuple, opts: dict) -> tuple[float, float]:
        for k in range(len(extra), -1, -1):
            key = (hbin, *extra[:k], *([None] * (len(extra) - k)))
            if key in self.q:
                return self.q[key]
        if (None,) + (None,) * len(extra) in self.q:
            return self.q[(None,) + (None,) * len(extra)]
        c0 = float(opts["c0"])
        return (-Z90 * c0, Z90 * c0)


def hbin_of(h_days: float) -> int:
    """Horizon bins of the calibration: up to 2 days | up to 5 | up to 10 | longer. The race scored +1, +3 and +7
    days only; the live shadow also logs +14 and +30 days, whose residuals (their scale extrapolated from the 7-day
    lag by (H / L) ** beta) went into the +7 days' bin until the red team of Dec 15, 2026 (R4) gave them their own."""
    return 0 if h_days <= 2.0 else (1 if h_days <= 5.0 else (2 if h_days <= 10.0 else 3))


def _cell_values(df: pd.DataFrame, opts: dict) -> list:
    cols = []
    for c in opts["cells"]:
        if c == "event":
            cols.append(df["event"].astype(int).to_numpy())
        elif c == "level":
            cols.append(np.searchsorted(LEVEL_EDGES, df["median"].astype(float).to_numpy()))
        elif c == "slow":
            cols.append(df["slow"].astype(int).to_numpy())
    return cols


def fit_calibration(resolved: pd.DataFrame, now, opts: dict | None = None) -> Calibration:
    """The calibration at origin `now` from resolved forecasts: rows with `target` (time) <= now and, per row, `h`
    (days), `lmed_v2` (log of v2's median), `move` (log, v2's event + drift part), `scale` (and `scale_n`, for
    `min_cal_n`), `event`, `slow`,
    `median` (copper, for the level cell) and `la` (log actual). Rows whose target is after `now` are dropped here
    (the causality guard), and only targets of the last `cal_days` days count."""
    o = options(opts)
    cal = Calibration()
    if resolved is None or resolved.empty:
        cal.shrink = float(o["shrink"])
        return cal
    now = pd.Timestamp(now)
    t = pd.to_datetime(resolved["target"], utc=True)
    r = resolved[(t <= now) & (t > now - pd.Timedelta(days=float(o["cal_days"])))]
    r = r[np.isfinite(r["la"]) & np.isfinite(r["lmed_v2"]) & (r["scale"] > 0)]
    if float(o["min_cal_n"]) > 0 and "scale_n" in r:
        r = r[r["scale_n"] >= float(o["min_cal_n"])]
    cal.n = int(len(r))
    s0 = float(o["shrink"])
    if o["shrink_mode"] == "online" and len(r):
        e = r["la"].to_numpy() - r["lmed_v2"].to_numpy()
        mv = r["move"].to_numpy()
        loss = {g: float(np.mean(np.abs(e + (1.0 - g) * mv))) for g in o["shrink_grid"]}
        best = min(loss, key=lambda g: (loss[g], abs(g - s0)))
        w = len(r) / (len(r) + float(o["k_shrink"]))
        cal.shrink = w * best + (1 - w) * s0
    else:
        cal.shrink = s0
    if not len(r):
        return cal
    lmed = r["lmed_v2"].to_numpy() - (1.0 - cal.shrink) * r["move"].to_numpy()
    z = (r["la"].to_numpy() - lmed) / r["scale"].to_numpy()
    c0 = float(o["c0"])
    prior = np.array([-Z90 * c0, Z90 * c0])
    k0, kc = float(o["k0"]), float(o["k_cell"])
    ext = len(o["cells"])

    def qs(v):
        return np.array([np.quantile(v, 0.1), np.quantile(v, 0.9)])

    pooled = (len(z) * qs(z) + k0 * prior) / (len(z) + k0)
    cal.q[(None,) + (None,) * ext] = tuple(pooled)
    hb = np.array([hbin_of(h) for h in r["h"].to_numpy()])
    cells = _cell_values(r, o)
    for b in np.unique(hb):
        m = hb == b
        par = (m.sum() * qs(z[m]) + kc * pooled) / (m.sum() + kc)
        cal.q[(int(b),) + (None,) * ext] = tuple(par)
        # each finer level shrinks toward the one above it
        parents = {(): par}
        for depth in range(ext):
            nxt = {}
            for key, pq in parents.items():
                mm = m.copy()
                for d, val in enumerate(key):
                    mm &= cells[d] == val
                for val in np.unique(cells[depth][mm]):
                    sub = mm & (cells[depth] == val)
                    q = (sub.sum() * qs(z[sub]) + kc * pq) / (sub.sum() + kc)
                    k2 = key + (int(val),)
                    nxt[k2] = q
                    cal.q[(int(b),) + k2 + (None,) * (ext - depth - 1)] = tuple(q)
            parents = nxt
    return cal


def resolved_from_scores(rows: list[dict] | None) -> pd.DataFrame:
    """v3's scored shadow rows (learn/scores_v3: forecast.score_forecasts with ns="_v3", which keeps v3's columns)
    as fit_calibration's input: `target`, `h`, `lmed_v2`, `move`, `scale`, `scale_n`, `event`, `slow`, `median`,
    `la`. Rows without v3's columns or an actual are left out."""
    cols = ["target", "h", "lmed_v2", "move", "scale", "scale_n", "event", "slow", "median", "la"]
    need = ("target", "h_days", "median_v2", "move", "scale", "median", "actual")
    df = pd.DataFrame([r for r in rows or [] if all(r.get(k) is not None for k in need)])
    if df.empty:
        return pd.DataFrame(columns=cols)
    num = {c: pd.to_numeric(df[c], errors="coerce") for c in ("h_days", "median_v2", "move", "scale", "median", "actual")}

    def zero(c):
        return pd.to_numeric(df[c], errors="coerce").fillna(0) if c in df else pd.Series(0, index=df.index)

    out = pd.DataFrame({
        "target": df["target"].astype(str), "h": num["h_days"],
        "lmed_v2": np.log(num["median_v2"].clip(lower=1)), "move": num["move"].fillna(0.0), "scale": num["scale"],
        "scale_n": zero("scale_n"), "event": zero("event").astype(int), "slow": zero("slow").astype(int),
        "median": num["median"], "la": np.log(num["actual"].clip(lower=1))})
    return out.dropna(subset=["h", "lmed_v2", "scale", "median", "la"]).reset_index(drop=True)


# ------------------------------------------------------------------------------------------------ apply
def apply(view: pd.DataFrame, hourly: pd.DataFrame, calendar, priors, now: datetime, summary: pd.DataFrame,
          points: pd.DataFrame, opts: dict | None = None, calib: Calibration | None = None,
          recurring: bool = False, scales: pd.DataFrame | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """v2's (summary, points) -> v3's. Adds to each point `median_v2`, `move` (log), `scale`, `scale_n`, `event` and
    `slow`
    (what fit_calibration needs once the target has passed). `scales` (realized_scale's frame at these points' h_days)
    may be passed in to save its computation."""
    o = options(opts)
    if points is None or points.empty or summary is None or summary.empty:
        return summary, points
    cal = calib if calib is not None else fit_calibration(None, now, o)
    shrink = float(cal.shrink if cal.shrink is not None else o["shrink"])
    p = points.copy()
    hd = sorted({float(h) for h in p["h_days"]})
    hz = [max(h, 0.05) for h in hd]
    lv = summary["level"].astype(float)
    if scales is None or any(h not in scales.columns for h in hz):
        scales = realized_scale(hourly, now, hz, levels=lv, opts=o)
    targets = {lab: datetime.fromisoformat(t) for lab, t in p.drop_duplicates("label")[["label", "target"]].values}
    ev = event_cells(view, calendar, priors, now, targets, o, recurring=recurring)
    item = p["item"].astype(int)
    eff_now = item.map(summary["effect_now"]).astype(float).fillna(0.0).to_numpy()
    drift = item.map(summary["drift_week"]).astype(float).fillna(0.0).to_numpy()
    h = p["h_days"].astype(float).to_numpy()
    move = p["effect"].astype(float).to_numpy() - eff_now + drift * h / 7.0
    med2 = p["median"].astype(float).to_numpy()
    lmed2 = np.log(np.maximum(med2, 1.0))
    lmed = lmed2 - (1.0 - shrink) * move
    sc = np.full(len(p), np.nan)
    sn = np.zeros(len(p))
    for hh in np.unique(h):
        m = h == hh
        sc[m] = scales[max(float(hh), 0.05)].reindex(item[m].to_numpy()).to_numpy(float)
        nc = f"n_{max(float(hh), 0.05)}"
        if nc in scales:
            sn[m] = scales[nc].reindex(item[m].to_numpy()).fillna(0).to_numpy(float)
    w2 = (np.log(np.maximum(p["p90"].astype(float), 1.0) / np.maximum(p["p10"].astype(float), 1.0))) / (2 * Z90)
    # no measured scale and no price-level pool (the first hours of a house): v2's own band, as a scale
    sc = np.where(np.isfinite(sc), sc, w2.to_numpy())
    s2 = (1 - float(o["mix_v2"])) * sc ** 2 + float(o["mix_v2"]) * w2.to_numpy() ** 2
    s2 = s2 + float(o["event_sd"]) * (p["eff_sd"].astype(float).to_numpy() / Z90) ** 2
    scale = np.maximum(np.sqrt(s2), float(o["s_min"]))
    evc = np.zeros(len(p), dtype=int)
    lab = p["label"].to_numpy()
    for lb in np.unique(lab):
        m = lab == lb
        evc[m] = ev[lb].reindex(item[m].to_numpy()).fillna(0).astype(int).to_numpy()
    tags = view["tags"] if "tags" in view else pd.Series([[]] * len(view), index=view.index)
    slow_of = {int(i): int(bool(set(t or []) & SLOW_TAGS)) for i, t in tags.items()}
    slow = item.map(slow_of).fillna(0).astype(int).to_numpy()
    med = np.exp(lmed)
    tmp = pd.DataFrame({"event": evc, "slow": slow, "median": med})
    cells = _cell_values(tmp, o)
    q10 = np.empty(len(p))
    q90 = np.empty(len(p))
    hb = np.array([hbin_of(x) for x in h], dtype=int)
    keys = np.stack([hb, *cells], axis=1) if len(p) else np.zeros((0, 1 + len(cells)), int)
    uk, inv = np.unique(keys, axis=0, return_inverse=True)
    for u, row in enumerate(uk):
        m = inv.reshape(-1) == u
        q10[m], q90[m] = cal.quantiles(int(row[0]), tuple(int(c) for c in row[1:]), o)
    q10 = np.minimum(q10, -0.05)    # a band is never on one side of its own median
    q90 = np.maximum(q90, 0.05)
    p10 = np.maximum(np.minimum(med * np.exp(q10 * scale), med - 1.0), 1.0)
    p90 = np.maximum(med * np.exp(q90 * scale), med + 1.0)
    cap = (pd.to_numeric(item.map(view["cap"]), errors="coerce").to_numpy(float) if "cap" in view
           else np.full(len(p), np.nan))
    # forecast.cap_band, vectorized: a median above the cap goes to it with the p10 keeping its ratio; p90 clipped
    has = np.isfinite(cap) & (cap > 0)
    k = np.where(has & (med > cap), cap / np.where(med > 0, med, 1.0), 1.0)
    med, p10 = med * k, p10 * k
    p10 = np.where(has, np.minimum(p10, cap), p10)
    p90 = np.where(has, np.minimum(p90, cap), p90)
    p["median_v2"] = p["median"]
    # round half to even, as Python's round() in forecast_items
    p["median"], p["p10"], p["p90"] = np.round(med).astype(int), np.round(p10).astype(int), np.round(p90).astype(int)
    p["move"] = np.round(move, 5)
    p["scale"] = np.round(scale, 5)
    p["scale_n"] = sn.astype(int)
    p["event"] = evc
    p["slow"] = slow
    s = summary.copy()
    if shrink != 1.0:
        # the summary's best point is priced on events + drift from the 12-hour level: keep `shrink` of that move
        for c in ("best_event_part", "best_drift_part"):
            s[c] = s[c] * shrink
        part = (s["best_event_part"].fillna(0) + s["best_drift_part"].fillna(0)).astype(float)
        has = s["best_label"].notna()
        s.loc[has, "best_median"] = (s.loc[has, "level"] * np.exp(part[has])).round()
        s.loc[has, "exp_return_best"] = s.loc[has, "best_median"] / s.loc[has, "level"] - 1
    s.attrs = dict(summary.attrs, v3={"shrink": shrink, "calibration_rows": cal.n})
    return s, p
