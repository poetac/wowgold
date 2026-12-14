#!/usr/bin/env python3
"""Red team of rounds 7-9 (Dec 15, 2026): the coach's call record (src/wowgold/call_record.py) under other scoring
rules, and how often its "unreliable" flag fires for a call with no edge.

Write-up: research/studies/2026-12-15-redteam-rounds-7-9.md (R8-R11). Derived numbers only.

1. The record as built on a copy of the data branch (call_record.build's replay and kit days), then each call
   re-scored with: the hold judged against p0 with no cut (the cut is paid whether he sells now or later), hold and
   sell-each-day judged at two weeks (median of f[11..13]) instead of one, and a symmetric dead zone of +-3%.
2. The flag on a coin: a call type right with probability p on each decision DAY (the day's calls share a market:
   all of one day's calls move together), k calls a day, d days in the 3-week window; the share of evaluations that
   flag it (right * 2 < n with n >= 12 on 5+ days), and how often it flips between consecutive days.

3. (Dec 15, P5) The flag as fixed against the old one on a long series of decision days (`flag_sim`): the share of
   days flagged and of days it flips, for the red team's coin (independent days) and for calls judged on
   overlapping weeks (one decision day a calendar day).

Usage:
  PYTHONPATH=src python research/studies/redteam_r79_calls.py /tmp/ds_copy --as-of 2026-12-14
  PYTHONPATH=src python research/studies/redteam_r79_calls.py --flag-sim [--out /tmp/flag_sim.json]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import date
from pathlib import Path

import numpy as np


def rescore(calls, fwd_of, rule):
    from wowgold import call_record as CR
    from wowgold import hold_sell as HS
    n = r = 0
    for c in calls:
        if c["call"] not in (HS.SELL_DAILY, HS.HOLD):
            continue
        f = fwd_of(c)
        p0 = c["p0"]
        w7 = [x for x in f[:CR.FWD_DAYS] if x]
        e7 = [x for x in f[4:7] if x]
        e14 = [x for x in f[11:14] if x]
        w14 = [x for x in f if x]
        if rule.endswith("14"):
            if not e14 or len(w14) < CR.MIN_FWD14:
                continue
            end = float(np.median(e14))
        else:
            if not e7 or len(w7) < CR.MIN_FWD7:
                continue
            end = float(np.median(e7))
        mv = math.log(end / p0)
        if rule.startswith("dead"):
            if abs(mv) < math.log(1.03):
                continue
            ok = mv < 0 if c["call"] == HS.SELL_DAILY else mv > 0
        elif rule.startswith("nocut"):
            ok = mv < 0 if c["call"] == HS.SELL_DAILY else mv > 0
        else:      # as built
            ok = mv < 0 if c["call"] == HS.SELL_DAILY else end / p0 - 1 > CR.AH_CUT
        n += 1
        r += bool(ok)
    return r, n


def per_type(calls, fwd_of, rule):
    from wowgold import hold_sell as HS
    out = {}
    for t in (HS.SELL_DAILY, HS.HOLD):
        out[t] = rescore([c for c in calls if c["call"] == t], fwd_of, rule)
    return out


def coin(p, k, d, reps=20000, seed=1):
    """Share of 21-day windows that flag a call right with probability p a day (all k calls of a day together),
    d decision days in the window; and the share of consecutive windows whose flag differs (a 1-day slide)."""
    rng = np.random.default_rng(seed)
    flags = []
    for _ in range(reps // 10):
        days = rng.random(d + 10) < p           # a sliding series: 10 consecutive windows
        f = []
        for s in range(10):
            w = days[s:s + d]
            n = k * d
            right = k * int(w.sum())
            f.append(n >= 12 and d >= 5 and right * 2 < n)
        flags.append(f)
    a = np.array(flags)
    return float(a.mean()), float((a[:, 1:] != a[:, :-1]).mean())


def _mbb(days_right: np.ndarray, rng: np.random.Generator, boot: int = 1000) -> tuple[float, float] | None:
    """call_record._blocks (the moving-block `hit_range`) on one window, all of a day's calls alike, vectorized."""
    from wowgold import call_record as CR
    n = len(days_right)
    if n < CR.MIN_RANGE_DAYS:
        return None
    b = min(CR.BLOCK_DAYS, n)
    starts, k = n - b + 1, math.ceil(n / b)
    cs = np.concatenate([[0.0], np.cumsum(days_right.astype(float))])
    blk = cs[b:b + starts] - cs[:starts]
    stats = blk[rng.integers(0, starts, size=(boot, k))].sum(axis=1) / (k * b)
    lo, hi = np.percentile(stats, [5, 95])
    return float(lo), float(hi)


def _batch(days_right: np.ndarray) -> tuple[float, float] | None:
    """call_record.block_range on one window of decision days: 7-day blocks counted back from its end, a t
    interval over the blocks' shares."""
    from wowgold import call_record as CR
    from wowgold.research_stats import t_ppf
    x = days_right[::-1].astype(float)
    shares = np.array([x[i:i + CR.BLOCK_DAYS].mean() for i in range(0, len(x), CR.BLOCK_DAYS)])
    if len(shares) < CR.FLAG_MIN_BLOCKS:
        return None
    half = t_ppf(0.95, len(shares) - 1) * shares.std(ddof=1) / math.sqrt(len(shares))
    return float(shares.mean() - half), float(shares.mean() + half)


