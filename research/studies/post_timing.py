#!/usr/bin/env python3
"""When, and for how long, to post the goods he sells (research/AGENDA.md H9 applied to his goods; wave 2's posting
work carried to every hour of three market days).

The question: with ten minutes a day at the keyboard, at which Phoenix hour should he post, for how long, how many
units at once, and when should a listing be pulled and posted again, to get the most per unit? The answer is
measured on his own goods: what he posted (his log) and what he gathers (herbs, leather, fish, meat and eggs, cloth).

What this reads
  --archives DIR  hourly all-items archives (`h<house>_<day>.csv.gz` from `archive-YYYY-MM`), outside the repository
  --data DIR      a copy of the data branch: his log (ledger/events) and the client item table (merchant prices)
  --raw DIR       optional: the raw pairs of house 114 (`raw114_<day>`, `rawb114_<day>`; only pairs an hour apart).
                  Two uses: the share of goods where a new listing came in AT the lowest price (a match: at one
                  price the newest sells first, so it passes him too) beside those under it, which the hourly rows
                  cannot tell apart; and, per kind, how much of the hourly count beyond the certain sales is whole
                  listings gone ahead of a certain fill (`chain_share`, through snapshot.diff_snapshots: needs the
                  package on the path)

What it measures (every hour of every house, pooled over his goods; ranges are 90%, resampling whole goods)
  tide       the lowest price at each Phoenix hour against its market day's median lowest price (log, per good,
             median over days and houses), and the share of a day's counted sales in each hour
  hazard     for a listing at the lowest price at hour t: the share where a listing under it appears within 1, 2,
             8 hours (`undercut_hazard`), and how deep the first one cuts; also only where the lowest is normal
             (within 25% of the good's median over the window)
  posts      a made-up post of q units at a normal lowest price at hour t, for 2, 8 or 24 hours, against the book as
             it happened (`simulate_posts`): first in line until passed, it takes the hour's sales while first;
             once passed it waits until the cheaper units are gone. q is in hours of the good's certain sales
             (0.5, 2, 8, 24). The sales are not known, so three readings, from few to many:
               sure   sold_sure only (units taken from a listing still there; measured from Nov 29 10:00 UTC), and
                      passed also by a probable match, nothing of the hour it is passed in
               mid    sold_sure plus the kind's chain share of the rest of the hourly count
               count  the hourly count (sold_lo; before Dec 1 the old walk, which counted cancelled walls)
             Per unit sold: what sold paid after the cut, less the deposits lost on what did not sell (those units
             go up again next session the same way), against the good's median lowest price; and the share sold.
  rules      by listing length, by size, by merchant value / price, by Phoenix hour; the best hour picked on one day
             and read on the other (count reading: the only one with two days); evening (7 pm to midnight Phoenix)
             against the other hours per day; relist at hour 2 against leave, for a 24-hour post passed in its first
             two hours (deposit lost, posted again first in line at the new lowest price)
Nothing raw is written: medians, shares and counts per hour, kind and length. `--sim-out` writes the per-post table
(derived numbers per good: keep it outside the repository).

Usage:  PYTHONPATH=src python research/studies/post_timing.py --archives /tmp/arch --data /tmp/ds [--raw /tmp/raw] \
            --out pt.json
"""
from __future__ import annotations

import argparse
import glob
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

