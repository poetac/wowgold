#!/usr/bin/env python3
"""Red team of the live sell-or-hold rule (wowgold.hold_sell), Dec 14, 2026: write-up 2026-12-14-redteam-hold-sell.md.

Backtest: run `hold_sell.assess` causally at past as-of market days (it already keeps only days <= as_of), with the
calendar's raid openings and the universe's raid tags as the coach does, then measure what each good did next on the
primary house: the log change from the as-of day's price to the median of the per-market-day medians of the hourly
lowest listing on days as_of+5 .. as_of+7 (whatever of those exists, never beyond the last market day in the hourly
files; days with few snapshots are used for the forward truth, loosely, and the count is printed). Calls are scored
by the sign of that change: SELL DAILY right when it fell, HOLD and SELL WEEKLY right when it rose (a SELL WEEKLY says
"the rise is in the price", so it is right when it did NOT keep rising; both readings are printed).

Also: per good, the primary house's valid days, median listed units and median snapshots (thin goods), and the
largest one-day step in `min_med` inside the window (a relisting artefact shows as a step that reverts).

Derived numbers only. Run on a copy of the data branch:
  WOWGOLD_DATA=/tmp/ds_rt7 WOWGOLD_CACHE=/tmp/ds_rt7_cache python research/studies/redteam_hold_sell.py
"""
from __future__ import annotations

import os
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "src"))

AS_OF = ["2026-12-04", "2026-12-05", "2026-12-06", "2026-12-08", "2026-12-10", "2026-12-12"]
FWD = (5, 7)


