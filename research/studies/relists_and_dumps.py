"""What happens after a buyout-and-relist, and after a dump, on every collected house.

Reads the per-day archives of every item's hourly rows (release archive-YYYY-MM, assets h<house>_<day>.csv.gz; kept
30 days) from a directory and prints a JSON summary. Nothing raw is written anywhere: counts and medians only.

    python research/studies/relists_and_dumps.py --dir /path/to/archives [--names static/items.jsonl] > out.json

Definitions
- A relist is production's own (analytics.reset_events): the lowest listing at least doubles in an hour in which at
  least a quarter of what was listed sold, and the book afterwards is mostly new listings at one price level.
- "Sold high": units the hourly estimate counts as sold in an hour that began and ended with the lowest listing at
  1.5x the old level or more, i.e. what a seller sitting at the relist price could have sold.
- A jump is the looser, price-only event: the lowest listing is 1.8x or more the median low of the three hours before,
  on an item that was liquid then (5+ listings, 20+ units). It catches a bottom layer bought over two hours, which the
  relist definition misses (Small Eggs on 114, twice on Nov 28-29).
- The demand curve: for liquid items (20+ units sold in a usual hour), units sold in an hour as a share of the
  item's usual hourly sales, by how far the lowest listing stood above the item's usual low through that hour.
- A dump is an hour in which the lowest listing falls 20% or more below the hour before, on an item that was liquid
  (5+ listings, 20+ units) and at its usual level (within 25% of its median low over the previous hours), and the
  cheap layer is thin (units within 5% of the new low are at most 5% of what is listed).
- Three ways to post after a jump (posts_after_jump): at the jumped lowest listing, at 1.3x the level before, or
  not at all until six hours later, per unit, with what the estimate lets a post have sold at least and at most.
Sales are estimates (snapshot.py), and in the first hours that measured it 7% to 17% of them were certain.
Write-up of the first run (seven houses, market day 2026-11-28): 2026-11-29-relists-and-dumps.md, beside this file.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "src"))
from wowgold.analytics import reset_events  # noqa: E402

HIGH = 1.5          # "still elevated": lowest listing at 1.5x the old level or more
FOLLOW = 6          # hours followed after an event


def load(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, compression="gzip", on_bad_lines="skip")
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    for c in ("n", "qty", "min", "mkt", "p50", "d5", "d10", "d25", "sold_lo", "sold_hi", "new_qty", "gap_h"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df.sort_values(["item", "ts"]).reset_index(drop=True)


def relists(df: pd.DataFrame) -> pd.DataFrame:
    ev = reset_events(df)
    if ev.empty:
        return ev
    last = df["ts"].max()
    groups = {i: g for i, g in df[df["item"].isin(ev["item"].unique())].groupby("item")}
    rows = []
    for r in ev.itertuples(index=False):
        g = groups[r.item]
        before_rows = g[g["ts"] < r.ts - pd.Timedelta(minutes=30)]
        usual = float(before_rows["sold_lo"][before_rows["gap_h"].between(0.5, 1.5)].median()) if len(before_rows) else np.nan
        after = g[g["ts"] > r.ts].head(FOLLOW)
        prev_min = r.relist
        sold_high, hours_high, first_hour_sold, still = 0.0, 0, np.nan, True
        for k, a in enumerate(after.itertuples(index=False), start=1):
            high = prev_min >= HIGH * r.before and a.min >= HIGH * r.before
            if k == 1:
                first_hour_sold = float(a.sold_lo) if high else 0.0 if a.min < HIGH * r.before else float(a.sold_lo)
            if still and high:
                sold_high += max(0.0, float(a.sold_lo))
                hours_high += 1
            else:
                still = False
            prev_min = a.min
        dt = (after["ts"] - r.ts).dt.total_seconds() / 3600
        back20 = dt[after["min"] <= 1.2 * r.before]
        rows.append({"item": int(r.item), "ts": r.ts, "before": float(r.before), "relist": float(r.relist),
                     "jump": float(r.relist / r.before), "bought": float(r.bought), "listed_before": float(r.listed_before),
                     "listed_after": float(r.listed), "usual_hourly_sold": usual,
                     "followed_h": float((last - r.ts).total_seconds() / 3600),
                     "first_hour_sold_high": first_hour_sold, "sold_high": sold_high, "hours_high": hours_high,
                     "hours_to_within20": float(back20.iloc[0]) if len(back20) else np.nan,
                     "min_1h": float(after["min"].iloc[0]) if len(after) else np.nan,
                     "min_3h": float(after["min"].iloc[2]) if len(after) >= 3 else np.nan})
    return pd.DataFrame(rows)


def dumps(df: pd.DataFrame) -> pd.DataFrame:
    by = df.groupby("item")
    p_min, p_n, p_qty = by["min"].shift(1), by["n"].shift(1), by["qty"].shift(1)
    # the usual low: the median of the lows of up to six earlier hours (at least three), not counting this hour
    usual = by["min"].transform(lambda s: s.shift(1).rolling(6, min_periods=3).median())
    n1, n3 = by["min"].shift(-1), by["min"].shift(-3)
    s1 = by["sold_lo"].shift(-1)
    hit = ((df["min"] <= 0.8 * p_min) & (p_n >= 5) & (p_qty >= 20) & df["gap_h"].between(0.5, 1.5)
           & (p_min >= 0.8 * usual) & (p_min <= 1.25 * usual) & (df["d5"] <= 0.05 * df["qty"]) & (df["min"] > 0))
    d = df[hit].assign(prior=p_min[hit], usual=usual[hit], min_1h=n1[hit], min_3h=n3[hit], sold_1h=s1[hit])
    d = d.assign(discount=1 - d["min"] / d["prior"], back_1h=d["min_1h"] >= 0.95 * d["prior"],
                 back_3h=d["min_3h"] >= 0.95 * d["prior"],
                 # per unit, bought at the dump and sold at the old low after the 5% cut
                 margin=d["prior"] * 0.95 - d["min"], units=d["d5"])
    return d[["item", "ts", "prior", "min", "discount", "units", "qty", "min_1h", "min_3h", "sold_1h", "back_1h", "back_3h", "margin"]]


def jumps(df: pd.DataFrame) -> pd.DataFrame:
    """Price-only jumps, with what sold in the hours after while the lowest listing stayed 1.5x the old level or more."""
    by = df.groupby("item")
    base = by["min"].transform(lambda s: s.shift(1).rolling(3, min_periods=3).median())
    p_n, p_qty, p_min = by["n"].shift(1), by["qty"].shift(1), by["min"].shift(1)
    usual = by["sold_lo"].transform(lambda s: s.shift(1).rolling(6, min_periods=3).median())
    hit = (df["min"] >= 1.8 * base) & (p_min < 1.5 * base) & (p_n >= 5) & (p_qty >= 20) & (base > 0)
    idx = np.flatnonzero(hit.to_numpy())
    item, mn, sold, ts = df["item"].to_numpy(), df["min"].to_numpy(float), df["sold_lo"].to_numpy(float), df["ts"].to_numpy()
    rows = []
    for i in idx:
        b = float(base.iloc[i])
        sold_high, hours_high, first, back20, prev = 0.0, 0, np.nan, np.nan, mn[i]
        still = True
        for k in range(1, FOLLOW + 1):
            j = i + k
            if j >= len(df) or item[j] != item[i]:
                break
            high = prev >= HIGH * b and mn[j] >= HIGH * b
            if k == 1:
                first = max(0.0, sold[j]) if high else 0.0
            if still and high:
                sold_high += max(0.0, sold[j])
                hours_high += 1
            else:
                still = False
            if np.isnan(back20) and mn[j] <= 1.2 * b:
                back20 = float(k)
            prev = mn[j]
        left = 0
        while i + left + 1 < len(df) and item[i + left + 1] == item[i]:
            left += 1
        rows.append({"item": int(item[i]), "ts": pd.Timestamp(ts[i]), "before": b, "jumped_to": float(mn[i]), "jump": float(mn[i] / b),
                     "sold_in_jump_hour": float(sold[i]), "usual_hourly_sold": float(usual.iloc[i]) if pd.notna(usual.iloc[i]) else np.nan,
                     "followed_h": float(left), "first_hour_sold_high": first, "sold_high": sold_high, "hours_high": hours_high,
                     "hours_to_within20": back20,
                     "min_1h": float(mn[i + 1]) if left >= 1 else np.nan, "min_3h": float(mn[i + 3]) if left >= 3 else np.nan})
    return pd.DataFrame(rows)


def jump_stats(r: pd.DataFrame) -> dict:
    if r.empty:
        return {"events": 0}
    f1, f3, f6 = r[r["followed_h"] >= 1], r[r["followed_h"] >= 3], r[r["followed_h"] >= 6]
    return {"events": int(len(r)), "items": int(r["item"].nunique()), "jump_median": med(r["jump"]),
            "followed_1h": int(len(f1)), "followed_3h": int(len(f3)), "followed_6h": int(len(f6)),
            "first_hour_still_high": share(f1["min_1h"] >= HIGH * f1["before"]),
            "first_hour_none_sold_high": share(f1["first_hour_sold_high"] <= 0),
            "first_hour_sold_high_vs_usual_median": med((f1["first_hour_sold_high"] / f1["usual_hourly_sold"]).replace([np.inf, -np.inf], np.nan)),
            "sold_high_3h_vs_usual_hour_median": med((f3["sold_high"] / f3["usual_hourly_sold"]).replace([np.inf, -np.inf], np.nan)),
            "hours_high_median": med(f3["hours_high"]),
            "back_within20_in_3h": share(f3["hours_to_within20"] <= 3), "back_within20_in_6h": share(f6["hours_to_within20"] <= 6),
            "price_1h_vs_before_median": med(f1["min_1h"] / f1["before"]), "price_3h_vs_before_median": med(f3["min_3h"] / f3["before"])}


NEAR = 1.3          # the "near" post: 1.3x the level before the jump
CUT = 0.95          # what a sale pays after the house's 5%


def posts_after_jump(df: pd.DataFrame, hours: int = FOLLOW, lots: tuple = (0.5, 1.0, 2.0)) -> pd.DataFrame:
    """A seller who is at the house in the hour a liquid item's lowest listing jumps, with a lot to sell and one
    chance to post. Three choices, per unit and in units of the level before the jump, `hours` hours later:
      match: post at the jumped lowest listing (first in line there: equal prices sell newest first)
      near:  post at NEAR x the level before the jump
      wait:  post nothing now; valued at the lowest listing `hours` later
    A post sells what the hourly estimate counts as sold in each later hour in which no listing stood below it at
    the hour's start and at its end (anything cheaper sells first). What is left after `hours` is valued at the
    lowest listing then. Everything pays the cut. Low for "near": a cheaper post would have drawn more buyers than
    the hour's estimate saw at the higher price. Lot sizes are in usual hours of the item's sales.
    The estimate counts units gone from the book the hour started with, so in an hour that only STARTED with no
    listing below the post, what it counts was still listed at the post's price or above: `*_most` adds those
    hours and is the most the post can have sold (the estimate also counts cancelled listings as sold)."""
    by = df.groupby("item")
    base = by["min"].transform(lambda s: s.shift(1).rolling(3, min_periods=3).median())
    p_n, p_qty, p_min = by["n"].shift(1), by["qty"].shift(1), by["min"].shift(1)
    usual = by["sold_lo"].transform(lambda s: s.shift(1).rolling(6, min_periods=3).median())
    hit = (df["min"] >= 1.8 * base) & (p_min < 1.5 * base) & (p_n >= 5) & (p_qty >= 20) & (base > 0) & (usual >= 20)
    item, mn, sold = df["item"].to_numpy(), df["min"].to_numpy(float), df["sold_lo"].to_numpy(float)
    b_, u_ = base.to_numpy(float), usual.to_numpy(float)
    day_ = by["min"].transform("median").to_numpy(float)      # the item's median lowest listing over the whole day
    rows = []
    for i in np.flatnonzero(hit.to_numpy()):
        j_end = i + hours
        if j_end >= len(df) or item[j_end] != item[i]:
            continue                                    # not followed for the full window
        lows = mn[i:j_end + 1]
        if np.isnan(lows).any():
            continue                                    # sold out at some point: no lowest listing to compare with
        b, top, end = b_[i], mn[i], mn[j_end]
        stood = np.minimum(lows[:-1], lows[1:])         # the lowest listing over each later hour (its two ends)
        got = np.clip(sold[i + 1:j_end + 1], 0, None)
        can_match = float(got[stood >= top].sum())
        can_near = float(got[stood >= NEAR * b].sum())
        row = {"item": int(item[i]), "jump": top / b, "end": end / b, "wait": end * CUT / b,
               "before_vs_day": b / day_[i] if day_[i] > 0 else np.nan, "end_vs_day": end / day_[i] if day_[i] > 0 else np.nan,
               "sold_at_match": can_match / u_[i], "sold_at_near": can_near / u_[i],
               "sold_at_match_most": float(got[lows[:-1] >= top].sum()) / u_[i],
               "sold_at_near_most": float(got[lows[:-1] >= NEAR * b].sum()) / u_[i],
               "first_hour_most": float(got[0]) / u_[i]}
        for lot in lots:
            units = lot * u_[i]
            m, n = min(units, can_match) / units, min(units, can_near) / units
            row[f"match_{lot}"] = (m * top + (1 - m) * end) * CUT / b
            row[f"near_{lot}"] = (n * NEAR * b + (1 - n) * end) * CUT / b
            row[f"match_all_{lot}"], row[f"near_all_{lot}"] = m >= 1, n >= 1
        rows.append(row)
    return pd.DataFrame(rows)


def post_stats(p: pd.DataFrame, lots: tuple = (0.5, 1.0, 2.0)) -> dict:
    if p.empty:
        return {"events": 0}
    out = {"events": int(len(p)), "items": int(p["item"].nunique()), "jump_median": med(p["jump"]),
           "lowest_at_end_vs_before_median": med(p["end"]), "lowest_at_end_vs_before_mean": round(float(p["end"].mean()), 3),
           "wait_mean": round(float(p["wait"].mean()), 3), "wait_median": med(p["wait"]),
           "before_vs_days_median_low_median": med(p["before_vs_day"]), "end_vs_days_median_low_median": med(p["end_vs_day"]),
           "sold_at_match_vs_usual_hour_median": med(p["sold_at_match"]), "none_sold_at_match": share(p["sold_at_match"] <= 0),
           "sold_at_near_vs_usual_hour_median": med(p["sold_at_near"]), "none_sold_at_near": share(p["sold_at_near"] <= 0),
           "none_sold_at_match_at_most": share(p["sold_at_match_most"] <= 0),
           "sold_at_match_most_vs_usual_hour_median": med(p["sold_at_match_most"]),
           "under_a_tenth_of_a_usual_hour_at_match_at_most": share(p["sold_at_match_most"] < 0.1),
           "under_half_a_usual_hour_at_match_at_most": share(p["sold_at_match_most"] < 0.5),
           "none_sold_first_hour_at_most": share(p["first_hour_most"] <= 0),
           "none_sold_at_near_at_most": share(p["sold_at_near_most"] <= 0),
           "sold_at_near_most_vs_usual_hour_median": med(p["sold_at_near_most"]), "lots": {}}
    for lot in lots:
        d = p[f"match_{lot}"] - p[f"near_{lot}"]
        out["lots"][str(lot)] = {
            "match_mean": round(float(p[f"match_{lot}"].mean()), 3), "match_median": med(p[f"match_{lot}"]),
            "near_mean": round(float(p[f"near_{lot}"].mean()), 3), "near_median": med(p[f"near_{lot}"]),
            "match_sold_all": share(p[f"match_all_{lot}"]), "near_sold_all": share(p[f"near_all_{lot}"]),
            "match_minus_near_mean": round(float(d.mean()), 3),
            "match_minus_near_se": round(float(d.std(ddof=1) / np.sqrt(len(d))), 3) if len(d) > 1 else None,
            "match_better": share(d > 0.02), "near_better": share(d < -0.02)}
    return out


PREMIUMS = ((0.0, 0.9), (0.9, 1.1), (1.1, 1.3), (1.3, 1.5), (1.5, 2.0), (2.0, 3.0), (3.0, 1e9))


def demand_curve(df: pd.DataFrame, min_usual: float = 20.0) -> pd.DataFrame:
    """Per liquid item-hour: where the lowest listing stood against the item's usual low (the day's median) at the
    hour's start and end, and units sold as a share of the item's usual hourly sales (the day's median)."""
    g = df[df["gap_h"].between(0.5, 1.5)].copy()
    by = df.groupby("item")
    g["p_min"] = by["min"].shift(1).reindex(g.index)
    stats = df[df["gap_h"].between(0.5, 1.5)].groupby("item").agg(usual_low=("min", "median"), usual_sold=("sold_lo", "median"),
                                                                   hours=("ts", "nunique"))
    g = g.join(stats, on="item")
    g = g[(g["hours"] >= 12) & (g["usual_sold"] >= min_usual) & (g["usual_low"] > 0) & g["p_min"].notna()]
    g["lo_ratio"] = np.minimum(g["p_min"], g["min"]) / g["usual_low"]
    g["hi_ratio"] = np.maximum(g["p_min"], g["min"]) / g["usual_low"]
    g["sold_share"] = g["sold_lo"].clip(lower=0) / g["usual_sold"]
    return g[["item", "ts", "lo_ratio", "hi_ratio", "sold_share", "sold_lo", "usual_sold"]]


def curve_stats(c: pd.DataFrame) -> list[dict]:
    out = []
    for lo, hi in PREMIUMS:
        b = c[(c["lo_ratio"] >= lo) & (c["hi_ratio"] < hi)]            # the whole hour inside the band
        out.append({"from": lo, "to": None if hi >= 1e9 else hi, "item_hours": int(len(b)), "items": int(b["item"].nunique()),
                    "sold_share_median": med(b["sold_share"]), "sold_share_mean": None if b.empty else round(float(b["sold_share"].clip(upper=10).mean()), 3),
                    "hours_with_no_sale": share(b["sold_lo"] <= 0)})
    return out


def med(s) -> float | None:
    s = pd.to_numeric(pd.Series(s), errors="coerce").dropna()
    return None if s.empty else round(float(s.median()), 3)


def share(s) -> float | None:
    s = pd.Series(s).dropna()
    return None if s.empty else round(float(s.astype(bool).mean()), 3)


def relist_stats(r: pd.DataFrame) -> dict:
    if r.empty:
        return {"events": 0}
    f1, f3, f6 = r[r["followed_h"] >= 1], r[r["followed_h"] >= 3], r[r["followed_h"] >= 6]
    return {
        "events": int(len(r)), "items": int(r["item"].nunique()),
        "jump_median": med(r["jump"]), "bought_median": med(r["bought"]),
        "followed_1h": int(len(f1)), "followed_3h": int(len(f3)), "followed_6h": int(len(f6)),
        # the hour after: did anything sell while the lowest listing was still 1.5x the old level or more
        "first_hour_none_sold_high": share(f1["first_hour_sold_high"] <= 0),
        "first_hour_sold_high_median": med(f1["first_hour_sold_high"]),
        "first_hour_still_high": share(f1["min_1h"] >= HIGH * f1["before"]),
        "sold_high_vs_bought_median": med((f3["sold_high"] / f3["bought"]).replace([np.inf, -np.inf], np.nan)),
        "sold_high_median_3h": med(f3["sold_high"]),
        "hours_high_median": med(f3["hours_high"]),
        "back_within20_in_3h": share(f3["hours_to_within20"] <= 3), "back_within20_in_6h": share(f6["hours_to_within20"] <= 6),
        "price_1h_vs_before_median": med(f1["min_1h"] / f1["before"]), "price_3h_vs_before_median": med(f3["min_3h"] / f3["before"]),
    }


def dump_stats(d: pd.DataFrame) -> dict:
    if d.empty:
        return {"events": 0}
    k1, k3 = d[d["min_1h"].notna()], d[d["min_3h"].notna()]
    return {"events": int(len(d)), "items": int(d["item"].nunique()), "discount_median": med(d["discount"]),
            "units_median": med(d["units"]), "known_1h": int(len(k1)), "known_3h": int(len(k3)),
            "back_within5_1h": share(k1["back_1h"]), "back_within5_3h": share(k3["back_3h"]),
            "price_1h_vs_prior_median": med(k1["min_1h"] / k1["prior"]), "price_3h_vs_prior_median": med(k3["min_3h"] / k3["prior"]),
            # an hour later: is the cheap layer gone (lowest listing 5%+ above the dump), or is there an even lower one
            "cheap_layer_gone_1h": share(k1["min_1h"] >= 1.05 * k1["min"]), "lower_still_1h": share(k1["min_1h"] < k1["min"]),
            # bought at the dump (2.5% over its lowest, for the layer) and sold by matching the lowest listing 3 h later, after the cut
            "net_sold_at_low_3h_median": med(k3["min_3h"] * 0.95 / (k3["min"] * 1.025) - 1),
            "net_sold_at_low_3h_share_positive": share(k3["min_3h"] * 0.95 / (k3["min"] * 1.025) - 1 > 0),
            "margin_per_unit_median": med(d["margin"]), "value_median": med(d["margin"] * d["units"])}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--names", help="static/items.jsonl of the data branch, for the examples' names")
    ap.add_argument("--examples", default="114:6889,114:13757")
    a = ap.parse_args()
    names = {}
    if a.names and os.path.exists(a.names):
        for line in open(a.names, encoding="utf-8"):
            try:
                m = json.loads(line)
                names[int(m["id"])] = m.get("name")
            except (ValueError, KeyError, TypeError):
                pass
    out = {"houses": {}, "days": set()}
    all_r, all_d, all_j, all_c, all_p = [], [], [], [], {3: [], 6: []}
    for path in sorted(glob.glob(os.path.join(a.dir, "h*_*.csv.gz"))):
        m = re.match(r"h(\d+)_(\d{4}-\d{2}-\d{2})\.csv\.gz$", os.path.basename(path))
        if not m:
            continue
        house, day = int(m.group(1)), m.group(2)
        df = load(path)
        r, d = relists(df).assign(house=house), dumps(df).assign(house=house)
        all_r.append(r)
        all_d.append(d)
        all_j.append(jumps(df).assign(house=house))
        all_c.append(demand_curve(df).assign(house=house))
        for hours in all_p:
            all_p[hours].append(posts_after_jump(df, hours).assign(house=house))
        out["days"].add(day)
        h = out["houses"].setdefault(str(house), {"snapshots": 0, "items": 0})
        h["snapshots"] += int(df["ts"].nunique())
        h["items"] = max(h["items"], int(df["item"].nunique()))
        h.setdefault("relists", []).append(r)
        h.setdefault("dumps", []).append(d)
    for house, h in out["houses"].items():
        r, d = pd.concat(h.pop("relists")), pd.concat(h.pop("dumps"))
        h["relists"], h["dumps"] = relist_stats(r), dump_stats(d)
    R = pd.concat(all_r) if all_r else pd.DataFrame()
    D = pd.concat(all_d) if all_d else pd.DataFrame()
    J = pd.concat(all_j) if all_j else pd.DataFrame()
    C = pd.concat(all_c) if all_c else pd.DataFrame()
    out["days"] = sorted(out["days"])
    out["pooled"] = {"relists": relist_stats(R), "dumps": dump_stats(D)}
    if len(J):
        out["pooled"]["jumps"] = jump_stats(J)
        out["pooled"]["jumps_liquid_items"] = jump_stats(J[J["usual_hourly_sold"] >= 20])
        out["pooled"]["jumps_by_house"] = {str(h): jump_stats(g) for h, g in J.groupby("house")}
    for hours, parts in all_p.items():
        P = pd.concat(parts) if parts else pd.DataFrame()
        out["pooled"][f"posts_after_jump_{hours}h"] = post_stats(P)
        if len(P):      # the same, leaving out the largest jumps (a 20x sticker moves a mean on its own)
            out["pooled"][f"posts_after_jump_{hours}h_under_4x"] = post_stats(P[P["jump"] < 4])
            out["pooled"][f"posts_after_jump_{hours}h_by_house"] = {str(h): post_stats(g) for h, g in P.groupby("house")}
    if len(C):
        out["pooled"]["demand_curve"] = curve_stats(C)
        out["pooled"]["demand_curve_by_house"] = {str(h): curve_stats(g) for h, g in C.groupby("house")}
    if len(D):
        out["pooled"]["dumps_by_discount"] = {f"{int(lo * 100)}-{int(hi * 100)}%": dump_stats(D[(D["discount"] >= lo) & (D["discount"] < hi)])
                                              for lo, hi in ((0.2, 0.35), (0.35, 0.5), (0.5, 1.01))}
        worth = D[D["margin"] * D["units"] >= 5000]                       # 50s or more on the table
        out["pooled"]["dumps_worth_50s"] = dump_stats(worth)
    # relists by how liquid the item was before (units sold in a usual hour)
    if len(R):
        liquid = R[R["usual_hourly_sold"] >= 20]
        out["pooled"]["relists_liquid_items"] = relist_stats(liquid)
        out["pooled"]["relists_thin_items"] = relist_stats(R[~(R["usual_hourly_sold"] >= 20)])
    ex = []
    for pair in a.examples.split(","):
        if ":" not in pair:
            continue
        house, item = (int(x) for x in pair.split(":"))
        for r in (J[(J["house"] == house) & (J["item"] == item)].itertuples(index=False) if len(J) else []):
            ex.append({"kind": "jump", "house": house, "item": item, "name": names.get(item), "ts": r.ts.strftime("%Y-%m-%dT%H:%MZ"),
                       "before": r.before, "jumped_to": r.jumped_to, "sold_in_jump_hour": r.sold_in_jump_hour,
                       "usual_hourly_sold": None if pd.isna(r.usual_hourly_sold) else r.usual_hourly_sold,
                       "first_hour_sold_high": None if pd.isna(r.first_hour_sold_high) else r.first_hour_sold_high,
                       "sold_high": r.sold_high, "hours_high": r.hours_high,
                       "hours_to_within20": None if pd.isna(r.hours_to_within20) else r.hours_to_within20,
                       "min_1h": None if pd.isna(r.min_1h) else r.min_1h, "min_3h": None if pd.isna(r.min_3h) else r.min_3h})
        for r in R[(R["house"] == house) & (R["item"] == item)].itertuples(index=False):
            ex.append({"kind": "relist", "house": house, "item": item, "name": names.get(item), "ts": r.ts.strftime("%Y-%m-%dT%H:%MZ"),
                       "before": r.before, "relist": r.relist, "bought": r.bought, "usual_hourly_sold": r.usual_hourly_sold,
                       "first_hour_sold_high": r.first_hour_sold_high, "sold_high": r.sold_high, "hours_high": r.hours_high,
                       "hours_to_within20": None if pd.isna(r.hours_to_within20) else r.hours_to_within20,
                       "min_1h": r.min_1h, "min_3h": None if pd.isna(r.min_3h) else r.min_3h})
    out["examples"] = ex
    if len(R):
        top = R.sort_values("bought", ascending=False).head(8)
        out["largest_relists"] = [{"house": int(r.house), "item": int(r.item), "name": names.get(int(r.item)), "before": r.before,
                                   "relist": r.relist, "bought": r.bought, "first_hour_sold_high": r.first_hour_sold_high,
                                   "sold_high": r.sold_high, "hours_to_within20": None if pd.isna(r.hours_to_within20) else r.hours_to_within20}
                                  for r in top.itertuples(index=False)]
    json.dump(out, sys.stdout, indent=1, default=float)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
