#!/usr/bin/env python3
"""Reagents and what they make: do the prices and quantities on one side say where the other side goes?

The owner's idea (Nov 29, 2026): a crafted good and its reagents are tied together, so the price and the listed
quantity of the herbs should say something about where the potions go, and the other way round, in every profession.

What this reads
  --archives DIR  the hourly all-items archives of every house (`h<house>_<day>.csv.gz` from the monthly GitHub
                  release `archive-YYYY-MM`), downloaded into a directory OUTSIDE the repository
  --data DIR      a copy of the data branch (recipes, merchant prices, item names, house 114's daily history)

The design, the same for every market day that has a full archive (a market day starts 10:00 UTC):
  state    S = the day's first 6 hours     what an item and its reagents cost, how much is listed, how fast it sells
  base     B = hours 6 to 8                the price a decision would be made at
  outcome  O = the day's last 4 hours, on the same day (about 15 hours after the base) and 1, 2, 4 and 7 days later
Every quantity is compared with the same item on the other houses at the same time (its deviation from the median
of the houses, in logs) and each house's own level is taken out, so "dear" means dearer than this item is elsewhere
right now. A window's price is the median of its hourly market values (the mean of the cheapest 15% of units), so one
odd hour cannot sit on both sides of a comparison. Ranges are 90%, resampling whole items.

The tests (stated in research/AGENDA.md before they were run)
  L1  level     across houses, how much of a difference in reagent cost shows in the product's price
  L2  spread    when a product is dear or cheap against its reagents, which side moves to close it
  L3  quantity  what listed quantities and sales add: the product's own, its main reagent's, and the reverse
  L4  held out  fitted on six houses, how well each model ranks the moves on the seventh
  X1  houses    any liquid item, crafted or not: a price out of line with the other houses comes back
  W1  writs     goods named by a Craftsman's Writ against the other goods of their profession
  C1  clock     the hour-of-day shape of prices, listed quantity and sales, and whether the houses agree on it
  B1  factions  the Alliance and Horde houses of one realm: does a move on one come before a move on the other
  D1  days      house 114's daily history (the existing cost study in costpush.py, rerun), with quantity changes

Usage:  python research/studies/reagents_and_products.py --archives /tmp/arch --data /tmp/ds --out /tmp/rp.json
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
import warnings
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from wowgold.research_stats import Stat, day_cluster_ci  # noqa: E402

CUT = 0.05                    # the auction house's cut on a sale
S_HOURS, B_END, O_START = 6, 9, 20
HORIZONS = (0, 1, 2, 4, 7)    # outcome on the same day, and this many days later
MIN_N, MIN_QTY, REAG_QTY = 5, 10, 20        # a product's listings and units, a reagent's units, to count as priced
LIQ_N, LIQ_QTY = 10, 50                     # "liquid" for the all-items test
MIN_HOUSES = 4                              # an item must be priced on this many houses to be compared
ADDED = 0.02                                # what an added predictor must add to a held-out ranking (AGENDA, the bars)
WRIT = "Craftsman's Writ:"
HOME = 114                                  # the owner's house: its held-out score is reported on its own


# ---------------------------------------------------------------------------------------------- loading
def read_day(path: str) -> tuple[int, pd.Timestamp, pd.DataFrame] | None:
    """One house's market day as one row per item: window medians of price and quantity, sales in the first 9 hours."""
    m = re.search(r"h(\d+)_(\d{4}-\d{2}-\d{2})\.csv\.gz$", os.path.basename(path))
    if not m:
        return None
    house, day = int(m.group(1)), pd.Timestamp(m.group(2))
    d = pd.read_csv(path, usecols=["ts", "item", "n", "qty", "mkt", "sold_lo", "new_qty"])
    ts = pd.to_datetime(d["ts"], utc=True).dt.tz_localize(None)
    d["k"] = ((ts - (day + pd.Timedelta(hours=10))).dt.total_seconds() // 3600).astype(int)
    d = d[(d["k"] >= 0) & (d["k"] < 24) & (d["mkt"] > 0)]
    if d["k"].nunique() < 20:
        return None                     # a partial day: no state and outcome to compare
    out = []
    for name, lo, hi, need in (("S", 0, S_HOURS, 3), ("B", S_HOURS, B_END, 2), ("O", O_START, 24, 2)):
        g = d[(d["k"] >= lo) & (d["k"] < hi)].groupby("item")
        w = pd.DataFrame({"p" + name: g["mkt"].median(), "q" + name: g["qty"].median()})
        out.append(w[g["k"].nunique() >= need])
    g = d[d["k"] < B_END].groupby("item")
    out.append(pd.DataFrame({"n": g["n"].median(), "sold": g["sold_lo"].sum(), "new": g["new_qty"].sum()}))
    f = pd.concat(out, axis=1).reset_index().rename(columns={"index": "item"})
    f.insert(0, "day", day)
    f.insert(0, "house", house)
    return house, day, f


def read_outcome_day(path: str) -> pd.DataFrame | None:
    """A partial market day (under 20 hours) whose outcome window O was collected in full (all of its 4 hours): its
    O prices only, to serve as X7's sale day (AGENDA X7, note of Dec 14 evening). Market day Dec 13 lost 10:00-15:59
    UTC (the window S and part of B) but kept O, so its sale prices read exactly as on a full day. Full days, and
    days missing any hour of O, give None."""
    m = re.search(r"h(\d+)_(\d{4}-\d{2}-\d{2})\.csv\.gz$", os.path.basename(path))
    if not m:
        return None
    house, day = int(m.group(1)), pd.Timestamp(m.group(2))
    d = pd.read_csv(path, usecols=["ts", "item", "mkt"])
    ts = pd.to_datetime(d["ts"], utc=True).dt.tz_localize(None)
    d["k"] = ((ts - (day + pd.Timedelta(hours=10))).dt.total_seconds() // 3600).astype(int)
    d = d[(d["k"] >= 0) & (d["k"] < 24) & (d["mkt"] > 0)]
    if d["k"].nunique() >= 20 or d.loc[d["k"] >= O_START, "k"].nunique() < 24 - O_START:
        return None
    g = d[d["k"] >= O_START].groupby("item")
    o = g["mkt"].median()[g["k"].nunique() >= 2]
    return pd.DataFrame({"house": house, "day": day, "item": o.index, "pO": o.to_numpy()})


def load_outcome_days(directory: str) -> pd.DataFrame:
    """Every partial day with a complete outcome window (read_outcome_day), for X7's sale days only."""
    parts = [r for r in (read_outcome_day(p) for p in sorted(glob.glob(os.path.join(directory, "h*_*.csv.gz"))))
             if r is not None]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["house", "day", "item", "pO"])


def load_archives(directory: str) -> pd.DataFrame:
    parts = [r[2] for r in (read_day(p) for p in sorted(glob.glob(os.path.join(directory, "h*_*.csv.gz")))) if r]
    if not parts:
        raise SystemExit(f"no full market days in {directory}")
    return pd.concat(parts, ignore_index=True)


def load_static(data: Path):
    from wowgold import metadata
    from wowgold.store import Store

    store = Store(data, Path(os.environ.get("WOWGOLD_CACHE", "/tmp/wowgold-study-cache")))
    meta = store.load_items_meta()
    vendor = {int(k): float(v) for k, v in (store.read_json("static/vendor_prices.json", {}) or {}).items() if v}
    recipes = [r for r in metadata.load_recipes(store)
               if r.get("source") != "wow-classic-items" and "DNT" not in str(r.get("profession"))
               and r.get("crafted_item") and r.get("reagents")]
    return store, meta, vendor, recipes


def kind_of(meta: dict, item: int) -> str:
    c = (meta.get(int(item)) or {}).get("class_id")
    return {0: "consumable", 2: "gear", 4: "gear", 7: "trade good"}.get(c, "other")


# ---------------------------------------------------------------------------------------------- crafted rows
def crafted_rows(F: pd.DataFrame, recipes: list[dict], vendor: dict[int, float], meta: dict) -> pd.DataFrame:
    """One row per (house, day, product): its price and its recipe's cost in each window, its quantities, and the
    reagent that carries most of the cost. The recipe is the cheapest fully priced one in the state window."""
    by_prod: dict[int, list[dict]] = defaultdict(list)
    for r in recipes:
        by_prod[int(r["crafted_item"])].append(r)
    book = {k: g.set_index("item").to_dict("index") for k, g in F.groupby(["house", "day"])}

    def price(f: dict, item: int, w: str) -> float:
        p = (f.get(item) or {}).get("p" + w, np.nan)
        v = vendor.get(item)
        if v:
            return v if not np.isfinite(p) else min(p, v)
        return p

    def cost(f: dict, rec: dict, w: str) -> float:
        return sum(float(q) * price(f, int(i), w) for i, q in rec["reagents"]) / float(rec.get("crafted_qty") or 1)

    rows = []
    for (house, day), f in book.items():
        for prod, recs in by_prod.items():
            me = f.get(prod)
            if not me or not (np.isfinite(me.get("pS", np.nan)) and np.isfinite(me.get("pB", np.nan))):
                continue
            if not (me.get("n", 0) >= MIN_N and me.get("qS", 0) >= MIN_QTY):
                continue
            best = None
            for rec in recs:
                moving = [int(i) for i, _ in rec["reagents"] if int(i) not in vendor]
                if not moving or any((f.get(i) or {}).get("qS", 0) < REAG_QTY for i in moving):
                    continue
                cs, cb = cost(f, rec, "S"), cost(f, rec, "B")
                if np.isfinite(cs) and np.isfinite(cb) and cs > 0 and (best is None or cs < best[0]):
                    best = (cs, cb, rec, moving)
            if best is None:
                continue
            cs, cb, rec, moving = best
            share = {i: float(q) * price(f, int(i), "S") for i, q in rec["reagents"] if int(i) in moving}
            main = max(share, key=share.get)
            mr = f[main]
            row = {"house": house, "day": day, "product": prod, "profession": rec.get("profession"),
                   "kind": kind_of(meta, prod), "pS": me["pS"], "pB": me["pB"], "cS": cs, "cB": cb,
                   "qS": me["qS"], "qB": me.get("qB", np.nan), "sold": me.get("sold", 0), "main": int(main),
                   "main_share": share[main] / max(sum(share.values()), 1e-9), "rS": mr.get("pS", np.nan),
                   "rB": mr.get("pB", np.nan), "qRS": mr.get("qS", np.nan), "qRB": mr.get("qB", np.nan),
                   "soldR": mr.get("sold", 0)}
            for j in HORIZONS:
                fj = book.get((house, day + pd.Timedelta(days=j)))
                row[f"pO{j}"] = (fj.get(prod) or {}).get("pO", np.nan) if fj else np.nan
                row[f"cO{j}"] = cost(fj, rec, "O") if fj else np.nan
                row[f"rO{j}"] = (fj.get(main) or {}).get("pO", np.nan) if fj else np.nan
            rows.append(row)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------------- statistics
def rel(df: pd.DataFrame, values: pd.Series, keys: tuple[str, ...]) -> pd.Series:
    """`values` minus its median across houses for the same item and day; NaN where too few houses have it."""
    v = values.replace([np.inf, -np.inf], np.nan)
    g = v.groupby([df[k] for k in keys])
    return (v - g.transform("median")).where(g.transform("count") >= MIN_HOUSES)


def _design(df, y, xs, cluster):
    d = df[[y, *xs, "house", "day", cluster]].replace([np.inf, -np.inf], np.nan).dropna()
    if len(d) < 80 or d[cluster].nunique() < 20:
        return None
    z = d[[y, *xs]].astype(float)
    z = z - z.groupby([d["house"], d["day"]]).transform("mean")      # each house's own level and drift, each day
    return d, z[xs].to_numpy(), z[y].to_numpy()


def ols(df: pd.DataFrame, y: str, xs: list[str], cluster: str = "product", reps: int = 600, seed: int = 11):
    """Slopes of y on xs within house and day, with 90% ranges from resampling whole items."""
    des = _design(df, y, xs, cluster)
    if des is None:
        return None
    d, X, Y = des
    codes, _ = pd.factorize(d[cluster])
    G, k = int(codes.max()) + 1, len(xs)
    xtx, xty = np.zeros((G, k, k)), np.zeros((G, k))
    np.add.at(xtx, codes, X[:, :, None] * X[:, None, :])
    np.add.at(xty, codes, X * Y[:, None])
    try:
        b = np.linalg.solve(xtx.sum(0), xty.sum(0))
        w = np.random.default_rng(seed).multinomial(G, np.full(G, 1 / G), size=reps).astype(float)
        bs = np.linalg.solve(np.einsum("rg,gij->rij", w, xtx), np.einsum("rg,gi->ri", w, xty)[:, :, None])[:, :, 0]
    except np.linalg.LinAlgError:
        return None
    lo, hi = np.percentile(bs, [5, 95], axis=0)
    return {"rows": int(len(d)), "items": G, "days": int(d["day"].nunique()),
            "slope": {x: round(float(b[i]), 3) for i, x in enumerate(xs)},
            "range90": {x: [round(float(lo[i]), 3), round(float(hi[i]), 3)] for i, x in enumerate(xs)}}


def iv(df: pd.DataFrame, y: str, x: str, z: str, cluster: str = "product", reps: int = 600, seed: int = 11):
    """Slope of y on x where x is measured with noise: a second, later measurement z of the same thing stands in
    for it (cov(y, z) / cov(x, z)), which removes the pull toward zero that hour-to-hour noise in x causes."""
    des = _design(df, y, [x, z], cluster)
    if des is None:
        return None
    d, X, Y = des
    codes, _ = pd.factorize(d[cluster])
    G = int(codes.max()) + 1
    yz, xz = np.bincount(codes, Y * X[:, 1], G), np.bincount(codes, X[:, 0] * X[:, 1], G)
    w = np.random.default_rng(seed).multinomial(G, np.full(G, 1 / G), size=reps).astype(float)
    bs = (w @ yz) / (w @ xz)
    lo, hi = np.percentile(bs, [5, 95])
    return {"rows": int(len(d)), "items": G, "slope": round(float(yz.sum() / xz.sum()), 3),
            "range90": [round(float(lo), 3), round(float(hi), 3)]}


def held_out(df: pd.DataFrame, y: str, models: dict[str, list[str]], cluster: str = "product"):
    """Fit each model on all houses but one and rank the moves on the one left out (Spearman), house by house."""
    allx = sorted({x for xs in models.values() for x in xs})
    des = _design(df, y, allx, cluster)
    if des is None:
        return None
    d, X, Y = des
    col = {x: i for i, x in enumerate(allx)}
    houses = sorted(d["house"].unique())
    out, first = {}, None
    for name, xs in models.items():
        idx = [col[x] for x in xs]
        ics = {}
        for h in houses:
            te = (d["house"] == h).to_numpy()
            if te.sum() < 30 or (~te).sum() < 60:
                continue
            b = np.linalg.lstsq(X[~te][:, idx], Y[~te], rcond=None)[0]
            ics[int(h)] = float(pd.Series(X[te][:, idx] @ b).rank().corr(pd.Series(Y[te]).rank()))
        if ics:
            v = np.array(list(ics.values()))
            out[name] = {"rank_corr": round(float(v.mean()), 3), "houses_positive": int((v > 0).sum()),
                         "houses": len(v), "lowest": round(float(v.min()), 3),
                         "home": round(ics[HOME], 3) if HOME in ics else None,
                         "by_house": {h: round(c, 3) for h, c in ics.items()}}
            if first is None:
                first = ics
            else:       # the agenda's bar for something added to another predictor: +0.02 on at least 5 of 7 houses
                out[name]["houses_better_by_0.02"] = int(sum(ics[h] - first[h] >= ADDED for h in ics if h in first))
    return out


def med_pct(s: pd.Series) -> float | None:
    s = s.replace([np.inf, -np.inf], np.nan).dropna()
    return round(float(np.expm1(s.median())), 4) if len(s) else None


# ---------------------------------------------------------------------------------------------- the tests
def test_levels(R: pd.DataFrame) -> dict:
    R = R.assign(p=rel(R, np.log(R["pS"]), ("product", "day")), c=rel(R, np.log(R["cS"]), ("product", "day")),
                 z=rel(R, np.log(R["cO0"]), ("product", "day")))
    out = {"all": ols(R, "p", ["c"]), "noise_corrected": iv(R, "p", "c", "z"), "by_kind": {}, "by_profession": {}}
    for col, key, least in (("kind", "by_kind", 30), ("profession", "by_profession", 30)):
        for name, g in R.groupby(col):
            if g["product"].nunique() >= least:
                fit = ols(g, "p", ["c"], reps=300)
                if fit:
                    out[key][str(name)] = {"slope": fit["slope"]["c"], "range90": fit["range90"]["c"], "items": fit["items"]}
    return out


def add_state(R: pd.DataFrame) -> pd.DataFrame:
    k = ("product", "day")
    R = R.assign(
        pSx=rel(R, np.log(R["pS"]), k), cSx=rel(R, np.log(R["cS"]), k),
        qPx=rel(R, np.log1p(R["qS"]), k), sPx=rel(R, np.log1p(R["sold"]), k),
        qRx=rel(R, np.log1p(R["qRS"]), k), sRx=rel(R, np.log1p(R["soldR"]), k),
        dqPx=rel(R, np.log1p(R["qB"]) - np.log1p(R["qS"]), k), dqRx=rel(R, np.log1p(R["qRB"]) - np.log1p(R["qRS"]), k))
    R["mSx"] = R["pSx"] - R["cSx"]
    for j in HORIZONS:
        R[f"dP{j}"] = rel(R, np.log(R[f"pO{j}"]) - np.log(R["pB"]), k)
        R[f"dC{j}"] = rel(R, np.log(R[f"cO{j}"]) - np.log(R["cB"]), k)
    return R


QTY = ["qPx", "sPx", "qRx", "sRx", "dqPx", "dqRx"]


def test_spread(R: pd.DataFrame) -> dict:
    out = {}
    for j in HORIZONS:
        yp, yc = f"dP{j}", f"dC{j}"
        if R[yp].notna().sum() < 80:
            continue
        r = {"margin_on_product": ols(R, yp, ["mSx"]), "margin_on_cost": ols(R, yc, ["mSx"]),
             "product": ols(R, yp, ["pSx", "cSx"]), "cost": ols(R, yc, ["cSx", "pSx"]),
             "product_with_quantities": ols(R, yp, ["pSx", "cSx", *QTY]),
             "held_out": held_out(R, yp, {"own price only": ["pSx"], "plus reagent cost": ["pSx", "cSx"],
                                          "plus quantities": ["pSx", "cSx", *QTY]})}
        d = R.dropna(subset=["mSx", yp, yc])
        if len(d) >= 200:
            lo, hi = d[d["mSx"] <= d["mSx"].quantile(0.1)], d[d["mSx"] >= d["mSx"].quantile(0.9)]
            r["tails"] = {
                "thinnest_margins": {"margin": med_pct(lo["mSx"]), "product": med_pct(lo[yp]), "cost": med_pct(lo[yc]),
                                     "product_rose": round(float((lo[yp] > 0).mean()), 3), "rows": int(len(lo))},
                "fattest_margins": {"margin": med_pct(hi["mSx"]), "product": med_pct(hi[yp]), "cost": med_pct(hi[yc]),
                                    "product_fell": round(float((hi[yp] < 0).mean()), 3), "rows": int(len(hi))}}
        out[f"+{j}d" if j else "same day"] = r
    return out


def test_reagents(R: pd.DataFrame, F: pd.DataFrame) -> dict:
    """The reverse direction, one row per (house, day, reagent): does the state of the goods it goes into say where
    the reagent goes, beyond the reagent's own price and quantity?"""
    g = R.dropna(subset=["pSx"]).groupby(["house", "day", "main"])
    up = g.agg(P_dear=("pSx", "mean"), P_sold=("sPx", "mean"), P_qty=("qPx", "mean"), products=("product", "size")).reset_index()
    up = up.rename(columns={"main": "item"}).merge(F, on=["house", "day", "item"], how="left")
    k = ("item", "day")
    up = up.assign(rSx=rel(up, np.log(up["pS"]), k), qx=rel(up, np.log1p(up["qS"]), k), sx=rel(up, np.log1p(up["sold"]), k))
    out = {}
    nxt = F[["house", "day", "item", "pO"]]
    for j in HORIZONS:
        o = nxt.assign(day=nxt["day"] - pd.Timedelta(days=j)).rename(columns={"pO": "o"})
        u = up.merge(o, on=["house", "day", "item"], how="left")
        u["dR"] = rel(u, np.log(u["o"]) - np.log(u["pB"]), k)
        if u["dR"].notna().sum() < 80:
            continue
        own, full = ["rSx", "qx", "sx"], ["rSx", "qx", "sx", "P_dear", "P_sold", "P_qty"]
        out[f"+{j}d" if j else "same day"] = {
            "reagent": ols(u, "dR", full, cluster="item"),
            "held_out": held_out(u, "dR", {"own price only": ["rSx"], "own price and quantity": own, "plus its products": full},
                                 cluster="item")}
    return out


def test_realms(F: pd.DataFrame, sale_days: pd.DataFrame | None = None) -> dict:
    """Any liquid item: a price out of line with the same item on the other houses, and what it did next.
    `sale_days` (load_outcome_days) adds partial days with a complete outcome window as sale days for the week's
    purchase only (X7, +7d buy_the_cheap_house); every other reading uses full days alone."""
    L = F[(F["n"] >= LIQ_N) & (F["qS"] >= LIQ_QTY)].copy()
    k = ("item", "day")
    L["dq"] = np.log1p(L["qB"]) - np.log1p(L["qS"])            # how the listed quantity changed during the morning
    L = L.assign(x=rel(L, np.log(L["pS"]), k), qx=rel(L, np.log1p(L["qS"]), k), sx=rel(L, np.log1p(L["sold"]), k),
                 dqx=rel(L, L["dq"], k))
    out = {"rows": int(L["x"].notna().sum()), "items": int(L.loc[L["x"].notna(), "item"].nunique())}
    nxt = F[["house", "day", "item", "pO"]]
    for j in HORIZONS:
        o = nxt.assign(day=nxt["day"] - pd.Timedelta(days=j)).rename(columns={"pO": "o"})
        u = L.merge(o, on=["house", "day", "item"], how="left")
        u["raw"] = np.log(u["o"]) - np.log(u["pB"])
        u["d"] = rel(u, u["raw"], k)
        if u["d"].notna().sum() < 200:
            continue
        full = ["x", "qx", "sx", "dqx"]
        r = {"reversion": ols(u, "d", ["x"], cluster="item"), "with_quantities": ols(u, "d", full, cluster="item"),
             "held_out": held_out(u, "d", {"own price only": ["x"], "quantities only": full[1:], "price and quantities": full},
                                  cluster="item"),
             "listed_quantity_tails": {}, "buy_the_cheap_house": {}}
        for label, part in (("fell 30%+", u[u["dq"] <= np.log(0.7)]), ("within 10%", u[u["dq"].abs() <= np.log(1.1)]),
                            ("rose 30%+", u[u["dq"] >= np.log(1.3)])):
            part = part.dropna(subset=["d"])
            if len(part) >= 30:
                r["listed_quantity_tails"][label] = {"rows": int(len(part)), "price_after": med_pct(part["d"]),
                                                     "rose": round(float((part["d"] > 0).mean()), 3)}
        for theta in (0.1, 0.2, 0.4):
            b = u[(u["x"] <= -theta) & u["raw"].notna()]
            if len(b) >= 30:
                r["buy_the_cheap_house"][f"{int(theta * 100)}%+ below"] = _flip(b)
        r["buy_the_cheap_house"]["any liquid item"] = _flip(u[u["raw"].notna()])
        if j == 7 and sale_days is not None and len(sale_days):
            # X7's sale day may be a partial day whose window O was collected in full (AGENDA X7, Dec 14 evening)
            extra = sale_days.assign(day=sale_days["day"] - pd.Timedelta(days=j)).rename(columns={"pO": "o2"})
            u = u.merge(extra, on=["house", "day", "item"], how="left")
            u["raw"] = u["raw"].fillna(np.log(u["o2"]) - np.log(u["pB"]))
            r["sale_days_partial"] = sorted(str(d.date()) for d in sale_days["day"].unique())
            for theta in (0.1, 0.2, 0.4):
                b = u[(u["x"] <= -theta) & u["raw"].notna()]
                if len(b) >= 30:
                    r["buy_the_cheap_house"][f"{int(theta * 100)}%+ below"] = _flip(b)
            r["buy_the_cheap_house"]["any liquid item"] = _flip(u[u["raw"].notna()])
        out[f"+{j}d" if j else "same day"] = r
    return out


def _flip(b: pd.DataFrame, reps: int = 400, seed: int = 7) -> dict:
    """Bought at the base price, sold at the outcome price, after the cut (deposits and unsold listings not counted).
    The 90% ranges of the share that won and of the median come from resampling whole items."""
    net = (np.exp(b["raw"]) * (1 - CUT) - 1).to_numpy()
    out = {"rows": int(len(b)), "items": int(b["item"].nunique()), "median_net": round(float(np.median(net)), 4),
           "upper_quarter_net": round(float(np.quantile(net, 0.75)), 4), "won": round(float((net > 0).mean()), 3)}
    codes, _ = pd.factorize(b["item"])
    G = int(codes.max()) + 1
    order = np.argsort(net, kind="mergesort")
    w = np.random.default_rng(seed).multinomial(G, np.full(G, 1 / G), size=reps)[:, codes].astype(float)   # reps x rows
    total = w.sum(axis=1)
    won = (w * (net > 0)).sum(axis=1) / total
    at = (np.cumsum(w[:, order], axis=1) >= total[:, None] / 2).argmax(axis=1)       # the weighted median of each draw
    med = net[order][at]
    out["won_range90"] = [round(float(x), 3) for x in np.percentile(won, [5, 95])]
    out["median_range90"] = [round(float(x), 4) for x in np.percentile(med, [5, 95])]
    if "day" in b:
        out["by_base_day"] = _flip_by_day(b, net)
    return out


def _weighted_median(net: np.ndarray) -> Stat:
    """The weighted median of `net` for each row of a (draws x rows) weight matrix (rule 7's day_cluster_ci)."""
    order = np.argsort(net, kind="mergesort")

    def stat(w: np.ndarray) -> np.ndarray:
        w = w[:, order]
        total = w.sum(axis=1)
        at = (np.cumsum(w, axis=1) >= total[:, None] / 2).argmax(axis=1)
        out = net[order][at].astype(float)
        out[total <= 0] = np.nan
        return out
    return stat


def _flip_by_day(b: pd.DataFrame, net: np.ndarray, held_from: str = "2026-11-29") -> dict:
    """The purchase per base day (AGENDA X7: every test's per-day reading), and the median's day-level ranges
    (rule 7) over all base days and over the held-out ones (from `held_from`; Nov 28 chose the 20% line)."""
    days = pd.to_datetime(b["day"]).dt.strftime("%Y-%m-%d").to_numpy()
    per = {d: {"rows": int((days == d).sum()), "median_net": round(float(np.median(net[days == d])), 4),
               "won": round(float((net[days == d] > 0).mean()), 3)} for d in sorted(set(days))}
    out: dict = {"days": per}
    items = b["item"].to_numpy()
    for label, keep in (("all", np.ones(len(net), bool)), ("held_out", days >= held_from)):
        if keep.sum() >= 30:
            ci = day_cluster_ci(items[keep], days[keep], _weighted_median(net[keep]), reps=300)
            out[label] = {"days": ci["days"], "median_net": round(ci["estimate"], 4),
                          **{k: (None if ci[k] is None else [round(float(x), 4) for x in ci[k]])
                             for k in ("item_range", "two_way_range", "t_range")}}
    return out


def test_writs(R: pd.DataFrame, F: pd.DataFrame, meta: dict) -> dict:
    names = {str((m or {}).get("name") or ""): int(i) for i, m in meta.items()}
    writ_of = {names[n[len(WRIT):].strip()]: names[n] for n in names if n.startswith(WRIT) and n[len(WRIT):].strip() in names}
    named = set(writ_of)
    d = R.assign(margin=np.log(R["pS"] * (1 - CUT)) - np.log(R["cS"]), sold_l=np.log1p(R["sold"]))
    per = d.groupby(["product", "profession"]).agg(margin=("margin", "median"), sold=("sold_l", "median")).reset_index()
    per["writ"] = per["product"].isin(named)
    per = per[per["profession"].isin(per.loc[per["writ"], "profession"].unique())]
    if per["writ"].sum() < 8:
        return {"named_goods_priced": int(per["writ"].sum()), "writs_listed": len([n for n in names if n.startswith(WRIT)])}
    out = {"named_goods_priced": int(per["writ"].sum()), "other_goods": int((~per["writ"]).sum())}
    rng = np.random.default_rng(5)
    for col in ("margin", "sold"):
        dm = per[col] - per.groupby("profession")[col].transform("median")
        a, b = dm[per["writ"]].to_numpy(), dm[~per["writ"]].to_numpy()
        boot = [np.median(rng.choice(a, len(a))) - np.median(rng.choice(b, len(b))) for _ in range(800)]
        out[col] = {"difference": round(float(np.median(a) - np.median(b)), 3),
                    "range90": [round(float(x), 3) for x in np.percentile(boot, [5, 95])]}
    # the same good on different houses: where its writ is listed or sells more, does the good sell more or dearer?
    back = {w: p for p, w in writ_of.items()}
    w = F[F["item"].isin(back)].assign(product=lambda x: x["item"].map(back))[["house", "day", "product", "qS", "sold"]]
    w = w.rename(columns={"qS": "writ_listed", "sold": "writ_sold"})
    n = R[R["product"].isin(named)].merge(w, on=["house", "day", "product"], how="left").fillna({"writ_listed": 0, "writ_sold": 0})
    k = ("product", "day")
    n = n.assign(wl=rel(n, np.log1p(n["writ_listed"]), k), ws=rel(n, np.log1p(n["writ_sold"]), k))
    out["same_good_across_houses"] = {"its_sales": ols(n, "sPx", ["wl", "ws"]), "its_price": ols(n, "pSx", ["wl", "ws"])}
    return out


def test_clock(directory: str) -> dict:
    """The shape of a day: each liquid item's hourly price and listed quantity against its own median, by UTC hour,
    and each hour's share of the sales. A day's own drift is taken out first: it is measured from the same clock
    hours a day apart (so partial days are read too) and removed as a straight line. One profile per house."""
    by_house: dict[int, list[pd.DataFrame]] = defaultdict(list)
    for path in sorted(glob.glob(os.path.join(directory, "h*_*.csv.gz"))):
        m = re.search(r"h(\d+)_(\d{4}-\d{2}-\d{2})\.csv\.gz$", os.path.basename(path))
        if m:
            d = pd.read_csv(path, usecols=["ts", "item", "n", "qty", "mkt", "sold_lo"])
            d["t"] = (pd.to_datetime(d["ts"], utc=True).dt.tz_localize(None) - pd.Timestamp("2026-11-01")).dt.total_seconds() // 3600
            by_house[int(m.group(1))].append(d[d["mkt"] > 0])
    prof, drift = [], {}
    for house, parts in by_house.items():
        d = pd.concat(parts, ignore_index=True)
        hours = d["t"].nunique()
        if hours < 24:
            continue
        g = d.groupby("item")
        ok = (g["n"].transform("median") >= LIQ_N) & (g["qty"].transform("median") >= LIQ_QTY) & (g["t"].transform("nunique") >= 0.9 * hours)
        d = d[ok].copy()
        d["lp"] = np.log(d["mkt"]) - np.log(d["mkt"]).groupby(d["item"]).transform("median")
        d["lq"] = np.log1p(d["qty"]) - np.log1p(d["qty"]).groupby(d["item"]).transform("median")
        h = d.groupby("t").agg(price=("lp", "mean"), listed=("lq", "mean"), sold=("sold_lo", "sum"))
        ahead = h["price"].reindex(h.index + 24).to_numpy() - h["price"].to_numpy()        # the same clock hour a day on
        if np.isfinite(ahead).sum() < 3:
            continue
        slope = float(np.nanmean(ahead)) / 24
        drift[house] = round(float(np.expm1(slope * 24)), 4)
        h["price"] = h["price"] - slope * (h.index.to_numpy() - h.index.to_numpy().mean())
        h["sold"] = h["sold"] / max(float(h["sold"].sum()), 1.0) * len(h) / 24          # share of an average day
        h["utc"], h["house"] = (h.index.to_numpy() % 24).astype(int), house
        prof.append(h.groupby(["house", "utc"])[["price", "listed", "sold"]].mean().reset_index())
    if not prof:
        return {}
    P = pd.concat(prof, ignore_index=True)
    mean = P.groupby("utc")[["price", "listed", "sold"]].mean()
    out = {"houses": int(P["house"].nunique()), "hours_read": int(max(len(pd.concat(v)["t"].unique()) for v in by_house.values())),
           "price_drift_a_day_removed": drift}
    for col, label in (("price", "price"), ("listed", "listed")):
        wide = P.pivot(index="utc", columns="house", values=col)
        c = wide.corr().to_numpy()
        out[label] = {"by_utc_hour": {int(h): round(float(np.expm1(v)), 4) for h, v in mean[col].items()},
                      "lowest_utc_hour": int(mean[col].idxmin()), "highest_utc_hour": int(mean[col].idxmax()),
                      "swing": round(float(np.expm1(mean[col].max() - mean[col].min())), 4),
                      "houses_agree": round(float(c[np.triu_indices_from(c, 1)].mean()), 3) if c.shape[0] > 1 else None}
    out["sales_share_by_utc_hour"] = {int(h): round(float(v), 4) for h, v in mean["sold"].items()}
    return out


def test_factions(directory: str, home: int = HOME, other: int = 111, far: int = 113, lag: int = 6) -> dict:
    """B1: the two factions of one realm share players through the neutral house. Does a move on one come before
    a move on the other? Per item priced on both and hour t: this house's change over the next `lag` hours against
    its own and the other house's change over the last `lag` hours, each hour's common move taken out. A house of
    another realm (`far`) is the yardstick: what it "predicts" is the market at large, not the link. Then the gap
    between the two houses against its level in the first `lag` hours: when it widens, which side closes it?"""
    wide = {}
    for h in (home, other, far):
        parts = []
        for path in sorted(glob.glob(os.path.join(directory, f"h{h}_*.csv.gz"))):
            d = pd.read_csv(path, usecols=["ts", "item", "n", "qty", "mkt"])
            d["t"] = (pd.to_datetime(d["ts"], utc=True).dt.tz_localize(None) - pd.Timestamp("2026-11-01")).dt.total_seconds() // 3600
            parts.append(d[d["mkt"] > 0])
        if not parts:
            return {}
        d = pd.concat(parts, ignore_index=True)
        g = d.groupby("item")
        d = d[(g["n"].transform("median") >= LIQ_N) & (g["qty"].transform("median") >= LIQ_QTY)]
        wide[h] = np.log(d.pivot_table(index="item", columns="t", values="mkt", aggfunc="last"))
    items = wide[home].index.intersection(wide[other].index).intersection(wide[far].index)
    seen = sorted(set(wide[home].columns) & set(wide[other].columns) & set(wide[far].columns))
    if len(items) < 50 or len(seen) < 3 * lag:
        return {"items": int(len(items)), "hours": len(seen)}
    hours = np.arange(int(seen[0]), int(seen[-1]) + 1)            # every hour in a row, so a shift is a time step
    lp = {h: wide[h].reindex(index=items, columns=hours).to_numpy() for h in wide}

    def past(m: np.ndarray) -> np.ndarray:
        out = np.full_like(m, np.nan)
        out[:, lag:] = m[:, lag:] - m[:, :-lag]
        return out

    def stack(me: int, them: int) -> pd.DataFrame:
        a = lp[me]
        ahead = np.full_like(a, np.nan)
        ahead[:, :-lag] = a[:, lag:] - a[:, :-lag]
        gap = a - lp[them]
        gap = gap - np.nanmean(gap[:, :lag], axis=1, keepdims=True)
        gap[:, :lag] = np.nan                                     # the hours that set the usual gap don't count
        return pd.DataFrame({"item": np.repeat(items.to_numpy(), len(hours)), "day": np.tile(hours, len(items)),
                             "house": me, "y": ahead.ravel(), "own": past(a).ravel(), "other": past(lp[them]).ravel(),
                             "far": past(lp[far]).ravel(), "gap": gap.ravel()})      # "day" holds the hour

    out = {"items": int(len(items)), "hours": len(seen), "lag_hours": lag}
    for me, them, label in ((home, other, f"{home} after {other}"), (other, home, f"{other} after {home}")):
        f = stack(me, them)
        out[label] = {"moves": ols(f, "y", ["own", "other", "far"], cluster="item"),
                      "gap": ols(f, "y", ["gap"], cluster="item")}
    return out


def test_days(store, recipes: list[dict], vendor: dict, meta: dict, house: int = 114) -> dict:
    """House 114's daily history: the cost study that already exists (costpush.py), rerun, plus quantity changes."""
    from wowgold import auctionator, costpush

    daily = store.load_daily(house, months=24)
    bf = auctionator.as_daily(auctionator.load_backfill(store), daily)
    if not bf.empty:
        daily = pd.concat([daily, bf], ignore_index=True).sort_values(["item", "day"]).reset_index(drop=True)
    g, P = costpush.build_graph(recipes), costpush.panels(daily)
    if P is None:
        return {"verdict": "no data"}
    C = costpush.costs(P, g, vendor)
    st = costpush.study(P, C, meta, {})
    out = {"verdict": st.get("verdict"), "days": st.get("days"), "products": st.get("products"), "noise": st.get("noise")}
    for h in costpush.HORIZONS:
        push, pull = (st.get("push") or {}).get(h) or {}, (st.get("pull") or {}).get(h) or {}
        out[f"{h}d"] = {"cost_to_product": {"slope": ((push.get("fe") or {}).get("coef") or {}).get("x"),
                                            "range90": ((push.get("fe") or {}).get("ci90") or {}).get("x"), "event": push.get("event")},
                        "product_to_cost": {"slope": ((pull.get("fe") or {}).get("coef") or {}).get("x"),
                                            "range90": ((pull.get("fe") or {}).get("ci90") or {}).get("x"), "event": pull.get("event")}}
    # quantity changes, in the same gapped design: what was known by t-1 against the move from t on
    df = costpush.frame(P, C, meta, {})
    if df.empty or "qty_avg" not in daily:
        return out
    d = daily.assign(day=pd.to_datetime(daily["day"].astype(str)).dt.normalize(), q=pd.to_numeric(daily["qty_avg"], errors="coerce"))
    d = d[d["q"] > 0].drop_duplicates(["item", "day"], keep="last")
    lq = np.log(d.pivot(index="item", columns="day", values="q").reindex(columns=P.days))
    k = costpush.K_DAYS
    dq = (lq.shift(1, axis=1) - lq.shift(1 + k, axis=1))            # the change over k days ending t-1
    main = {p: max(parts, key=lambda x: x[2])[0] for p, parts in C.shares.items() if parts}
    tcol = {i: c for i, c in enumerate(P.days)}

    def look(item, t):
        try:
            return float(dq.at[int(item), tcol[int(t)]])
        except (KeyError, ValueError):
            return np.nan

    df["yq"] = [look(p, t) for p, t in zip(df["product"], df["t"])]
    df["xq"] = [look(main.get(int(p), -1), t) for p, t in zip(df["product"], df["t"])]
    for h in costpush.HORIZONS:
        fit = costpush.fe_ols(df, f"y{h}", ["x", "yp", "m", "xq", "yq"])
        rev = costpush.fe_ols(df, f"yr{h}", ["yp", "x", "m", "xq", "yq"])
        out[f"{h}d"]["with_quantity_changes"] = {
            "product": fit and {"slope": fit["coef"], "range90": fit["ci90"], "rows": fit["n"]},
            "cost": rev and {"slope": rev["coef"], "range90": rev["ci90"], "rows": rev["n"]}}
    return out


# ---------------------------------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--archives", required=True, help="directory of h<house>_<day>.csv.gz files (outside the repo)")
    ap.add_argument("--data", default=os.environ.get("WOWGOLD_DATA", "datastore"), help="a copy of the data branch")
    ap.add_argument("--out", help="write the full result here as JSON")
    ap.add_argument("--skip-days", action="store_true", help="skip the daily history of house 114")
    a = ap.parse_args()
    warnings.simplefilter("ignore", RuntimeWarning)
    store, meta, vendor, recipes = load_static(Path(a.data))
    F = load_archives(a.archives)
    R = add_state(crafted_rows(F, recipes, vendor, meta))
    res = {"data": {"houses": sorted(int(h) for h in F["house"].unique()),
                    "days": sorted(str(d.date()) for d in F["day"].unique()),
                    "crafted_rows": int(len(R)), "products": int(R["product"].nunique()),
                    "by_profession": {str(k): int(v) for k, v in R.groupby("profession")["product"].nunique().items()},
                    "sell_under_cost": round(float((np.log(R["pS"] * (1 - CUT)) < np.log(R["cS"])).mean()), 3)},
           "L1_level": test_levels(R), "L2_L3_L4_spread": test_spread(R), "L3_reagents": test_reagents(R, F),
           "X1_houses": test_realms(F, load_outcome_days(a.archives)), "W1_writs": test_writs(R, F, meta), "C1_clock": test_clock(a.archives),
           "B1_factions": test_factions(a.archives)}
    if not a.skip_days:
        res["D1_days"] = test_days(store, recipes, vendor, meta)
    text = json.dumps(res, indent=1, default=str)
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
