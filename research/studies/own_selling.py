#!/usr/bin/env python3
"""What actually sells for him: his own auction results per item (study, Dec 15, 2026).

Question (the coach, Dec 15: "measure his own auction house results"): per item he lists on house 114, how much of
what he posts sells, how long it takes, what the expiries cost him in deposits, and what a listing nets; then which
items are worth listing at all, at what price against the house's lowest listing, and which go to a merchant.

Evidence, kept apart:
  1. His own record: every auction the addon logged since its first post (Nov 28, 2026) and how it ended, read by
     `selling.auctions` (the selling record's one reading of the log: posts, the game's ids, sale/expiry/cancel
     mails, his auction ids in the hourly snapshots). Deposits from his own sale mails or the game's rule
     (`selling._deposits`). Auctionator's posting history from before then carries no ends and is not counted.
  2. Where his price stood: the house's lowest listing in its last hourly snapshot at most 90 minutes before the
     post (`selling.LOW_MAX_AGE_MIN`). The snapshot can be an hour old: a rough position.
  3. What the market absorbs, for the goods the plan tells him to post: house 114's hourly rows of the last seven
     market days, the median lowest listing a day and units gone a day (`sold_sure` certain, `sold_lo`-`sold_hi` the
     count's range, both scaled to 24 hours).
  4. What he paid: his "buy" rows. Units he resold are charged at his average buy price, so "net of purchases"
     shows what a listing added beyond money he had already spent on the same item.

Time to sell. For gear (one auction, one buyer) the game's AUCTION_CANCELED before the auction's end is the sale
minute. For commodities it is not: of the five commodity listings the hourly snapshots followed by id, three were
still on the house one to two hours after that event. A commodity's time to sell here is the bound its mail gives:
the money arrives an hour after the sale, so the sale was at most (first sale mail - 1 hour - post) after the post,
and that bound is only as tight as how soon he read the mail.

Output: tables in plain text, and with --json the same numbers. Derived numbers only; nothing is written into the
repository or the data branch.

Run:  PYTHONPATH=src python research/studies/own_selling.py /tmp/ds [--now 2026-12-15T16:00Z] [--json /tmp/s.json]
"""
from __future__ import annotations

import argparse
import json
import statistics as st
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from wowgold import ledger, own_hours, selling
from wowgold.metadata import apply_client_vendor, trusted_vendor
from wowgold.store import Store

HOUSE = 114
CUT = 0.05
MAIL_H = 1.0                      # a sale's money is in the mailbox an hour after the sale
LOW_AGE = pd.Timedelta(minutes=selling.LOW_MAX_AGE_MIN)
MARKET_DAYS = 7
PLAN_ITEMS = {6050: "Frost Protection Potion", 4589: "Long Elegant Feather", 11083: "Soul Dust",
              264121: "Craftsman's Writ: Flask of Chromatic Resistance"}
WRITS = {264121, 264078}
SETTLED = ("sold", "part", "expired", "cancelled")
FEW = 3                           # under this many settled listings, his own record of an item is an anecdote
VENDOR_X = 1.16                   # settings selling.vendor_below_x: list only when the AH nets this much over a merchant


def _g(c: float | None) -> str:
    if c is None or pd.isna(c):
        return "-"
    c = float(c)
    if abs(c) >= 10000:
        return f"{c / 1e4:.2f}g"
    if abs(c) >= 100:
        return f"{c / 100:.1f}s"
    return f"{c:.0f}c"


def _h(x: float | None) -> str:
    return "-" if x is None else f"{x * 60:.0f} min" if x < 1 else f"{x:.1f} h"


def load(root: Path, now: datetime):
    store = Store(root, Path("/tmp/own_selling_cache"))
    ev = ledger.load_events(store)
    meta = apply_client_vendor(store.load_items_meta(), store)
    names = {int(i): m["name"] for i, m in meta.items() if m.get("name")}
    hourly = store.load_hourly(HOUSE, days=30, end=now, columns=["min", "qty", "sold_lo", "sold_hi", "sold_sure"])
    hourly["ts"] = pd.to_datetime(hourly["ts"], utc=True)
    inv = store.read_json("ledger/inventory.json", {"chars": {}})
    mine, _ = selling.auctions(ev, now, names=names, hours=own_hours.load(store.root),
                               lows=hourly[["ts", "item", "min"]], inv=inv)
    vendor = trusted_vendor(meta)
    selling._deposits(mine, vendor)
    return ev, mine, hourly, vendor, names, store


