#!/usr/bin/env python3
"""How does players' spending move as the server ages? (research/AGENDA.md, tests LC1 to LC4: stated Dec 1, 2026)

The owner, Dec 1, after a gold-making video he watched (Gilly, recorded Nov 27): early in a server most gold goes to
what the game itself sells (class training, riding, leveling professions); once raids open it moves to what players
sell each other (consumables, enchants, recipes, crafted gear). The video's calls, each a claim about months, not
hours: the bars and ores professions are leveled on fall once most players have leveled them; scarce inputs that
cannot be farmed in bulk (rare gems, essences, elementals, lotus) rise; raid consumables and their herbs stop falling
once the raids open on Dec 9; high-end recipes rise as the rush for mounts ends and fewer players farm the dungeons
that drop them. None of it is data: it is an outside idea, tested here on Forever's own houses only (the owner's rule
of Nov 29: no outside data).

The project already assumes something about this: config/priors.yaml `lifecycle_drift_per_week` (scarce_material
-2% a week until week 8 after launch, then +1%; profession_leveling 0; raid_consumable -4% then -1%). Nothing has
tested those numbers. These tests do.

Two stages, so the first cannot be tuned to the second:
  --freeze            (Dec 1) the baskets and each good's base price on the seven houses, written to
                      research/studies/data/lifecycle_2026-12-01.csv. Not run twice.
  --score WINDOW      M1 (market days Dec 29 to 31), M2 (Jan 28 to 30), M3 (Feb 26 to 28) for LC1, LC2 and the
                      named calls; LC4 (Dec 12 to 14 against Jan 9 to 11).
  --index             LC3, the spending index, per market day and house from Dec 1.

Prices: a good's price on a day is the daily rows' `min_med` (the median of the day's hourly lowest listings); over a
window, the median of the window's days. Only API days with `hours_covered` 12 or more count (Auctionator scan
days and the API's partial first day, Nov 27, are left out). A good counts on a house when it has a price on two or more of the window's days and a
median of 20 or more units listed (recipes: 3 or more).

Every basket is read against the house's own general price level: the control is every commodity with a price in
both windows and 20 or more units listed, and its median log change is taken off each good's log change on that
house. So "rose" means rose more than prices in general did, which takes out the gold that players pile up over time.

Run (a copy of the data branch, never the branch itself):
  WOWGOLD_DATA=/tmp/ds python research/studies/server_lifecycle.py --freeze
  WOWGOLD_DATA=/tmp/ds python research/studies/server_lifecycle.py --score M2
  WOWGOLD_DATA=/tmp/ds python research/studies/server_lifecycle.py --index
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "src"))
from wowgold.config import Paths  # noqa: E402
from wowgold.store import Store  # noqa: E402
from wowgold.universe import Universe, norm  # noqa: E402

FROZEN = HERE / "data" / "lifecycle_2026-12-01.csv"
ROUTES = HERE / "data" / "power_leveling_routes.csv"
HOUSES = [114, 111, 113, 116, 117, 120, 124]
PRIMARY = 114
BASE_DAYS = ["2026-11-28", "2026-11-29"]  # Nov 27 was the API's first, partial day
WINDOWS = {
    "M1": (BASE_DAYS, ["2026-12-29", "2026-12-30", "2026-12-31"]),
    "M2": (BASE_DAYS, ["2027-01-28", "2027-01-29", "2027-01-30"]),
    "M3": (BASE_DAYS, ["2027-02-26", "2027-02-27", "2027-02-28"]),
    "LC4": (["2026-12-12", "2026-12-13", "2026-12-14"], ["2027-01-09", "2027-01-10", "2027-01-11"]),
}
INDEX_FROM = "2026-12-01"
MIN_LISTED, MIN_LISTED_RECIPE = 20, 3
REPS = 4000

# The baskets, fixed on Dec 1 before any later price exists. Names are in-game names.
BASKETS = {
    # bars, ores and stones that Blacksmithing, Engineering and Mining are leveled on: the video says they fall
    "leveling_metal": ["Iron Bar", "Mithril Bar", "Thorium Bar", "Truesilver Bar", "Iron Ore", "Mithril Ore",
                       "Thorium Ore", "Heavy Stone", "Solid Stone", "Dense Stone"],
    # inputs that cannot be farmed in bulk and that endgame crafting needs: the video says they rise
    "scarce_endgame": ["Arcane Crystal", "Blue Sapphire", "Huge Emerald", "Star Ruby", "Azerothian Diamond",
                       "Large Opal", "Arcanite Bar", "Black Lotus", "Essence of Water", "Essence of Earth",
                       "Essence of Fire", "Essence of Air", "Elemental Earth", "Elemental Fire",
                       "Large Brilliant Shard", "Greater Eternal Essence", "Illusion Dust"],
    # raid consumables and what they are made of: the video says they stop falling once raids open
    "raid_goods": ["Dreamfoil", "Mountain Silversage", "Plaguebloom", "Golden Sansam", "Icecap", "Stonescale Eel",
                   "Oily Blackmouth", "Free Action Potion", "Major Healing Potion", "Major Mana Potion",
                   "Greater Fire Protection Potion", "Elixir of the Mongoose", "Flask of the Titans",
                   "Flask of Supreme Power"],
    # recipes that cost a lot up front and drop in dungeons or raids: the video says they rise
    "high_end_recipes": ["Recipe: Flask of the Titans", "Recipe: Flask of Supreme Power",
                         "Recipe: Flask of Distilled Wisdom", "Recipe: Transmute Undeath to Water",
                         "Recipe: Greater Arcane Elixir", "Plans: Lionheart Helm"],
}
# The video's named calls, scored one by one at M2 on house 114 (absolute prices, not against the control).
CALLS = [
    ("Thorium Bar", "down", None), ("Mithril Bar", "down", None),
    ("Arcane Crystal", "up", None), ("Blue Sapphire", "up", None), ("Huge Emerald", "up", None),
    ("Elemental Earth", "up", None), ("Dreamfoil", "up", None), ("Black Lotus", "up", None),
    ("Free Action Potion", "at_least", 2500),
    ("Recipe: Flask of the Titans", "up", None), ("Plans: Lionheart Helm", "up", None),
]


def store_meta() -> tuple[Store, dict]:
    p = Paths()
    s = Store(p.data, p.cache)
    return s, s.load_items_meta()


def name_ids(meta: dict) -> dict[str, int]:
    """In-game name -> item id. Where two ids share a name (Forever's copies of some recipes), the one the API
    lists on the primary house is kept by the caller; here the lowest id, which is the original."""
    out: dict[str, int] = {}
    for i, m in sorted(meta.items()):
        if m.get("name") and not m.get("missing"):
            out.setdefault(norm(m["name"]), int(i))
    return out


def daily(store: Store, house: int) -> pd.DataFrame:
    d = store.load_daily(house, months=6)
    d = d[(d["min_med"] > 0) & (d["day"] >= "2026-11-27")]
    hc = pd.to_numeric(d["hours_covered"], errors="coerce").fillna(0)
    return d[hc >= 12].copy()


def window_price(d: pd.DataFrame, days: list[str], min_listed: int) -> pd.Series:
    w = d[d["day"].isin(days)]
    g = w.groupby("item")
    p = g["min_med"].median()
    ok = (g["min_med"].count() >= 2) & (g["qty_avg"].median() >= min_listed)
    return p[ok]


def freeze() -> None:
    if FROZEN.exists():
        sys.exit(f"{FROZEN} exists: the base is frozen once and never recomputed")
    store, meta = store_meta()
    ids = name_ids(meta)
    p = Paths()
    uni = Universe.load(p.config / "universe.yaml")
    uni.resolve(meta)
    raid_tag = {i for i, e in uni.id_to_entry.items() if "raid_consumable" in e.tags}
    lvl = leveling_route_ids(ids)
    rows = []
    named = {}
    for basket, names in BASKETS.items():
        for n in names:
            if norm(n) not in ids:
                sys.exit(f"unknown name {n!r}")
            named[ids[norm(n)]] = basket
    for h in HOUSES:
        d = daily(store, h)
        base = window_price(d, BASE_DAYS, 1)
        qty = d[d["day"].isin(BASE_DAYS)].groupby("item")["qty_avg"].median()
        for i, basket in named.items():
            rows.append({"house": h, "item": i, "name": meta[i]["name"], "basket": basket,
                         "base": int(round(base[i])) if i in base.index else "",
                         "qty": round(float(qty[i]), 1) if i in qty.index else ""})
    with FROZEN.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["house", "item", "name", "basket", "base", "qty"])
        w.writeheader()
        w.writerows(rows)
    # the broad groups of LC3 and LC4, frozen as id lists beside the baskets
    side = FROZEN.with_suffix(".groups.json")
    side.write_text(json.dumps({"raid_consumable_tag": sorted(raid_tag), "leveling_routes": sorted(lvl),
                                "base_days": BASE_DAYS}, indent=0), encoding="utf-8")
    print(f"wrote {len(rows)} rows to {FROZEN} and the groups to {side}")


def leveling_route_ids(ids: dict[str, int]) -> set[int]:
    """Goods a leveling route buys 10 or more of, merchant goods left out (as power_leveling_goods.py)."""
    out = set()
    with ROUTES.open(newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            q = max(float(r["wowhead"] or 0), float(r["metabot"] or 0))
            if q >= 10 and not int(r["merchant_sells"]) and norm(r["good"]) in ids:
                out.add(ids[norm(r["good"])])
    return out


def rel_changes(store: Store, items_by_basket: dict[str, set[int]], w0: list[str], w1: list[str],
                frozen_base: dict[tuple[int, int], int] | None) -> pd.DataFrame:
    """One row per (house, item): log change against the house's control."""
    rows = []
    for h in HOUSES:
        d = daily(store, h)
        p0, p1 = window_price(d, w0, MIN_LISTED), window_price(d, w1, MIN_LISTED)
        ctrl = (np.log(p1) - np.log(p0)).dropna()
        level = float(ctrl.median()) if len(ctrl) else np.nan
        r0, r1 = window_price(d, w0, MIN_LISTED_RECIPE), window_price(d, w1, MIN_LISTED_RECIPE)
        for basket, items in items_by_basket.items():
            recipe = basket == "high_end_recipes"
            a, b = (r0, r1) if recipe else (p0, p1)
            for i in items:
                base = frozen_base.get((h, i)) if frozen_base else None
                x0 = base if base else (a[i] if i in a.index else None)
                if x0 is None or i not in b.index:
                    continue
                ch = float(np.log(b[i]) - np.log(x0))
                rows.append({"house": h, "item": i, "basket": basket, "change": ch, "rel": ch - level, "control": level})
    return pd.DataFrame(rows)


def boot_median(df: pd.DataFrame, col: str, rng) -> tuple[float, float, float]:
    """Median over goods of each good's mean over houses; 90% range from resampling goods."""
    per = df.groupby("item")[col].mean().to_numpy()
    if len(per) == 0:
        return (np.nan, np.nan, np.nan)
    bs = [np.median(rng.choice(per, len(per))) for _ in range(REPS)]
    return (float(np.median(per)), float(np.quantile(bs, 0.05)), float(np.quantile(bs, 0.95)))


def pct(x: float) -> float:
    return round(float(np.expm1(x)) * 100, 1)


def score(window: str) -> None:
    store, meta = store_meta()
    fr = pd.read_csv(FROZEN)
    groups = json.loads(FROZEN.with_suffix(".groups.json").read_text(encoding="utf-8"))
    w0, w1 = WINDOWS[window]
    baskets = {b: set(g["item"]) for b, g in fr.groupby("basket")}
    frozen_base = None
    if window != "LC4":
        frozen_base = {(int(r.house), int(r.item)): int(r.base) for r in fr.itertuples() if str(r.base) not in ("", "nan")}
    else:
        baskets["raid_consumable_tag"] = set(groups["raid_consumable_tag"]) - baskets["leveling_metal"]
    df = rel_changes(store, baskets, w0, w1, frozen_base)
    rng = np.random.default_rng(20261201)
    out = {"window": window, "from": w0, "to": w1, "baskets": {}}
    for b, g in df.groupby("basket"):
        m, lo, hi = boot_median(g, "rel", rng)
        out["baskets"][b] = {"goods": int(g["item"].nunique()), "against_control_pct": [pct(m), pct(lo), pct(hi)],
                             "absolute_pct": pct(boot_median(g, "change", rng)[0]),
                             "house_114_against_control_pct": pct(g[g["house"] == PRIMARY]["rel"].median())
                             if (g["house"] == PRIMARY).any() else None}
    out["control_by_house_pct"] = {int(h): pct(v) for h, v in df.groupby("house")["control"].first().items()}
    if window != "LC4":
        # LC1: scarce_endgame minus leveling_metal, per house and pooled (resampling goods within each basket)
        s, l = df[df["basket"] == "scarce_endgame"], df[df["basket"] == "leveling_metal"]
        ps, pl = s.groupby("item")["rel"].mean().to_numpy(), l.groupby("item")["rel"].mean().to_numpy()
        bs = [np.median(rng.choice(ps, len(ps))) - np.median(rng.choice(pl, len(pl))) for _ in range(REPS)]
        spread = float(np.median(ps) - np.median(pl))
        by_house = {int(h): pct(s[s["house"] == h]["rel"].median() - l[l["house"] == h]["rel"].median())
                    for h in HOUSES if (s["house"] == h).any() and (l["house"] == h).any()}
        out["LC1_spread_pct"] = [pct(spread), pct(np.quantile(bs, 0.05)), pct(np.quantile(bs, 0.95))]
        out["LC1_spread_by_house_pct"] = by_house
        r = df[df["basket"] == "high_end_recipes"]
        out["LC2_listings_change_pct"] = listings_change(store, set(r["item"]), w0, w1)
        out["calls_house_114"] = calls(df, fr, meta)
    json.dump(out, sys.stdout, indent=1)
    print()


def listings_change(store: Store, items: set[int], w0: list[str], w1: list[str]) -> float | None:
    ch = []
    for h in HOUSES:
        d = daily(store, h)
        d = d[d["item"].isin(items)]
        n0 = d[d["day"].isin(w0)].groupby("item")["n_avg"].median()
        n1 = d[d["day"].isin(w1)].groupby("item")["n_avg"].median()
        j = n0.index.intersection(n1.index)
        ch += list(np.log(n1[j].clip(lower=0.5)) - np.log(n0[j].clip(lower=0.5)))
    return pct(float(np.median(ch))) if ch else None


def calls(df: pd.DataFrame, fr: pd.DataFrame, meta: dict) -> list[dict]:
    out = []
    ids = name_ids(meta)
    for name, kind, level in CALLS:
        i = ids[norm(name)]
        row = df[(df["house"] == PRIMARY) & (df["item"] == i)]
        base = fr[(fr["house"] == PRIMARY) & (fr["item"] == i)]["base"]
        if row.empty or base.empty or str(base.iloc[0]) in ("", "nan"):
            out.append({"good": name, "call": kind, "result": "no price"})
            continue
        b = float(base.iloc[0])
        now = b * float(np.exp(row["change"].iloc[0]))
        hit = {"down": now < b, "up": now > b, "at_least": now >= (level or 0)}[kind]
        out.append({"good": name, "call": kind if level is None else f"{kind} {level}c", "base": int(b),
                    "now": int(round(now)), "hit": bool(hit)})
    return out


def index() -> None:
    """LC3: of the gold spent each market day on two groups, the share that went to endgame goods.
    Endgame = scarce_endgame + raid_goods + every good tagged raid_consumable; leveling = every good a leveling
    route buys 10 or more of. A good in both counts as neither. Gold = sold_lo (cheapest-first count) x min_med."""
    store, _ = store_meta()
    fr = pd.read_csv(FROZEN)
    groups = json.loads(FROZEN.with_suffix(".groups.json").read_text(encoding="utf-8"))
    end = set(fr[fr["basket"].isin(["scarce_endgame", "raid_goods"])]["item"]) | set(groups["raid_consumable_tag"])
    lvl = set(groups["leveling_routes"])
    end, lvl = end - lvl, lvl - end
    rows = []
    for h in HOUSES:
        d = daily(store, h)
        d = d[(d["day"] >= INDEX_FROM) & (pd.to_numeric(d["sold_lo"], errors="coerce") >= 0)]
        d = d.assign(gold=pd.to_numeric(d["sold_lo"]) * d["min_med"] / 10000.0)
        for day, g in d.groupby("day"):
            e, l = g[g["item"].isin(end)]["gold"].sum(), g[g["item"].isin(lvl)]["gold"].sum()
            if e + l > 0:
                rows.append({"house": h, "day": day, "endgame_gold": round(e), "leveling_gold": round(l),
                             "share": round(e / (e + l), 4)})
    df = pd.DataFrame(rows)
    out = {"days": sorted(df["day"].unique().tolist()) if len(df) else [], "by_house": {}}
    for h, g in df.groupby("house"):
        g = g.sort_values("day")
        t = (pd.to_datetime(g["day"]) - pd.Timestamp(INDEX_FROM)).dt.days.to_numpy()
        slope = float(np.polyfit(t, g["share"].to_numpy(), 1)[0]) if len(g) >= 3 else None
        out["by_house"][int(h)] = {"first": g["share"].iloc[0], "last": g["share"].iloc[-1],
                                   "slope_per_week": round(slope * 7, 4) if slope is not None else None}
    out["rows"] = rows
    json.dump(out, sys.stdout, indent=1)
    print()


def main() -> None:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--freeze", action="store_true")
    g.add_argument("--score", choices=sorted(WINDOWS))
    g.add_argument("--index", action="store_true")
    a = ap.parse_args()
    if a.freeze:
        freeze()
    elif a.score:
        score(a.score)
    else:
        index()


if __name__ == "__main__":
    main()
