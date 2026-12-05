#!/usr/bin/env python3
"""What did the people who reset a market make? (research/AGENDA.md, test F2)

The owner's idea (Nov 29, 2026): buy out a good's whole stock and list it again much higher. This follows everyone
who already does it on the seven collected houses and asks what the purchase ended up worth.

What this reads
  --archives DIR  the hourly all-items archives (`h<house>_<day>.csv.gz` from the monthly release `archive-YYYY-MM`),
                  downloaded into a directory OUTSIDE the repository. A house's days are joined, so a reset is
                  followed across midnight.
  --data DIR      a copy of the data branch (the merchant price of each item, for the deposit)
  --raw DIR       optional: the two raw snapshots kept each market day on house 114 (`raw114_<day>.csv.gz` and
                  `rawb114_<day>.csv.gz` from `raw-YYYY-MM`), for the check on the cost bounds

The accounting, written into the agenda on Nov 30 before any of its numbers was looked at
  reset      production's (analytics.reset_events), kept where the snapshot an hour before exists: the book he
             bought from. What he bought is the units the hourly count says left the bottom of that book.
  cost       not in the hourly rows. Bounded from the book's columns the hour before (cost_bounds): a low and a high.
  sold       in each of the next 24 hours, the units the count says sold while the lowest listing stood at 90% of
             his relist price or more, until the first snapshot with a lowest listing under that; never more than he
             bought. A unit pays the lowest listing its hour began with, at most his price, less the house's cut.
  left       what is unsold after the 24 hours loses a 24-hour deposit and counts at what he paid a unit, or at the
             lowest listing then when that is lower, less the cut. Never at its own asking price.
  kind       the low cost; every hour that began at his level counts, and all of it is his
  harsh      the high cost; only hours that began and ended at his level, and his share of what was listed right
             after the reset
  thin       under 20 units a day sold over the measured hours before the reset (at least six of them)
The verdict (verdict()) is for thin goods followed the full 24 hours; the six-hour table only shows whether one
day repeats another. Ranges are 90%, resampling whole items. Nothing raw is written: counts, shares, medians.

F2b, written into the agenda on Nov 30 after F2's first reading and before any of its own numbers: the resetter who
follows the market down. F2 credits only what sold at his relist price, and that price almost never holds. Here
every hour counts that began with the lowest listing at or above his break-even (what he paid a unit, divided by
one less the cut), each unit paid at that lowest listing and at most his relist price, with no stop when the
lowest listing dips under it. Cost, deposit, what is left and the two readings are F2's, and the harsh one pays
the lower of the lowest listings at the hour's two ends (added the same day, after the first run on Nov 28 and
before any later day: a unit cancelled to be posted again lower counts as sold at the old price). Resets whose
units cost at most 1.05 times what a merchant pays are left out and counted apart: their buyer sells to the
merchant. Market day Nov 28 shaped this test, so its verdict is read on later days only.

What it cannot see: a seller who cancels his own cheap listings and posts them again at double looks the same as a
buyout (for him the cost is what he passed up), and the hourly count takes a cancelled listing for a sale, so both
readings lean the resetter's way on what sold.

Usage:  python research/studies/what_resetters_made.py --archives /tmp/arch --data /tmp/ds [--raw /tmp/raw] --out f2.json
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

LEVEL = 0.9                   # "at or within 10% of the relist price"
HOURS, SHORT = 24, 6          # a 24-hour listing; the six-hour cut only compares days
NEUTRAL = {116, 117}          # the neutral houses keep 15% and charge five times the deposit (config: game.fees)
CUT_FACTION, CUT_NEUTRAL, NEUTRAL_DEPOSIT_X = 0.05, 0.15, 5
DEPOSIT_24H = 0.60            # of the merchant's price a unit (plan.DEPOSIT_RATE[24]), at least 1c a listing
THIN = 20.0                   # units a day: the bar's group
SPEEDS = (("under 20 a day", 0.0, THIN), ("20 to 200 a day", THIN, 200.0), ("200 or more a day", 200.0, math.inf))
BOOKS = (("3 to 5 listings", 3, 6), ("6 to 15 listings", 6, 16), ("16 or more listings", 16, math.inf))
MIN_HOURS_BEFORE = 6          # measured hours before a reset for its good's speed to be known
MAX_GAP = 6.0                 # sales are counted across a gap of up to six hours (collect.MAX_DIFF_GAP_HOURS)
MIN_RESETS = 30               # a market day counts toward the verdict with this many thin resets followed in full
FLOOR_X = 1.05                # bought at this many times the merchant's price or less: a merchant-floor sweep, no reset
SHAPED_ON = "2026-11-28"      # the market day whose first reading shaped F2b: its verdict is read on later days
DOWN = "_down"                # the columns of F2b's accounting
HOME = 114
BOOK = ["n", "qty", "min", "mkt", "p10", "p25", "p50", "d5", "d10", "d25", "cost10"]
NUMBERS = [*BOOK, "sold_lo", "new_qty", "gap_h"]


# ---------------------------------------------------------------------------------------------- the cost
def cost_bounds(book: dict, bought: float, cap: float) -> tuple[float, float]:
    """The least and the most the cheapest `bought` units of a book can have cost, from its hourly columns alone
    (snapshot.aggregate): `min`; the units within 5%, 10% and 25% of it (`d5`, `d10`, `d25`); what the units within
    10% cost in all (`cost10`); the mean of the cheapest 15% (`mkt`); and the price of the unit a tenth, a quarter
    and half of the way up the book (`p10`, `p25`, `p50`). A unit on one side of such a mark costs at most its
    price, on the other side at least. Nothing above the median is known, so a unit there costs at most `cap`: the
    price he listed at afterwards."""
    total, low_price = float(book["qty"]), float(book["min"])
    n = int(min(bought, total))
    if n <= 0 or not low_price > 0:
        return 0.0, 0.0
    band = [(int(book[c]), x * low_price) for c, x in (("d5", 1.05), ("d10", 1.10), ("d25", 1.25))]
    mark = [(int(math.ceil(max(1.0, f * total))), float(book[c])) for c, f in (("p10", 0.10), ("p25", 0.25), ("p50", 0.50))]

    def least(r: int) -> float:
        v = low_price
        for units, price in band:
            if r > units:
                v = max(v, price)
        for rank, price in mark:
            if r >= rank:
                v = max(v, price)
        return v

    def most(r: int) -> float:
        v = max(cap, low_price)
        for units, price in band:
            if r <= units:
                v = min(v, price)
        for rank, price in mark:
            if r <= rank:
                v = min(v, price)
        return max(v, least(r))

    cuts = sorted({u for u, _ in band} | {r for r, _ in mark} | {r - 1 for r, _ in mark})

    def span(a: int, b: int) -> tuple[float, float]:
        """The least and the most that the units ranked a+1 to b cost (both bounds are flat between two cuts)."""
        pts = [a, *[c for c in cuts if a < c < b], b]
        return (sum(least(y) * (y - x) for x, y in zip(pts, pts[1:])),
                sum(most(y) * (y - x) for x, y in zip(pts, pts[1:])))

    low, high = span(0, n)
    take = max(1, int(math.ceil(total * 0.15)))
    # two layers whose cost is known outright: the units within 10% of the lowest, and the cheapest 15% (to rounding)
    for units, known, slack in ((band[1][0], float(book["cost10"]), 0.0), (take, float(book["mkt"]) * take, 0.5 * take)):
        if units < 1 or not known > 0:
            continue
        if n >= units:
            lo, hi = span(units, n)
            low, high = max(low, known - slack + lo), min(high, known + slack + hi)
        else:           # he bought the cheapest part of that layer
            lo, hi = span(n, units)
            low, high = max(low, known - slack - hi), min(high, known + slack - lo, (known + slack) * n / units)
    return low, max(high, low)


# ---------------------------------------------------------------------------------------------- what sold
def follow(rows: dict[int, tuple[float, float]], snaps: dict[int, float], k0: int, relist: float, bought: float,
           share: float, hours: int, level: float | None = None, stop: bool = True, low_end: bool = False) -> dict | None:
    """The `hours` hours after a reset seen at hour `k0`. `rows[k]` is (the lowest listing at hour k, or NaN when
    nothing was listed; the units counted as sold since the snapshot before). `snaps[k]` is, for every snapshot the
    house has, the hours of sales counted there (0 when they were not counted: the stretch is blind, nothing is
    credited for it). None when the house was not seen up to the end of the window.
    F2: `level` is 90% of his relist price and the walk stops at the first lowest listing under it. F2b: `level` is
    his break-even and the walk goes on (`stop=False`): he posts again under whoever undercut him while it pays.
    With `low_end` the harsh reading pays the lower of the lowest listings at the hour's two ends: a unit he
    cancelled to post again lower looks, in the count, like a sale at the price the hour began with."""
    end = k0 + hours
    if k0 not in snaps or max(snaps) < end:
        return None
    level = LEVEL * relist if level is None else level
    kind_units = kind_paid = harsh_units = harsh_paid = 0.0
    fell, blind, start, last = None, 0, relist, k0
    for k in sorted(x for x in snaps if k0 < x <= end):
        low_now, sold = rows.get(k, (math.nan, 0.0))
        if not snaps[k] > 0:
            blind += 1
        sold = max(0.0, sold) if snaps[k] > 0 and sold == sold else 0.0
        stood = not (low_now < level)                    # no listing at all is not a listing under his level
        if sold > 0 and not (start < level):
            price = min(relist, start) if start == start else relist
            u = min(sold, bought - kind_units)
            kind_units, kind_paid = kind_units + u, kind_paid + u * price
            if stood:
                u = min(sold * share, bought - harsh_units)
                harsh_units += u
                harsh_paid += u * (min(price, low_now) if low_end and low_now == low_now else price)
        last = k
        if not stood and fell is None:
            fell = k - k0
        if not stood and stop:
            break
        start = low_now
    final = rows.get(max(x for x in snaps if x <= end), (math.nan, 0.0))[0]      # the lowest listing when the window ends
    return {"kind_units": kind_units, "kind_paid": kind_paid, "harsh_units": harsh_units, "harsh_paid": harsh_paid,
            "fell": fell, "blind": blind, "final": final, "walked_to": last}


def result(paid: float, units: float, cost: float, bought: float, final: float, cut: float, deposit_unit: float) -> float:
    """What a reset ended at: what sold less the cut, what is left at what he paid a unit (or the lowest listing
    at the end when that is lower) less the cut, less a 24-hour deposit on what is left, less the cost."""
    left = max(0.0, bought - units)
    each = cost / bought
    worth = min(each, final) if final == final else each
    deposit = max(1.0, math.floor(left * deposit_unit)) if left > 0 else 0.0
    return paid * (1 - cut) + left * worth * (1 - cut) - deposit - cost


def speed_before(rows: dict[int, tuple[float, float]], snaps: dict[int, float], k0: int) -> float | None:
    """Units a day the good sold over the measured hours before the reset's own hour; None with fewer than six.
    An hour without a row for the good is an hour in which it was not listed and nothing of it sold."""
    seen = [k for k, h in snaps.items() if h > 0 and k < k0]
    hours = sum(snaps[k] for k in seen)
    if hours < MIN_HOURS_BEFORE:
        return None
    sold = [rows.get(k, (math.nan, 0.0))[1] for k in seen]
    return 24.0 * sum(max(0.0, s) for s in sold if s == s) / hours


# ---------------------------------------------------------------------------------------------- loading
def load_house(paths: list[str]) -> pd.DataFrame:
    parts = []
    for p in paths:
        d = pd.read_csv(p, compression="gzip", on_bad_lines="skip", usecols=lambda c: c in ("ts", "item", *NUMBERS))
        for c in NUMBERS:
            d[c] = pd.to_numeric(d[c], errors="coerce")
        parts.append(d)
    df = pd.concat(parts, ignore_index=True)
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    df["k"] = ((df["ts"] - df["ts"].min()).dt.total_seconds() / 3600).round().astype(int)      # hours since the first snapshot
    return df.sort_values(["item", "ts"]).drop_duplicates(["item", "k"], keep="last").reset_index(drop=True)


def house_events(df: pd.DataFrame, house: int, sell: dict[int, float]) -> tuple[list[dict], dict]:
    """Every reset on one house with its cost bounds and both readings at 24 and at 6 hours."""
    from wowgold.analytics import reset_events

    t0 = df["ts"].min()
    snaps = {int(k): float(g) if 0.5 <= g <= MAX_GAP else 0.0 for k, g in df.groupby("k")["gap_h"].median().items()}
    ev = reset_events(df)
    seen = {"snapshots": len(snaps), "resets": int(len(ev)), "no_book_the_hour_before": 0}
    if ev.empty:
        return [], seen
    groups = {i: g.set_index("k") for i, g in df[df["item"].isin(ev["item"].unique())].groupby("item")}
    neutral = house in NEUTRAL
    cut = CUT_NEUTRAL if neutral else CUT_FACTION
    out = []
    for r in ev.itertuples(index=False):
        g, k0 = groups[r.item], int(round((r.ts - t0).total_seconds() / 3600))
        if k0 - 1 not in g.index or not float(g.at[k0 - 1, "min"]) > 0:
            seen["no_book_the_hour_before"] += 1
            continue
        book = {c: float(g.at[k0 - 1, c]) for c in BOOK}
        bought, relist = float(min(r.bought, book["qty"])), float(r.relist)
        low, high = cost_bounds(book, bought, relist)
        if not (bought > 0 and low > 0):
            seen["no_book_the_hour_before"] += 1
            continue
        rows = {int(k): (float(m), float(s)) for k, m, s in zip(g.index, g["min"], g["sold_lo"])}
        listed_after = float(g.at[k0, "qty"]) if float(g.at[k0, "qty"]) > 0 else bought
        deposit_unit = DEPOSIT_24H * float(sell.get(int(r.item), 0.0)) * (NEUTRAL_DEPOSIT_X if neutral else 1)
        speed = speed_before(rows, snaps, k0)
        merchant = float(sell.get(int(r.item), 0.0))
        row = {"house": house, "item": int(r.item), "day": str((r.ts - pd.Timedelta(hours=10)).date()),
               "jump": relist / book["min"], "bought": bought, "bought_share": bought / book["qty"],
               "listings_before": book["n"], "speed": math.nan if speed is None else speed,
               "cost_low": low, "cost_high": high, "floor": bool(merchant > 0 and low / bought <= FLOOR_X * merchant),
               "deposit_share": deposit_unit * bought / low}
        share = min(1.0, bought / listed_after)
        for hours in (HOURS, SHORT):
            f = follow(rows, snaps, k0, relist, bought, share, hours)
            if f is None:
                continue
            row.update({
                f"kind_{hours}": result(f["kind_paid"], f["kind_units"], low, bought, f["final"], cut, deposit_unit) / low,
                f"harsh_{hours}": result(f["harsh_paid"], f["harsh_units"], high, bought, f["final"], cut, deposit_unit) / high,
                f"kind_units_{hours}": f["kind_units"], f"harsh_units_{hours}": f["harsh_units"],
                f"fell_{hours}": math.nan if f["fell"] is None else float(f["fell"]), f"blind_{hours}": f["blind"],
                f"no_deposit_{hours}": result(f["kind_paid"], f["kind_units"], low, bought, f["final"], cut, 0.0) / low,
                f"end_over_paid_{hours}": f["final"] / (low / bought)})
            # F2b: he follows the market down while a sale still pays (each reading with its own break-even)
            k = follow(rows, snaps, k0, relist, bought, share, hours, level=low / bought / (1 - cut), stop=False)
            h = follow(rows, snaps, k0, relist, bought, share, hours, level=high / bought / (1 - cut), stop=False, low_end=True)
            row.update({
                f"kind{DOWN}_{hours}": result(k["kind_paid"], k["kind_units"], low, bought, k["final"], cut, deposit_unit) / low,
                f"harsh{DOWN}_{hours}": result(h["harsh_paid"], h["harsh_units"], high, bought, h["final"], cut, deposit_unit) / high,
                f"kind_units{DOWN}_{hours}": k["kind_units"], f"harsh_units{DOWN}_{hours}": h["harsh_units"]})
        out.append(row)
    return out, seen


# ---------------------------------------------------------------------------------------------- summaries
def boot(ev: pd.DataFrame, col: str, reps: int = 600, seed: int = 11) -> dict:
    """The median of a result and the share above zero, with 90% ranges from resampling whole items."""
    x = ev[col].to_numpy(float)
    codes, _ = pd.factorize(ev["item"])
    groups = int(codes.max()) + 1
    w = np.random.default_rng(seed).multinomial(groups, np.full(groups, 1 / groups), size=reps)[:, codes].astype(float)
    total = w.sum(axis=1)
    order = np.argsort(x, kind="mergesort")
    at = (np.cumsum(w[:, order], axis=1) >= total[:, None] / 2).argmax(axis=1)
    med, won = x[order][at], (w * (x > 0)).sum(axis=1) / total
    return {"median": round(float(np.median(x)), 4), "median_range90": [round(float(v), 4) for v in np.percentile(med, [5, 95])],
            "won": round(float((x > 0).mean()), 3), "won_range90": [round(float(v), 3) for v in np.percentile(won, [5, 95])]}


def followed(ev: pd.DataFrame, hours: int) -> pd.DataFrame:
    col = f"kind_{hours}"
    return ev[ev[col].notna()] if len(ev) and col in ev else ev.iloc[0:0]


def summary(ev: pd.DataFrame, hours: int = HOURS, acc: str = "") -> dict:
    """One group of resets under one accounting: "" is F2's (sold at his price), DOWN is F2b's."""
    ev = followed(ev, hours)
    if len(ev) < 5:
        return {"resets": int(len(ev))}
    fell = ev[f"fell_{hours}"]
    return {"resets": int(len(ev)), "items": int(ev["item"].nunique()),
            "with_a_blind_stretch": int((ev[f"blind_{hours}"] > 0).sum()),
            "kind": boot(ev, f"kind{acc}_{hours}"), "harsh": boot(ev, f"harsh{acc}_{hours}"),
            "nothing_sold": {"kind": round(float((ev[f"kind_units{acc}_{hours}"] <= 0).mean()), 3),
                             "harsh": round(float((ev[f"harsh_units{acc}_{hours}"] <= 0).mean()), 3)},
            "sold_out": {"kind": round(float((ev[f"kind_units{acc}_{hours}"] >= ev["bought"]).mean()), 3),
                         "harsh": round(float((ev[f"harsh_units{acc}_{hours}"] >= ev["bought"]).mean()), 3)},
            "share_of_the_units_sold": {"kind": round(float((ev[f"kind_units{acc}_{hours}"] / ev["bought"]).mean()), 3),
                                        "harsh": round(float((ev[f"harsh_units{acc}_{hours}"] / ev["bought"]).mean()), 3)},
            "undercut_within_the_window": round(float(fell.notna().mean()), 3),
            "hours_until_undercut_median": None if fell.notna().sum() == 0 else float(fell.median()),
            "jump_median": round(float(ev["jump"].median()), 2), "units_bought_median": float(ev["bought"].median()),
            "share_of_the_book_bought_median": round(float(ev["bought_share"].median()), 3),
            "high_cost_over_low_cost_median": round(float((ev["cost_high"] / ev["cost_low"]).median()), 3)}


def beside_the_bar(ev: pd.DataFrame, hours: int = HOURS, reps: int = 600, seed: int = 5) -> dict:
    """What the bar does not ask for and a reader needs: the average beside the median (a few resets carry it), the
    same weighted by what each reset cost, what the deposit is next to the cost, the result with no deposit at all,
    where the lowest listing stood at the end against what he paid, and how many were merchant-floor sweeps."""
    ev = followed(ev, hours)
    if len(ev) < 5:
        return {"resets": int(len(ev))}
    codes, _ = pd.factorize(ev["item"])
    groups = int(codes.max()) + 1
    w = np.random.default_rng(seed).multinomial(groups, np.full(groups, 1 / groups), size=reps)[:, codes].astype(float)
    out: dict = {"resets": int(len(ev))}
    for name, col, cost in (("kind", f"kind_{hours}", "cost_low"), ("harsh", f"harsh_{hours}", "cost_high")):
        x, c = ev[col].to_numpy(float), ev[cost].to_numpy(float)
        gains = np.sort(np.clip(x * c, 0, None))
        out[name] = {"mean": round(float(x.mean()), 3),
                     "mean_range90": [round(float(v), 3) for v in np.percentile((w * x).sum(1) / w.sum(1), [5, 95])],
                     "weighted_by_cost": round(float((x * c).sum() / c.sum()), 3),
                     "weighted_by_cost_range90": [round(float(v), 3) for v in np.percentile((w * x * c).sum(1) / (w * c).sum(1), [5, 95])],
                     "share_of_all_gains_in_the_three_best": round(float(gains[-3:].sum() / gains.sum()), 3) if gains.sum() > 0 else None}
    nd, end = ev[f"no_deposit_{hours}"], ev[f"end_over_paid_{hours}"].dropna()
    out.update({"deposit_over_cost_median": round(float(ev["deposit_share"].median()), 3),
                "with_no_deposit": {"median": round(float(nd.median()), 4), "won": round(float((nd > 0).mean()), 3)},
                "lowest_listing_at_the_end_over_what_he_paid_median": round(float(end.median()), 3) if len(end) else None,
                "bought_at_the_merchant_floor": int(ev["floor"].sum())})
    return out


def verdict(days: dict[str, dict], pooled: dict, houses: dict[int, float]) -> str:
    """The rule written into the agenda before the numbers. `days`: each market day's summary of thin resets
    followed in full; `pooled`: the same over the days that count; `houses`: the harsh median house by house."""
    full = {d: s for d, s in days.items() if s.get("resets", 0) >= MIN_RESETS}
    if not full:
        return "too few resets of thin goods to say"
    against = all(s["kind"]["median"] <= 0 or s["kind"]["won"] <= 0.5 for s in full.values())
    pays = (pooled["harsh"]["median"] > 0 and pooled["harsh"]["won"] > 0.5
            and all(s["harsh"]["median"] > 0 for s in full.values())
            and sum(m > 0 for m in houses.values()) >= 6 and houses.get(HOME, 0.0) > 0)
    if len(full) < 2:
        lean = "it pays" if pays else "it does not pay" if against else "neither way"
        return f"a first reading on one market day of resets, leaning: {lean}"
    return "it pays" if pays else "it does not pay" if against else "undecided"


def study(E: pd.DataFrame) -> dict:
    out: dict = {}
    full = followed(E, HOURS)
    thin = full[full["speed"] < THIN] if len(full) else full
    by_day = {d: summary(g) for d, g in thin.groupby("day")}
    counted = [d for d, s in by_day.items() if s.get("resets", 0) >= MIN_RESETS]
    pooled = summary(thin[thin["day"].isin(counted)]) if counted else {"resets": 0}
    houses = {int(h): round(float(g[f"harsh_{HOURS}"].median()), 4) for h, g in thin[thin["day"].isin(counted)].groupby("house")}
    out["thin_goods_24h"] = {
        "pooled": pooled, "by_day": by_day,
        "by_house": {str(h): {"resets": int(len(g)), "kind_median": round(float(g[f"kind_{HOURS}"].median()), 4),
                              "harsh_median": round(float(g[f"harsh_{HOURS}"].median()), 4),
                              "kind_won": round(float((g[f"kind_{HOURS}"] > 0).mean()), 3),
                              "harsh_won": round(float((g[f"harsh_{HOURS}"] > 0).mean()), 3)}
                     for h, g in thin[thin["day"].isin(counted)].groupby("house")},
        "verdict": verdict(by_day, pooled, houses), "beside_the_bar": beside_the_bar(thin)}
    # F2b: thin goods bought above the merchant's floor, the resetter following the market down; read on the days
    # after the one that shaped it
    above = thin[~thin["floor"]] if len(thin) else thin
    days_down = {d: summary(g, HOURS, DOWN) for d, g in above.groupby("day")}
    later = {d: s for d, s in days_down.items() if d > SHAPED_ON}
    counted = [d for d, s in later.items() if s.get("resets", 0) >= MIN_RESETS]
    held = above[above["day"].isin(counted)] if len(above) else above
    pooled_down = summary(held, HOURS, DOWN) if counted else {"resets": 0}
    houses_down = {int(h): round(float(g[f"harsh{DOWN}_{HOURS}"].median()), 4) for h, g in held.groupby("house")} if counted else {}
    out["following_the_market_down_24h"] = {
        "thin_goods_above_the_merchant_floor": {
            "held_out": pooled_down, "by_day": days_down, "harsh_median_by_house_held_out": {str(h): v for h, v in houses_down.items()},
            "verdict": verdict(later, pooled_down, houses_down) if later else
            "no market day after the one that shaped the test has its 24 hours yet"},
        "left_out_as_merchant_floor_sweeps": {"thin goods": int(thin["floor"].sum()) if len(thin) else 0,
                                              "all resets followed": int(full["floor"].sum()) if len(full) else 0},
        "by_speed_above_the_floor": {label: summary(full[(full["speed"] >= lo) & (full["speed"] < hi) & ~full["floor"]], HOURS, DOWN)
                                     for label, lo, hi in SPEEDS} if len(full) else {}}
    out["by_speed_24h"] = {label: summary(full[(full["speed"] >= lo) & (full["speed"] < hi)]) for label, lo, hi in SPEEDS}
    out["by_speed_24h"]["speed not known"] = summary(full[full["speed"].isna()])
    for name, part in (("by_book_24h", full), ("thin_goods_by_book_24h", thin)):
        out[name] = {label: summary(part[(part["listings_before"] >= lo) & (part["listings_before"] < hi)]) for label, lo, hi in BOOKS}
    short = followed(E, SHORT)
    out["six_hours_by_day"] = {d: {"thin goods": summary(g[g["speed"] < THIN], SHORT), "all resets": summary(g, SHORT)}
                               for d, g in short.groupby("day")}
    return out


# ---------------------------------------------------------------------------------------------- the check on the cost
def cost_check(raw_dir: str) -> dict:
    """Where the true cost can be read: resets seen between the two raw snapshots kept each market day. The cost of
    the listings the count took as bought, against the two bounds made from the first snapshot's hourly columns."""
    from wowgold import snapshot
    from wowgold.analytics import reset_events
    from wowgold.collect import counts_newest_first
    from wowgold.store import hourly_rows

    rows, pairs = [], 0
    for first in sorted(glob.glob(os.path.join(raw_dir, "raw[0-9]*_*.csv.gz"))):
        m = re.search(r"raw(\d+)_(\d{4}-\d{2}-\d{2})\.csv\.gz$", os.path.basename(first))
        second = os.path.join(raw_dir, f"rawb{m.group(1)}_{m.group(2)}.csv.gz") if m else ""
        if not m or not os.path.exists(second):
            continue
        a, b = pd.read_csv(first), pd.read_csv(second)
        if "ts" not in a or "ts" not in b or a.empty or b.empty:
            continue                # Nov 28's first snapshot carries no time, and its second is 13 hours later
        ta, tb = pd.Timestamp(a["ts"].iloc[0]), pd.Timestamp(b["ts"].iloc[0])
        gap = (tb - ta).total_seconds() / 3600.0
        if not 0 < gap <= 1.5:
            continue
        pairs += 1
        detail: list = []
        sales = snapshot.diff_snapshots(a, b, gap, detail=detail, newest_first=counts_newest_first(tb.to_pydatetime())).per_item
        before = snapshot.aggregate(a)
        hourly = pd.concat([hourly_rows(before, None, ta, None), hourly_rows(snapshot.aggregate(b), sales, tb, gap)], ignore_index=True)
        hourly["ts"] = pd.to_datetime(hourly["ts"], utc=True)
        paid: dict[int, float] = defaultdict(float)
        for item, qty, unit, _tl, _how in detail:
            paid[int(item)] += float(qty) * float(unit)
        for r in reset_events(hourly).itertuples(index=False):
            book = {c: float(before.at[r.item, c]) for c in BOOK}
            low, high = cost_bounds(book, float(r.bought), float(r.relist))
            true = paid.get(int(r.item), 0.0)
            if true > 0 and low > 0:
                rows.append({"day": m.group(2), "low": low, "high": high, "true": true})
    if not rows:
        return {"pairs": pairs, "resets": 0}
    c = pd.DataFrame(rows)
    width = c["high"] - c["low"]
    where = ((c["true"] - c["low"]) / width.where(width > 0)).dropna()
    return {"pairs": pairs, "resets": int(len(c)), "by_day": {d: int(n) for d, n in c.groupby("day").size().items()},
            "inside_the_bounds": int(((c["true"] >= c["low"] - 1) & (c["true"] <= c["high"] + 1)).sum()),
            "high_over_low_median": round(float((c["high"] / c["low"]).median()), 3),
            "true_over_low_median": round(float((c["true"] / c["low"]).median()), 3),
            "true_over_high_median": round(float((c["true"] / c["high"]).median()), 3),
            "where_between_the_bounds_median": None if where.empty else round(float(where.median()), 3),
            "bounds_that_differ": int(len(where))}