def buys(ev: pd.DataFrame) -> dict[int, tuple[int, int]]:
    """item -> (units bought, copper paid), from the addon's buy rows that name the item."""
    out: dict[int, list] = defaultdict(lambda: [0, 0])
    b = ev[(ev["e"] == "buy") & ev["item"].notna()]
    for _, r in b.iterrows():
        q = int(r.get("qty") or 0)
        total = r.get("total")
        total = total if total is not None and not pd.isna(total) else (r.get("unit") or 0) * q
        out[int(r["item"])][0] += q
        out[int(r["item"])][1] += int(total)
    return {k: (v[0], v[1]) for k, v in out.items()}


def low_at(lows: dict, item: int, t: pd.Timestamp) -> float | None:
    g = lows.get(item)
    if g is None:
        return None
    w = g[(g["ts"] <= t) & (g["ts"] >= t - LOW_AGE)]
    return float(w["min"].iloc[-1]) if len(w) and w["min"].iloc[-1] > 0 else None


def wait_hours(x: dict) -> float | None:
    """Hours from post to sale: the game's minute for gear, the mail's bound for a commodity."""
    if not x["commodity"]:
        return None if x["wait"] is None else x["wait"] / 3600
    paid = [m["ts"] for m in x["mails"] if m["kind"] == "sold"]
    if not paid:
        return None
    return max(0.0, (min(paid) - pd.Timedelta(hours=MAIL_H) - x["t"]).total_seconds() / 3600)


def per_item(mine: list[dict], lows: dict, bought: dict, vendor: dict) -> pd.DataFrame:
    by: dict[int, list] = defaultdict(list)
    for x in mine:
        by[x["item"]].append(x)
    rows = []
    for item, xs in by.items():
        f = Counter(x["fate"] for x in xs)
        settled = [x for x in xs if x["fate"] in SETTLED]
        sold = [x for x in xs if x["fate"] in ("sold", "part")]
        earned = sum(selling._earned(m) for x in xs for m in x["mails"])
        lost = sum(x["lost"] or 0 for x in xs)
        u_post = sum(x["qty"] for x in xs)
        u_sold = sum(x["units"] or 0 for x in xs)
        bq, bc = bought.get(item, (0, 0))
        resold = min(u_sold, bq)
        cost = bc / bq * resold if bq else 0
        waits = [w for w in (wait_hours(x) for x in sold) if w is not None]
        ratios = [r for r in ((lambda lo: x["unit"] / lo if lo else None)(low_at(lows, item, x["t"])) for x in xs)
                  if r is not None]
        rows.append({
            "item": item, "name": xs[0]["name"] or f"item {item}", "kind": "commodity" if xs[0]["commodity"] else "gear",
            "listings": len(xs), "settled": len(settled), "sold": len(sold), "expired": f["expired"],
            "cancelled": f["cancelled"], "open_or_unknown": len(xs) - len(settled),
            "sell_through": len(sold) / len(settled) if settled else None,
            "units_posted": u_post, "units_sold": u_sold,
            "earned_c": earned, "deposits_lost_c": lost,
            "net_per_listing_c": (earned - lost) / len(settled) if settled else None,
            "bought_units": bq, "resold_cost_c": round(cost),
            "net_after_purchases_c": earned - lost - round(cost),
            "wait_median_h": st.median(waits) if waits else None, "wait_n": len(waits),
            "price_vs_low": st.median(ratios) if ratios else None,
            "unit_median_c": st.median(x["unit"] for x in xs), "vendor_c": vendor.get(item),
            "first": min(x["t"] for x in xs).strftime("%m-%d"), "last": max(x["t"] for x in xs).strftime("%m-%d"),
        })
    return pd.DataFrame(rows).sort_values("earned_c", ascending=False)


