#!/usr/bin/env python3
"""Hold or sell what he gathers from level 45 to 60? (study of Dec 14, 2026; write-up 2026-12-14-hold-or-sell.md)

The owner's question: for the herbs, leathers and fish a Herbalism + Skinning + Fishing priest gathers from level 45
to 60, should he sell each day or hold, and for how long? The answer is a drift: if a good loses value while he holds
it, he sells each day; if it gains clearly more than the risk, he holds. This script measures that drift on Forever's
own houses (the owner's rule of Nov 29: no outside data; past launches are a reference column written by hand in the
write-up, from research/history).

What it measures, per good (prices: the daily rows' `min_med`, the median of the day's hourly lowest listings):
  * now: house 114 on the last closed valid market day (Dec 12: the first full day after the Dec 11 alchemy hotfix),
    and the median of Dec 11-12.
  * API drift: log change from W0 (market days Nov 28-30) to W1 (Dec 10-12), per week (12 days between the
    windows' middles). Absolute (the gold he gets) and against the house's own price level (`control_change`, the
    control of server_lifecycle and the prediction cards). Valid days: predictions.valid_house_days with the cards'
    rule (house seen 18 hours or more, the good listed in 12 snapshots or more); a window needs 2 valid days.
  * the same drift on each of the seven Normal houses: the median and how many of them fell.
  * launch drift (114 only): the Auctionator backfill (auctionator.as_daily, rescaled to the API where days overlap;
    only full scans, 4,000 items or more) from L (market days Nov 8-13) to W1, per week. One house, scan prices.
  * slope: least squares of log price on the day over every valid API day Nov 28-Dec 12 on 114 (a check on the
    window reading: it uses the days between).
  * the hotfix step: Dec 12 against Dec 10 on 114, against the control (the Dec 11 hotfix cut flask and potion herbs).
  * listed supply (qty_avg, W0 to W1) and units sold a day on 114 (auctionator.daily_sales over the 7 days to Dec 12).
  * from the owner's addon log: the fish he has caught and the goods he has sold (counts only).

The verdict rule was written before the numbers were read:
  SELL DAILY  114's absolute API drift is -3% a week or worse and 5 or more of the 7 houses fell;
  HOLD        114's absolute API drift is +3% a week or better, 5 or more houses rose, and the launch drift (where
              there is one) is not negative; the hold runs to the next event the good answers to;
  NO EDGE     otherwise: sell when it suits him (a batch a week saves minutes and costs nothing on average).
<<<<<<< HEAD
The call: the rule's verdict, except that a HOLD on a good tagged raid_consumable or farm_herb becomes SELL WEEKLY.
=======
The call: the rule's verdict, except that a HOLD on a good tagged raid_consumable or farm_herb becomes SELL WEEKLY
(since Dec 14 the rule, the exception and the goods live in src/wowgold/hold_sell.py, which the coach page runs on the
latest days; the exception there is tied to a raid opening of config/calendar.yaml inside the window, here Dec 9).
>>>>>>> wt-coach6
Its W0 to W1 window straddles the Dec 9 raid unlock, and these goods rose with it, so the "drift" is the run-up (pattern 4: front-run, peaking at or near the
unlock), already in today's price, and the days after the unlock (Dec 10-12, the hotfix inside) are too few to
measure a forward drift. This exception was added after the table was first read (the write-up says so).
Confidence: high when the house, the seven houses, the launch drift and the slope agree in sign; medium when two of
the three checks agree; low otherwise or when the good has fewer than 8 valid API days on 114.

Run (a copy of the data branch, never the branch itself):
  python research/studies/hold_or_sell.py /tmp/ds_hold
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "src"))

HOUSES = [114, 111, 113, 116, 117, 120, 124]
PRIMARY = 114
HOURS_MIN, ITEM_OBS_MIN = 18, 12          # the prediction cards' valid day
W0 = ["2026-11-28", "2026-11-29", "2026-11-30"]
W1 = ["2026-12-10", "2026-12-11", "2026-12-12"]
WR = ["2026-12-04", "2026-12-05", "2026-12-06"]   # the last valid days before the Dec 9 unlock (Dec 7-8 are short)
WEEKS_API = 12 / 7                         # Nov 29 to Dec 11
WEEKS_RUNUP = 6 / 7                        # Nov 29 to Dec 5
PROV_FROM = "2026-12-13T10:00Z"            # market day Dec 13, not closed: its hourly lows so far
LAUNCH = ["2026-11-08", "2026-11-09", "2026-11-10", "2026-11-11", "2026-11-12", "2026-11-13"]
FULL_SCAN_ITEMS = 4000
NOW_DAYS = ["2026-12-11", "2026-12-12"]
HOTFIX_PRE, HOTFIX_POST = "2026-12-10", "2026-12-12"
API_FROM, API_TO = "2026-11-28", "2026-12-12"
<<<<<<< HEAD
CUT = 0.03                                 # +-3% a week

# What a level 45-60 Undead priest with Herbalism, Skinning and Fishing brings home (zones: Feralas, Tanaris, the
# Hinterlands, Un'Goro, Felwood, Azshara, Western/Eastern Plaguelands, Burning Steppes, Winterspring, Silithus).
GOODS = {
    "herb": ["Sungrass", "Blindweed", "Purple Lotus", "Arthas' Tears", "Ghost Mushroom", "Gromsblood",
             "Golden Sansam", "Dreamfoil", "Mountain Silversage", "Plaguebloom", "Icecap", "Black Lotus"],
    "leather": ["Thick Leather", "Thick Hide", "Rugged Leather", "Rugged Hide", "Devilsaur Leather",
                "Heavy Scorpid Scale", "Turtle Scale", "Worn Dragonscale", "Warbear Leather"],
    "fish": ["Raw Spotted Yellowtail", "Oily Blackmouth", "Firefin Snapper", "Raw Rockscale Cod",
             "Raw Greater Sagefish", "Raw Mithril Head Trout", "Stonescale Eel", "Raw Redgill",
             "Raw Nightfin Snapper", "Raw Sunscale Salmon", "Raw Whitescale Salmon"],
}
=======
# The goods, the +-3% cut and the rule are the package's (wowgold.hold_sell), shared with the coach page.
>>>>>>> wt-coach6


def money(c: float | None) -> str:
    if c is None or not np.isfinite(c):
        return "-"
    c = int(round(c))
    g, s, cc = c // 10000, (c // 100) % 100, c % 100
    if g:
        return f"{g}g{s:02d}"
    if s:
        return f"{s}s{cc:02d}" if s < 10 else f"{s}s"
    return f"{cc}c"


def pct(x: float | None, nd: int = 0) -> str:
    if x is None or not np.isfinite(x):
        return "-"
    return f"{100 * (np.exp(x) - 1):+.{nd}f}%"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("data", help="a copy of the data branch")
    args = ap.parse_args()
    data = Path(args.data).resolve()
    os.environ["WOWGOLD_DATA"] = str(data)
    os.environ.setdefault("WOWGOLD_CACHE", str(data) + "_cache")
    from wowgold import auctionator as A
<<<<<<< HEAD
=======
    from wowgold import hold_sell as HS
    from wowgold.calendar import Calendar
>>>>>>> wt-coach6
    from wowgold.config import Paths
    from wowgold.ledger import load_events
    from wowgold.predictions import control_change, coverage, valid_house_days
    from wowgold.store import Store
    from wowgold.universe import norm

    p = Paths()
    store = Store(p.data, p.cache)
    meta = store.load_items_meta()
    ids: dict[str, int] = {}
    for i, m in sorted(meta.items()):
        if m.get("name") and not m.get("missing"):
            ids.setdefault(norm(m["name"]), int(i))
<<<<<<< HEAD
    goods = [(g, n, ids[norm(n)]) for g, names in GOODS.items() for n in names if norm(n) in ids]
    missing = [n for names in GOODS.values() for n in names if norm(n) not in ids]
=======
    goods = [(g, n, ids[norm(n)]) for g, names in HS.GOODS.items() for n in names if norm(n) in ids]
    missing = [n for names in HS.GOODS.values() for n in names if norm(n) not in ids]
>>>>>>> wt-coach6
    if missing:
        print("not in the item table:", ", ".join(missing))

    def valid(h: int) -> pd.DataFrame:
        raw = store.load_daily(h, months=24)
        raw["day"] = raw["day"].astype(str)
        d = valid_house_days(raw[raw["day"] >= API_FROM], HOURS_MIN)
        return d, raw

    def win(d: pd.DataFrame, days: list[str], col: str = "min_med", need: int = 2) -> pd.Series:
        w = d[d["day"].isin(days) & (d["obs"] >= ITEM_OBS_MIN)]
        g = w.groupby("item")[col]
        return g.median()[g.count() >= need]

    per_house: dict[int, dict] = {}
    for h in HOUSES:
        d, raw = valid(h)
        cov = coverage(raw[raw["day"] >= API_FROM])
        per_house[h] = {
            "d": d, "raw": raw, "w0": win(d, W0), "w1": win(d, W1), "now": win(d, NOW_DAYS, need=1),
            "q0": win(d, W0, "qty_avg"), "q1": win(d, W1, "qty_avg"),
            "wr": win(d, WR), "ctrl": control_change(d, W0, W1), "valid_days": sorted(cov[cov >= HOURS_MIN].index),
        }
    H = per_house[PRIMARY]
    print(f"valid API market days on {PRIMARY} ({HOURS_MIN}+ h): {', '.join(x[5:] for x in H['valid_days'])}")
    print("house price level W0 -> W1 (control, per week): "
          + ", ".join(f"{h} {pct(per_house[h]['ctrl'] / WEEKS_API)}" for h in HOUSES))

    # launch window on 114: full Auctionator scans, rescaled to the API level
    bf = A.load_backfill(store)
    full = bf.groupby(bf["day"].astype(str))["item"].nunique()
    full_days = sorted(full[full >= FULL_SCAN_ITEMS].index)
    scan = A.as_daily(bf, H["raw"])
    scan["day"] = scan["day"].astype(str)
    scan = scan[scan["day"].isin(full_days) & (scan["min_med"] > 0)]
    lw = [x for x in LAUNCH if x in full_days]
    launch = scan[scan["day"].isin(lw)].groupby("item")["min_med"].median()
    l_mid = pd.Timestamp(lw[len(lw) // 2]) if lw else None
    weeks_launch = (pd.Timestamp("2026-12-11") - l_mid).days / 7 if l_mid is not None else np.nan
    print(f"launch window (full scans on {PRIMARY}): {', '.join(x[5:] for x in lw)}; {weeks_launch:.1f} weeks to W1")

    sales = A.daily_sales(H["raw"], "2026-12-12", lookback_days=7)
    hr = store.load_hourly(PRIMARY, days=2, end=pd.Timestamp("2026-12-14T09:59Z").to_pydatetime(), columns=["min"])
    hr = hr[hr["ts"] >= pd.Timestamp(PROV_FROM)]
    prov = hr.groupby("item")["min"].median()
    print(f"Dec 13 provisional: {hr['ts'].nunique()} snapshots on {PRIMARY} from {PROV_FROM}")
    from wowgold.universe import Universe
    uni = Universe.load(p.config / "universe.yaml")
    uni.resolve(meta)

    def slope(item: int) -> tuple[float, int]:
        s = H["d"][(H["d"]["item"] == item) & (H["d"]["obs"] >= ITEM_OBS_MIN) & (H["d"]["day"] <= API_TO)]
        if len(s) < 5:
            return np.nan, len(s)
        x = (pd.to_datetime(s["day"]) - pd.Timestamp(API_FROM)).dt.days.to_numpy(float)
        y = np.log(s["min_med"].to_numpy(float))
        return float(np.polyfit(x, y, 1)[0] * 7), len(s)

    d114 = H["d"]
    # the hotfix step: one day each side, so the control (every good with 20+ listed both days) is read here
    a, b = win(d114, [HOTFIX_PRE], need=1), win(d114, [HOTFIX_POST], need=1)
    qa, qb = win(d114, [HOTFIX_PRE], "qty_avg", 1), win(d114, [HOTFIX_POST], "qty_avg", 1)
    base = (qa >= 20) & (qb.reindex(qa.index) >= 20)
    hot_level = float((np.log(b) - np.log(a)).reindex(base[base].index).dropna().median())
    print(f"hotfix step Dec 10 -> Dec 12, every good with 20+ listed on {PRIMARY}: {pct(hot_level)}")

    rows = []
    for grp, name, i in goods:
        r = {"group": grp, "good": name, "item": i}
        r["now"] = H["now"].get(i, np.nan)
        r["raid"] = bool({"raid_consumable", "farm_herb"} & uni.tags_for(i, meta))
        last = d114[(d114["item"] == i) & (d114["obs"] >= ITEM_OBS_MIN)].sort_values("day")
        r["last_day"] = last["day"].iloc[-1][5:] if len(last) else "-"
        r["last"] = float(last["min_med"].iloc[-1]) if len(last) else np.nan
        w0, w1 = H["w0"].get(i, np.nan), H["w1"].get(i, np.nan)
        r["api"] = np.log(w1 / w0) / WEEKS_API if w0 > 0 and w1 > 0 else np.nan
        r["api_rel"] = r["api"] - H["ctrl"] / WEEKS_API
        wr = H["wr"].get(i, np.nan)
        r["runup"] = np.log(wr / w0) / WEEKS_RUNUP if w0 > 0 and wr > 0 else np.nan
        r["after"] = np.log(w1 / wr) if wr > 0 and w1 > 0 else np.nan
        r["prov"] = np.log(prov[i] / r["last"]) if i in prov.index and r.get("last", 0) > 0 else np.nan
        drifts = []
        for h in HOUSES:
            ph = per_house[h]
            x0, x1 = ph["w0"].get(i, np.nan), ph["w1"].get(i, np.nan)
            if x0 > 0 and x1 > 0:
                drifts.append(np.log(x1 / x0) / WEEKS_API)
        r["houses"] = len(drifts)
        r["h_med"] = float(np.median(drifts)) if drifts else np.nan
        r["h_down"] = sum(x < 0 for x in drifts)
        others = [per_house[h]["now"].get(i, np.nan) for h in HOUSES if h != PRIMARY]
        others = [x for x in others if x > 0]
        r["vs_others"] = np.log(r["now"] / np.median(others)) if others and r["now"] > 0 else np.nan
        lv = launch.get(i, np.nan)
        r["launch"] = np.log(w1 / lv) / weeks_launch if lv > 0 and w1 > 0 else np.nan
        r["slope"], r["n_days"] = slope(i)
        q0, q1 = H["q0"].get(i, np.nan), H["q1"].get(i, np.nan)
        r["supply"] = np.log(q1 / q0) / WEEKS_API if q0 > 0 and q1 > 0 else np.nan
        r["qty"] = q1
        r["hotfix"] = (np.log(b[i] / a[i]) - hot_level) if i in a.index and i in b.index else np.nan
        r["sold"] = float(sales["sold_day_lo"].get(i, np.nan)) if len(sales) else np.nan
        rows.append(r)
    t = pd.DataFrame(rows)
<<<<<<< HEAD

    def verdict(r) -> tuple[str, str]:
        api, n = r["api"], r["houses"]
        if not np.isfinite(api) or n < 4:
            return "too thin", "low"
        up = n - r["h_down"]
        if api <= np.log(1 - CUT) and r["h_down"] >= 5:
            v = "SELL DAILY"
            sign = -1
        elif api >= np.log(1 + CUT) and up >= 5 and not (np.isfinite(r["launch"]) and r["launch"] < 0):
            v = "HOLD"
            sign = 1
        else:
            v, sign = "NO EDGE", 0
        if sign == 0:
            return v, "-"
        checks = [np.sign(r["h_med"]) == sign, np.isfinite(r["slope"]) and np.sign(r["slope"]) == sign,
                  (not np.isfinite(r["launch"])) or np.sign(r["launch"]) == sign]
        if r["n_days"] < 8:
            return v, "low"
        return v, {3: "high", 2: "medium"}.get(sum(checks), "low")

    t[["verdict", "conf"]] = t.apply(lambda r: pd.Series(verdict(r)), axis=1)
    hold_raid = (t["verdict"] == "HOLD") & t["raid"]
    t["call"] = t["verdict"].where(~hold_raid, "SELL WEEKLY")
    t["call_conf"] = t["conf"].where(~hold_raid, "low")
=======
    openings = HS.raid_openings(Calendar.load(p.config / "calendar.yaml").events, W0[0], W1[-1])
    print("raid openings inside W0 to W1: " + (", ".join(e.id for e in openings) or "none"))

    def verdict(r) -> tuple[str, str]:
        v = HS.rule(r["api"], r["houses"], r["h_down"], r["launch"])
        if v == HS.THIN:
            return v, "low"
        sign = {HS.SELL_DAILY: -1, HS.HOLD: 1}.get(v, 0)
        checks = [np.sign(r["h_med"]) == sign, np.isfinite(r["slope"]) and np.sign(r["slope"]) == sign,
                  (not np.isfinite(r["launch"])) or np.sign(r["launch"]) == sign]
        return v, HS.confidence(v, checks, r["n_days"])

    t[["verdict", "conf"]] = t.apply(lambda r: pd.Series(verdict(r)), axis=1)
    calls = [HS.call(r.verdict, r.conf, r.raid, openings) for r in t.itertuples()]
    t["call"], t["call_conf"] = [c for c, _ in calls], [c for _, c in calls]
>>>>>>> wt-coach6

    print("\n## The table (drifts per week; houses = the seven Normal houses' API drift)\n")
    print("| good | 114 Dec 12 | Dec 13 prov. | 114 vs other 6 | launch drift (114) | API drift 114 | vs house level "
          "| 7 houses: median, fell | slope 114 | supply/wk | rule | conf | call | conf |")
    print("|" + "---|" * 14)
    for r in t.itertuples():
        print(f"| {r.good} | {money(r.last)} | {pct(r.prov)} | {pct(r.vs_others)} | {pct(r.launch)} | {pct(r.api)} "
              f"| {pct(r.api_rel)} | {pct(r.h_med)}, {r.h_down}/{r.houses} | {pct(r.slope)} | {pct(r.supply)} "
              f"| {r.verdict} | {r.conf} | {r.call} | {r.call_conf} |")

    print("\n## The phases on 114: run-up (Nov 28-30 to Dec 4-6, per week), the unlock and hotfix (Dec 4-6 to Dec 10-12,"
          " total), the hotfix step (Dec 10 to 12 against every good), listed units, units sold a day\n")
    print("| good | run-up/wk | Dec 4-6 -> Dec 10-12 | hotfix step | listed (Dec 10-12) | sold/day (7 days, upper) |")
    print("|---|---|---|---|---|---|")
    for r in t.itertuples():
        print(f"| {r.good} | {pct(r.runup)} | {pct(r.after)} | {pct(r.hotfix)} "
              f"| {'-' if not np.isfinite(r.qty) else int(round(r.qty))} "
              f"| {'-' if not np.isfinite(r.sold) else int(round(r.sold))} |")

    print("\n## By group (median over the group's goods)\n")
    print("| group | goods | launch drift | API drift 114 | vs house level | 7-house median | run-up/wk | after | supply/wk |")
    print("|---|---|---|---|---|---|---|---|---|")
    for g, s in t.groupby("group", sort=False):
        print(f"| {g} | {len(s)} | {pct(s['launch'].median())} | {pct(s['api'].median())} | {pct(s['api_rel'].median())} "
              f"| {pct(s['h_med'].median())} | {pct(s['runup'].median())} | {pct(s['after'].median())} "
              f"| {pct(s['supply'].median())} |")

    # the owner's own log: what he catches and sells (counts only)
    ev = load_events(store)
    if not ev.empty and "e" in ev:
        print("\n## From his addon log (counts)\n")
        c = ev[ev["e"] == "catch"]
        if len(c):
            got = c.groupby("item")["qty"].sum().sort_values(ascending=False)
            print("caught: " + ", ".join(f"{meta.get(int(k), {}).get('name', k)} {int(v)}" for k, v in got.items()))
            if "zone" in c:
                print("waters: " + ", ".join(f"{z} {n}" for z, n in c["zone"].value_counts().items()))
        s = ev[ev["e"] == "sold"]
        if len(s) and "name" in s:
            ours = {n for _, n, _ in goods}
            sold = s[s["name"].isin(ours)].groupby("name")["qty"].sum().sort_values(ascending=False)
            print("sold of these goods: " + (", ".join(f"{k} {int(v)}" for k, v in sold.items()) or "none"))


if __name__ == "__main__":
    main()
