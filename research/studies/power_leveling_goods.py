"""Do the goods that professions are leveled on hold their price, and do the ones several professions need hold best?

The owner's idea (2026-11-29): players at 60 with gold will level their alts' professions, so the goods the leveling
guides buy should rise, and goods that several professions need should be the most resilient.

    WOWGOLD_DATA=/path/to/data python research/studies/power_leveling_goods.py [--early-until 2026-11-15] [--late-from 2026-11-22]

Input: research/studies/data/power_leveling_routes.csv, the shopping lists of two sets of Forever leveling guides
(Wowhead's step-by-step guides for eight professions; metabot.gg's computed routes for four), read on 2026-11-29 and
expanded to what a leveler buys (a bolt is its cloth, a grinding stone its stones; leather tiers are bought as such).
A good counts for a profession when either route for it uses 10 or more. Goods a merchant sells are left out.

Prices: the lowest listing per day on the primary house. Auctionator's scans where there is no API day, the median
of the API's hourly lows where there is. Only days with a full scan, and only goods seen on nearly every one of
them with 20 or more listed. Per good: the change from the early window's median to the late window's, the standard
deviation of its day-to-day log changes, and its worst fall from a running peak. Per group: medians.
First run and what it showed: 2026-11-29-leveling-goods-and-quest-sets.md, beside this file.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))
from wowgold import auctionator  # noqa: E402
from wowgold.config import Paths, Settings  # noqa: E402
from wowgold.store import Store  # noqa: E402
from wowgold.universe import Universe, norm  # noqa: E402

MIN_UNITS = 10       # units on a route before a good counts for that profession
MIN_LISTED = 20      # median units listed before a good's daily low is taken as a price
FULL_SCAN = 3000     # goods with a price before a day counts as a full scan


def routes(path: str) -> dict[str, dict[str, float]]:
    """good -> {profession: units}, the larger of the two routes; merchant goods left out."""
    out: dict[str, dict[str, float]] = collections.defaultdict(dict)
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            q = max(float(r["wowhead"] or 0), float(r["metabot"] or 0))
            if q >= MIN_UNITS and not int(r["merchant_sells"]):
                out[r["good"]][r["profession"]] = q
    return out


def daily_lows(store: Store, house: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(day x item lowest listing, day x item units listed) on full-scan days."""
    b = auctionator.load_backfill(store)
    b = b[b["min_low"] > 0][["day", "item", "min_low", "qty"]].rename(columns={"min_low": "low"})
    d = store.load_daily(house, months=24)   # every month: the early window is November's
    if d is not None and not d.empty:
        api = d[d["min_med"] > 0][["day", "item", "min_med", "qty_avg"]].rename(columns={"min_med": "low", "qty_avg": "qty"})
        b = pd.concat([b[~b["day"].isin(set(api["day"]))], api], ignore_index=True)
    full = b.groupby("day")["item"].nunique()
    b = b[b["day"].isin(full[full >= FULL_SCAN].index)]
    b = b.astype({"low": float, "qty": float})     # an empty backfill would leave both columns as objects
    return (b.pivot_table(index="day", columns="item", values="low", aggfunc="min"),
            b.pivot_table(index="day", columns="item", values="qty", aggfunc="max"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--routes", default=os.path.join(HERE, "data", "power_leveling_routes.csv"))
    ap.add_argument("--early-until", default="2026-11-15")
    ap.add_argument("--late-from", default="2026-11-22")
    a = ap.parse_args()
    p = Paths()
    store = Store(p.data, p.cache)
    meta = store.load_items_meta()
    uni = Universe.load(p.config / "universe.yaml")
    uni.resolve(meta)
    ids = {}
    for i, m in meta.items():
        if m.get("name") and not m.get("missing"):
            ids.setdefault(norm(m["name"]), int(i))
    r = routes(a.routes)
    multi = {ids[norm(g)] for g, d in r.items() if len(d) >= 2 and norm(g) in ids}
    single = {ids[norm(g)] for g, d in r.items() if len(d) == 1 and norm(g) in ids}
    raid = {i for i, e in uni.id_to_entry.items() if "raid_consumable" in e.tags} - multi - single
    listed = set(uni.ids()) - multi - single - raid
    low, qty = daily_lows(store, Settings.load(p).primary_house)
    days = list(low.index)
    ok = [i for i in low.columns if low[i].notna().sum() >= len(days) - 2 and qty[i].median() >= MIN_LISTED]
    lp = np.log(low[ok])
    early, late = [d for d in days if d <= a.early_until], [d for d in days if d >= a.late_from]
    chg = lp.loc[late].median() - lp.loc[early].median()
    swing = lp.diff().std()
    fall = (lp - lp.cummax()).min()
    groups = {"several professions level on it": multi, "one profession levels on it": single, "raid consumables and their parts (on the list)": raid,
              "other goods on the list": listed, "everything else": set(ok) - multi - single - raid - listed}
    out = {"days": days, "early": early, "late": late, "goods_compared": len(ok), "groups": {}, "several_professions": {}}
    for g, members in groups.items():
        ii = [i for i in ok if i in members]
        if ii:
            out["groups"][g] = {"goods": len(ii), "change": round(float(np.expm1(chg[ii].median())), 3), "share_that_fell": round(float((chg[ii] < 0).mean()), 2),
                                "daily_swing": round(float(swing[ii].median()), 2), "worst_fall_from_a_peak": round(float(np.expm1(fall[ii].median())), 2)}
    name = {v: k for k, v in ((g, ids[norm(g)]) for g in r if norm(g) in ids)}
    for i in sorted((i for i in ok if i in multi), key=lambda i: -len(r[name[i]])):
        out["several_professions"][name[i]] = {"professions": {k: int(v) for k, v in sorted(r[name[i]].items(), key=lambda x: -x[1])},
                                               "early": int(round(float(np.exp(lp.loc[early, i].median())))), "late": int(round(float(np.exp(lp.loc[late, i].median())))),
                                               "change": round(float(np.expm1(chg[i])), 2), "daily_swing": round(float(swing[i]), 2)}
    json.dump(out, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