DEPOSIT_RATE = {2: 0.05, 8: 0.20, 24: 0.60}      # of the merchant price per unit (src/wowgold/plan.py)
CUT = {116: 0.15, 117: 0.15}                     # the neutral houses; 5% elsewhere
PHOENIX = -7                                     # UTC-7, no daylight saving
DAY_START_UTC = 10                               # a market day starts 10:00 UTC (3 am Phoenix)
COLS = ["ts", "item", "min", "d5", "sold_lo", "sold_sure", "new_qty"]
# What he gathers at level 37-38 (Herbalism, Skinning, Fishing, his kills) and his alt's cloth: by client name
GATHERED = {
    "herb": ["Peacebloom", "Silverleaf", "Earthroot", "Mageroyal", "Briarthorn", "Swiftthistle", "Bruiseweed",
             "Stranglekelp", "Wild Steelbloom", "Grave Moss", "Kingsblood", "Liferoot", "Fadeleaf", "Goldthorn",
             "Khadgar's Whisker"],
    "leather": ["Light Leather", "Medium Leather", "Heavy Leather", "Thick Leather", "Light Hide", "Medium Hide",
                "Heavy Hide", "Ruined Leather Scraps"],
    "fish": ["Raw Brilliant Smallfish", "Raw Slitherskin Mackerel", "Raw Rainbow Fin Albacore", "Raw Bristle Whisker Catfish",
             "Raw Rockscale Cod", "Oily Blackmouth", "Firefin Snapper", "Raw Mithril Head Trout",
             "Raw Spotted Yellowtail", "Raw Sunscale Salmon", "Raw Redgill", "Raw Glossy Mightfish"],
    "meat": ["Small Egg", "Raptor Egg", "Giant Egg", "Red Wolf Meat", "Raptor Flesh", "Tiger Meat", "Mystery Meat",
             "Turtle Meat", "Crocolisk Meat", "Big Bear Meat", "Chunk of Boar Meat", "Boar Ribs", "Clam Meat"],
    "cloth": ["Linen Cloth", "Wool Cloth", "Silk Cloth", "Mageweave Cloth"],
}
SUBCLASS_KIND = {5: "cloth", 6: "leather", 8: "meat", 9: "herb"}


# ---------------------------------------------------------------- reading
def read_archives(arch: Path) -> pd.DataFrame:
    frames = []
    for p in sorted(glob.glob(str(arch / "h*_*.csv.gz"))):
        house = int(re.search(r"h(\d+)_", Path(p).name).group(1))
        d = pd.read_csv(p, usecols=lambda c: c in COLS)
        d["house"] = house
        frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    df["ts"] = pd.to_datetime(df["ts"], utc=True).dt.floor("h")
    return df


def read_items(data: Path) -> pd.DataFrame:
    rows = [json.loads(line) for line in open(data / "static" / "client" / "items.jsonl", encoding="utf-8")]
    t = pd.DataFrame(rows)[["id", "n", "s", "c", "sc"]].rename(columns={"id": "item", "n": "name", "s": "vendor"})
    return t.drop_duplicates("item").set_index("item")


def his_posts(data: Path) -> pd.DataFrame:
    rows = []
    for p in sorted(glob.glob(str(data / "ledger" / "events" / "*.jsonl"))):
        for line in open(p, encoding="utf-8"):
            e = json.loads(line)
            if e.get("e") == "post" and "item" in e:
                rows.append({"item": int(e["item"]), "qty": int(e.get("qty") or 1), "unit": e.get("unit"), "t": e["t"]})
    return pd.DataFrame(rows, columns=["item", "qty", "unit", "t"])


def his_goods(items: pd.DataFrame, posts: pd.DataFrame, min_units: int = 5) -> pd.DataFrame:
    """His goods: what he gathers (GATHERED) and anything he posted min_units or more of. kind from the list, else
    from the client's trade-goods subclass, else 'other' (potions, ammunition, crafted goods)."""
    by_name = {n: i for i, n in items["name"].items()}
    kind = {}
    for k, names in GATHERED.items():
        for n in names:
            if n in by_name:
                kind[by_name[n]] = k
    units = posts.groupby("item")["qty"].sum() if len(posts) else pd.Series(dtype=float)
    for i, u in units.items():
        if u >= min_units and i in items.index and i not in kind:
            r = items.loc[i]
            kind[i] = SUBCLASS_KIND.get(int(r["sc"]), "other") if int(r["c"]) == 7 else "other"
    g = pd.DataFrame({"item": list(kind), "kind": list(kind.values())}).set_index("item")
    g["name"] = items["name"].reindex(g.index)
    g["vendor"] = items["vendor"].reindex(g.index).fillna(0).astype(float)
    g["his_units"] = units.reindex(g.index).fillna(0).astype(int)
    return g


