"""Wager cards: for every suggested bet, the chance it hits, the gold it makes, the gold a bad week costs, and what
it's worth on average, from 2,000 simulated weeks of prices that follow the forecast.

The simulation (per card, seeded by its id so the numbers don't jitter between runs):
  * the price's median path runs through the forecast's medians (+1d, +3d, +7d and event peaks)
  * around it, a random walk (the part of the spread that grows with time) plus one uncertainty about the level the
    price settles at (the part that doesn't), both read off the forecast's 10%-90% ranges, and a small daily wobble
  * exits: the target (sold at the target, minus the 5% cut); an optional stop; at the wager's date the rest is sold
    at 97% of the price after the cut, never under the merchant floor (a vendor always pays its price)

Stakes come from the War Chest (play money), sized by each wager's edge and by its source's record on the training
dummy (paper trades): sources that keep hitting get bigger stakes, new or losing ones get small tryouts. Mount first
still holds (the War Chest is play money only) and so do the play-money caps.
"""

from __future__ import annotations

import hashlib
import math
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from . import calibrate as _cal
from . import kind_odds
from .money import fmt

N_PATHS = 2000
MIN_EDGE = 0.05      # a wager gets a stake only if it's expected to make at least 5% of what it costs
MAX_HORIZON = 90     # days simulated at most
CUT = 0.05
UNDERCUT = 0.97
Z90 = 1.2816
_MODEL = _cal.load()  # fitted shape parameters (config/model.yaml, docs/MODEL.md); the defaults are the shipped ones
DF = int(_MODEL["df"])            # Student-t shocks: fat tails
PHI = float(_MODEL["phi"])        # a passing dip or spike in the lowest listing keeps this share each day
MARKET_SD = 0.01     # one market-wide daily move shared by every card
KELLY = 0.25         # quarter Kelly: the edges are estimates
EVENT_FRACTION = 0.4 # one event takes at most 40% of the War Chest
MIN_EV = 2000        # a stake must be expected to make at least 20s, or the AH trip isn't worth his minutes
MIN_VOTES = 10       # independent results before a source leaves its tryout
MAX_DAILY_NOISE = float(_MODEL["max_daily_noise"])  # cap on a day's passing noise (thin-scan volatility is partly
                                                    # measurement noise, not prices you could sell at)
TRANSIENT = float(_MODEL["transient"])  # the passing part of the spread, as a share of the forecast's non-growing part


def _seed(key: str) -> int:
    return int(hashlib.sha256(key.encode()).hexdigest()[:12], 16)


def price_model(item: int, s0: float, fc_points: pd.DataFrame | None, view_row: dict | None, now: datetime,
                horizon: int, strip_event_sd: bool = False) -> tuple[np.ndarray, float, float, np.ndarray]:
    """(median path for days 0..horizon, daily random-walk sd, daily noise sd, the same path without the event
    effects) from the forecast points. `strip_event_sd` takes the event-effect uncertainty out of the spread, for a
    caller that models "does the event happen" separately (a mixture): otherwise it would be counted twice."""
    pts: list[tuple[float, float, float, float, float, float]] = []
    if fc_points is not None and not fc_points.empty:
        p = fc_points[fc_points["item"] == item]
        for r in p.itertuples():
            try:
                h = float(r.h_days)
                med, lo, hi = float(r.median), float(r.p10), float(r.p90)
                eff = float(getattr(r, "effect", 0.0) or 0.0)
                esd = float(getattr(r, "eff_sd", 0.0) or 0.0)
            except (TypeError, ValueError, AttributeError):
                continue
            if h > 0 and med > 0 and lo > 0 and hi > lo:
                pts.append((h, med, lo, hi, 0.0 if math.isnan(eff) else eff, 0.0 if math.isnan(esd) else esd))
    pts.sort()
    days = np.arange(horizon + 1, dtype=float)
    if pts:
        hs = np.array([0.0] + [x[0] for x in pts])
        lm = np.array([math.log(s0)] + [math.log(x[1]) for x in pts])
        path = np.exp(np.interp(days, hs, lm))       # flat beyond the last point
        ef = np.array([pts[0][4] if pts[0][0] <= 1.5 else 0.0] + [x[4] for x in pts])
        flat = np.exp(np.interp(days, hs, lm - (ef - ef[0])))   # what's left if the events do nothing
        sds = []
        for h, _, lo, hi, _, esd in pts:
            sd = (math.log(hi) - math.log(lo)) / (2 * Z90)
            if strip_event_sd:
                sd = math.sqrt(max(sd ** 2 - esd ** 2, 0.0004))
            sds.append((h, sd))
        near = [x for x in sds if x[0] <= 1.5]
        far = [x for x in sds if x[0] >= 3]
        if near and far:
            (h1, s1), (h2, s2) = near[0], far[-1]
            rw2 = max((s2 ** 2 - s1 ** 2) / max(h2 - h1, 1e-6), 0.0)
            rw = min(math.sqrt(rw2), 0.08)
            noise = math.sqrt(max(s1 ** 2 - rw ** 2 * h1, 0.0005))
        else:
            h, sd = sds[-1]
            rw = min(sd / math.sqrt(max(h, 1.0)), 0.08)
            noise = math.sqrt(max(sd ** 2 - rw ** 2 * h, 0.0005))
    else:
        vol = float((view_row or {}).get("vol_daily") or 0.08)
        vol = min(max(vol, 0.02), 0.8)
        rw, noise = min(vol, 0.08), math.sqrt(max(vol ** 2 - min(vol, 0.08) ** 2, 0.0005))
        path = np.full(horizon + 1, s0)
        flat = path
    return path, rw, noise, flat


def shared_draws(key: str, n: int = N_PATHS, h: int = MAX_HORIZON) -> dict:
    """Random draws every card shares, so the War Chest's cards win and lose together the way markets do: one
    uniform per simulated week per event (does the event lift prices or not) and one market-wide random walk."""
    rng = np.random.default_rng(_seed("shared:" + key))
    return {"market": np.cumsum(rng.normal(0, MARKET_SD, (n, h)), axis=1), "events": {}, "key": key, "n": n}


def event_draw(shared: dict | None, event: str | None, n: int) -> np.ndarray | None:
    if not shared or not event:
        return None
    ev = shared["events"]
    if event not in ev:
        ev[event] = np.random.default_rng(_seed(f"event:{shared['key']}:{event}")).random(n)
    return ev[event]


def _t(rng: np.random.Generator, size) -> np.ndarray:
    """Unit-variance Student-t shocks (df 4): prices jump more often than a normal curve allows."""
    return rng.standard_t(DF, size) / math.sqrt(DF / (DF - 2))