def main() -> None:
    from wowgold import hold_sell as HS
    from wowgold.calendar import Calendar
    from wowgold.config import Paths
    from wowgold.store import Store
    from wowgold.universe import Universe

    p = Paths()
    store = Store(p.data, p.cache)
    meta = store.load_items_meta()
    uni = Universe.load(p.config / "universe.yaml")
    uni.resolve(meta)
    found, _ = HS.name_ids(meta)
    raid = {i for _, _, i in found if HS.RAID_TAGS & uni.tags_for(i, meta)}
    events = Calendar.load(p.config / "calendar.yaml").events
    daily = {h: store.load_daily(h, months=3) for h in HS.HOUSES}

    # forward truth: per market day, the median of the hourly lowest listing on the primary house
    hr = store.load_hourly(HS.HOUSES[0], days=40, columns=["min"])
    hr["mday"] = (pd.to_datetime(hr["ts"], utc=True) - pd.Timedelta(hours=10)).dt.date.astype(str)
    snaps = hr.groupby("mday")["ts"].nunique()
    fwd_px = hr[hr["min"] > 0].groupby(["mday", "item"])["min"].median().unstack()
    print("hourly snapshots per market day on 114: " + ", ".join(f"{k[5:]} {v}" for k, v in snaps.items()))

    rows = []
    for d in AS_OF:
        a = HS.assess(daily, meta, date.fromisoformat(d), events=events, raid_ids=raid)
        fdays = [(date.fromisoformat(d) + timedelta(days=k)).isoformat() for k in range(FWD[0], FWD[1] + 1)]
        fdays = [x for x in fdays if x in fwd_px.index]
        if not fdays:
            fdays = [x for x in fwd_px.index if x > d][-2:]
        for r in a["rows"]:
            i = r["item"]
            fut = fwd_px.loc[fdays, i].median() if i in fwd_px.columns else np.nan
            fwd = np.log(fut / r["price"]) if r["price"] and fut and np.isfinite(fut) else np.nan
            rows.append({"as_of": d, "window": f"{a['first']}..{a['last']} ({a['n_days']})", "fdays": ",".join(x[5:] for x in fdays),
                         "good": r["good"], "group": r["group"], "rule": r["verdict"], "call": r["call"],
                         "conf": r["call_conf"], "drift": r["drift"], "fwd": fwd, "stake": HS.stake(r),
                         "n_days": r["n_days"], "houses": r["houses"], "h_down": r["h_down"],
                         "openings": ",".join(e.id for e in a["openings"])})
    t = pd.DataFrame(rows)
    pct = lambda x: "-" if not np.isfinite(x) else f"{np.expm1(x) * 100:+.0f}%"  # noqa: E731

    print("\n## Calls by as-of day (primary house), forward = as-of price to median of days +5..+7\n")
    print("| as of | window (valid days) | forward days | openings | SELL DAILY: n, fell | HOLD: n, rose | "
          "SELL WEEKLY: n, rose | NO EDGE: n | all goods: median fwd |")
    print("|---|---|---|---|---|---|---|---|---|")
    for d, s in t.groupby("as_of"):
        def hit(c, sign, s=s):
            x = s[s["call"] == c]["fwd"].dropna()
            return f"{len(x)}, {int((np.sign(x) == sign).sum())}" if len(x) else "0"
        print(f"| {d[5:]} | {s['window'].iloc[0]} | {s['fdays'].iloc[0]} | {s['openings'].iloc[0] or '-'} "
              f"| {hit(HS.SELL_DAILY, -1)} | {hit(HS.HOLD, 1)} | {hit(HS.SELL_WEEKLY, 1)} "
              f"| {(s['call'] == HS.NO_EDGE).sum()} | {pct(s['fwd'].median())} |")

    print("\n## Every directional call\n")
    print("| as of | good | rule | call | conf | drift/wk | forward | days | houses (down) | stake/unit/wk (c) |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for r in t[t["call"].isin(HS.ORDER)].itertuples():
        print(f"| {r.as_of[5:]} | {r.good} | {r.rule} | {r.call} | {r.conf} | {pct(r.drift)} | {pct(r.fwd)} "
              f"| {r.n_days} | {r.houses} ({r.h_down}) | {r.stake:.0f} |")

    print("\n## Drift as a forecast of the forward change (all goods with both, per as-of day)\n")
    print("| as of | n | corr(drift, fwd) | sign agreement | median fwd where drift<0 | where drift>0 |")
    print("|---|---|---|---|---|---|")
    for d, s in t.groupby("as_of"):
        s = s.dropna(subset=["drift", "fwd"])
        if len(s) < 3:
            continue
        agree = (np.sign(s["drift"]) == np.sign(s["fwd"])).mean()
        print(f"| {d[5:]} | {len(s)} | {np.corrcoef(s['drift'], s['fwd'])[0, 1]:+.2f} | {agree:.0%} "
              f"| {pct(s[s.drift < 0]['fwd'].median())} | {pct(s[s.drift > 0]['fwd'].median())} |")

    # thin goods and steps on the primary house, as of the latest day
    w = HS.window(daily[HS.HOUSES[0]], date.fromisoformat(AS_OF[-1]))
    print(f"\n## Thinness and steps on {HS.HOUSES[0]} (window to {AS_OF[-1]})\n")
    print("| good | valid days | median listed | median snapshots | largest 1-day step | reverts next day |")
    print("|---|---|---|---|---|---|")
    for _, name, i in found:
        s = w[w["item"] == i].sort_values("day")
        if s.empty:
            print(f"| {name} | 0 | - | - | - | - |")
            continue
        lp = np.log(s["min_med"].to_numpy(float))
        st = np.diff(lp)
        k = int(np.argmax(np.abs(st))) if len(st) else -1
        rev = "-" if k < 0 or k + 1 >= len(st) else ("yes" if np.sign(st[k + 1]) == -np.sign(st[k])
                                                     and abs(st[k + 1]) > 0.5 * abs(st[k]) else "no")
        print(f"| {name} | {len(s)} | {s['qty_avg'].median():.0f} | {s['obs'].median():.0f} "
              f"| {pct(st[k]) if k >= 0 else '-'} | {rev} |")


if __name__ == "__main__":
    os.environ.setdefault("WOWGOLD_DATA", "datastore")
    main()
