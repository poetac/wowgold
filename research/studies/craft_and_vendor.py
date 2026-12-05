#!/usr/bin/env python3
"""Crafting and the merchant: margins that cannot lose (or lose little) on one house.

Four questions, all on one house (the owner's, 114) and every hour of the archive's market days:
  1 floor   craft to a merchant: recipes whose product a merchant buys for more than the reagents cost at the
            house's lowest listings (reagents a merchant sells at the merchant's price). No market risk at all.
  2 craft   craft to the auction house: the product's usual lowest listing after the 5% cut against the reagents,
            with its sales a day, the deposit, and the worst case (nothing sells: the product goes to a merchant).
  3 under   listings below what a merchant pays for them: how often, at which hour of the owner's day, how much
            silver each one holds, and how long it stays (hour by hour, and listing by listing on the raw pairs).
  4 resell  goods a merchant sells that list above the merchant's price after the cut and the deposit.

What this reads
  --archives DIR  the hourly all-items archives h<house>_<day>.csv.gz (release archive-YYYY-MM), outside the repo
  --raw DIR       optional: raw snapshots raw<house>_<day>.csv.gz / rawb<house>_<day>.csv.gz (every listing; the
                  first two snapshots of a market day) for exact depth and listing-level persistence
  --data DIR      a copy of the data branch (items, merchant prices, recipes, ledger/inventory.json for the recipes
                  and skills his characters have)

Prices: the merchant's buying price is trusted only from the game client, Forever's client tables or Blizzard's
API (metadata.trusted_vendor). A merchant's selling price comes from static/vendor_prices.json (the open dataset:
present when some merchant sells the item; which merchant and faction it does not say, so every line that leans
on one is marked). The deposit is plan.deposit (a share of the merchant's buying price by listing length).

Usage:  python research/studies/craft_and_vendor.py --archives /tmp/arch --raw /tmp/raw --data /tmp/ds --out /tmp/cv.json
Derived numbers only: the output names items and prices, so it stays outside the public repository.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

CUT = 0.05
DEPOSIT_RATE = {2: 0.05, 8: 0.20, 24: 0.60}   # plan.DEPOSIT_RATE (kept here so the margin tests need no package)
PHOENIX = -7                                  # UTC offset of the owner's clock
BANDS = ((0.25, "d25"), (0.10, "d10"), (0.05, "d5"))
SESSION_CRAFTS = (40, 100, 200)               # crafts in one sitting: a stack or two, about 5 and 10 minutes
LOOK_ITEMS = 10                               # what a 10-minute look at the auction house can buy: about ten goods
WORTH_A_CLICK = 20                            # copper: a listing gaining less than this is not worth its click and bag slot


# ---------------------------------------------------------------------------------------------- margins
def deposit(qty: int, vendor_sell: float, hours: int) -> int:
    """The auction deposit: floor(merchant buying price x quantity x rate), at least 1c (plan.deposit)."""
    return max(1, int(qty * max(0.0, float(vendor_sell or 0)) * DEPOSIT_RATE[hours]))


def ah_net(price: float, qty: int = 1, vendor_sell: float = 0, hours: int = 2, p_sell: float = 1.0,
           cut: float = CUT) -> float:
    """What a post of `qty` at `price` each brings, on average, with probability `p_sell` that it sells: the price
    less the cut when it sells (the deposit comes back), the deposit lost when it does not (the goods come back)."""
    dep = deposit(qty, vendor_sell, hours)
    return p_sell * price * qty * (1 - cut) - (1 - p_sell) * dep


def craft_to_vendor(vendor_sell: float, made: float, reagent_cost: float) -> float:
    """Copper gained per craft when every product goes to a merchant: no cut, no deposit, no market."""
    return float(vendor_sell) * float(made) - float(reagent_cost)


def craft_to_ah(low: float, made: float, reagent_cost: float, vendor_sell: float = 0, hours: int = 2) -> dict:
    """Per craft: `sold` if every product sells at `low` (the cut taken, the deposit returned) and `worst` if none
    sells: the deposit is lost and each product goes to a merchant."""
    made = float(made)
    sold = low * made * (1 - CUT) - reagent_cost
    worst = float(vendor_sell or 0) * made - reagent_cost - deposit(int(round(made)), vendor_sell, hours)
    return {"sold": sold, "worst": worst}


def walk_cost(book: list[tuple[float, int]], n: int) -> float | None:
    """What n units cost bought cheapest first from a book of (unit price, quantity); None if the book is short."""
    left, total = int(n), 0.0
    for price, q in sorted(book):
        take = min(left, int(q))
        total += take * price
        left -= take
        if left <= 0:
            return total
    return None if left > 0 else total


def under_vendor_value(book: list[tuple[float, int]], vendor_sell: float) -> tuple[int, float]:
    """Units listed under the merchant's price and the copper a merchant would pay over their cost."""
    units, gain = 0, 0.0
    for price, q in book:
        if price < vendor_sell:
            units += int(q)
            gain += (vendor_sell - price) * int(q)
    return units, gain