# ---------------------------------------------------------------- the panel
def panel(df: pd.DataFrame, house: int, items) -> dict:
    """items x hours arrays for one house over the hours the archive covers (NaN where the good was not listed;
    sales unknown or not measured as 0)."""
    d = df[(df["house"] == house) & df["item"].isin(items)]
    hours = pd.date_range(df["ts"].min(), df["ts"].max(), freq="h")
    idx = pd.Index(sorted(set(d["item"])), name="item")
    out = {"items": np.asarray(idx), "ts": hours, "house": house}
    for c in ("min", "d5", "sold_lo", "sold_sure", "new_qty"):
        m = d.pivot_table(index="item", columns="ts", values=c, aggfunc="first").reindex(index=idx, columns=hours)
        a = m.to_numpy(dtype=float)
        if c != "min" and c != "d5":
            a = np.where(a < 0, np.nan, a)
        out[c] = a
    for c in ("sold_lo", "sold_sure", "new_qty"):
        out[c] = np.nan_to_num(out[c], nan=0.0)
    return out


def phoenix_hour(ts) -> np.ndarray:
    return ((pd.DatetimeIndex(ts).hour + PHOENIX) % 24).to_numpy()


def market_day(ts) -> np.ndarray:
    t = pd.DatetimeIndex(ts) - pd.Timedelta(hours=DAY_START_UTC)
    return t.strftime("%Y-%m-%d").to_numpy()


# ---------------------------------------------------------------- the hazard
def undercut_hazard(mins: np.ndarray, horizons=(1, 2, 8)) -> dict:
    """For every good i and hour t with a lowest price, the first k in 1..H with mins[i, t+k] < mins[i, t]
    (a listing under it came in; a good not listed at t+k counts as nobody under it). Only (i, t) with all H
    hours after t inside the window are counted for horizon H.

    Returns first_k (items x hours, NaN = none within the longest horizon or not counted), depth at the first
    undercut (1 - new low / old low), and for each horizon the share of counted (i, t) undercut within it."""
    n, T = mins.shape
    H = max(horizons)
    first = np.full((n, T), np.nan)
    depth = np.full((n, T), np.nan)
    for k in range(H, 0, -1):          # from far to near, so the nearest undercut wins
        a, b = mins[:, : T - k], mins[:, k:]
        hit = np.zeros((n, T), bool)
        with np.errstate(invalid="ignore"):
            hit[:, : T - k] = b < a
        first[hit] = k
        depth[hit] = (1 - b / a)[hit[:, : T - k]]
    out = {"first_k": first, "depth": depth}
    for h in horizons:
        ok = ~np.isnan(mins)
        ok[:, T - h:] = False
        hit = ok & (first <= h)
        out[h] = (int(hit.sum()), int(ok.sum()))
    return out


# ---------------------------------------------------------------- made-up posts
def simulate_posts(mins: np.ndarray, sales: np.ndarray, new_qty: np.ndarray, t: int, D: int, q: np.ndarray,
                   cautious: bool = False) -> np.ndarray:
    """Units of a post of q[i] units at mins[i, t], listed right after snapshot t for D hours, that sell (per good).

    The post is first in line until it is passed; while first it takes each hour's sales (sales[:, t+k] are the
    units sold between snapshots t+k-1 and t+k), up to what is left of it. It is passed by a listing under its
    price (the lowest at t+k under it) and, when `cautious`, also by a probable match (the lowest equal to it and
    new units listed that hour: at one price the newest sells first). Of the hour it is passed in it takes half
    the sales, none when `cautious`. Once passed it waits until the lowest listing stands above its price again
    (the cheaper units gone, or nothing listed), then it is first again. Hours after the window are not counted."""
    T = mins.shape[1]
    L = mins[:, t]
    rem = q.astype(float).copy()
    front = np.ones(len(L), bool)
    got = np.zeros(len(L))
    for k in range(1, D + 1):
        if t + k >= T:
            break
        m = mins[:, t + k]
        with np.errstate(invalid="ignore"):
            passed = m < L
            if cautious:
                passed = passed | ((m == L) & (new_qty[:, t + k] > 0))
            back = np.isnan(m) | (m > L)
        share = np.where(passed, 0.0 if cautious else 0.5, 1.0)
        take = np.where(front, np.minimum(rem, sales[:, t + k] * share), 0.0)
        got += take
        rem -= take
        front = np.where(passed, False, front | back)
    return np.where(np.isnan(L), np.nan, got)