def flag_sim(p: float, k: int, d: int, model: str, days: int = 120, reps: int = 300, seed: int = 2) -> dict:
    """The flag on a long series of decision days, old against new, one evaluation a decision day.

    model "coin": each decision day right with probability p, all k calls of the day together (the red team's
    model); the window holds the last d decision days.
    model "weeks": one decision day a calendar day, its calls judged on the market's next 7 days, so consecutive
    days share 6 of their 7 (a day is right when the sum of 7 daily N(mu, 1) moves is above 0, mu set so that
    P(right) = p); the window holds the last d days.
    old: n = k d >= MIN_CALLS, d >= 5, right * 2 < n (as built to Dec 15).
    mbb: the proposal read literally: the moving-block `hit_range` with call_record's hysteresis.
    new: call_record's flag (`block_range`, `flag_step`: on when the range's upper end is under one half, off
    when its lower end is over it).
    Returns, per rule, the share of days flagged and the share of consecutive days the flag differs (each a mean
    over the series, after the first window)."""
    from statistics import NormalDist
    from wowgold import call_record as CR
    rng = np.random.default_rng(seed)
    acc = {r: ([], []) for r in ("old", "mbb", "new")}
    mu = NormalDist().inv_cdf(p) / math.sqrt(7)
    for _ in range(reps):
        if model == "coin":
            right = rng.random(days + d) < p
        else:
            m = rng.normal(mu, 1.0, days + d + 7)
            right = np.convolve(m, np.ones(7), "valid")[:days + d] > 0
        seq = {r: [] for r in acc}
        st = {"mbb": False, "new": False}
        for t in range(d, d + days):
            w = right[t - d:t]
            n = k * d
            enough = n >= CR.MIN_CALLS
            seq["old"].append(enough and d >= 5 and k * int(w.sum()) * 2 < n)
            st["mbb"] = CR.flag_step(st["mbb"], _mbb(w, rng) if enough else None)
            st["new"] = CR.flag_step(st["new"], _batch(w) if enough else None)
            seq["mbb"].append(st["mbb"])
            seq["new"].append(st["new"])
        for r, v in seq.items():
            v = np.array(v)
            acc[r][0].append(v.mean())
            acc[r][1].append((v[1:] != v[:-1]).mean())
    return {f"{r}_{w}": round(float(np.mean(a[i])), 3) for r, a in acc.items() for i, w in enumerate(("flagged", "flips"))}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("data", type=Path, nargs="?")
    ap.add_argument("--flag-sim", action="store_true", help="only the flag's simulation, old rule against new (P5)")
    ap.add_argument("--as-of", default="2026-12-14")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    if a.flag_sim:
        res = {f"{model} p={p} k={k} d={d}": flag_sim(p, k, d, model)
               for model, ds in (("coin", (7, 14, 21)), ("weeks", (21,))) for p in (0.35, 0.4, 0.5, 0.55, 0.6)
               for k in (3,) for d in ds}
        print(json.dumps(res, indent=1))
        if a.out:
            a.out.write_text(json.dumps(res, indent=1), encoding="utf-8")
        return 0
    from wowgold import call_record as CR
    from wowgold import hold_sell as HS
    from wowgold.config import Paths
    from wowgold.store import Store
    paths = Paths()
    store = Store(a.data, Path("/tmp/rt10_calls_cache"))
    as_of = date.fromisoformat(a.as_of)
    from wowgold.calendar import Calendar
    cal = Calendar.load(paths.config / "calendar.yaml")
    meta = store.load_items_meta()
    houses = [114] + [h for h in HS.HOUSES if h != 114]
    daily = {h: store.load_daily(h, months=3) for h in houses}
    calls = CR.replay(daily, meta, as_of, 114, cal.events, CR.raid_ids(meta, paths.config))
    P = daily[114]
    found, _ = HS.name_ids(meta)
    fwd = CR.forward_prices(P[P["item"].isin([i for _, _, i in found])], as_of)

    def fwd_of(c):
        fp = fwd.get(c["item"], {})
        return [fp.get(CR._day(c["day"], j)) for j in range(CR.NAIVE_DAYS)]

    res = {"as_of": a.as_of, "calls": len(calls)}
    summ = CR.summarize(calls, [], as_of)
    res["as_built"] = {t: {"right": s["right"], "n": s["n"], "days": s["days"], "unreliable": s["unreliable"],
                           "recent": [s["recent_right"], s["recent_n"], s["recent_days"]]}
                       for t, s in summ.items() if t != CR.KIT}
    for rule in ("built7", "nocut7", "built14", "nocut14", "dead7"):
        res[rule] = {t: list(v) for t, v in per_type(calls, fwd_of, rule).items()}
    # hold calls: the size of the week's move against the 5% cut
    mv = []
    for c in calls:
        if c["call"] == HS.HOLD and c.get("move") is not None:
            mv.append(c["move"])
    res["hold_moves"] = {"n": len(mv), "rose": int(sum(m > 0 for m in mv)),
                         "rose_0_to_5pct": int(sum(0 < m <= math.log(1 + CR.AH_CUT) for m in mv))}
    days_per = {}
    for c in calls:
        days_per.setdefault((c["call"], c["day"]), 0)
        days_per[(c["call"], c["day"])] += 1
    res["calls_per_day"] = {t: float(np.median([v for (tt, _), v in days_per.items() if tt == t] or [0]))
                            for t in (HS.SELL_DAILY, HS.HOLD, HS.SELL_WEEKLY)}
    res["coin"] = {f"p={p} k={k} d={d}": coin(p, k, d) for p in (0.5, 0.55, 0.6) for k in (2, 3) for d in (7, 14)}
    print(json.dumps(res, indent=1, default=str))
    if a.out:
        a.out.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