def batch_cost(books: dict[int, list[tuple[float, int]]], reagents: list[tuple[int, float]],
               vendor_reagents: dict[int, float], k: int) -> float | None:
    """The reagents of k crafts: auction reagents bought cheapest first, merchant-sold ones at the merchant's price
    without limit. None when the book runs out."""
    total = 0.0
    for i, q in reagents:
        if i in vendor_reagents:
            total += vendor_reagents[i] * q * k
            continue
        c = walk_cost(books.get(i, []), int(np.ceil(q * k)))
        if c is None:
            return None
        total += c
    return total


def max_crafts_to_vendor(books: dict[int, list[tuple[float, int]]], reagents: list[tuple[int, float]],
                         vendor_reagents: dict[int, float], value_per_craft: float, cap: int = 2000) -> tuple[int, float]:
    """How many crafts still pay a merchant when the auction reagents are bought cheapest first, and their total
    gain: crafting stops at the first craft that would gain nothing."""
    def cost(k: int) -> float | None:
        return batch_cost(books, reagents, vendor_reagents, k)

    best_k, best_gain, prev = 0, 0.0, 0.0
    k = 1
    while k <= cap:
        c = cost(k)
        if c is None:
            break
        if c - prev >= value_per_craft:     # this craft gains nothing at a merchant
            break
        best_k, best_gain, prev = k, k * value_per_craft - c, c
        k += 1
    return best_k, best_gain


# ---------------------------------------------------------------------------------------------- loading
def load_hourly(directory: str, house: int) -> pd.DataFrame:
    parts = []
    for p in sorted(glob.glob(os.path.join(directory, f"h{house}_*.csv.gz"))):
        d = pd.read_csv(p, usecols=["ts", "item", "n", "qty", "min", "mkt", "d5", "d10", "d25", "cost10",
                                    "sold_lo", "sold_hi"])
        d["day"] = re.search(r"_(\d{4}-\d{2}-\d{2})", p).group(1)
        parts.append(d)
    if not parts:
        raise SystemExit(f"no archives for house {house} in {directory}")
    h = pd.concat(parts, ignore_index=True)
    h["t"] = pd.to_datetime(h["ts"], utc=True).dt.floor("h")
    h["phx"] = (h["t"].dt.hour + PHOENIX) % 24
    return h[h["min"] > 0]


def load_raw(directory: str | None, house: int) -> dict[str, pd.DataFrame]:
    out = {}
    if not directory:
        return out
    for p in sorted(glob.glob(os.path.join(directory, f"raw*{house}_*.csv.gz"))):
        d = pd.read_csv(p)
        out[os.path.basename(p).split(".")[0]] = d[d["unit"] > 0]
    return out


def load_static(data: Path):
    from wowgold import metadata
    from wowgold.store import Store

    store = Store(data, Path(os.environ.get("WOWGOLD_CACHE", "/tmp/wowgold-study-cache")))
    meta = metadata.apply_client_vendor(store.load_items_meta(), store)
    sell = metadata.trusted_vendor(meta)
    buy = {int(k): float(v) for k, v in (store.read_json("static/vendor_prices.json", {}) or {}).items() if v}
    recipes = metadata.load_recipes(store)
    inv = store.read_json("ledger/inventory.json", {}) or {}
    return meta, sell, buy, recipes, inv


def recipe_table(recipes: list[dict]) -> list[dict]:
    """Forever's recipes (Blizzard's API) with the skill and recipe item the Classic dataset gives the same product."""
    classic = {}
    for r in recipes:
        if r.get("source") == "wow-classic-items" and r.get("crafted_item"):
            classic.setdefault(int(r["crafted_item"]), r)
    out = []
    for r in recipes:
        if r.get("source") == "wow-classic-items" or not r.get("crafted_item") or not r.get("reagents"):
            continue
        if "DNT" in str(r.get("profession")):
            continue
        c = classic.get(int(r["crafted_item"])) or {}
        out.append({**r, "skill": c.get("skill"), "recipe_items": c.get("recipe_items") or []})
    return out


