#!/usr/bin/env python3
"""Reposts inside sold_lo: how much of the sales count could be sellers cancelling and posting again (AGENDA S2).

A whole listing that leaves the front of the book is counted into sold_lo: sold, or cancelled by its seller, and the
API cannot say which. A seller who cancels to post again at the going price (the newest listing at a price sells
first) leaves a mark: a new listing of the same good and quantity, at the old price or just under. The sales count
marks such twins (`snapshot.repost_twins`; `diff_snapshots`' column `repost_units`) without changing sold_lo.

The mark is evidence only if it is more common on the listings counted as sold than on listings known to be sold.
So the same mark is read on four groups of each pair (`snapshot.repost_groups`): gone_lo (whole listings counted
into sold_lo), partial (partly bought in the hour: certain sales), survivor (untouched at or under the dearest
gone_lo price of the good: the front of the book) and pulled (gone from behind the walk with long time left:
cancels). S2a reads x - y = twin share of gone_lo minus that of partial, per day and pooled, with the day-level
ranges of rule 7. S2b: the share of sold_lo units marked, per item class/subclass and price band. S2c: sold_lo -
repost_units >= sold_sure on every good, every pair.

Input: --raw, a directory (outside the repository) of raw<house>_<day>.csv.gz and rawb<house>_<day>.csv.gz from the
monthly raw-YYYY-MM releases; --data, a copy of the data branch (static/items.jsonl for the item classes); --days,
the market days to read (default: every pair found whose two snapshots are 30 to 90 minutes apart). Only house 114
has raw pairs. Output: derived counts and shares (no listing, no row), printed and as JSON with --out.

Run:  PYTHONPATH=src python research/studies/reposts.py --raw /tmp/raw --data /tmp/ds --out /tmp/s2.json
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from wowgold.research_stats import day_cluster_ci
from wowgold.snapshot import diff_snapshots, repost_groups

BANDS = [0, 10, 100, 1_000, 10_000, 10**12]
BAND_NAMES = ["<10c", "10-99c", "1-9s", "10-99s", "1g+"]
MIN_KIND_UNITS = 2_000


def item_kinds(data: Path) -> dict[int, str]:
    """item id -> "class/subclass" from the data branch's static item file (the last row of an id wins)."""
    out: dict[int, str] = {}
    p = data / "static" / "items.jsonl"
    if p.exists():
        for line in p.open(encoding="utf-8"):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("id") is not None and r.get("class"):
                out[int(r["id"])] = f"{r['class']}/{r.get('subclass') or '?'}"
    return out


def find_pairs(raw: Path, house: int, days: list[str] | None) -> list[tuple[str, Path, Path]]:
    """(day, first, second) for each market day with both raw files, in day order."""
    out = []
    for f in sorted(raw.glob(f"raw{house}_*.csv.gz")):
        m = re.match(rf"raw{house}_(\d{{4}}-\d{{2}}-\d{{2}})\.csv\.gz$", f.name)
        if not m or (days and m.group(1) not in days):
            continue
        b = raw / f"rawb{house}_{m.group(1)}.csv.gz"
        if b.exists():
            out.append((m.group(1), f, b))
    return out


def gap_hours(a: pd.DataFrame, b: pd.DataFrame) -> float | None:
    if "ts" not in a or "ts" not in b or not len(a) or not len(b):
        return None
    return (pd.Timestamp(b["ts"].iloc[0]) - pd.Timestamp(a["ts"].iloc[0])).total_seconds() / 3600.0


def read_pair(a: pd.DataFrame, b: pd.DataFrame, kinds: dict[int, str]) -> tuple[pd.DataFrame, pd.DataFrame, int]:
    """(the four groups with their twin mark, per good counts of commodities, breaches of S2c) for one pair."""
    per_listing: dict = {}
    res = diff_snapshots(a, b, 1.0, per_listing=per_listing).per_item
    goods = set(a.loc[a["kind"] == "c", "item"]) | set(b.loc[b["kind"] == "c", "item"])
    res = res[res.index.isin(goods)]
    breaches = int(((res["sold_lo"] - res["repost_units"]) < res["sold_sure"]).sum())
    g = repost_groups(a, b, per_listing)
    g["kind"] = g["item"].map(kinds).fillna("?")
    g["band"] = pd.cut(g["unit"], BANDS, labels=BAND_NAMES, right=False).astype(str)
    return g, res, breaches