def by_price(mine: list[dict], lows: dict) -> dict:
    """Sell-through by where his price stood against the lowest listing, writs left out (a market of copper)."""
    out: dict = defaultdict(lambda: {"n": 0, "sold": 0})
    for x in mine:
        if x["item"] in WRITS or x["fate"] not in SETTLED:
            continue
        lo = low_at(lows, x["item"], x["t"])
        r = None if lo is None else x["unit"] / lo
        band = ("no price" if r is None else "under" if r < 1 - selling.AT_LOW else "at" if r <= 1 + selling.AT_LOW
                else "up to 25% over" if r < 1.25 else "25%+ over")
        k = f"{'commodity' if x['commodity'] else 'gear'}: {band}"
        out[k]["n"] += 1
        out[k]["sold"] += x["fate"] in ("sold", "part")
    return dict(sorted(out.items()))


def market(hourly: pd.DataFrame, item: int, now: datetime) -> dict | None:
    """The last MARKET_DAYS market days (from 10:00 UTC) of one item: median lowest listing a day, and units gone a
    day (certain, and the count's range), scaled to 24 hours."""
    start = pd.Timestamp(now) - pd.Timedelta(days=MARKET_DAYS)
    g = hourly[(hourly["item"] == item) & (hourly["ts"] >= start)].sort_values("ts")
    if g.empty:
        return None
    hours = float(g["gap_h"].clip(upper=6).sum()) if "gap_h" in g else float(len(g))
    day = (g["ts"] - pd.Timedelta(hours=10)).dt.strftime("%m-%d")
    lows = g.groupby(day)["min"].median()
    per = 24 / hours if hours else 0
    return {"low_by_day_c": {k: int(v) for k, v in lows.items()}, "low_median_c": int(g["min"].median()),
            "low_p25_c": int(g["min"].quantile(0.25)), "low_p75_c": int(g["min"].quantile(0.75)),
            "units_listed_median": int(g["qty"].median()),
            "sold_sure_day": round(g["sold_sure"].clip(lower=0).sum() * per),
            "sold_range_day": [round(g["sold_lo"].clip(lower=0).sum() * per), round(g["sold_hi"].sum() * per)],
            "hours": round(hours, 1)}


def window(mine: list[dict], ev: pd.DataFrame, now: datetime, days: int, bought: dict) -> dict:
    """Sale money after the cut in the last `days` days by mail time (PR 132's 4.8g a day is this), the same less
    the deposits of listings posted in that window that did not sell, and less what the resold units had cost."""
    start = pd.Timestamp(now) - pd.Timedelta(days=days)
    earned = sum(selling._earned(m) for x in mine for m in x["mails"] if m["ts"] >= start)
    s = ev[(ev["e"] == "sold")].copy()
    s["ts"] = pd.to_datetime(s["t"], unit="s", utc=True)
    s = s[s["ts"] >= start]
    all_mail = int((s["gross"].fillna(0) - s["cut"].fillna(0)).sum())
    lost = sum(x["lost"] or 0 for x in mine if x["t"] >= start)
    cost = 0.0
    for item in {x["item"] for x in mine}:
        bq, bc = bought.get(item, (0, 0))
        if not bq:
            continue
        u = sum(m["qty"] for x in mine if x["item"] == item for m in x["mails"] if m["kind"] == "sold" and m["ts"] >= start)
        cost += bc / bq * min(u, bq)
    return {"days": days, "sale_mails_after_cut_c": all_mail, "matched_to_listings_c": earned,
            "deposits_lost_c": lost, "resold_cost_c": round(cost),
            "per_day_c": round(all_mail / days), "per_day_net_c": round((all_mail - lost - cost) / days)}