def his_skills(inv: dict) -> tuple[dict[str, int], dict[str, set[str]]]:
    """Best rank per profession over his characters, and every recipe name they know per profession."""
    rank: dict[str, int] = {}
    known: dict[str, set[str]] = {}
    for ch in (inv.get("chars") or {}).values():
        profs = {p["name"]: int(p.get("rank") or 0) for p in ch.get("professions") or []}
        for prof, names in (ch.get("recipes") or {}).items():
            if prof in profs:                       # a recipe list without the profession is a window he looked at
                known.setdefault(prof, set()).update(names)
        for prof, r in profs.items():
            rank[prof] = max(rank.get(prof, 0), r)
    return rank, known


# ---------------------------------------------------------------------------------------------- the four questions
def usual(h: pd.DataFrame) -> pd.DataFrame:
    g = h.groupby("item")
    days = max(1, h["day"].nunique())
    return pd.DataFrame({"low": g["min"].median(), "low_p25": g["min"].quantile(0.25), "low_p75": g["min"].quantile(0.75),
                         "hours": g["t"].nunique(), "d10": g["d10"].median(),
                         "sold_lo_day": g["sold_lo"].sum() / days, "sold_hi_day": g["sold_hi"].sum() / days})


def reagent_cost(reagents, prices: dict[int, float], vbuy: dict[int, float]) -> tuple[float | None, list[str]]:
    total, how = 0.0, []
    for i, q in reagents:
        i = int(i)
        ah, vb = prices.get(i), vbuy.get(i)
        opts = [(p, s) for p, s in ((ah, "ah"), (vb, "merchant")) if p]
        if not opts:
            return None, how
        p, s = min(opts)
        total += p * q
        how.append(s)
    return total, how


def q1_floor(h, recs, sell, vbuy, names, rank, known, profs):
    """Craft to a merchant, hour by hour at the lowest listings."""
    piv = h.pivot_table(index="t", columns="item", values="min", aggfunc="min")
    d10 = h.pivot_table(index="t", columns="item", values="d10", aggfunc="min")
    rows = []
    for r in recs:
        if r["profession"] not in profs:
            continue
        prod = int(r["crafted_item"])
        vs = sell.get(prod)
        if not vs:
            continue
        made = float(r.get("crafted_qty") or 1)
        reag = [(int(i), float(q)) for i, q in r["reagents"]]
        if not all(i in piv.columns or i in vbuy for i, _ in reag):
            continue
        cost = pd.Series(0.0, index=piv.index)
        depth = pd.Series(np.inf, index=piv.index)
        for i, q in reag:
            ah = piv[i] if i in piv.columns else pd.Series(np.nan, index=piv.index)
            vb = vbuy.get(i)
            unit = ah if vb is None else ah.fillna(vb).clip(upper=vb)
            cost = cost + unit * q
            if vb is None or (i in piv.columns):
                dd = (d10[i] if i in d10.columns else pd.Series(0, index=piv.index)).fillna(0) / q
                dd = dd.where(~((vb is not None) & (unit >= (vb or 0))), np.inf)
                depth = np.minimum(depth, dd)
        gain = vs * made - cost
        ok = gain > 0
        if not ok.any():
            best = float(gain.max()) if gain.notna().any() else None
            if best is not None and best > -0.25 * vs * made:
                rows.append(_rrow(r, prod, names, rank, known, vs, made, cost, gain, ok, depth, near=True))
            continue
        rows.append(_rrow(r, prod, names, rank, known, vs, made, cost, gain, ok, depth))
    return sorted(rows, key=lambda x: -(x["gain_day_est"] or 0))