# ---------------------------------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--archives", required=True, help="directory of h<house>_<day>.csv.gz files (outside the repo)")
    ap.add_argument("--data", default=os.environ.get("WOWGOLD_DATA", "datastore"), help="a copy of the data branch")
    ap.add_argument("--raw", help="directory of raw<house>_<day>.csv.gz and rawb<house>_<day>.csv.gz pairs (outside the repo)")
    ap.add_argument("--out", help="write the full result here as JSON")
    a = ap.parse_args()
    from wowgold.store import Store

    store = Store(Path(a.data), Path(os.environ.get("WOWGOLD_CACHE", "/tmp/wowgold-study-cache")))
    sell = {int(i): float((m or {}).get("sell") or 0) for i, m in store.load_items_meta().items()}
    by_house: dict[int, list[str]] = defaultdict(list)
    days = set()
    for p in sorted(glob.glob(os.path.join(a.archives, "h*_*.csv.gz"))):
        m = re.search(r"h(\d+)_(\d{4}-\d{2}-\d{2})\.csv\.gz$", os.path.basename(p))
        if m:
            by_house[int(m.group(1))].append(p)
            days.add(m.group(2))
    if not by_house:
        raise SystemExit(f"no archives in {a.archives}")
    events, seen = [], {}
    for house, paths in sorted(by_house.items()):
        ev, seen[str(house)] = house_events(load_house(paths), house, sell)
        events += ev
    E = pd.DataFrame(events)
    res = {"data": {"houses": sorted(by_house), "archive_days": sorted(days), "by_house": seen,
                    "resets_with_a_book": int(len(E)),
                    "followed_24h": int(len(followed(E, HOURS))), "followed_6h": int(len(followed(E, SHORT))),
                    "speed_known": int(E["speed"].notna().sum()) if len(E) else 0}}
    res.update(study(E))
    if a.raw:
        res["cost_check"] = cost_check(a.raw)
    text = json.dumps(res, indent=1, default=str)
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