def verdict(r: dict, m: dict | None) -> str:
    """List / vendor / don't list, from his record where it is big enough, else from the market."""
    v = r.get("vendor_c") or 0
    low = (m or {}).get("low_median_c") or r.get("unit_median_c") or 0
    if r["item"] in WRITS:
        return "don't list: the house pays copper for it"
    if v and low * (1 - CUT) < v * VENDOR_X:
        return "vendor: the house nets under 1.16x the merchant"
    if r["settled"] >= FEW:
        st_ = r["sell_through"] or 0
        return "list" if st_ >= 0.8 else "list, at the low" if st_ >= 0.5 else "don't list at your prices"
    return "list (from the market; too few of yours)" if m else f"too few to say ({r['settled']} settled)"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("data", type=Path)
    ap.add_argument("--now", default=None)
    ap.add_argument("--json", type=Path, default=None)
    a = ap.parse_args()
    now = pd.Timestamp(a.now).to_pydatetime() if a.now else datetime.now(timezone.utc)
    ev, mine, hourly, vendor, names, _ = load(a.data, now)
    lows = {i: g.sort_values("ts")[["ts", "min"]] for i, g in hourly[["ts", "item", "min"]].groupby("item")}
    bought = buys(ev)
    items = per_item(mine, lows, bought, vendor)
    mkts = {i: market(hourly, i, now) for i in set(items["item"]) | set(PLAN_ITEMS)}
    items["verdict"] = [verdict(r, mkts.get(r["item"])) for r in items.to_dict("records")]

    fates = Counter(x["fate"] for x in mine)
    nonwrit = [x for x in mine if x["item"] not in WRITS]
    fates_nw = Counter(x["fate"] for x in nonwrit)
    out = {
        "now": pd.Timestamp(now).isoformat(), "span": [min(x["t"] for x in mine).isoformat(),
                                                       max(x["t"] for x in mine).isoformat()],
        "listings": len(mine), "fates": dict(fates), "fates_without_writs": dict(fates_nw),
        "items": items.to_dict("records"), "by_price": by_price(mine, lows),
        "plan_items": {str(i): {"name": n, "market": mkts.get(i), "vendor_c": vendor.get(i),
                                "bought": bought.get(i)} for i, n in PLAN_ITEMS.items()},
        "windows": [window(mine, ev, now, d, bought) for d in (7, 14)],
    }
    waits = defaultdict(list)
    for x in nonwrit:
        if x["fate"] in ("sold", "part"):
            w = wait_hours(x)
            if w is not None:
                waits["commodity" if x["commodity"] else "gear"].append(w)
    out["waits"] = {k: {"n": len(v), "quartiles_h": [round(q, 2) for q in st.quantiles(v, n=4)]} for k, v in waits.items()
                    if len(v) >= 4}

    print(f"{len(mine)} listings {out['span'][0][:10]} to {out['span'][1][:10]}: {dict(fates)}")
    print(f"without the writs: {dict(fates_nw)}")
    print("\nsell-through by price against the lowest listing (writs left out):")
    for k, v in out["by_price"].items():
        print(f"  {k:28} {v['sold']:3}/{v['n']:3}  {v['sold'] / v['n']:.0%}")
    print("\ntime to sell (hours; gear: the game's minute, commodity: the mail's bound):", out["waits"])
    print("\nwindows:", json.dumps(out["windows"]))
    print("\nper item (settled >= 2, or a plan item, or any deposit lost):")
    show = items[(items["settled"] >= 2) | items["item"].isin(PLAN_ITEMS) | (items["deposits_lost_c"] > 0)]
    for r in show.to_dict("records"):
        stt = "-" if r["sell_through"] is None else f"{r['sell_through']:.0%}"
        pvl = "-" if r["price_vs_low"] is None else f"{r['price_vs_low']:.2f}"
        print(f"  {r['name'][:30]:30} {r['kind'][:4]} {r['sold']:3}/{r['settled']:<3} {stt:>4} units {r['units_sold']}/"
              f"{r['units_posted']}  earned {_g(r['earned_c'])} lost {_g(r['deposits_lost_c'])} "
              f"net/listing {_g(r['net_per_listing_c'])} after buys {_g(r['net_after_purchases_c'])} "
              f"wait {_h(r['wait_median_h'])} x-low {pvl} vendor {_g(r['vendor_c'])}  -> {r['verdict']}")
    print("\nthe plan's items, market of the last 7 days:")
    for i, p in out["plan_items"].items():
        print(f"  {p['name']}: vendor {_g(p['vendor_c'])}, bought {p['bought']}, {json.dumps(p['market'])}")
    if a.json:
        a.json.write_text(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