def diff_stat(is_a: np.ndarray, is_b: np.ndarray, twin: np.ndarray):
    """Twin share of group a minus that of group b, as a statistic of a (draws x rows) weight matrix."""
    ta, tb = (is_a * twin).astype(float), (is_b * twin).astype(float)
    a, b = is_a.astype(float), is_b.astype(float)

    def f(W: np.ndarray) -> np.ndarray:
        with np.errstate(invalid="ignore", divide="ignore"):
            return (W @ ta) / (W @ a) - (W @ tb) / (W @ b)
    return f


def report(raw: Path, data: Path, house: int = 114, days: list[str] | None = None) -> dict:
    kinds = item_kinds(data)
    frames, per_day, skipped, breaches = [], {}, [], 0
    for day, fa, fb in find_pairs(raw, house, days):
        a, b = pd.read_csv(fa), pd.read_csv(fb)
        gap = gap_hours(a, b)
        if gap is None or not 0.5 <= gap <= 1.5:
            skipped.append({"day": day, "gap_hours": None if gap is None else round(gap, 2)})
            continue
        g, res, br = read_pair(a, b, kinds)
        breaches += br
        g["day"] = day
        frames.append(g)
        lo = g[g["group"] == "gone_lo"]
        per_day[day] = {
            "sold_lo": int(res["sold_lo"].sum()), "sold_sure": int(res["sold_sure"].sum()),
            "repost_units": int(res["repost_units"].sum()),
            "marked_share_of_sold_lo": round(float(res["repost_units"].sum() / max(res["sold_lo"].sum(), 1)), 3),
            "twin_rate": {k: (round(float(g.loc[g["group"] == k, "twin"].mean()), 3) if (g["group"] == k).any() else None)
                          for k in ("gone_lo", "partial", "survivor", "pulled")},
            "listings": {k: int((g["group"] == k).sum()) for k in ("gone_lo", "partial", "survivor", "pulled")},
            "gone_lo_units": int(lo["units"].sum()),
        }
    out: dict = {"house": house, "days": per_day, "skipped": skipped, "s2c_breaches": breaches}
    if not frames:
        return out
    G = pd.concat(frames, ignore_index=True)
    # S2a: x - y, goods and days resampled (rule 7)
    ab = G[G["group"].isin(["gone_lo", "partial"])]
    stat = diff_stat((ab["group"] == "gone_lo").to_numpy(), (ab["group"] == "partial").to_numpy(), ab["twin"].to_numpy())
    ci = day_cluster_ci(ab["item"].to_numpy(), ab["day"].to_numpy(), stat)
    out["s2a_gone_minus_partial"] = {k: ci[k] for k in ("estimate", "per_day", "item_range", "two_way_range", "t_range", "days")}
    # S2b: the share of sold_lo units marked, by kind and by price band
    lo = G[G["group"] == "gone_lo"].assign(marked=lambda d: d["units"] * d["twin"])
    by_kind = lo.groupby("kind")[["units", "marked"]].sum()
    by_kind = by_kind[by_kind["units"] >= MIN_KIND_UNITS].sort_values("units", ascending=False)
    out["s2b_by_kind"] = {k: {"sold_lo_whole_units": int(r.units), "marked_share": round(float(r.marked / r.units), 3)}
                          for k, r in by_kind.iterrows()}
    by_band = lo.groupby("band")[["units", "marked"]].sum().reindex(BAND_NAMES).dropna()
    out["s2b_by_band"] = {k: {"sold_lo_whole_units": int(r.units), "marked_share": round(float(r.marked / r.units), 3) if r.units else None}
                          for k, r in by_band.iterrows()}
    rates = G.groupby(["kind", "group"])["twin"].mean().unstack()
    out["twin_rate_by_kind"] = {k: {g: (None if pd.isna(v) else round(float(v), 3)) for g, v in rates.loc[k].items()}
                                for k in by_kind.index if k in rates.index}
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--raw", required=True, type=Path)
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--house", type=int, default=114)
    ap.add_argument("--days", nargs="*")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    rep = report(a.raw, a.data, a.house, a.days)
    text = json.dumps(rep, indent=1, default=str)
    if a.out:
        a.out.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