def _rrow(r, prod, names, rank, known, vs, made, cost, gain, ok, depth, near=False):
    g = gain[ok]
    dep = depth[ok].replace(np.inf, np.nan)
    crafts_h = dep.median() if not dep.empty else None
    return {"recipe": r["name"], "profession": r["profession"], "product": names.get(prod) or prod,
            "known": r["name"] in known.get(r["profession"], set()),
            "skill": r.get("skill"), "his_rank": rank.get(r["profession"]), "recipe_item": bool(r.get("recipe_items")),
            "merchant_pays": vs * made, "cost_median": float(cost.median()) if cost.notna().any() else None,
            "hours": int(cost.notna().sum()), "hours_paying": int(ok.sum()),
            "gain_median_paying": float(g.median()) if len(g) else None,
            "gain_best": float(gain.max()) if gain.notna().any() else None,
            "crafts_per_hour_d10": float(crafts_h) if crafts_h is not None and not pd.isna(crafts_h) else None,
            "near_miss": near,
            "gain_day_est": (float(g.median()) * min(float(crafts_h or 0), 200) * (int(ok.sum()) / max(1, int(cost.notna().sum()))))
            if len(g) and crafts_h is not None and not pd.isna(crafts_h) else 0.0}


def q1_exact(raw: dict[str, pd.DataFrame], floor_rows, recs, sell, vbuy):
    """The paying recipes on each raw snapshot: crafts until the next one costs more than a merchant pays."""
    want = {(x["recipe"], x["profession"]) for x in floor_rows if not x["near_miss"]}
    by = {(r["name"], r["profession"]): r for r in recs}
    out = {}
    for snap, d in raw.items():
        com = d
        books = {int(i): list(zip(g["unit"].astype(float), g["qty"].astype(int))) for i, g in com.groupby("item")}
        for key in want:
            r = by[key]
            made = float(r.get("crafted_qty") or 1)
            reag = [(int(i), float(q)) for i, q in r["reagents"]]
            vr = {}
            for i, _ in reag:
                vb = vbuy.get(i)
                ah_low = min((p for p, _ in books.get(i, [])), default=None)
                if vb is not None and (ah_low is None or vb <= ah_low):
                    vr[i] = vb
            value = sell[int(r["crafted_item"])] * made
            k, g = max_crafts_to_vendor(books, reag, vr, value)
            row = {"crafts": k, "gain": round(g)}
            for n in SESSION_CRAFTS:            # what one sitting of n crafts gains (negative: it loses)
                c = batch_cost(books, reag, vr, n)
                row[f"first_{n}"] = None if c is None else round(n * value - c)
            out.setdefault(key[0], {})[snap] = row
    for name, per in out.items():
        ks = sorted(v["crafts"] for v in per.values())
        gs = sorted(v["gain"] for v in per.values())
        per["summary"] = {"snapshots": len(ks), "paying": sum(k > 0 for k in ks), "crafts_median": ks[len(ks) // 2],
                          "gain_median": gs[len(gs) // 2], "gain_max": gs[-1]}
        for n in SESSION_CRAFTS:
            v = sorted(x[f"first_{n}"] for s, x in per.items() if s != "summary" and x.get(f"first_{n}") is not None)
            per["summary"][f"first_{n}_median"] = v[len(v) // 2] if v else None
            per["summary"][f"first_{n}_worst"] = v[0] if v else None
    return out


def q2_craft(h, recs, sell, vbuy, names, rank, known, profs, recipe_price):
    u = usual(h)
    low = u["low"].to_dict()
    rows, tally = [], []
    for r in recs:
        if r["profession"] not in profs:
            continue
        prod = int(r["crafted_item"])
        if prod not in u.index:
            continue
        cost, how = reagent_cost(r["reagents"], low, vbuy)
        if cost is None or cost <= 0:
            continue
        made = float(r.get("crafted_qty") or 1)
        vs = sell.get(prod, 0)
        p = float(u.at[prod, "low"])
        hours = 2 if not vs or p < 2 * vs else (8 if p < 6 * vs else 24)
        m = craft_to_ah(p, made, cost, vs, hours)
        if r["name"] in known.get(r["profession"], set()):
            tally.append((r["name"], m["sold"] > 0, max(m["sold"], vs * made - cost) > 0))
        if m["sold"] <= 0:
            continue
        ri = r.get("recipe_items") or []
        rows.append({"recipe": r["name"], "profession": r["profession"], "product": names.get(prod) or prod,
                     "known": r["name"] in known.get(r["profession"], set()), "skill": r.get("skill"),
                     "his_rank": rank.get(r["profession"]), "recipe_item": bool(ri),
                     "recipe_cost": recipe_price(ri[0]) if ri else None,
                     "low": p, "low_p25": float(u.at[prod, "low_p25"]), "made": made, "cost": cost,
                     "reagents_from": "+".join(sorted(set(how))), "gain_sold": m["sold"], "worst": m["worst"],
                     "margin": m["sold"] / cost, "sold_lo_day": float(u.at[prod, "sold_lo_day"]),
                     "sold_hi_day": float(u.at[prod, "sold_hi_day"]), "hours_listed": int(u.at[prod, "hours"])})
    known_tally = {"priced": len({n for n, _, _ in tally}), "beat_reagents_on_ah": len({n for n, a, _ in tally if a}),
                   "beat_reagents_ah_or_merchant": len({n for n, _, b in tally if b})}
    return sorted(rows, key=lambda x: -x["gain_sold"] * min(x["sold_lo_day"], 20)), known_tally


def q3_under(h, sell, names):
    """Hourly: items whose lowest listing is under the merchant's price; silver over cost, a lower bound."""
    v = h["item"].map(sell)
    x = h[v.notna() & (h["min"] < v)].copy()
    x["vend"] = x["item"].map(sell)
    lb = (x["vend"] - x["min"]).clip(lower=0)      # at least the lowest unit
    for frac, col in BANDS:
        band = x[col].fillna(0) * (x["vend"] - x["min"] * (1 + frac)).clip(lower=0)
        lb = np.maximum(lb, band)
    x["gain_lb"] = lb
    hrs = sorted(h["t"].unique())
    nxt = {a: b for a, b in zip(hrs, hrs[1:])}
    key = set(zip(x["item"], x["t"]))
    x["next_hour_too"] = [(i, nxt.get(t)) in key if nxt.get(t) is not None else np.nan for i, t in zip(x["item"], x["t"])]
    by_hour = x.groupby("phx").agg(n=("item", "size"), gain_lb=("gain_lb", "sum"), gain_med=("gain_lb", "median"),
                                   gain_max=("gain_lb", "max"))
    n_days = h.groupby("phx")["day"].nunique()
    by_hour["per_look"] = by_hour["gain_lb"] / n_days.reindex(by_hour.index)
    by_hour["per_look_over_10s"] = x[x["gain_lb"] >= 1000].groupby("phx")["gain_lb"].sum().reindex(by_hour.index).fillna(0) / n_days.reindex(by_hour.index)
    # one look buys the LOOK_ITEMS best goods of that hour: its value per look, the median and best over the days
    look = (x[x["gain_lb"] >= WORTH_A_CLICK].sort_values("gain_lb", ascending=False).groupby("t").head(LOOK_ITEMS)
            .groupby(["t", "phx"])["gain_lb"].sum().reset_index())
    look = look.set_index("t").reindex(sorted(h["t"].unique())).assign(phx=lambda d: (d.index.hour + PHOENIX) % 24)
    look["gain_lb"] = look["gain_lb"].fillna(0)
    g = look.groupby("phx")["gain_lb"]
    by_hour["look_median"], by_hour["look_best"] = g.median(), g.max()
    top = (x.groupby("item").agg(hours=("t", "nunique"), gain=("gain_lb", "sum"), best=("gain_lb", "max"),
                                 low=("min", "min"), vend=("vend", "first"))
           .sort_values("gain", ascending=False).head(25))
    top["name"] = [names.get(i) or i for i in top.index]
    return x, by_hour, top


def q3_exact(raw: dict[str, pd.DataFrame], sell, names):
    """Each raw snapshot: listings under the merchant's price, and which of them are still there an hour later."""
    snaps = {}
    for snap, d in raw.items():
        v = d["item"].map(sell)
        u = d[v.notna() & (d["unit"] < v)].copy()
        u["gain"] = (u["item"].map(sell) - u["unit"]) * u["qty"]
        snaps[snap] = u
    out = {}
    for snap, u in snaps.items():
        out[snap] = {"listings": int(len(u)), "gain": float(u["gain"].sum()),
                     "gain_over_1s": float(u.loc[u["gain"] >= 100, "gain"].sum()),
                     "best_look": float(u[u["gain"] >= WORTH_A_CLICK].groupby("item")["gain"].sum().nlargest(LOOK_ITEMS).sum()),
                     "listings_worth_a_click": int((u["gain"] >= WORTH_A_CLICK).sum()),
                     "kinds": u.groupby("kind")["gain"].sum().round().to_dict(),
                     "top": [(names.get(int(i)) or int(i), round(g)) for i, g in
                             u.groupby("item")["gain"].sum().sort_values(ascending=False).head(8).items()]}
    for day in sorted({k[-10:] for k in snaps}):
        a, b = snaps.get(f"raw114_{day}"), snaps.get(f"rawb114_{day}")
        if a is None or b is None or "ts" not in raw[f"raw114_{day}"] or raw[f"raw114_{day}"]["ts"].isna().all():
            continue
        alive = a["id"].isin(raw[f"rawb114_{day}"]["id"])
        out[f"pair_{day}"] = {"listings": int(len(a)), "still_there_1h": int(alive.sum()),
                              "gain": float(a["gain"].sum()), "gain_still_there": float(a.loc[alive, "gain"].sum())}
    return out


def q4_resell(h, sell, vbuy, names, meta):
    u = usual(h)
    rows = []
    for i, vb in vbuy.items():
        if i not in u.index:
            continue
        p = float(u.at[i, "low"])
        vs = sell.get(i, 0)
        hours = 2 if not vs or p < 2 * vs else (8 if p < 6 * vs else 24)
        gain = p * (1 - CUT) - vb
        if gain <= 0:
            continue
        m = meta.get(i) or {}
        rows.append({"item": names.get(i) or i, "id": i, "class_id": m.get("class_id"), "merchant_sells": vb,
                     "low": p, "low_p25": float(u.at[i, "low_p25"]), "gain_unit": gain,
                     "gain_unit_p25": float(u.at[i, "low_p25"]) * (1 - CUT) - vb,
                     "deposit_unit": deposit(1, vs, hours), "sold_lo_day": float(u.at[i, "sold_lo_day"]),
                     "sold_hi_day": float(u.at[i, "sold_hi_day"]), "hours_listed": int(u.at[i, "hours"]),
                     "gain_day_sure": gain * float(u.at[i, "sold_lo_day"])})
    return sorted(rows, key=lambda x: -x["gain_day_sure"])


# ---------------------------------------------------------------------------------------------- main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--archives", required=True)
    ap.add_argument("--raw")
    ap.add_argument("--data", required=True)
    ap.add_argument("--house", type=int, default=114)
    ap.add_argument("--out")
    a = ap.parse_args(argv)

    meta, sell, vbuy, recipes, inv = load_static(Path(a.data))
    names = {int(i): m.get("name") for i, m in meta.items()}
    h = load_hourly(a.archives, a.house)
    raw = load_raw(a.raw, a.house)
    recs = recipe_table(recipes)
    rank, known = his_skills(inv)
    profs = {"Cooking", "First Aid", "Tailoring"} | set(known)
    low = usual(h)["low"].to_dict()

    def recipe_price(i):
        i = int(i)
        return vbuy.get(i) or low.get(i)

    f = q1_floor(h, recs, sell, vbuy, names, rank, known, profs)
    res = {"house": a.house, "days": sorted(h["day"].unique().tolist()), "hours": int(h["t"].nunique()),
           "skills": rank, "floor": f, "floor_exact": q1_exact(raw, f, recs, sell, vbuy) if raw else {},
           }
    res["craft"], res["known_recipes"] = q2_craft(h, recs, sell, vbuy, names, rank, known, profs, recipe_price)
    x, by_hour, top = q3_under(h, sell, names)
    res["under_by_phoenix_hour"] = by_hour.round(1).reset_index().to_dict("records")
    res["under_top_items"] = top.reset_index().to_dict("records")
    res["under_persist_next_hour"] = float(x["next_hour_too"].dropna().mean()) if len(x) else None
    res["under_exact"] = q3_exact(raw, sell, names) if raw else {}
    res["resell"] = q4_resell(h, sell, vbuy, names, meta)

    js = json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    if a.out:
        Path(a.out).write_text(js, encoding="utf-8")
    print(f"house {a.house}: {res['hours']} hours over {', '.join(res['days'])}; skills {rank}")
    print(f"1 floor: {sum(not r['near_miss'] for r in f)} recipes pay a merchant in some hour")
    print(f"2 craft: {len(res['craft'])} recipes beat their reagents on the auction house; his own: {res['known_recipes']}")
    print(f"3 under: {len(x)} item-hours under the merchant's price; next hour too: {res['under_persist_next_hour']}")
    print(f"4 resell: {len(res['resell'])} merchant goods list above the merchant's price after the cut")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