def raw_pairs(raw: Path):
    """The raw pairs of house 114 whose two snapshots carry their time and are an hour apart (the files before Nov 29
    carry none: the second of those is not the next hour)."""
    for a_path in sorted(glob.glob(str(raw / "raw114_*.csv.gz"))):
        b_path = a_path.replace("raw114_", "rawb114_")
        if not Path(b_path).exists():
            continue
        a, b = pd.read_csv(a_path), pd.read_csv(b_path)
        if "ts" not in a or "ts" not in b or a.empty or b.empty:
            continue
        ta, tb = pd.Timestamp(a["ts"].iloc[0]), pd.Timestamp(b["ts"].iloc[0])
        if abs((tb - ta) / pd.Timedelta(hours=1) - 1) <= 0.1:
            yield a, b, tb


def chain_share(raw: Path, items, kinds: pd.Series, hourly: pd.DataFrame) -> dict:
    """Per kind, on the raw pairs of house 114 that are an hour apart: whole listings gone ahead of a certain fill
    (snapshot.diff_snapshots' sold_chain: the buyer went through them unless they were cancelled first) as a share
    of what the hourly count put beyond the certain sales that hour (sold_lo - sold_sure of the hourly row)."""
    from wowgold.snapshot import diff_snapshots
    num, den = {}, {}
    for a, b, tb in raw_pairs(raw):
        r = diff_snapshots(a, b).per_item
        r = r[r.index.isin(items)]
        h = hourly[(hourly["house"] == 114) & (hourly["ts"] == tb.floor("h"))].set_index("item")
        rest = (h["sold_lo"] - h["sold_sure"]).clip(lower=0).reindex(r.index).fillna(0)
        for k, g in r.groupby(kinds.reindex(r.index).to_numpy()):
            num[k] = num.get(k, 0) + float(g["sold_chain"].sum())
            den[k] = den.get(k, 0) + float(rest.reindex(g.index).sum())
    return {k: min(1.0, num[k] / den[k]) for k in num if den[k] > 0}


SIZES = (0.5, 2, 8, 24)                         # a post's units in hours of the good's certain sales
EVENING = (19, 20, 21, 22, 23, 0)                  # Phoenix hours: the evening window (chosen on Nov 28-29, count)
READINGS = ("sure", "mid", "count")
VR_BINS, VR_LABELS = [0, 0.05, 0.1, 0.2, 0.4, 100], ["<5%", "5-10%", "10-20%", "20-40%", ">40%"]


def steady(g: pd.DataFrame) -> dict:
    """Per unit sold, against the good's median lowest price: (what sold paid after the cut - deposits lost) / units
    sold, the units that did not sell going up again next session the same way; and the share sold per post."""
    sold = g["got"].sum()
    return {"per_sold": round(float((g["rev"].sum() - g["lost"].sum()) / sold), 4) if sold else None,
            "fill": round(float(sold / g["q"].sum()), 4), "posts": int(len(g))}


def table(g: pd.DataFrame, keys: list) -> dict:
    return {"|".join(map(str, k if isinstance(k, tuple) else (k,))): steady(x)
            for k, x in g.groupby(keys, observed=True)}


def per_item(g: pd.DataFrame, what: str) -> pd.Series:
    return pd.Series({i: steady(x)[what] for i, x in g.groupby("item")}, dtype=float)


