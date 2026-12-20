#!/usr/bin/env python3
"""A read of house 114's hourly rows two days after the Dec 17 hotfix (write-up: 2026-12-19-market-read.md).

Four questions, each answered from the tracked hourly rows on the data branch (derived numbers only):
  hotfix   how far each kind of good moved after the hotfix hour, six hours at a time, with the units listed and
           the hourly sales count beside it: is the fall over?
  kit      the raid kit's core lines by market day, and the kit's cost by Phoenix weekday and time of day against
           its own 7-day centred median (before the hotfix only: the break would read as a weekday)
  resets   how many goods' lowest listing tripled within 16 hours of a 10-hour base, per evening: is an evening of
           jumps an event or an ordinary night?
  wands    what the Classic disenchant table says a crafted wand is worth against its lowest listing (the table is
           NOT confirmed for weapons on Forever: this only sizes the in-game test)

Usage:  PYTHONPATH=src python research/studies/market_read.py --data /tmp/ds [--house 114] [--out mr.json]
`--data` is a copy of the data branch. Nothing raw is written.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

HOTFIX = pd.Timestamp("2026-12-18T01:00Z")     # the post is 01:04 UTC; the 01:32 snapshot is the first after it
KIT = {"Major Mana Potion": 8, "Greater Mageblood Elixir": 4, "Superior Mana Potion": 6, "Dark Rune": 6,
       "Sage's Tea": 4, "Lesser Mana Oil": 2}
KINDS = {"herbs": ("Herb",), "potions and elixirs": ("Potions", "Elixirs"), "flasks": ("Flasks",),
         "leather": ("Leather",), "cloth": ("Cloth",), "enchanting": ("Enchanting",),
         "metal and stone": ("Metal & Stone",)}
# Classic's table for a green WEAPON: (highest item level, essence, chance, count, dust, chance, count)
WEAPON_GREEN = [(15, 10938, .80, 1.5, 10940, .20, 1.5), (20, 10939, .75, 1.5, 10940, .20, 2.5),
                (25, 10998, .75, 1.5, 10940, .15, 5.0), (30, 11082, .75, 1.5, 11083, .20, 1.5),
                (35, 11134, .75, 1.5, 11083, .20, 3.5), (40, 11135, .75, 1.5, 11137, .20, 1.5),
                (45, 11174, .75, 1.5, 11137, .20, 3.5), (50, 11175, .75, 1.5, 11176, .20, 1.5),
                (55, 16202, .75, 1.5, 11176, .20, 3.5), (60, 16203, .75, 1.5, 16204, .20, 1.5)]
WANDS = ("Lesser Magic Wand", "Greater Magic Wand", "Lesser Mystic Wand", "Twisted Nether Wand", "Dreambough Wand",
         "Lesser Eternal Wand")


def load(data: Path, house: int) -> tuple[pd.DataFrame, dict[int, dict]]:
    files = sorted((data / "hourly" / str(house)).glob("*/*.csv*"))
    h = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    h["ts"] = pd.to_datetime(h["ts"].str.replace("Z", "+00:00"), utc=True)
    meta: dict[int, dict] = {}
    with open(data / "static" / "items.jsonl", encoding="utf-8") as fh:
        for line in fh:
            j = json.loads(line)
            meta[int(j["id"])] = {**meta.get(int(j["id"]), {}), **{k: v for k, v in j.items() if v is not None}}
    return h, meta


def liquid(h: pd.DataFrame, floor_gold: float = 50.0) -> set[int]:
    """Goods whose counted sales over the last three days are worth at least `floor_gold` a day."""
    x = h[(h["ts"] >= h["ts"].max() - pd.Timedelta(days=3)) & (h["gap_h"] > 0)]
    s = x.groupby("item").agg(sold=("sold_lo", "sum"), hours=("gap_h", "sum"), px=("min", "median"))
    return set(s.index[(s["sold"] / s["hours"] * 24 * s["px"] / 1e4) >= floor_gold])


def hotfix(h: pd.DataFrame, meta: dict[int, dict]) -> dict:
    liq, out = liquid(h), {}
    for kind, subs in KINDS.items():
        ids = [i for i in liq if (meta.get(i) or {}).get("subclass") in subs]
        x = h[h["item"].isin(ids) & (h["ts"] >= HOTFIX - pd.Timedelta(hours=48))]
        base = x[x["ts"] < HOTFIX].groupby("item").agg(px=("min", "median"), qty=("qty", "median"))
        x = x.assign(rel=x["min"] / x["item"].map(base["px"]), relq=x["qty"] / x["item"].map(base["qty"]),
                     bin=x["ts"].dt.floor("6h"))
        full = x.groupby("bin")["ts"].nunique() >= 5            # a six-hour bin with at least five snapshots
        g = x.groupby("bin").agg(price=("rel", "median"), listed=("relq", "median"))
        out[kind] = {"goods": len(ids),
                     "bins": {str(b)[:13]: [round(r.price, 3), round(r.listed, 2)] for b, r in g[full].iterrows()}}
    return out


def kit(h: pd.DataFrame, meta: dict[int, dict]) -> dict:
    ids = {}
    for i, m in meta.items():
        if m.get("name") in KIT and i in set(h["item"]):
            ids[i] = m["name"]
    x = h[h["item"].isin(ids)].assign(hr=h["ts"].dt.floor("h"))
    p = x.pivot_table(index="hr", columns="item", values="min")
    cost = sum(p[i] * KIT[n] for i, n in ids.items()).dropna() / 1e4
    day = (cost.index - pd.Timedelta(hours=10)).date
    by_day = cost.groupby(day).median().round(2)
    lines = {ids[i]: (p[i].groupby((p.index - pd.Timedelta(hours=10)).date).median() / 1e4).round(2).to_dict()
             for i in ids}
    before = cost[cost.index < HOTFIX]
    rel = before / before.rolling("7D", center=True).median() - 1
    loc = rel.index.tz_convert("America/Phoenix")
    d = pd.DataFrame({"rel": rel.values, "weekday": loc.day_name(), "hour": loc.hour})
    d["block"] = pd.cut(d["hour"], [-1, 5, 11, 17, 23], labels=["0-6", "6-12", "12-18", "18-24"])
    return {"core_by_day": {str(k): float(v) for k, v in by_day.items()},
            "lines_by_day": {n: {str(k): float(v) for k, v in s.items()} for n, s in lines.items()},
            "weekday": d.groupby("weekday")["rel"].agg(["median", "count"]).round(3).to_dict("index"),
            "block": d.groupby("block", observed=True)["rel"].agg(["median", "count"]).round(3).to_dict("index")}


def resets(h: pd.DataFrame) -> dict:
    out = {}
    last = h["ts"].max()
    for day in pd.date_range("2026-12-10", "2026-12-18", tz="UTC"):
        t0 = day + pd.Timedelta(hours=6)
        if t0 + pd.Timedelta(hours=25) > last:
            continue
        base = h[(h["ts"] >= t0) & (h["ts"] < t0 + pd.Timedelta(hours=10))].groupby("item").agg(
            px=("min", "median"), qty=("qty", "median"))
        w = h[(h["ts"] >= t0 + pd.Timedelta(hours=10)) & (h["ts"] < t0 + pd.Timedelta(hours=26))]
        peak = w.groupby("item")["min"].max()
        late = w[w["ts"] >= t0 + pd.Timedelta(hours=20)].groupby("item")["min"].median()
        d = base.join(peak.rename("peak")).join(late.rename("late")).dropna()
        d = d[d["qty"] >= 20]
        out[str(day.date())] = {"goods": len(d), "peak_3x": int((d["peak"] / d["px"] >= 3).sum()),
                                "still_2x_10h_later": int((d["late"] / d["px"] >= 2).sum())}
    return out


def wands(data: Path, house: int, h: pd.DataFrame, meta: dict[int, dict]) -> dict:
    """Crafted wands are outside the hourly list: their price is the last three full daily rows."""
    files = sorted((data / "daily" / str(house)).glob("*.csv*"))[-1:]
    d = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    d = d[pd.to_numeric(d["hours_covered"], errors="coerce").fillna(0) >= 12]
    days = sorted(d["day"].unique())[-3:]
    d = d[d["day"].isin(days)]
    mats = h[h["ts"] >= h["ts"].max() - pd.Timedelta(hours=24)].groupby("item")["min"].median()
    by_name = {m.get("name"): i for i, m in meta.items()}
    out = {}
    for name in WANDS:
        i = by_name.get(name)
        rows = d[d["item"] == i]
        if i is None or rows.empty:
            continue
        il = int(meta[i].get("level") or 0)
        row = next((r for r in WEAPON_GREEN if il <= r[0]), None)
        if row is None or row[1] not in mats.index or row[4] not in mats.index:
            continue
        de = (mats[row[1]] * row[2] * row[3] + mats[row[4]] * row[5] * row[6]) * 0.95
        out[name] = {"item_level": il, "lowest": round(float(rows["min_med"].median())),
                     "listed": round(float(rows["qty_avg"].median())),
                     "sold_a_day": round(float(rows["sold_lo"].sum() / rows["hours_covered"].sum() * 24), 1),
                     "classic_table_value": round(float(de))}
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", required=True)
    ap.add_argument("--house", type=int, default=114)
    ap.add_argument("--out")
    a = ap.parse_args()
    h, meta = load(Path(a.data), a.house)
    res = {"through": str(h["ts"].max()), "hotfix": hotfix(h, meta), "kit": kit(h, meta), "resets": resets(h),
           "wands": wands(Path(a.data), a.house, h, meta)}
    text = json.dumps(res, indent=1, default=str)
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
