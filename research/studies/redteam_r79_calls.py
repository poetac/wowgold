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

Usage:
  PYTHONPATH=src python research/studies/redteam_r79_calls.py /tmp/ds_copy --as-of 2026-12-14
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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("data", type=Path)
    ap.add_argument("--as-of", default="2026-12-14")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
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