def best_hour_held_out(s: pd.DataFrame) -> dict:
    """The Phoenix hour with the most per unit sold on all full days but one, kept as a three-hour window around it,
    read on the day left out against posting at any hour: per good, then the mean over goods (90% range)."""
    out = {}
    for reading, r in s.groupby("reading"):
        res = []
        for d in sorted(r["day"].unique()):
            fit, test = r[r["day"] != d], r[r["day"] == d]
            if fit.empty:
                continue
            hours = fit.groupby("phx").apply(lambda x: steady(x)["per_sold"] or -9.0)
            best = int(hours.idxmax())
            win = test[test["phx"].isin([(best + j) % 24 for j in (-1, 0, 1)])]
            gain = (per_item(win, "per_sold") - per_item(test, "per_sold")).dropna()
            fill = (per_item(win, "fill") - per_item(test, "fill")).dropna()
            res.append({"left_out": d, "best_fit_hour": best, "gain_per_sold": round(float(gain.mean()), 4),
                        "range": boot(gain.to_numpy(), gain.index.to_numpy()),
                        "fill_change": round(float(fill.mean()), 4), "goods": int(len(gain))})
        out[reading] = res
    return out


# ---------------------------------------------------------------- the raw pairs
def raw_match_share(raw: Path, items) -> dict:
    """In each raw pair of house 114 (about an hour apart): per good with a listing in the first snapshot, did a new
    listing (id absent from the first) come in under the lowest, or at it? Counts of goods."""
    res = {"pairs": 0, "goods": 0, "under": 0, "at_or_under": 0}
    for a, b, _ in raw_pairs(raw):
        a, b = a[a["item"].isin(items)], b[b["item"].isin(items)]
        low = a.groupby("item")["unit"].min()
        new = b[~b["id"].isin(set(a["id"]))]
        new = new[new["item"].isin(low.index)]
        nl = new["unit"].to_numpy() - low.reindex(new["item"]).to_numpy()
        under = set(new["item"][nl < 0])
        at = set(new["item"][nl <= 0])
        res["pairs"] += 1
        res["goods"] += len(low)
        res["under"] += len(under)
        res["at_or_under"] += len(at)
    return res


# ---------------------------------------------------------------- statistics
def boot(values: np.ndarray, groups: np.ndarray, reps: int = 400, seed: int = 5) -> list:
    """90% range of the mean, resampling whole groups (goods)."""
    v = pd.Series(values).groupby(groups).agg(["sum", "count"])
    s, c = v["sum"].to_numpy(), v["count"].to_numpy()
    if len(s) < 2:
        return [float("nan")] * 2
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(s), (reps, len(s)))
    est = s[draws].sum(1) / np.maximum(c[draws].sum(1), 1)
    return [round(float(x), 4) for x in np.percentile(est, [5, 95])]


