#!/usr/bin/env python3
"""The order of his buys before the raid date, from his own records (Dec 19, 2026).

Prints every number of `2026-12-19-gold-order.md` (derived numbers only; no raw rows are written anywhere):

1. What the auction house brought and took since riding was bought: sales net of the cut, purchases by kind.
2. What he holds: goods a list needs, supplies inside his kits, supplies beyond them, the rest, at today's floor.
3. The Tailoring switch in stages: the lowest his purse goes if each batch is crafted and sold to a merchant before
   the next is bought (from `wowgold profession tailoring --from 1 --to 230 --char main --json plan.json`).
4. What a Mooncloth nets, how many cooldowns fit before the raid date for each start day, and the same at half price.
5. Class training by level, all ranks against the healing ranks (the per-rank fees are a guide's: see the write-up).

Run:  WOWGOLD_DATA=<copy of the data branch> wowgold profession tailoring --from 1 --to 230 --char main --json /tmp/t230.json
      python research/studies/gold_order.py --data <copy of the data branch> --plan-json /tmp/t230.json
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
G = 10_000
CUT = 0.05

# Class training, 48-60, from outof.games' Forever priest table (read Dec 19): every trainer rank, and the ranks a
# Holy priest heals with (Power Word: Shield and Fortitude, Flash Heal, Greater Heal, Renew, Prayer of Healing, Inner
# Fire, Divine Spirit, Fade). method.gg prices the same ranks about a third lower: a guess until his bill at 48.
TRAIN_ALL = {48: 8.82, 50: 18.27, 52: 10.95, 54: 8.90, 56: 19.74, 58: 21.56, 60: 27.84}
TRAIN_HEAL = {48: 5.6, 50: 14.9, 52: 3.8, 54: 4.0, 56: 8.0, 58: 4.4, 60: 17.0}


def g(c: float) -> str:
    return f"{c / G:.2f}g"


def load_items(data: Path) -> dict[int, dict]:
    out = {}
    for line in open(data / "static" / "items.jsonl", encoding="utf-8"):
        r = json.loads(line)
        out[int(r["id"])] = r
    return out


def daily(data: Path, house: int) -> list[dict]:
    rows: list[dict] = []
    for f in sorted((data / "daily" / str(house)).glob("*.csv*")):
        with (gzip.open(f, "rt") if f.suffix == ".gz" else open(f, encoding="utf-8")) as fh:
            rows += list(csv.DictReader(fh))
    return rows


def floors(rows: list[dict], days: int = 3, min_hours: float = 15.0) -> dict[int, float]:
    """item -> the median of its daily `min_med` over the last `days` market days covered `min_hours` or more."""
    by: dict[int, list[tuple[str, float]]] = defaultdict(list)
    for r in rows:
        if float(r.get("hours_covered") or 0) >= min_hours and r.get("min_med"):
            by[int(r["item"])].append((r["day"], float(r["min_med"])))
    return {i: statistics.median(v for _, v in sorted(s)[-days:]) for i, s in by.items()}


def events(data: Path):
    from wowgold import ledger
    from wowgold.store import Store

    return ledger.load_events(Store(data, data / ".cache-study"))


def flow(ev, items: dict[int, dict], since: dt.datetime) -> None:
    import pandas as pd

    ev = ev[ev["ts"] >= pd.Timestamp(since)]
    sold = ev[ev["e"] == "sold"]
    net = (pd.to_numeric(sold["net"], errors="coerce").fillna(0) - pd.to_numeric(sold["deposit"], errors="coerce").fillna(0))
    buys = ev[ev["e"] == "buy"].copy()
    buys["total"] = pd.to_numeric(buys["total"], errors="coerce").fillna(0)
    print(f"1. The auction house since {since:%b %d}: sold {g(net.sum())} net ({len(sold)} sales), "
          f"bought {g(buys['total'].sum())} ({len(buys)} purchases)")
    sold_names = set(sold["name"].dropna())
    kinds: dict[str, float] = defaultdict(float)
    for _, r in buys.iterrows():
        m = items.get(int(r["item"])) if r["item"] == r["item"] else None
        name = (m or {}).get("name")
        if name in sold_names and (m or {}).get("class_id") != 7 or name in ("Cassandra's Grace",):
            kind = "bought and sold again (wagers, flips)"
        elif (m or {}).get("class_id") == 0:
            kind = "potions, elixirs, food"
        elif (m or {}).get("class_id") in (2, 4):
            kind = "gear"
        elif (m or {}).get("class_id") == 1:
            kind = "bags"
        elif (m or {}).get("class_id") == 7 or (m or {}).get("class") == "Trade Goods":
            kind = "trade goods (cloth, enchanting materials, the rest)"
        else:
            kind = "other (feathers, pelts, the rest)"
        kinds[kind] += float(r["total"])
    for k, v in sorted(kinds.items(), key=lambda x: -x[1]):
        print(f"     {k:55} {g(v):>8}")


def holdings(data: Path, items: dict[int, dict], fl: dict[int, float]) -> None:
    from wowgold import consumables, shopping

    inv = json.load(open(data / "ledger" / "inventory.json", encoding="utf-8"))
    kits = consumables.load(REPO / "config" / "consumables.yaml")
    lists = shopping.load(REPO / "config" / "shopping.yaml")
    by_name = {str(m.get("name") or "").lower(): i for i, m in items.items() if i in fl}
    levels = consumables.class_levels(inv)
    kit_need: dict[int, int] = defaultdict(int)
    for kit in kits:
        lvl = levels.get(kit.get("cls") or "")
        for ln in kit.get("lines") or []:
            i = by_name.get(str(ln["name"]).lower())
            if i is not None and lvl is not None and ln["lo"] <= lvl <= ln["hi"]:
                kit_need[i] += int(ln.get("qty") or 0)
    list_need: dict[int, int] = defaultdict(int)
    for lst in lists:
        for ln in lst.get("lines") or []:
            i = by_name.get(str(ln.get("item") or ln.get("name") or "").lower())
            if i is not None and ln.get("qty"):
                list_need[i] += int(ln["qty"])
    gold = sum(int(c.get("money") or 0) for c in inv["chars"].values())
    held: dict[int, int] = defaultdict(int)
    for c in inv["chars"].values():
        for place in ("bags", "bank", "mail"):
            bound = (c.get(place) or {}).get("bound") or {}
            for i, q in ((c.get(place) or {}).get("items") or {}).items():
                if i not in bound:
                    held[int(i)] += int(q)
    groups: dict[str, float] = defaultdict(float)
    spare = []
    for i, q in held.items():
        m, f = items.get(i) or {}, fl.get(i)
        if not f:
            continue
        each = f * (1 - CUT)
        if m.get("class_id") == 0:
            keep = min(q, kit_need.get(i, 0))
            groups["supplies inside his kits"] += keep * each
            if q > keep:
                groups["supplies beyond his kits (a raid list's units among them)"] += (q - keep) * each
                spare.append(((q - keep) * each, q - keep, m.get("name")))
        elif i in list_need:
            groups["cloth the Tailoring list needs"] += min(q, list_need[i]) * each
        else:
            groups["other goods"] += q * each
    print(f"2. He holds {g(gold)} of gold and {g(sum(groups.values()))} of goods at today's floor less the cut:")
    for k, v in sorted(groups.items(), key=lambda x: -x[1]):
        print(f"     {k:60} {g(v):>8}")
    print("   beyond his kits: " + ", ".join(f"{q} {n} {g(v)}" for v, q, n in sorted(spare, reverse=True)[:12]))


def stages(plan: dict) -> None:
    price = {s["name"]: s["price"] for s in plan["shopping"]}
    have = {s["name"]: s["have"] for s in plan["shopping"]}
    ranks = {r["at"]: r["fee"] for r in plan["ranks"]}
    fee = {f["recipe"]: f["fee"] for f in plan["fees"]}
    cash = low = 0.0
    paid: set[int] = set()
    print(f"3. Tailoring {plan['setup']['start']} to {plan['setup']['target']}: {g(plan['total'])} net "
          f"({g(plan['buy_total'])} if everything is bought at once). In batches of 10 crafts, each sold to a merchant:")
    for st in plan["steps"]:
        for at, f in ranks.items():
            if at not in paid and at < st["to"] and at >= st["from"] - (1 if at == 1 else 0):
                cash -= f
                paid.add(at)
        cash -= fee.get(st["recipe"], 0)
        low = min(low, cash)
        n, done = st["crafts"], 0.0
        while done < n:
            k = min(10.0, n - done)
            for m, q in st["mats"].items():
                need = q / n * k
                use = min(have.get(m, 0), need)
                have[m] = have.get(m, 0) - use
                cash -= (need - use) * price.get(m, 0)
            low = min(low, cash)
            cash += st.get("sells", 0) / n * k
            done += k
        print(f"     {st['from']:3}-{st['to']:3} {st['recipe']:26} purse after {g(cash):>9}   lowest so far {g(low):>9}")


def mooncloth(rows: list[dict], items: dict[int, dict], by: dt.date, today: dt.date, cost: float) -> None:
    ids = {m.get("name"): i for i, m in items.items()}
    fl = floors(rows)
    mc, fel = fl[ids["Mooncloth"]], fl[ids["Felcloth"]]
    net = mc * (1 - CUT) - 2 * fel
    series = sorted((r["day"], float(r["min_med"])) for r in rows
                    if int(r["item"]) == ids["Mooncloth"] and float(r.get("hours_covered") or 0) >= 15)
    print(f"4. Mooncloth {g(mc)}, Felcloth {g(fel)}: one cooldown nets {g(net)}. "
          f"14 days ago {g(series[-15][1])}, 7 days ago {g(series[-8][1])}.")
    print(f"   The switch ({g(cost * G)} all in) is paid back by cooldown {int(-(-cost * G // net))}; at half the price "
          f"by cooldown {int(-(-cost * G // (mc / 2 * (1 - CUT) - 2 * fel)))}.")
    for start in (today + dt.timedelta(days=d) for d in (5, 9, 13, 17, 21)):
        n = 1 + int(((by - start).days * 24) // 95) if start <= by else 0
        print(f"     first Mooncloth {start:%b %d}: {n} by {by:%b %d}, {g(n * net)} ({g(n * (mc / 2 * (1 - CUT) - 2 * fel))} at half price)")
    print(f"   A day of delay costs {g(net / 95 * 24)} of Mooncloth.")


def training() -> None:
    print("5. Class training 48-60 (a guide's fees):")
    print("     level   all ranks   healing ranks")
    for lv in sorted(TRAIN_ALL):
        print(f"     {lv:5} {TRAIN_ALL[lv]:10.2f}g {TRAIN_HEAL[lv]:12.2f}g")
    for name, upto in (("48-52", 52), ("48-58", 58), ("48-60", 60)):
        print(f"     {name}: all {sum(v for k, v in TRAIN_ALL.items() if k <= upto):.1f}g, "
              f"healing {sum(v for k, v in TRAIN_HEAL.items() if k <= upto):.1f}g")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", required=True, type=Path, help="a copy of the data branch")
    ap.add_argument("--plan-json", type=Path, help="`wowgold profession tailoring ... --json` output")
    ap.add_argument("--house", type=int, default=114)
    ap.add_argument("--since", default="2026-12-12", help="the market day riding was bought")
    ap.add_argument("--by", default="2027-01-12")
    ap.add_argument("--today", default="2026-12-19")
    ap.add_argument("--switch-gold", type=float, default=37.0)
    a = ap.parse_args()
    items = load_items(a.data)
    rows = daily(a.data, a.house)
    since = dt.datetime.fromisoformat(a.since).replace(hour=10, tzinfo=dt.timezone.utc)
    flow(events(a.data), items, since)
    holdings(a.data, items, floors(rows))
    if a.plan_json:
        stages(json.load(open(a.plan_json, encoding="utf-8")))
    mooncloth(rows, items, dt.date.fromisoformat(a.by), dt.date.fromisoformat(a.today), a.switch_gold)
    training()
    return 0


if __name__ == "__main__":
    sys.exit(main())