def simulate(key: str, entry: float, target: float, path: np.ndarray | list, rw: float, noise: float, floor: float = 0.0,
             stop: float | None = None, n: int = N_PATHS, fill_ratio: float | None = None, x0: float = 0.0,
             cap: float | None = None, shared: dict | None = None, event: str | None = None,
             keep: bool = False, held: bool = False) -> dict:
    """Per-unit outcomes of a limit buy at `entry` that then follows the exits, in LOWEST-LISTING prices (what you pay,
    and what you must undercut to sell). Returns shares and per-unit profits.

    * `path`: the usual lowest listing's median path for days 0..h, or a list of (path, weight): a mixture of futures
      ("the launch pattern repeats" with the weight you believe it, the forecast otherwise); each simulated week
      follows one of them (`event`: weeks share that draw with every card on the same event, via `shared`).
    * the price = that path x a random walk (the part of the spread that grows with time, sd `rw` a day) x a
      passing deviation: today's (`x0` = log(today's lowest / usual lowest)) halving every day, plus fresh daily noise
      (sd `noise`). Prices bounce around a level more than they wander (daily changes correlate about -0.5).
      Shocks are fat-tailed (Student t, 4 degrees of freedom). Prices never pass a Black Market `cap`.
    * the buy fills when the simulated lowest is at or under the entry (at once if today's already is); a week that
      never fills makes and loses nothing, so the chances are of the whole wager (it fills AND hits).
    * exits: the target (sold at the target, minus the cut); an optional stop; at the date the rest is sold at 97% of
      the lowest after the cut, never under the merchant floor (a vendor always pays its price).
    `fill_ratio` is the old typical-price model's lowest/typical ratio (kept for callers that pass typical paths).
    `held`: the buy is behind you (you hold it already): every simulated day counts from today, whatever the entry,
    so p_hit is the chance the lowest listing reaches the target by the date from today's price."""
    rng = np.random.default_rng(_seed(key))
    mix = path if isinstance(path, list) else [(path, 1.0)]
    h = len(mix[0][0]) - 1
    w = np.array([max(float(x[1]), 0.0) for x in mix])
    w = w / w.sum() if w.sum() > 0 else np.full(len(mix), 1 / len(mix))
    u = event_draw(shared, event, n) if len(mix) > 1 else None
    if u is None:
        u = rng.random(n)
    which = np.minimum(np.searchsorted(np.cumsum(w), u, side="right"), len(mix) - 1)
    stack = np.stack([np.asarray(x[0], dtype=float) for x in mix])
    med = stack[which][:, 1:]
    ratio = float(min(max(fill_ratio, 0.3), 1.0)) if fill_ratio and fill_ratio > 0 else 1.0
    walk = np.cumsum(_t(rng, (n, h)) * rw, axis=1)
    if shared is not None and "market" in shared and shared["market"].shape[1] >= h and shared["market"].shape[0] == n:
        walk = walk + shared["market"][:, :h]
    decay = PHI ** np.arange(1, h + 1)
    passing = decay[None, :] * x0 + _t(rng, (n, h)) * min(noise * TRANSIENT, MAX_DAILY_NOISE)
    prices = med * ratio * np.exp(walk + passing)
    if cap and cap > 0:
        prices = np.minimum(prices, cap)
    low0 = float(stack[0][0]) * ratio * math.exp(x0)
    # a buy pays the listing it takes, not its limit (as the paper trades book it): today's lowest when it's on offer
    # now, else the simulated lowest on the day it comes down to the entry
    if held or low0 <= entry * 1.0001:
        fill_day = np.full(n, -1)                              # on offer now (or already yours)
        cost = np.full(n, low0 if held else min(low0, entry))
    else:
        can = prices <= entry
        fill_day = np.where(can.any(axis=1), can.argmax(axis=1), h)
        cost = np.minimum(prices[np.arange(n), np.minimum(fill_day, h - 1)], entry)
    filled = fill_day < h
    live = np.arange(h)[None, :] > fill_day[:, None]          # the days after the buy
    hit_m = (prices >= target) & live
    hit_day = np.where(hit_m.any(axis=1), hit_m.argmax(axis=1), h)
    if stop:
        stop_m = (prices <= stop) & live
        stop_day = np.where(stop_m.any(axis=1), stop_m.argmax(axis=1), h)
    else:
        stop_day = np.full(n, h)
    exit_day = np.minimum(np.minimum(hit_day, stop_day), h - 1)
    px_exit = prices[np.arange(n), exit_day]
    forced = np.maximum(px_exit * UNDERCUT * (1 - CUT), floor)
    hit = filled & (hit_day <= np.minimum(stop_day, h - 1))
    out = np.where(hit, target * (1 - CUT), forced)
    profit = np.where(filled, out - cost, 0.0)
    # milestones on the way (the market's offer at some point after the buy, after the cut / the merchant floor)
    seen = np.where(live, prices, np.nan)
    any_live = live.any(axis=1)[:, None]
    with np.errstate(all="ignore"):
        best = np.nanmax(np.where(any_live, seen, entry), axis=1) * (1 - CUT)
        worst = np.maximum(np.nanmin(np.where(any_live, seen, entry), axis=1) * UNDERCUT * (1 - CUT), floor)
    pf = profit[filled]
    res = {"p_fill": float(filled.mean()), "p_hit": float(hit.mean()), "p_loss": float((profit < 0).mean()),
           "mean": float(profit.mean()), "var": float(profit.var()),
           "p10": float(np.percentile(profit, 10)), "p01": float(np.percentile(profit, 1)),
           "p90": float(np.percentile(profit, 90)),
           "p10_filled": float(np.percentile(pf, 10)) if pf.size else 0.0,
           "p01_filled": float(np.percentile(pf, 1)) if pf.size else 0.0,
           "p_hit_given_fill": float(hit[filled].mean()) if filled.any() else 0.0,
           "median_exit_day": int(np.median(exit_day[filled])) + 1 if filled.any() else h,
           "p_profit": float((profit > 0).mean()), "p_double": float((filled & (best >= 2 * entry)).mean()),
           "p_half": float((filled & (worst <= 0.5 * entry)).mean())}
    if len(mix) > 1:
        res["p_hit_each"] = [float(hit[which == k].mean()) if (which == k).any() else None for k in range(len(mix))]
    if keep:
        res["_profits"] = profit.astype(np.float32)
    return res


# ---------------------------------------------------------------------------------------------- the hourly clock
SIM_CLOCKS = ("daily", "hourly")
SPIKE_PATH = _cal.MODEL_PATH.parent / "spike_model.yaml"
_SPIKES: dict[str, dict | None] = {}
HOURLY_RHO = 0.8     # the ordinary hourly deviation's persistence when no spike model is fitted


def load_spikes(path=None, refresh: bool = False) -> dict | None:
    """config/spike_model.yaml (research/forecast/fit_spikes.py), or None when there is none or it does not pass
    configcheck.spike_errors (q_levels increasing in [0, 1], sizes positive and as long as the levels, chances and
    half-lives in range): a bad file means no spike model, never a crashed run, and `build` then uses the daily clock.
    WOWGOLD_SPIKES points at another file (experiments: a causal fit for a backtest)."""
    import os

    from .config import load_yaml
    from .configcheck import spike_errors

    p = str(path or os.environ.get("WOWGOLD_SPIKES") or SPIKE_PATH)
    if p not in _SPIKES or refresh:
        try:
            raw = load_yaml(p, {}) or {}
        except Exception:  # noqa: BLE001  a broken file means no spikes, never a crashed run (configcheck reports it)
            raw = {}
        ok = isinstance(raw, dict) and isinstance(raw.get("buckets"), dict) and raw["buckets"]
        _SPIKES[p] = raw if ok and not spike_errors(raw) else None
    return _SPIKES[p]


def spike_bucket(spikes: dict | None, view_row: dict | None) -> dict | None:
    """The fitted spike parameters for an item's liquidity (sales a day, the view's `sold_day_lo`)."""
    if not spikes:
        return None
    try:
        sd = float((view_row or {}).get("sold_day_lo"))
    except (TypeError, ValueError):
        sd = float("nan")
    sd = 0.0 if math.isnan(sd) else sd
    best = None
    for b in spikes["buckets"].values():
        lo, hi = (list(b.get("sales_per_day") or [0, None]) + [None])[:2]
        if sd >= float(lo or 0) and (hi is None or sd < float(hi)):
            best = b
    best = best or next(iter(spikes["buckets"].values()))
    return {**best, "q_levels": spikes.get("q_levels"), "sale_bands": spikes.get("sale_bands")}


def clock_in_use(settings) -> tuple[str, dict | None]:
    """(the clock the cards are made with now, its spike model): settings `wagers.sim_clock`, and the daily clock
    whenever the hourly one has no valid spike model to run on (a missing or bad config/spike_model.yaml)."""
    clock = str(settings.get("wagers.sim_clock", "daily") if hasattr(settings, "get") else "daily")
    clock = clock if clock in SIM_CLOCKS else "daily"
    spikes = load_spikes() if clock == "hourly" else None
    return (clock, spikes) if spikes is not None else ("daily", None)


def _ar(e: np.ndarray, rho: float) -> np.ndarray:
    """x_t = rho * x_{t-1} + e_t along axis 0 (time-major, x_{-1} = 0), in place on `e`, which is returned."""
    if rho > 1e-6:
        r = e.dtype.type(rho)
        for t in range(1, e.shape[0]):
            e[t] += r * e[t - 1]
    return e


def _jumps(rng: np.random.Generator, n: int, T: int, part: dict | None, q_levels, cap_q: float = 0.99):
    """A jump process on the log price: each hour a jump starts with `p_hour`, its size drawn from the fitted
    quantiles (at most the 99th), and it fades with the fitted half-life. Returns the (T, n) log excess, or None."""
    if not part or not part.get("size_q") or float(part.get("p_hour") or 0) <= 0:
        return None
    k = rng.binomial(T, float(part["p_hour"]), n)
    tot = int(k.sum())
    J = np.zeros((T, n), dtype=np.float32)
    if tot:
        cols = np.repeat(np.arange(n), k)
        rows = rng.integers(0, T, tot)
        size = np.interp(rng.random(tot) * cap_q, np.asarray(q_levels, float), np.asarray(part["size_q"], float))
        np.add.at(J, (rows, cols), size.astype(np.float32))
    return _ar(J, 0.5 ** (1.0 / max(float(part.get("half_life_h") or 6.0), 0.25)))


def hourly_prices(rng: np.random.Generator, path: np.ndarray | list, rw: float, noise: float, n: int = N_PATHS,
                  fill_ratio: float | None = None, x0: float = 0.0, cap: float | None = None, shared: dict | None = None,
                  event: str | None = None, spike: dict | None = None) -> dict:
    """The simulated hourly lowest listings of `simulate_hourly`: {"prices": (T, n) float32, "dev": the log excess
    over the usual listing (None without a sales model), "low0": today's lowest, "which": each path's future}."""
    mix = path if isinstance(path, list) else [(path, 1.0)]
    h = len(mix[0][0]) - 1
    T = 24 * h
    w = np.array([max(float(x[1]), 0.0) for x in mix])
    w = w / w.sum() if w.sum() > 0 else np.full(len(mix), 1 / len(mix))
    u = event_draw(shared, event, n) if len(mix) > 1 else None
    if u is None:
        u = rng.random(n)
    which = np.minimum(np.searchsorted(np.cumsum(w), u, side="right"), len(mix) - 1)
    stack = np.stack([np.asarray(x[0], dtype=float) for x in mix])
    hours = np.arange(1, T + 1, dtype=float) / 24.0
    days = np.arange(h + 1, dtype=float)
    ratio = float(min(max(fill_ratio, 0.3), 1.0)) if fill_ratio and fill_ratio > 0 else 1.0
    lmed = np.stack([np.interp(hours, days, np.log(np.maximum(s, 1e-9))) for s in stack], axis=1) + math.log(ratio)
    steps = _t(rng, (n, h)) * rw
    if shared is not None and "market" in shared and shared["market"].shape[1] >= h and shared["market"].shape[0] == n:
        steps = steps + np.diff(shared["market"][:, :h], axis=1, prepend=0.0)
    sp = spike or {}
    rho = float(sp.get("noise_rho_hour", HOURLY_RHO))
    sd = min(noise * TRANSIENT, MAX_DAILY_NOISE)
    if sp.get("noise_mode") == "fitted" and sp.get("noise_sd_hour") is not None:
        sd = max(float(sp["noise_sd_hour"]), 0.005)   # the archives' own hourly wobble, not the forecast band's
    # fat tails like the daily clock's Student-t: each simulated day draws one scale for its hours' shocks (a normal
    # scale mixture with DF degrees of freedom and unit variance)
    scale = np.sqrt((DF - 2) / rng.chisquare(DF, (h, n))) * (sd * math.sqrt(max(1 - rho * rho, 1e-6)))
    logp = rng.standard_normal((T, n), dtype=np.float32)
    logp.reshape(h, 24, n)[:] *= scale.astype(np.float32)[:, None, :]
    _ar(logp, rho)
    q = sp.get("q_levels")
    for part, sign in ((sp.get("spike"), 1), (sp.get("dip"), -1)):
        j = _jumps(rng, n, T, part, q)
        if j is not None:
            logp += j if sign > 0 else -j
    logp += ((PHI ** hours) * x0).astype(np.float32)[:, None]
    dev = logp.copy() if sp.get("p_sale_hour") else None     # the excess over the usual, for the chance of a sale
    # the walk: each day's step spread evenly over its 24 hours (whole days land where the daily clock's walk does)
    st = steps.T.astype(np.float32)
    frac = (np.arange(1, 25, dtype=np.float32) / 24)[None, :, None]
    logp.reshape(h, 24, n)[:] += (np.cumsum(st, axis=0) - st)[:, None, :] + st[:, None, :] * frac
    logp += (lmed[:, which] if len(mix) > 1 else lmed).astype(np.float32)
    prices = np.exp(logp, out=logp)
    if cap and cap > 0:
        np.minimum(prices, np.float32(cap), out=prices)
    low0 = float(stack[0][0]) * ratio * math.exp(x0)
    return {"prices": prices, "dev": dev, "low0": low0, "which": which, "h": h}