# ---------------------------------------------------------------- the study
def run(arch: Path, data: Path, raw: Path | None) -> dict:
    df = read_archives(arch)
    items = read_items(data)
    posts = his_posts(data)
    goods = his_goods(items, posts)
    houses = sorted(df["house"].unique())
    panels = [panel(df, h, goods.index) for h in houses]
    ts = panels[0]["ts"]
    T = len(ts)
    phx, mday = phoenix_hour(ts), market_day(ts)
    out = {"hours": T, "first": str(ts[0]), "last": str(ts[-1]), "houses": [int(h) for h in houses],
           "goods": int(len(goods)), "kinds": goods["kind"].value_counts().to_dict()}

    # ---- tide: lowest against the market day's median, and sales by Phoenix hour
    recs = []
    for p in panels:
        lm = np.log(p["min"])
        for d in np.unique(mday):
            cols = mday == d
            if cols.sum() < 20:      # a partial market day says nothing about its own median
                continue
            med = np.nanmedian(lm[:, cols], axis=1, keepdims=True)
            dev = lm[:, cols] - med
            s = p["sold_lo"][:, cols]
            ss = p["sold_sure"][:, cols]
            tot = s.sum(1, keepdims=True)
            for j, h in enumerate(phx[cols]):
                for i, it in enumerate(p["items"]):
                    if np.isnan(dev[i, j]):
                        continue
                    recs.append((p["house"], d, int(it), int(h), dev[i, j], s[i, j], ss[i, j], tot[i, 0]))
    tide = pd.DataFrame(recs, columns=["house", "day", "item", "phx", "dev", "sold", "sure", "daysold"])
    tide["kind"] = goods["kind"].reindex(tide["item"]).to_numpy()
    tide["share"] = np.where(tide["daysold"] > 0, tide["sold"] / tide["daysold"].where(tide["daysold"] > 0), np.nan)
    by_item_hour = tide.groupby(["item", "phx"])["dev"].median().unstack()
    pooled = {}
    for h in range(24):
        col = by_item_hour[h].dropna()
        sh = tide[tide["phx"] == h]
        pooled[h] = {"dev_med": round(float(col.median()), 4), "dev_mean": round(float(col.mean()), 4),
                     "dev_range": boot(col.to_numpy(), col.index.to_numpy()),
                     "sales_share": round(float(sh["share"].mean()), 4),
                     "sure_per_good_hour": round(float(sh["sure"].mean()), 2)}
    out["tide_by_phoenix_hour"] = pooled
    kinds = {}
    for k, g in tide.groupby("kind"):
        bih = g.groupby(["item", "phx"])["dev"].median().unstack()
        kinds[k] = {int(h): round(float(bih[h].median()), 4) for h in bih.columns}
    out["tide_by_kind"] = kinds
    house114 = tide[tide["house"] == 114].groupby(["item", "phx"])["dev"].median().unstack()
    out["tide_114"] = {int(h): round(float(house114[h].median()), 4) for h in house114.columns}

    # ---- hazard
    hz_rows = []
    for p in panels:
        hz = undercut_hazard(p["min"], (1, 2, 8))
        first, depth = hz["first_k"], hz["depth"]
        ref = np.nanmedian(p["min"], axis=1)
        for i, it in enumerate(p["items"]):
            for t in range(T - 8):
                if np.isnan(p["min"][i, t]):
                    continue
                f = first[i, t]
                hz_rows.append((p["house"], int(it), int(phx[t]), f if f == f else 99,
                                depth[i, t] if f == f else np.nan, p["min"][i, t] / ref[i]))
    hz = pd.DataFrame(hz_rows, columns=["house", "item", "phx", "k", "depth", "rel"])
    hz["kind"] = goods["kind"].reindex(hz["item"]).to_numpy()


    def hz_summary(g):
        r = {f"u{h}h": round(float((g["k"] <= h).mean()), 3) for h in (1, 2, 8)}
        d8 = g.loc[g["k"] <= 8, "depth"]
        r["depth8_med"] = round(float(d8.median()), 4) if len(d8) else None
        r["depth8_share_1c_or_1pct"] = round(float((d8 <= 0.01).mean()), 3) if len(d8) else None
        r["depth8_over_5pct"] = round(float((d8 > 0.05).mean()), 3) if len(d8) else None
        r["n"] = int(len(g))
        return r

    out["hazard_all"] = hz_summary(hz)
    for h in (1, 2, 8):
        out["hazard_all"][f"u{h}h_range"] = boot((hz["k"] <= h).to_numpy(float), hz["item"].to_numpy())
    out["hazard_by_kind"] = {k: hz_summary(g) for k, g in hz.groupby("kind")}
    out["hazard_by_phoenix_hour"] = {int(h): hz_summary(g) for h, g in hz.groupby("phx")}
    out["hazard_114"] = hz_summary(hz[hz["house"] == 114])
    normal = hz[(hz["rel"] >= 0.75) & (hz["rel"] <= 1.25)]
    out["hazard_normal_low"] = hz_summary(normal)       # a lowest price within 25% of the good's window median
    out["hazard_normal_low_by_kind"] = {k: hz_summary(g) for k, g in normal.groupby("kind")}
    if raw is not None:
        out["raw_match_share"] = raw_match_share(raw, set(goods.index))

    # ---- made-up posts: at a normal lowest price (0.75 to 1.25 of the good's window median; outside it the frozen
    # posting rule decides, not the clock), goods with a certain sale every four hours or more. Sizes are hours of
    # the good's certain sales. Three readings of the sales (see the module docstring): sure, mid, count
    full_days = {d for d in np.unique(mday) if (mday == d).sum() >= 20}
    chain = chain_share(raw, set(goods.index), goods["kind"], df) if raw is not None else {}
    out["chain_share_by_kind"] = {k: round(v, 3) for k, v in chain.items()}
    rows, relist = [], []
    for p in panels:
        vendor = goods["vendor"].reindex(p["items"]).to_numpy()
        kinds = goods["kind"].reindex(p["items"]).to_numpy()
        ref = np.nanmedian(p["min"], axis=1)
        cover = np.where(p["sold_sure"].sum(0) > 0)[0]
        s0 = int(cover[0]) if len(cover) else T
        rate = p["sold_sure"][:, s0:].sum(1) / max(1, T - s0)       # certain units an hour
        c = np.array([chain.get(k, np.nan) for k in kinds])
        sales = {"sure": p["sold_sure"], "count": p["sold_lo"]}
        if chain:
            sales["mid"] = p["sold_sure"] + np.nan_to_num(c)[:, None] * (p["sold_lo"] - p["sold_sure"]).clip(0)
        cut = CUT.get(p["house"], 0.05)
        first2 = undercut_hazard(p["min"], (2,))["first_k"]
        for t in range(0, T - 24):
            if mday[t] not in full_days:
                continue
            L = p["min"][:, t]
            with np.errstate(invalid="ignore"):
                ok = (rate >= 0.25) & (L >= 0.75 * ref) & (L <= 1.25 * ref)
            for reading, sal in sales.items():
                if reading != "count" and t + 1 < s0:
                    continue
                cautious = reading == "sure"
                for D in (2, 8, 24):
                    for hs in SIZES:
                        q = np.maximum(1.0, np.round(rate * hs))
                        got = simulate_posts(p["min"], sal, p["new_qty"], t, D, q, cautious)
                        for i in np.where(ok)[0]:
                            rows.append((p["house"], int(p["items"][i]), int(phx[t]), mday[t], D, hs, reading,
                                         q[i], got[i], got[i] * L[i] * (1 - cut) / ref[i],
                                         DEPOSIT_RATE[D] * vendor[i] * (q[i] - got[i]) / ref[i], vendor[i] / L[i]))
                # relist or leave: a 24 h post of 2 hours of certain sales passed within 2 hours. Leave: what it
                # sells in hours 3 to 24. Relist at hour 2: its deposit is lost, the rest goes up again at the new
                # lowest price for 24 hours (its first 22 counted), first in line
                q = np.maximum(1.0, np.round(rate * 2))
                g2 = simulate_posts(p["min"], sal, p["new_qty"], t, 2, q, cautious)
                g24 = simulate_posts(p["min"], sal, p["new_qty"], t, 24, q, cautious)
                rem = q - g2
                L2 = p["min"][:, t + 2]
                g_re = simulate_posts(p["min"], sal, p["new_qty"], t + 2, 22, rem, cautious)
                for i in np.where(ok & (first2[:, t] <= 2) & (rem > 0) & ~np.isnan(L2))[0]:
                    dep = DEPOSIT_RATE[24] * vendor[i]
                    leave = (g24[i] - g2[i]) * L[i] * (1 - cut) - dep * (rem[i] - (g24[i] - g2[i]))
                    re = g_re[i] * L2[i] * (1 - cut) - dep * rem[i] - dep * (rem[i] - g_re[i])
                    relist.append((reading, int(p["items"][i]), leave / rem[i] / ref[i], re / rem[i] / ref[i],
                                   1 - L2[i] / L[i], (g24[i] - g2[i]) / rem[i], g_re[i] / rem[i], vendor[i] / L[i]))
    sim = pd.DataFrame(rows, columns=["house", "item", "phx", "day", "D", "hs", "reading", "q", "got", "rev",
                                      "lost", "vr"])
    sim["kind"] = goods["kind"].reindex(sim["item"]).to_numpy()
    sim["vr_bin"] = pd.cut(sim["vr"], VR_BINS, labels=VR_LABELS)
    sim["evening"] = sim["phx"].isin(EVENING)
    out["sim"] = {"goods": int(sim["item"].nunique()),
                  "post_hours_by_reading": {r: int(g["phx"].size // (3 * len(SIZES)))
                                            for r, g in sim.groupby("reading")},
                  "days_by_reading": {r: sorted(g["day"].unique()) for r, g in sim.groupby("reading")}}
    out["by_length"] = table(sim[sim["hs"] == 2], ["reading", "D"])
    out["by_size_24h"] = table(sim[sim["D"] == 24], ["reading", "hs"])
    out["by_size_8h"] = table(sim[sim["D"] == 8], ["reading", "hs"])
    out["by_length_kind"] = table(sim[sim["hs"] == 2], ["reading", "kind", "D"])
    out["by_length_vr"] = table(sim[sim["hs"] == 2], ["reading", "vr_bin", "D"])
    for D in (2, 8, 24):
        out[f"by_hour_{D}h"] = table(sim[(sim["D"] == D) & (sim["hs"] == 2)], ["reading", "phx"])
    s24 = sim[(sim["D"] == 24) & (sim["hs"] == 2)]
    out["best_hour_held_out"] = best_hour_held_out(s24[s24["reading"] == "count"])
    ev = {}
    for (reading, day), g in s24.groupby(["reading", "day"]):
        e, o = g[g["evening"]], g[~g["evening"]]
        dp = (per_item(e, "per_sold") - per_item(o, "per_sold")).dropna()
        df_ = (per_item(e, "fill") - per_item(o, "fill")).dropna()
        ev[f"{reading}|{day}"] = {"per_sold_gain": round(float(dp.mean()), 4),
                                  "range": boot(dp.to_numpy(), dp.index.to_numpy()),
                                  "fill_gain": round(float(df_.mean()), 4),
                                  "fill_range": boot(df_.to_numpy(), df_.index.to_numpy()), "goods": int(len(dp))}
    out["evening_vs_other"] = ev

    rl = pd.DataFrame(relist, columns=["reading", "item", "leave", "relist", "depth", "leave_fill", "relist_fill",
                                       "vr"])
    rl["cut"] = np.where(rl["depth"] <= 0.03, "cut 3% or less", "cut over 3%")
    rl["vr_bin"] = pd.cut(rl["vr"], [0, 0.2, 100], labels=["merchant under 20%", "merchant 20% or more"])
    res = {}
    for keys, g in rl.groupby(["reading", "cut", "vr_bin"], observed=True):
        d = (g["relist"] - g["leave"]).to_numpy()
        res["|".join(map(str, keys))] = {"n": int(len(g)), "relist_minus_leave": round(float(d.mean()), 4),
                                         "range": boot(d, g["item"].to_numpy()),
                                         "leave_fill": round(float(g["leave_fill"].mean()), 3),
                                         "relist_fill": round(float(g["relist_fill"].mean()), 3)}
    out["relist_or_leave"] = res
    out["_sim"] = sim

    # his own clock: when he posts (Phoenix hour)
    if len(posts):
        ph = ((pd.to_datetime(posts["t"], unit="s", utc=True).dt.hour + PHOENIX) % 24)
        out["his_post_hours"] = {int(k): int(v) for k, v in ph.value_counts().sort_index().items()}
        pdays = pd.to_datetime(posts["t"], unit="s", utc=True).dt.date.nunique()
        out["his_post_days"] = int(pdays)
    out["_sim"] = sim   # dropped before writing; for main() and the private picks
    out["_goods"] = goods
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--archives", required=True, type=Path)
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--raw", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--sim-out", type=Path, help="optional: the per-post table (derived, keep outside the repository)")
    a = ap.parse_args()
    res = run(a.archives, a.data, a.raw)
    sim, goods = res.pop("_sim"), res.pop("_goods")
    if a.sim_out:
        sim.to_pickle(a.sim_out)
        goods.to_pickle(a.sim_out.with_suffix(".goods.pkl"))
    text = json.dumps(res, indent=1, default=str)
    if a.out:
        a.out.write_text(text, encoding="utf-8")
    print(text[:6000])


if __name__ == "__main__":
    main()