def simulate_hourly(key: str, entry: float, target: float, path: np.ndarray | list, rw: float, noise: float,
                    floor: float = 0.0, stop: float | None = None, n: int = N_PATHS, fill_ratio: float | None = None,
                    x0: float = 0.0, cap: float | None = None, shared: dict | None = None, event: str | None = None,
                    keep: bool = False, held: bool = False, spike: dict | None = None) -> dict:
    """`simulate` on the live odds check's clock: the lowest listing hour by hour (24 a day), so a chance means what
    the paper record grades (betting.paper_evaluate). Settings `wagers.sim_clock: hourly`; docs/MODEL.md.

    * the usual lowest listing: the same median path (log-interpolated through the hours) x the same random walk
      (each day's Student-t step spread evenly over its hours, plus the shared market walk) as the daily clock;
    * the passing deviation: today's (`x0`) fading at the daily clock's rate (PHI a day), plus an hourly AR(1) whose
      stationary sd is the daily clock's daily noise and whose hourly persistence is fitted (`noise_rho_hour`), its
      shocks scaled by one fat-tail draw per day (a normal scale mixture: Student t with DF degrees of freedom): at a
      whole day the price has the daily clock's spread, between days it moves hour by hour;
    * sell-out spikes and cheap-listing dips (`spike`: one liquidity bucket of config/spike_model.yaml): a jump starts
      in an hour with the fitted chance, its size drawn from the fitted distribution, fading with the fitted
      half-life (research/forecast/fit_spikes.py);
    * fill: the first hour the lowest listing is at or under the entry (at once when today's is); hit (the odds
      check's "touched"): after the fill, the lowest listing stands at or above the target at the start and the end of
      an hour in which units sold (the chance of a sale in an hour from the fitted `p_sale_hour`, by how far the
      listing stands over its usual); stop: an hour at or under it; at the date the rest is sold at 97% of the median
      of the last four hours' lowest listing after the cut, never under the merchant floor.
    Arrays are time-major (hours x paths) and float32: 2,000 paths x 24 h x H days stay fast."""
    rng = np.random.default_rng(_seed(key + ":hourly"))
    sim = hourly_prices(rng, path, rw, noise, n, fill_ratio, x0, cap, shared, event, spike)
    prices, dev, low0, which, h = sim["prices"], sim["dev"], sim["low0"], sim["which"], sim["h"]
    T = 24 * h
    mix = path if isinstance(path, list) else [(path, 1.0)]
    sp = spike or {}
    cols = np.arange(n)
    if held or low0 <= entry * 1.0001:
        fill_h = np.full(n, -1)
        cost = np.full(n, low0 if held else min(low0, entry))
    else:
        can = prices <= entry
        fill_h = np.where(can.any(axis=0), can.argmax(axis=0), T)
        cost = np.minimum(prices[np.minimum(fill_h, T - 1), cols].astype(float), entry)
    filled = fill_h < T
    live = np.arange(T)[:, None] > fill_h[None, :]
    up = prices >= target
    cand = np.empty_like(up)
    cand[0] = up[0] & (low0 >= target)
    cand[1:] = up[1:] & up[:-1]
    cand &= live
    if dev is not None and cand.any():
        # units sold in the hour: the fitted chance by the listing's excess over its usual (log)
        bands = sp.get("sale_bands") or [math.log(1.1), math.log(1.5)]
        ps = sp.get("p_sale_hour") or {}
        pl, pm, ph = (float(ps.get(k, 1.0)) for k in ("low", "mid", "high"))
        z = dev[cand]
        p = np.where(z < bands[0], pl, np.where(z < bands[1], pm, ph))
        cand[cand] = rng.random(int(cand.sum())) < p
    hit_h = np.where(cand.any(axis=0), cand.argmax(axis=0), T)
    if stop:
        stop_m = (prices <= stop) & live
        stop_h = np.where(stop_m.any(axis=0), stop_m.argmax(axis=0), T)
    else:
        stop_h = np.full(n, T)
    hit = filled & (hit_h < T) & (hit_h <= stop_h)
    at_date = np.median(prices[-4:], axis=0).astype(float)
    px_exit = np.where(stop_h < T, prices[np.minimum(stop_h, T - 1), cols].astype(float), at_date)
    forced = np.maximum(px_exit * UNDERCUT * (1 - CUT), floor)
    out = np.where(hit, target * (1 - CUT), forced)
    profit = np.where(filled, out - cost, 0.0)
    exit_h = np.minimum(np.minimum(hit_h, stop_h), T - 1)
    any_live = live.any(axis=0)
    if (fill_h < 0).all():
        hi, lo = prices.max(axis=0), prices.min(axis=0)
    else:
        hi, lo = np.where(live, prices, -np.inf).max(axis=0), np.where(live, prices, np.inf).min(axis=0)
    best = np.where(any_live, hi.astype(float), entry) * (1 - CUT)
    worst = np.maximum(np.where(any_live, lo.astype(float), entry) * UNDERCUT * (1 - CUT), floor)
    pf = profit[filled]
    res = {"p_fill": float(filled.mean()), "p_hit": float(hit.mean()), "p_loss": float((profit < 0).mean()),
           "mean": float(profit.mean()), "var": float(profit.var()),
           "p10": float(np.percentile(profit, 10)), "p01": float(np.percentile(profit, 1)),
           "p90": float(np.percentile(profit, 90)),
           "p10_filled": float(np.percentile(pf, 10)) if pf.size else 0.0,
           "p01_filled": float(np.percentile(pf, 1)) if pf.size else 0.0,
           "p_hit_given_fill": float(hit[filled].mean()) if filled.any() else 0.0,
           "median_exit_day": int(np.median(exit_h[filled]) // 24) + 1 if filled.any() else h,
           "p_profit": float((profit > 0).mean()), "p_double": float((filled & (best >= 2 * entry)).mean()),
           "p_half": float((filled & (worst <= 0.5 * entry)).mean()), "clock": "hourly"}
    if len(mix) > 1:
        res["p_hit_each"] = [float(hit[which == k].mean()) if (which == k).any() else None for k in range(len(mix))]
    if keep:
        res["_profits"] = profit.astype(np.float32)
    return res


PRIOR_WORDS = {"scout": "launch pattern", "event": "event prior", "wild-event": "event prior", "wild-cap": "Black Market cap thesis",
               "wild-trend": "slow-trend thesis", "swing": "7-day range", "arena": "Gladiator's record"}


def trust(card: dict, view_row: dict, record: dict | None, belief: float | None) -> tuple[int, list[str]]:
    """0-100: how much these numbers deserve to be believed, and why. Four parts:
    prices (how much history: API hours, Auctionator scan days), liquidity (sales a day), the assumption (how tested
    the thesis behind the forecast is) and the record (this kind of wager on the training dummy)."""
    why = []
    dq = (view_row or {}).get("data_quality")
    hours = float((view_row or {}).get("hours") or 0)
    data = {"good": 30, "fair": 22, "backfill": 14}.get(dq, 8)
    if dq in ("good", "fair") and hours:
        data = min(30, 12 + hours / 8)
    why.append({"good": f"{hours / 24:.0f} days of hourly prices", "fair": f"{hours:.0f} hours of hourly prices",
                "backfill": "a few weeks of your Auctionator scans"}.get(dq, "thin price history"))
    sold = (view_row or {}).get("sold_day_lo")
    est = sold is None or (isinstance(sold, float) and math.isnan(sold))
    if est:
        q = float((view_row or {}).get("qty_med") or (view_row or {}).get("qty") or 0)
        sold_v, liq = 0.3 * q, 0.6
    else:
        sold_v, liq = float(sold), 1.0
    liq_pts = liq * 20 * min(1.0, math.log10(1 + sold_v) / math.log10(201))
    why.append(f"{'about ' if est else ''}{sold_v:,.0f} sold a day{' (estimated from listings)' if est else ''}")
    kind = card["kind"]
    if belief is not None:
        assume = 30 * belief
        why.append(f"{PRIOR_WORDS.get(kind, 'assumption')} believed {belief:.0%}")
    else:
        assume = {"swing": 16, "arena": 18}.get(kind, 12)
        why.append(PRIOR_WORDS.get(kind, "statistical"))
    if record and record.get("votes"):
        n = int(record["votes"])
        r = float(record.get("vote_mean") or 0)
        rec = 10 * min(1.0, n / 20) + 10 * min(1.0, max(0.0, 0.5 + 2 * r)) * min(1.0, n / 10)
        why.append(f"{n} independent results on the training dummy ({r:+.0%})")
    else:
        rec = 0.0
        why.append("no record yet")
    return int(round(min(100, data + liq_pts + assume + rec))), why


def _risk(downside: float, cost: float) -> str:
    if cost <= 0:
        return "low"
    x = -downside / cost
    return "low" if x <= 0.1 else "medium" if x <= 0.3 else "high"


# ---------------------------------------------------------------------------------------------- stakes
def source_weight(record: dict | None) -> tuple[float, str]:
    """How much the War Chest trusts a source of wagers, from its training-dummy (paper) record. Only independent
    results count: one vote per item and week, however many days the wager was shown. A source stays on small tryout
    stakes until it has 10 votes AND their average return is above zero with 95% confidence; then its weight grows
    with its edge, shrunk toward break-even by 10 imaginary votes."""
    votes = int((record or {}).get("votes") or 0)
    if votes < MIN_VOTES:
        return 0.5, f"tryout: {votes} of {MIN_VOTES} independent results so far"
    mean = float(record.get("vote_mean") or 0.0)
    sd = float(record.get("vote_sd") or 0.0)
    lcb = mean - 1.645 * sd / math.sqrt(votes)
    hr = record.get("hit_rate")
    words = f"{votes} independent results on the training dummy" + (f", {hr:.0%} hit" if hr is not None else "") + f", {mean:+.0%} average"
    if lcb <= 0:
        if mean <= 0:
            return 0.25, words + " (losing)"
        return 0.75, words + " (not yet better than luck)"
    shrunk = mean * votes / (votes + 10)
    return float(min(2.0, max(1.0, 1 + 3 * shrunk))), words


GUARD_KEYS = ("no_kinds", "min_daily_sold", "max_entry_over_median", "max_entry_over_craft")


def stake_guards(settings) -> dict:
    """capital.play_money.guards: the Dec 11 reset's terms as stake rules (arena audit P2). Each is absent by
    default, and an absent one is no guard:
      no_kinds: [wild-reset]          no stake on a card of these kinds (long shots on thin books)
      min_daily_sold: 5               no stake on a good with fewer measured sales a day (an estimate is not one)
      max_entry_over_median: 1.5      no stake when the entry is over this times the 7-day median lowest listing
      max_entry_over_craft: 1.0       no stake when the entry is over this times what its materials cost to make
                                      (the cheapest recipe the market prices every reagent of)"""
    g = (settings.get("capital.play_money.guards", None) if hasattr(settings, "get") else None) or {}
    if not isinstance(g, dict):
        return {}
    out: dict = {}
    kinds = g.get("no_kinds")
    if isinstance(kinds, str):
        kinds = [kinds]
    if isinstance(kinds, list) and kinds:
        out["no_kinds"] = [str(k) for k in kinds]
    for k in GUARD_KEYS[1:]:
        v = g.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0:
            out[k] = float(v)
    return out


def guard_reason(c: dict, guards: dict | None, craft_costs: dict[int, int] | None = None) -> dict | None:
    """The first of the reset's guards (`stake_guards`) a card fails, as {rule, why}, or None. The card is still
    shown and paper-traded; it only takes no stake."""
    if not guards:
        return None
    r = c.get("_view") or {}
    if c.get("kind") in (guards.get("no_kinds") or []):
        return {"rule": "kind", "why": f"a {c['kind']} long shot on a thin book, which the Dec 11 reset rules out"}
    need = guards.get("min_daily_sold")
    if need:
        sold = r.get("sold_day_lo")
        measured = sold is not None and not (isinstance(sold, float) and math.isnan(sold))
        n = float(sold) if measured else 0.0
        if n < need:
            got = f"about {n:.0f} measured sales a day" if measured else "no measured sales"
            return {"rule": "thin", "why": f"{got}, under the {need:g} the Dec 11 reset asks of a good"}
    x = guards.get("max_entry_over_median")
    if x:
        med = r.get("min_b50")
        if med is None or (isinstance(med, float) and math.isnan(med)):
            med = r.get("b50")
        if med is not None and not (isinstance(med, float) and math.isnan(med)) and float(med) > 0 \
                and c["entry"] > x * float(med):
            return {"rule": "spike", "why": f"buying at {fmt(c['entry'])} is {c['entry'] / float(med):.1f}x its 7-day "
                                            f"median of {fmt(int(round(float(med))))}: into a spike"}
    y = guards.get("max_entry_over_craft")
    made = (craft_costs or {}).get(int(c.get("item") or 0))
    if y and made and c["entry"] > y * float(made):
        return {"rule": "craft", "why": f"buying at {fmt(c['entry'])} is over the {fmt(int(made))} its materials cost "
                                        f"to make"}
    return None


def size_stakes(cards: list[dict], available: int, max_per_bet: int, wild_cap: int, records: dict,
                min_ev: int = MIN_EV, event_cap: int | None = None, kelly: float = KELLY,
                max_open: int | None = None, wild_open: int = 0, guards: dict | None = None,
                craft_costs: dict[int, int] | None = None) -> None:
    """Stakes by quarter Kelly on each wager's simulated edge x its source's weight, then the caps: per wager, a
    tryout cap for unproven sources, long shots share a quarter of the chest, one event at most 40% of it, and the
    total within what's free. A stake whose expected gold is under `min_ev` isn't worth a trip to the AH.
    A card on an item he already holds a wager on (`held`) takes no stake: the per-wager cap is per item, and the
    card is today's estimate for what he holds. `wild_open`: what the long shots he holds cost, part of the quarter.
    `guards` (stake_guards: the Dec 11 reset's terms; empty: none) give a card no stake and say why in `guard`, with
    `craft_costs` ({item: what one costs to make}) for the craft-cost guard.
    Writes stake, qty and the gold numbers (per-unit results x qty) into each card."""
    want: dict[str, float] = {}
    for c in cards:
        u = c["_unit"]
        c.pop("small", None)
        if guards:
            c.pop("guard", None)
            g = guard_reason(c, guards, craft_costs)
            if g:
                c["guard"] = g
                continue
        edge_ok = u["mean"] >= MIN_EDGE * c["entry"] * max(u.get("p_fill", 1.0), 1e-9)
        if c.get("waiting") or c.get("snipe") or not edge_ok or (c.get("held") or {}).get("qty"):
            continue
        if c.get("weight_hint"):   # a hired Gladiator brings its own record from the Arena
            w, why = float(c["weight_hint"]), c.get("record_hint") or "its Arena record"
        else:
            w, why = source_weight(records.get(c["kind"]))
        c["source_weight"], c["source_record"] = round(w, 2), why
        mu, var = u["mean"] / c["entry"], u.get("var", 0.0) / c["entry"] ** 2
        f = kelly * mu / var if var > 0 else 0.0                # fraction of the free chest, Kelly on the per-unit return
        want[c["id"]] = max(0.0, min(f, 0.5)) * w * available
    # per-wager caps
    for c in cards:
        if c["id"] not in want:
            continue
        s = min(want[c["id"]], max_per_bet)
        if c.get("source_weight", 1) < 1:              # a tryout: at most a quarter of a full stake
            s = min(s, 0.25 * max_per_bet)
        want[c["id"]] = s
    # one event can't take more than its share: the Dec 9 cards all win or lose together
    if event_cap:
        by_event: dict[str, list[dict]] = {}
        for c in cards:
            if c["id"] in want and c.get("events"):
                by_event.setdefault(c["events"][0], []).append(c)
        for cs in by_event.values():
            tot = sum(want[c["id"]] for c in cs)
            if tot > event_cap:
                for c in cs:
                    want[c["id"]] *= event_cap / tot
    # at most `max_open` wagers at once (capital.play_money.max_open_bets): the ones whose stake buys the most
    # expected gold keep theirs, the rest wait (a chest spread over 30 tiny wagers is 30 trips to the AH)
    if max_open is not None and max_open >= 0:
        live = [c for c in cards if want.get(c["id"], 0) > 0]
        if len(live) > max_open:
            gain = {c["id"]: want[c["id"]] * c["_unit"]["mean"] / max(c["entry"], 1) for c in live}
            for c in sorted(live, key=lambda x: -gain[x["id"]])[max_open:]:
                want[c["id"]] = 0.0
    # long shots share a quarter of the chest, the ones he already holds included
    wild = [c for c in cards if c["id"] in want and c["kind"].startswith("wild")]
    tot = sum(want[c["id"]] for c in wild)
    wild_room = max(0, wild_cap - max(0, int(wild_open or 0)))
    if tot > wild_room:
        for c in wild:
            want[c["id"]] *= wild_room / max(tot, 1e-9)
    total = sum(want.values())
    if total > available > 0:
        for k in want:
            want[k] *= available / total
    for c in cards:
        u = c.pop("_unit")
        stake = want.get(c["id"], 0.0) if available > 0 else 0.0
        qty = int(stake // max(c["entry"], 1))
        qty = min(qty, int(c.get("max_qty") or qty))
        if qty and qty * u["mean"] < min_ev:
            qty, c["small"] = 0, True                  # not worth the minutes it takes
        c["qty"] = qty
        c["cost"] = int(qty * c["entry"])
        c["stake"] = c["cost"]
        q = max(qty, 1)                                 # show the numbers for one unit when the stake rounds to zero
        c["per"] = "wager" if qty else "unit"
        c["upside"] = int(round(q * (c["target"] * (1 - CUT) - c["entry"])))
        c["downside"] = int(round(q * min(u["p10"], 0.0)))
        c["very_bad"] = int(round(q * min(u["p01"], 0.0)))
        c["downside_if_bought"] = int(round(q * min(u.get("p10_filled", u["p10"]), 0.0)))
        c["ev"] = int(round(q * u["mean"]))
        c["p_hit"] = round(u["p_hit"], 3)
        c["p_fill"] = round(u.get("p_fill", 1.0), 3)
        c["p_hit_given_fill"] = round(u.get("p_hit_given_fill", u["p_hit"]), 3)
        c["p_loss"] = round(u["p_loss"], 3)
        c["typical_days"] = u["median_exit_day"]
        c["risk"] = _risk(c["downside_if_bought"], q * c["entry"])
        c["worst"] = int(round(q * (c["floor"] - c["entry"]))) if c.get("floor") else None
        c["p_profit"] = round(u["p_profit"], 3)
        c["p_double"] = round(u["p_double"], 3)
        c["p_half"] = round(u["p_half"], 3)
        if "_profits" in u:
            c["_profits"] = u["_profits"]
        belief = c.get("event_belief")
        if c["kind"] == "scout":
            belief = CONFIDENCE.get(str(c.get("confidence") or "medium"), 0.5)
        c["trust"], c["trust_why"] = trust(c, c.pop("_view", {}) or {}, records.get(c["kind"]), belief)


def joint_risk(cards: list[dict], skip: set[str] | None = None) -> dict | None:
    """The War Chest's week as a whole: all staked cards simulated on the same weeks (shared market moves and event
    outcomes), so a bad raid week hits every raid card at once. `skip`: the wagers he skipped (`skipped_keys`): they
    are no part of his week."""
    skip = skip or set()
    staked = [c for c in cards if c.get("qty") and c.get("_profits") is not None
              and ":".join(str(c.get("id")).split(":")[:2]) not in skip]
    for c in cards:
        prof = c.pop("_profits", None)
        if c in staked:
            c["_p"] = prof
    if not staked:
        return None
    total = sum(c.pop("_p").astype(np.float64) * c["qty"] for c in staked)
    return {"ev": int(round(float(total.mean()))), "bad_week": int(round(float(np.percentile(total, 10)))),
            "very_bad": int(round(float(np.percentile(total, 1)))), "p_loss": round(float((total < 0).mean()), 3),
            "p_lose_1g": round(float((total < -10_000).mean()), 3), "cards": len(staked)}


# ---------------------------------------------------------------------------------------------- cards
def card_from_bet(b: dict, view: pd.DataFrame, fc_points: pd.DataFrame | None, meta: dict, now: datetime,
                  trusted: dict[int, int], prior_conf: dict | None = None, shared: dict | None = None,
                  levels: dict | None = None, holder: bool = True, clock: str = "daily",
                  spikes: dict | None = None, hourly_noise: str = "inherited") -> dict | None:
    """`clock`: "daily" (wagers.simulate, one look a day) or "hourly" (simulate_hourly with the liquidity bucket of
    `spikes`, config/spike_model.yaml: the odds check's clock; settings wagers.sim_clock). `levels`: the price each item's forecast starts from (forecast summary `level`, a 12-hour median). Its medians
    are moves from that level, so the path takes the moves, not the prices: a forecast built on 71c while the book
    already sits at 46c must not promise 72c tomorrow. `holder`: also work out the chance for someone who already
    holds the item (`_reach`; the backtest that fits the model has no use for it and skips it)."""
    from .betting import is_snipe, sell_anchor

    item = int(b["item"])
    entry = float(b.get("entry_max") or b.get("entry") or 0)
    target = float(b.get("target") or 0)
    if entry <= 0 or target <= entry:
        return None
    r = view.loc[item].to_dict() if view is not None and item in view.index else {}
    typ = float(r.get("mkt") or entry)
    lvl = float((levels or {}).get(item) or 0) or typ
    anchor = sell_anchor(r) or min(typ, entry)
    low_now = float(r.get("min") or anchor)
    try:
        by = datetime.fromisoformat(str(b.get("target_date")))
    except (TypeError, ValueError):
        by = now + timedelta(days=7)
    if by.tzinfo is None:
        by = by.replace(tzinfo=timezone.utc)
    horizon = int(min(MAX_HORIZON, max(1, math.ceil((by - now).total_seconds() / 86_400))))
    floor = float(trusted.get(item, 0))
    path, rw, noise, flat = price_model(item, lvl, fc_points, r, now, horizon)
    # the forecast describes the typical price as moves from its own level; the wager lives in lowest listings (what
    # you pay, what you undercut), starting from today's typical price
    to_low = (typ / lvl) * (min(1.5, max(0.2, anchor / typ)) if typ > 0 else 1.0)
    path, flat = path * to_low, flat * to_low
    x0 = float(min(1.0, max(-2.5, math.log(max(low_now, 1) / max(anchor, 1)))))
    stop = float(b["stop"]) if b.get("stop") else None
    cap = r.get("cap")
    cap = float(cap) if cap is not None and not pd.isna(cap) and float(cap) > 0 else None
    th = b.get("thesis") if isinstance(b.get("thesis"), dict) else None
    event_c = None
    sold = r.get("sold_day_lo")
    snipe = is_snipe(r, anchor, None if sold is None or pd.isna(sold) else float(sold)) and entry < 0.7 * anchor
    events = list(b.get("events") or [])
    if not th and float(np.max(np.abs(np.log(path / flat)))) > 0.02:
        # the forecast leans on an event prior: believe it only as much as the prior's confidence, otherwise the
        # event does nothing (a prior that's never been tested shouldn't make a wager look riskless). The event's own
        # uncertainty then lives in the mixture, so it's taken out of the spread (not counted twice).
        event_c = float((prior_conf or {}).get(item, 0.4) or 0.4)
        event_c = min(max(event_c, 0.1), 0.85)
        _, rw, noise, _ = price_model(item, lvl, fc_points, r, now, horizon, strip_event_sd=True)
        path = [(path, event_c), (flat, 1 - event_c)]
    key = str(b["id"])
    if clock == "hourly":
        from functools import partial

        sp = spike_bucket(spikes, r)
        sim = partial(simulate_hourly, spike=dict(sp or {}, noise_mode=hourly_noise))
    else:
        sim = simulate
    if th and th.get("expected"):
        # the scout's thesis: the price heads to `expected` by its peak date (log-linear), believed with `confidence`
        try:
            peak = datetime.fromisoformat(str(th.get("peak") or by.isoformat()))
        except ValueError:
            peak = by
        if peak.tzinfo is None:
            peak = peak.replace(tzinfo=timezone.utc)
        k = max(1.0, min(float(horizon), (peak - now).total_seconds() / 86_400))
        days = np.arange(horizon + 1, dtype=float)
        thesis_path = anchor * (float(th["expected"]) / anchor) ** np.minimum(days / k, 1.0)
        c = float(th.get("confidence", 0.5))
        futures, ev_key = [(thesis_path, c), (path, 1 - c)], None
        u = sim(key, entry, target, futures, rw, noise, floor, stop, x0=x0, cap=cap,
                shared=shared, keep=shared is not None)
        u["p_hit_if_right"], u["p_hit_forecast"] = (u.get("p_hit_each") or [None, None])[:2]
    else:
        futures, ev_key = path, (events[0] if events else None)
        u = sim(key, entry, target, path, rw, noise, floor, stop, x0=x0, cap=cap, shared=shared,
                event=ev_key, keep=shared is not None)
        if event_c is not None:
            u["p_hit_if_right"], u["p_hit_forecast"] = (u.get("p_hit_each") or [None, None])[:2]
    # The same weeks for someone who already holds it: the chance the lowest listing reaches the target by the date
    # from today's price, whether or not a new buy at this card's entry would ever fill. The card's own chance is
    # "fills AND hits", which FALLS as the price climbs past the entry toward the target: on Nov 28 his 80 eggs
    # (target 4s 50c, entry 2s 40c) read 96% with the lowest listing at 2s, then 55% at 2s 54c, 37% at 3s 14c and
    # 12% at 3s 94c. A holder's question is this one.
    first = futures[0][0] if isinstance(futures, list) else futures
    low0 = float(first[0]) * math.exp(x0)
    reach = None                                      # None: the card fills today, so its own chance is the answer
    if holder and low0 >= target:
        reach = 1.0                                   # it is there now
    elif holder and low0 > entry * 1.0001:
        reach = sim(key, entry, target, futures, rw, noise, floor, stop, x0=x0, cap=cap, shared=shared,
                    event=ev_key, held=True)
    listed = r.get("qty")
    max_qty = int(b.get("qty") or 0)
    if listed is not None and not pd.isna(listed) and float(listed) > 0:
        max_qty = min(max_qty or 10**9, max(1, int(0.1 * float(listed))))   # at most a tenth of what's listed
    why = b.get("rationale") or b.get("why") or ""
    card = {"id": key, "kind": b.get("kind", "bet"), "item": item, "name": b.get("name") or f"item {item}",
            "entry": int(round(entry)), "target": int(round(target)), "by": by.date().isoformat(), "horizon": horizon,
            "floor": int(floor) if floor else 0, "stop": int(stop) if stop else None, "max_qty": max_qty,
            "anchor": int(round(anchor)), "snipe": bool(snipe), "events": events,
            "class": _cal.item_class(meta.get(item), r),
            "p_hit_if_right": u.get("p_hit_if_right"), "p_hit_forecast": u.get("p_hit_forecast"),
            "confidence": (th or {}).get("confidence_label"), "sources": b.get("sources") or [],
            "waiting": bool(b.get("waiting")), "weight_hint": b.get("weight"), "record_hint": b.get("record"),
            "why": why, "exit_plan": b.get("exit_plan", ""), "invalidation": b.get("invalidation", ""),
            "source": b.get("source") or b.get("kind", "forecast"), "tags": b.get("tags", []),
            "event_belief": event_c, "_view": r,
            "model": {"rw": round(rw, 4), "noise": round(noise, 4), "x0": round(x0, 3),
                      "median_by": int(round((path[0][0] if isinstance(path, list) else path)[-1]))}, "_unit": u,
            "_reach": reach}
    if clock == "hourly":
        card["clock"] = "hourly"           # the calibration maps were fitted on the daily clock: not applied
    return card


def build(bets: list[dict], view: pd.DataFrame, fc_points: pd.DataFrame | None, meta: dict, settings, now: datetime,
          capital: dict, records: dict, trusted: dict[int, int], extra: list[dict] | None = None,
          fc_summary: pd.DataFrame | None = None, exclude: set[int] | None = None, out: dict | None = None,
          held: dict[int, dict] | None = None, skipped: set[str] | None = None,
          craft_costs: dict[int, int] | None = None, kind_fit: dict | None = None) -> list[dict]:
    """Wager cards for the suggested bets (and any extra ones: scout wagers, hired Gladiators), sized from the War
    Chest. Sorted: staked wagers by expected gold, then the rest. Snipes (one-off cheap listings) are left out:
    they're bargains to grab at the AH, not wagers. `exclude`: items you gather yourself (farm them, don't buy them).
    `held`: {item: {qty, cost}} of the wagers he holds: a card on one of them says so and takes no new stake.
    `capital.play_money.open_wild`: what the long shots he holds cost (they count against the wild quarter).
    `out` receives the War Chest's joint risk (all staked cards on the same simulated weeks, without the ones he
    skipped: `skipped`, from `skipped_keys`) and the simulation clock the cards were made with (`clock`: the odds
    check grades that clock's cards). `craft_costs` ({item: cost to make one}) feed the craft-cost guard
    (capital.play_money.guards, `stake_guards`). `kind_fit` (kind_odds.fit, on the paper record so far): each card's
    chance recalibrated for its kind and capped, with the fill haircut on its profit, before the stakes are sized
    (settings wagers.kind_odds; research/studies/2026-12-14-card-odds.md). None: the simulation's chances as they are."""
    pm = settings.get("capital.play_money", {}) or {}
    ko = kind_odds.settings_of(settings)
    if not ko.get("enabled"):
        kind_fit = None
    max_per_bet = int(float(pm.get("max_per_bet_gold", 1.0)) * 10_000)
    budget = int(float(pm.get("budget_gold", 5)) * 10_000)
    wild_cap = int(budget * float(pm.get("max_wild_fraction", 0.25)))
    event_cap = int(budget * float(pm.get("max_event_fraction", EVENT_FRACTION)))
    min_ev = int(float(pm.get("min_expected_gold", MIN_EV / 10_000)) * 10_000)
    available = int(((capital or {}).get("play_money") or {}).get("available", budget))
    prior_conf, levels = {}, {}
    if fc_summary is not None and not fc_summary.empty and "prior_conf" in fc_summary:
        prior_conf = {int(i): float(v) for i, v in fc_summary["prior_conf"].dropna().items()}
    if fc_summary is not None and not fc_summary.empty and "level" in fc_summary:
        levels = {int(i): float(v) for i, v in fc_summary["level"].dropna().items() if float(v) > 0}
    day = settings.market_day(now) if hasattr(settings, "market_day") else now.strftime("%Y-%m-%d")
    shared = shared_draws(day)
    clock, spikes = clock_in_use(settings)
    hnoise = str(settings.get("wagers.hourly_noise", "inherited") if hasattr(settings, "get") else "inherited")
    cards = []
    seen = set()
    for b in list(bets) + list(extra or []):
        if str(b.get("id")) in seen or (exclude and int(b.get("item", 0)) in exclude and b.get("kind") != "arena"):
            continue
        c = card_from_bet(b, view, fc_points, meta, now, trusted, prior_conf, shared, levels, clock=clock, spikes=spikes,
                          hourly_noise=hnoise)
        if c and not c["snipe"]:
            c["_unit"] = _cal.calibrated_unit(c["_unit"], c)   # calibrated chances; the raw ones go to c["model"]
            if kind_fit:
                c["_unit"] = kind_odds.apply(c["_unit"], c, kind_fit, ko)   # honest per kind (raw in c["model"])
            reach = c.pop("_reach", None)                      # the holder's chance, through the same maps
            if isinstance(reach, dict):
                reach = _cal.calibrated_unit(reach, {k: c.get(k) for k in ("class", "horizon", "target", "entry", "clock")})["p_hit"]
            if reach is not None and kind_fit:
                reach = kind_odds.chance(float(reach), str(c.get("kind")), kind_fit, float(ko["cap"]))
            if reach is not None:
                c["p_reach"] = round(float(reach), 3)
            _cal.mark_untested(c, _MODEL)                      # past the graded horizon: the odds say so
            if held and int(c.get("item") or 0) in held:
                c["held"] = held[int(c["item"])]               # today's estimate for what he holds: nothing more to buy
            cards.append(c)
            seen.add(c["id"])
    pm = (capital or {}).get("play_money") or {}
    open_now = int(pm.get("open_bets") or 0)        # placed or linked wagers already running
    max_open = settings.get("capital.play_money.max_open_bets") if hasattr(settings, "get") else None
    size_stakes(cards, available, max_per_bet, wild_cap, records, min_ev=min_ev, event_cap=event_cap,
                max_open=None if max_open is None else max(0, int(max_open) - open_now),
                wild_open=int(pm.get("open_wild") or 0), guards=stake_guards(settings), craft_costs=craft_costs)
    for c in cards:
        c.setdefault("p_reach", c["p_hit"])                    # on offer today: the card's chance is the holder's too
    paused = ((capital or {}).get("play_money") or {}).get("paused")
    if paused:
        from .plan import waits_word
        for c in cards:
            c["paused"] = waits_word(paused) if paused.get("name") else "the next goal"
    joint = joint_risk(cards, skipped)
    cards.sort(key=lambda c: (-(c["qty"] > 0), -c["ev"]))
    for c in cards:
        c["headline"] = headline(c)
    if out is not None:
        out["joint"] = joint
        out["clock"] = clock
    return cards


def headline(c: dict) -> str:
    chance = f"{c['p_hit']:.0%} chance"
    if c.get("p_fill", 1.0) < 0.9:
        chance += f" (the price comes down to yours in {c['p_fill']:.0%} of simulated weeks)"
    if c["qty"]:
        bad = c.get("downside_if_bought", c["downside"])
        return (f"Buy {c['qty']} {c['name']} at {fmt(c['entry'])} or less, sell at {fmt(c['target'])} by {c['by']}: "
                f"{chance}, +{fmt(c['upside'])} if it hits, {fmt(bad) if bad else 'nothing lost'} in a bad week once bought, "
                f"{fmt(c['ev'])} expected.")
    if c.get("paused"):
        why = f"the War Chest waits for {c['paused']} (paper-traded meanwhile)"
    elif c.get("guard"):
        why = c["guard"]["why"]
    elif c.get("small"):
        why = "too little gold to be worth a trip to the AH"
    elif c.get("source_weight"):
        why = "the War Chest is spent"
    else:
        why = "no edge"
    return (f"{c['name']}: {chance} of {fmt(c['target'])} by {c['by']} (per unit +{fmt(c['upside'])} / "
            f"{fmt(c['downside_if_bought'])}); no stake: {why}.")


# ---------------------------------------------------------------------------------------------- scout wagers
CONFIDENCE = {"low": 0.25, "medium": 0.5, "high": 0.7}


def scout_bets(path, view: pd.DataFrame, name_to_id: dict[str, int], now: datetime) -> list[dict]:
    """Early wagers from past launches (config/scout_wagers.yaml): bets the pattern argues for, believed with the
    confidence given there. They become wager cards like any other; you place or skip each one."""
    from .config import load_yaml
    from .universe import norm

    raw = load_yaml(path, {}) or {}
    out = []
    for w in raw.get("wagers") or []:
        st = w.get("status")
        if st is False or str(st).strip().lower() in ("done", "off", "retired", "false", "no"):
            continue   # (YAML reads a bare `off` as false)
        item = w.get("item")
        iid = int(item) if isinstance(item, int) or str(item).isdigit() else name_to_id.get(norm(str(item)))
        if not iid or view is None or iid not in view.index:
            continue
        try:
            by = datetime.fromisoformat(str(w["by"])).replace(tzinfo=timezone.utc)
        except (KeyError, ValueError):
            continue
        if by <= now:
            continue
        r = view.loc[iid]
        mn = float(r.get("min") or 0)
        if mn <= 0:
            continue
        buy_below = int(round(float(w.get("buy_below_gold", 0)) * 10_000)) or None
        entry = mn * 1.02
        conf_label = str(w.get("confidence", "medium"))
        card = {"id": f"scout:{w['id']}", "kind": "scout", "item": iid, "name": r.get("name") or str(item),
                "entry_max": min(entry, buy_below) if buy_below else entry, "qty": int(w.get("max_qty") or 10_000),
                "target": float(w["target_gold"]) * 10_000, "target_date": by.isoformat(),
                "rationale": str(w.get("why", "")).strip(), "source": "scout report",
                "sources": list(w.get("sources") or []),
                "thesis": {"expected": float(w.get("expected_gold") or w["target_gold"]) * 10_000,
                           "peak": str(w.get("peak") or w["by"]), "confidence": CONFIDENCE.get(conf_label, 0.5),
                           "confidence_label": conf_label},
                "waiting": bool(buy_below and entry > buy_below)}
        if card["waiting"]:
            card["rationale"] += f" Waiting: buy only under {fmt(buy_below)} (now {fmt(mn)})."
        out.append(card)
    return out


def _latest_decisions(decisions: list[dict], now: datetime, days: int = 3) -> dict[str, dict]:
    """His latest decision per wager (kind:item, or the scout id) among the last `days` days."""
    latest: dict[str, dict] = {}
    for d in decisions:
        wid = str(d.get("wager") or "")
        parts = wid.split(":")
        if len(parts) < 2:
            continue
        try:
            at = datetime.fromisoformat(str(d.get("at")).replace("Z", "+00:00"))
        except ValueError:
            continue
        if at.tzinfo is None:
            at = at.replace(tzinfo=timezone.utc)
        if (now - at).days > days:
            continue
        key = ":".join(parts[:2])
        if key not in latest or at >= latest[key]["_at"]:
            latest[key] = {**d, "_at": at}
    return latest


def skipped_keys(decisions: list[dict], now: datetime, days: int = 3) -> set[str]:
    """The wagers (kind:item) whose latest decision is a skip: no part of the War Chest's week (joint_risk)."""
    return {k for k, d in _latest_decisions(decisions, now, days).items() if d.get("action") != "place"}


def apply_decisions(cards: list[dict], decisions: list[dict], now: datetime, days: int = 3) -> list[dict]:
    """Mark each card with your latest decision (placed / skipped, from Discord or the addon). A decision follows a
    wager re-issued under a new day's id (same kind and item) for `days` days. Returns the placed cards still open."""
    latest = _latest_decisions(decisions, now, days)
    placed = []
    for c in cards:
        d = latest.get(":".join(str(c["id"]).split(":")[:2]))
        if d:
            c["decision"] = "placed" if d.get("action") == "place" else "skipped"
            c["decided_at"] = d["_at"].isoformat(timespec="minutes")
            if c["decision"] == "placed":
                placed.append(c)
    return placed


def war_chest(cards: list[dict], capital: dict, records: dict, joint: dict | None = None) -> dict:
    """What the dashboard shows about the War Chest: what's free, what the cards would stake, and each source's
    record and weight. Staked: the cards still his to buy (a card he skipped stakes nothing). `capital` is the purse
    as every other screen shows it: gold in wagers he holds, and what is free (a card he placed and has not bought
    yet is still free gold, and is counted here once, as staked)."""
    pm = (capital or {}).get("play_money") or {}
    by: dict[str, dict] = {}
    staked = 0
    for c in cards:
        k = c["kind"]
        e = by.setdefault(k, {"kind": k, "cards": 0, "staked": 0, "ev": 0})
        e["cards"] += 1
        if c.get("decision") == "skipped" or not c.get("qty"):
            continue
        staked += int(c.get("stake") or 0)
        e["staked"] += int(c.get("stake") or 0)
        e["ev"] += int(c.get("ev") or 0)
    for k, e in by.items():
        w, why = source_weight(records.get(k))
        e["weight"], e["record"] = round(w, 2), why
    return {"budget": int(pm.get("budget", 0)), "exposure": int(pm.get("exposure", 0)), "available": int(pm.get("available", 0)),
            "staked": staked, "sources": sorted(by.values(), key=lambda e: -e["staked"]), "joint": joint}


# ---------------------------------------------------------------------------------------------- keeping score of the odds
# Every card's odds are logged the first time it is shown each day (learn/odds/), and every card is a paper trade on
# the training dummy (learn/paper/). When the paper trade reaches its date, the odds are graded: of the wagers we
# called "about 40%", did about 40% happen? The card's chance is of the whole wager (the price came down to the entry
# AND reached the target), so a trade that never filled counts as a miss. One vote per idea and week, so a wager
# re-issued daily isn't counted seven times, and the verdict is a statistical test, not a fixed band: with 20 votes a
# perfectly honest model would miss a ±10-point band a third of the time.
_BINS = [(0.0, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 1.01)]
MIN_GRADED = 50
MIN_WEEKS = 4
MIN_DAYS = 5         # opening days before the day-by-day reading can back a verdict (research/AGENDA.md, the bars)
# Odds rows written before they carried their `clock` (Dec 6, 2026) are told apart by time: `wagers.sim_clock` went
# from daily to hourly with the commit of 2026-12-02T09:01:43Z (#19), so a card whose paper trade opened before that
# moment was made by the daily simulation and a later one by the hourly.
UNSTAMPED_HOURLY_FROM = "2026-12-02T09:01:43+00:00"


KIND_RANK = {"scout": 0, "arena": 1, "event": 2, "swing": 3}


def one_card_per_item(cards: list[dict]) -> list[dict]:
    """The cards he sees: one per item, so one item never shows two different targets and chances (a scout card at
    83% for 4s 50c beside an event card at 15% for 5s 51c read as a contradiction). A card he placed wins, then a
    scout report, a Gladiator's pick, an event, a swing, a long shot; the others ride along as `also` (target,
    chance, date), and every card is still paper-traded and graded."""
    groups: dict[int, list[dict]] = {}
    for c in cards:
        groups.setdefault(int(c.get("item") or 0), []).append(c)

    def rank(c: dict) -> tuple:
        return (c.get("decision") != "placed", KIND_RANK.get(str(c.get("kind")), 4), -float(c.get("ev") or 0))

    keep = {}
    for item, cs in groups.items():
        best = min(cs, key=rank)
        others = [x for x in cs if x is not best]
        if others:
            best = dict(best, also=[dict({"kind": x.get("kind"), "target": x.get("target"), "p_hit": x.get("p_hit"),
                                          "by": x.get("by")},
                                         **({"p_reach": x["p_reach"]} if x.get("p_reach") is not None else {}))
                                    for x in others][:3])
        keep[id(min(cs, key=rank))] = best
    return [keep[id(c)] for c in cards if id(c) in keep]


def log_key(card_id: str, day: str) -> str:
    """Card ids from the bet generator end with their day; scout and Arena ids don't, so the day is added."""
    tail = str(card_id).rsplit(":", 1)[-1]
    return str(card_id) if len(tail) == 10 and tail[4] == "-" and tail[7] == "-" else f"{card_id}:{day}"


def odds_rows(cards: list[dict], day: str) -> list[dict]:
    """What each card claimed (compact: the paper trade under the same id holds the item, prices and dates)."""
    out = []
    for c in cards:
        if c.get("p_hit") is None:
            continue
        r = {"id": log_key(c["id"], day), "p_hit": c["p_hit"], "p_fill": c.get("p_fill"),
             "p_hit_given_fill": c.get("p_hit_given_fill"), "p_profit": c.get("p_profit"),
             "p_double": c.get("p_double"), "p_half": c.get("p_half"), "trust": c.get("trust"),
             "qty": int(c.get("qty") or 0), "ev": c.get("ev"),
             # which simulation made these chances (a card carries `clock` only when the hourly one did): the odds
             # check grades one clock at a time
             "clock": c["clock"] if c.get("clock") in SIM_CLOCKS else "daily"}
        raw = ((c.get("model") or {}).get("kind_odds") or {}).get("p_hit")
        if raw is not None:
            r["p_raw"] = raw       # the simulation's chance before kind_odds: what the per-kind map is fitted on
        if c.get("decision"):
            r["decision"] = c["decision"]
        out.append(r)
    return out


def paper_rows(cards: list[dict], day: str) -> list[dict]:
    """Scout and Arena cards as paper trades (the bet generator's own suggestions are logged in the bets step)."""
    out = []
    for c in cards:
        if c["kind"] not in ("scout", "arena"):
            continue
        end = datetime.fromisoformat(str(c["by"])).replace(tzinfo=timezone.utc) + timedelta(hours=23, minutes=59)
        cost = max(int(c["entry"]), 1)
        out.append({"id": log_key(c["id"], day), "kind": c["kind"], "item": int(c["item"]), "name": c["name"],
                    "entry_max": int(c["entry"]), "qty": max(1, int(c.get("qty") or 1)), "target": int(c["target"]),
                    "target_date": end.isoformat(), "expected_return": round(float(c.get("ev") or 0) / (cost * max(1, int(c.get("qty") or 1))), 4),
                    "confidence": c.get("p_hit")})
    return out


def _wilson(k: float, n: int, z: float = 1.645) -> tuple[float, float]:
    if n <= 0:
        return 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def _votes(rows: pd.DataFrame) -> pd.DataFrame:
    """One vote per idea and week: what its cards said and what happened, averaged, on its first opening date."""
    if rows.empty:
        return pd.DataFrame(columns=["kind", "item", "week", "p", "y", "day"])
    return rows.groupby(["kind", "item", "week"], as_index=False).agg(p=("p", "mean"), y=("y", "mean"), day=("day", "min"))


def _day_reading(v: pd.DataFrame, min_days: int) -> dict:
    """The gap day by day: per UTC opening date, mean(happened) - mean(said) over the date's votes; their mean, and
    from `min_days` dates on the 90% t-interval of those per-day gaps (research_stats.day_cluster_ci, rule 7)."""
    from .research_stats import day_cluster_ci, mean_stat

    with np.errstate(invalid="ignore", divide="ignore"):     # a two-way draw can weigh every row 0
        res = day_cluster_ci(v["item"].to_numpy(), v["day"].to_numpy(), mean_stat((v["y"] - v["p"]).to_numpy(dtype=float)))
    gaps = [x for x in res["per_day"].values() if math.isfinite(x)]
    rng = res["t_range"] if len(gaps) >= min_days else None
    return {"days": len(gaps), "day_gap_mean": round(float(np.mean(gaps)), 3) if gaps else None,
            "day_gap_range": [round(x, 3) for x in rng] if rng else None}


def odds_check(paper: pd.DataFrame | None, odds: list[dict], min_votes: int = MIN_GRADED, min_weeks: int = MIN_WEEKS,
               clock: str | None = None, min_days: int = MIN_DAYS) -> dict:
    """How honest the chances of the cards made now have been: paper trades that have reached their date, graded
    against the chance their card showed.

    * A card is graded on its date, not before. A hit is known the hour it happens and a miss only at the date, so
      grading results as they settle grades the cards younger than their dates by their winners (Dec 6, 2026: 156
      graded, said 32%, 70% happened, z +13.5; of those, the 90 at their date said 11% and 48% happened). Cards before
      their date are `waiting`; those of them whose price already got to the target are `early_hits`.
    * One simulation at a time. `clock` is the one the cards are made with now (default: the newest card's). The
      verdict and the numbers beside it count that clock's cards only; the other clock's cards at their date are
      reported aside as `earlier_model` and never blended in (the daily clock said 13% on average for the swing cards
      it made, the hourly clock says about half).
    * Day by day too. The cards of one day share that day's market, so a z that takes every vote as independent
      overstates (research/AGENDA.md, rule 7). "too optimistic" and "too cautious" need |z| > 2 AND the 90%
      t-interval of the per-day gaps (`day_gap_range`, from `min_days` opening dates on) on z's side of zero. With
      |z| > 2 and the days not settling it, the verdict stays "too early".
    """
    out = {"graded": 0, "needed": min_votes, "weeks": 0, "weeks_needed": min_weeks, "days": 0, "days_needed": min_days,
           "verdict": "too early", "bins": [], "waiting": 0, "early_hits": 0}
    if paper is None or paper.empty or not odds or "id" not in paper:
        return out
    shown = pd.DataFrame(odds)
    if "id" not in shown or "p_hit" not in shown:
        return out
    shown = shown.assign(p_hit=pd.to_numeric(shown["p_hit"], errors="coerce")).dropna(subset=["p_hit"])
    shown = shown.drop_duplicates("id", keep="first").set_index("id")
    from .betting import PAPER_RULES, matured, stamps

    # every card that can be graded: its chance is on the log, its paper trade is not void and its opening can be read
    opened = stamps(paper["opened"]) if "opened" in paper else pd.Series(pd.NaT, index=paper.index)
    keep = paper["id"].isin(shown.index) & paper["status"].isin(["hit", "expired", "unfilled", "open", "waiting"])
    cards, opened = paper[keep & opened.notna()], opened[keep & opened.notna()]
    if cards.empty:
        return out
    said = shown.reindex(cards["id"])
    made = np.where((opened < pd.Timestamp(UNSTAMPED_HOURLY_FROM)).to_numpy(), "daily", "hourly")
    if "clock" in said:
        made = np.where(said["clock"].isin(SIM_CLOCKS).to_numpy(), said["clock"].astype(object).to_numpy(), made)
    # a card's chance is a claim about the PRICE (the lowest listing gets to the target): it is graded on "touched".
    # A paper trade is a "hit" only when its whole size sold there (rules 2), which is a claim the cards don't make;
    # results settled under the first rules have no `touched`, and their "hit" meant exactly the touch.
    got_there = (cards["status"] == "hit")
    if "touched" in cards:
        got_there = got_there | cards["touched"].fillna(False).astype(bool)
    at_date = matured(cards)
    g = pd.DataFrame({
        # the UTC date and ISO week the card's trade opened on: one vote per idea and week, one gap per date
        "kind": cards["kind"].to_numpy(), "item": cards["item"].astype(int).to_numpy(),
        "day": opened.dt.strftime("%Y-%m-%d").to_numpy(), "week": opened.dt.strftime("%G-%V").to_numpy(),
        "opened": opened.dt.tz_convert(None).to_numpy(),
        "clock": made, "p": said["p_hit"].astype(float).to_numpy(),
        "pf": pd.to_numeric(said["p_fill"], errors="coerce").fillna(1.0).to_numpy() if "p_fill" in said else 1.0,
        "y": got_there.astype(float).to_numpy(), "sold": (cards["status"] == "hit").astype(float).to_numpy(),
        "filled": (~cards["status"].isin(["unfilled", "waiting"])).to_numpy(),
        "new": ((pd.to_numeric(cards["rules"], errors="coerce").fillna(0) >= PAPER_RULES).to_numpy()
                if "rules" in cards else False),
        "done": (at_date & cards["status"].isin(["hit", "expired", "unfilled"])).to_numpy(),
        "ahead": (~at_date).to_numpy()})
    if clock not in SIM_CLOCKS:
        clock = str(g.sort_values(["opened", "clock"], na_position="first")["clock"].iloc[-1])      # the newest card's
    out["clock"] = clock

    def tally(rows: pd.DataFrame) -> tuple[pd.DataFrame, int, int]:
        """(the votes at their date, votes still before it, how many of those already got to their target)"""
        ahead = _votes(rows[rows["ahead"]])
        return _votes(rows[rows["done"]]), int(len(ahead)), int((ahead["y"] > 0).sum())

    rest = g[g["clock"] != clock]
    if len(rest):
        ev, waiting, early = tally(rest)
        if len(ev) or waiting:
            out["earlier_model"] = {"clock": "/".join(sorted(set(rest["clock"]))), "graded": int(len(ev)),
                                    "said": round(float(ev["p"].mean()), 3) if len(ev) else None,
                                    "happened": round(float(ev["y"].mean()), 3) if len(ev) else None,
                                    "waiting": waiting, "early_hits": early}
    g = g[g["clock"] == clock]
    v, out["waiting"], out["early_hits"] = tally(g)
    g = g[g["done"]]
    if v.empty:
        return out
    n, weeks = int(len(v)), int(v["week"].nunique())
    said_avg, happened = float(v["p"].mean()), float(v["y"].mean())
    var = float((v["p"] * (1 - v["p"])).sum())
    z = (float(v["y"].sum()) - float(v["p"].sum())) / math.sqrt(var) if var > 0 else 0.0
    bins = []
    for lo, hi in _BINS:
        b = v[(v["p"] >= lo) & (v["p"] < hi)]
        if len(b):
            a, c = _wilson(float(b["y"].sum()), len(b))
            bins.append({"from": lo, "to": min(hi, 1.0), "n": int(len(b)), "said": round(float(b["p"].mean()), 3),
                         "happened": round(float(b["y"].mean()), 3), "low": round(a, 3), "high": round(c, 3)})
    # the chance once bought: P(hit | it filled), graded on the trades that filled
    f = g[g["filled"]]
    cond = None
    if len(f):
        fv = f.assign(pc=np.clip(f["p"] / np.clip(f["pf"], 1e-6, None), 0, 1)).groupby(["kind", "item", "week"], as_index=False).agg(
            p=("pc", "mean"), y=("y", "mean"))
        cond = {"graded": int(len(fv)), "said": round(float(fv["p"].mean()), 3), "happened": round(float(fv["y"].mean()), 3)}
    by_kind = {k: {"n": int(len(x)), "said": round(float(x["p"].mean()), 3), "happened": round(float(x["y"].mean()), 3)}
               for k, x in v.groupby("kind")}
    days = _day_reading(v, min_days)
    rng = days["day_gap_range"]
    if n < min_votes or weeks < min_weeks:
        verdict = "too early"
    elif abs(z) <= 2:
        verdict = "honest so far"
    elif rng and (rng[1] < 0 if z < 0 else rng[0] > 0):
        verdict = "too optimistic" if z < 0 else "too cautious"
    else:
        verdict = "too early"      # vote by vote the cards look off, but the days do not settle it yet
    out.update({"graded": n, "trades": int(len(g)), "weeks": weeks, "verdict": verdict, "said": round(said_avg, 3),
                "happened": round(happened, 3), "z": round(z, 2), **days,
                "brier": round(float(((v["p"] - v["y"]) ** 2).mean()), 4),
                "brier_base": round(float(((happened - v["y"]) ** 2).mean()), 4), "bins": bins, "by_kind": by_kind,
                "once_bought": cond,
                # of the trades whose price got there, how many sold their whole size at the target
                "size_sold": {"got_there": int((g["y"] * g["new"]).sum()), "sold": int((g["sold"] * g["new"]).sum())}})
    return out
