#!/usr/bin/env python3
"""Gold from level 53 into raiding, measured on house 114 and his own records (write-up: 2026-12-25-gold-to-raiding.md).

Six questions, each answered from a copy of the data branch (derived numbers only):
  mooncloth   Mooncloth and Felcloth by market day, by three-hour block of the Phoenix day, the day's lowest hour
              against its middle, and the trend carried to the raid date
  kit         a raid night's consumables today, a week ago and two weeks ago
  crafts      every Tailoring, Enchanting and Cooking recipe of Forever's own table: what it sells for less the cut
              against its reagents, with the listings and the sales count beside it
  disenchant  Forever's observed disenchant counts (research/tailoring-2026-12-14/data): a craft or a listing against
              what it disenchants into, and against a merchant
  houses      the same goods on the other six houses
  own         his gold in and out by kind from Accountant Classic, and what he sold on the auction house

Usage:  python research/studies/gold_to_raiding.py --data /tmp/ds [--house 114] [--out g.json]
`--data` is a copy of the data branch. Nothing raw is written.
"""
from __future__ import annotations

import argparse
import csv
import glob
import gzip
import json
import math
import re
import statistics as st
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

CUT = 0.95                       # the faction house keeps 5% of a sale
PHOENIX = timedelta(hours=-7)
HOUSES = (114, 117, 111, 113, 116, 120, 124)
SHOPPING = Path(__file__).resolve().parents[2] / "config" / "shopping.yaml"


def night_lists(path: Path = SHOPPING, list_id: str = "raid-week-1", nights: int = 2) -> tuple[dict, dict]:
    """A raid night's core and extras, read from the shopping list the coach page prices (one list everywhere,
    owner's yes, Dec 27, 2026; research/gaps-2026-12-25/PROPOSALS.md, D). The list holds two nights' quantities."""
    import yaml
    lists = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("lists") or []
    lines = next((x.get("lines") or [] for x in lists if x.get("id") == list_id), [])
    out: dict[str, dict] = {"core": {}, "extra": {}}
    for line in lines:
        if line.get("group") in out and line.get("qty") and not line.get("need_by"):
            out[line["group"]][line["item"]] = line["qty"] / nights
    return out["core"], out["extra"]


NIGHT_CORE, NIGHT_EXTRA = night_lists()
FLASK = "Flask of Distilled Wisdom"
WATCH = ("Mooncloth", "Felcloth", "Mooncloth Bag", "Swarmtender's Footpads", "Venomspew Footpads",
         "Felblood Soul Bag", "Malleable Essence of Nature")
PROFESSIONS = ("Tailoring", "Enchanting", "Cooking")
DE_TABLE = Path(__file__).resolve().parent.parent / "tailoring-2026-12-14" / "data" / "forever_disenchant_observed.json"


def gold(c: float | None) -> str:
    return "-" if c is None else f"{c / 10000:.2f}g"


def num(v) -> float | None:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


class Data:
    def __init__(self, root: Path, house: int):
        self.root, self.house = root, house
        self.items: dict[int, dict] = {}
        for line in open(root / "static" / "items.jsonl", encoding="utf8"):
            r = json.loads(line)
            if r["id"] in self.items and not r.get("fetched"):      # the fetched (Forever API) row wins
                continue
            self.items[r["id"]] = r
        self.ids = defaultdict(list)
        for i, r in self.items.items():
            self.ids[r.get("name")].append(i)
        self.recipes = [r for r in map(json.loads, open(root / "static" / "recipes.jsonl", encoding="utf8"))
                        if r.get("source") != "wow-classic-items"]       # Forever's own table only
        self._daily: dict[int, dict] = {}

    def name(self, i: int) -> str:
        return self.items.get(int(i), {}).get("name") or str(i)

    def daily(self, house: int | None = None) -> dict:
        house = house or self.house
        if house not in self._daily:
            rows: dict[int, dict] = defaultdict(dict)
            for f in sorted(glob.glob(str(self.root / "daily" / str(house) / "*"))):
                with (gzip.open if f.endswith(".gz") else open)(f, "rt") as fh:
                    for r in csv.DictReader(fh):
                        if r.get("item", "").isdigit():
                            rows[int(r["item"])][r["day"]] = r
            self._daily[house] = rows
        return self._daily[house]

    def item(self, name: str, house: int | None = None) -> int | None:
        return next((i for i in self.ids.get(name, []) if i in self.daily(house)), None)

    def price(self, i: int | None, days: int = 3, back: int = 0, house: int | None = None) -> float | None:
        """Median of the daily `min_med` over `days` market days, ending `back` days before the last one."""
        d = self.daily(house).get(i or -1, {})
        ks = sorted(d)
        ks = ks[: len(ks) - back] if back else ks
        v = [x for x in (num(d[k].get("min_med")) for k in ks[-days:]) if x]
        return st.median(v) if v else None

    def sales(self, i: int, days: int = 7, house: int | None = None) -> tuple[float, float]:
        """(listings that left the bottom of the book, units certainly bought) a day over the last `days` days."""
        d = self.daily(house).get(i, {})
        ks = sorted(d)[-days:]
        if not ks:
            return 0.0, 0.0
        left = [max(0.0, num(d[k].get("sold_lo")) or 0) / max(1.0, num(d[k].get("hours_covered")) or 24) * 24 for k in ks]
        sure = [max(0.0, num(d[k].get("sold_sure")) or 0) for k in ks]
        return sum(left) / len(ks), sum(sure) / len(ks)

    def hourly(self, wanted: set[int]) -> dict[int, list]:
        out = defaultdict(list)
        for f in sorted(glob.glob(str(self.root / "hourly" / str(self.house) / "*" / "*.csv*"))):
            with (gzip.open if f.endswith(".gz") else open)(f, "rt") as fh:
                for r in csv.DictReader(fh):
                    if r.get("item", "").isdigit() and int(r["item"]) in wanted and num(r.get("min")):
                        t = datetime.strptime(r["ts"], "%Y-%m-%dT%H:%MZ") + PHOENIX
                        out[int(r["item"])].append((t, float(r["min"]), max(0.0, num(r.get("sold_sure")) or 0)))
        return out

    def reagents(self, r: dict) -> float | None:
        total = 0.0
        for i, q in r["reagents"]:
            p = self.price(i) or self.items.get(i, {}).get("buy")      # a vendor's price where no one lists it
            if p is None:
                return None
            total += p * q
        return total


def mooncloth(d: Data, raid: str) -> dict:
    out = {}
    ids = {n: d.item(n) for n in ("Mooncloth", "Felcloth")}
    rows = d.hourly({i for i in ids.values() if i})
    for n, i in ids.items():
        by_day = defaultdict(list)
        for t, m, _ in rows[i]:
            by_day[t.date()].append(m)
        med = {k: st.median(v) for k, v in by_day.items()}
        block, sold = defaultdict(list), Counter()
        for t, m, s in rows[i]:
            block[t.hour // 3 * 3].append(m / med[t.date()])
            sold[t.hour // 3 * 3] += s
        lows = [min(v) / st.median(v) for v in by_day.values() if len(v) >= 18]
        days = sorted(med)
        out[n] = {"days": {str(k): round(med[k]) for k in days},
                  "block_vs_day": {h: round(st.mean(v) - 1, 3) for h, v in sorted(block.items())},
                  "sure_share": {h: round(sold[h] / max(1, sum(sold.values())), 2) for h in sorted(sold)},
                  "low_vs_median": round(st.mean(lows) - 1, 3) if lows else None, "snapshots": len(rows[i])}
    mc, fc = out["Mooncloth"]["days"], out["Felcloth"]["days"]
    last = sorted(mc)[-1]
    now_p, fel = mc[last], fc[sorted(fc)[-1]]
    out["net_now"] = round(now_p * CUT - 2 * fel)

    def slope(since: int) -> float:
        ks = sorted(mc)[-since - 1:]
        return math.log(mc[ks[-1]] / mc[ks[0]]) / max(1, len(ks) - 1)
    slopes = sorted((slope(7), slope(10)))
    ahead = (datetime.fromisoformat(raid).date() - datetime.fromisoformat(last).date()).days
    out["slopes_per_day"] = [round(s, 4) for s in slopes]
    out["at_raid"] = {"days_ahead": ahead, "price": [round(now_p * math.exp(s * ahead)) for s in slopes],
                      "net": [round(now_p * math.exp(s * ahead) * CUT - 2 * fel) for s in slopes]}
    return out


def kit(d: Data) -> dict:
    def cost(lines: dict, back: int) -> float:
        return sum((d.price(d.item(n), 1, back) or 0) * q for n, q in lines.items())
    out = {"lines": {n: [d.price(d.item(n), 1, b) for b in (0, 7, 14)]
                     for n in (*NIGHT_CORE, *NIGHT_EXTRA, FLASK, "Greater Fire Protection Potion")}}
    for b, label in ((0, "now"), (7, "7_days_ago"), (14, "14_days_ago")):
        core, extra, flask = cost(NIGHT_CORE, b), cost(NIGHT_EXTRA, b), d.price(d.item(FLASK), 1, b) or 0
        out[label] = {"core_night": round(core), "full_night": round(core + extra), "flask": round(flask),
                      "lean_week_2_nights": round(2 * core), "full_week_3_nights": round(3 * (core + extra)),
                      "flask_week_3_nights": round(3 * (core + extra + flask))}
    return out


def crafts(d: Data, top: int) -> list[dict]:
    out = []
    for r in d.recipes:
        ci = r.get("crafted_item")
        if r["profession"] not in PROFESSIONS or not ci or ci not in d.daily():
            continue
        sells, mats = d.price(ci), d.reagents(r)
        if not sells or mats is None:
            continue
        rows = d.daily()[ci]
        left, sure = d.sales(ci)
        out.append({"profession": r["profession"], "craft": r["name"], "sells": round(sells * (r.get("crafted_qty") or 1)),
                    "materials": round(mats), "net": round(sells * CUT * (r.get("crafted_qty") or 1) - mats),
                    "listings": num(rows[sorted(rows)[-1]].get("n_avg")), "left_a_day": round(left, 1),
                    "sure_a_day": round(sure, 1)})
    return sorted(out, key=lambda x: -x["net"])[:top]


def disenchant(d: Data) -> dict:
    table = json.loads(DE_TABLE.read_text())

    def value(i: int) -> float | None:
        total = 0.0
        for mat, p, q, _n in table.get(str(i), []):
            pr = d.price(mat)
            if pr is None:
                return None
            total += p * q * pr * CUT
        return total or None
    made = []
    for r in d.recipes:
        ci, mats = r.get("crafted_item"), d.reagents(r)
        v = value(ci) if ci else None
        if r["profession"] == "Tailoring" and v and mats is not None:
            made.append({"craft": r["name"], "disenchants_to": round(v), "materials": round(mats),
                         "merchant": d.items.get(ci, {}).get("sell"), "net": round(v - mats),
                         "counted": table[str(ci)][0][3]})
    bought = [{"item": d.name(int(k)), "listed": round(p), "disenchants_to": round(v)}
              for k in table if (v := value(int(k))) and (p := d.price(int(k))) and p < v * 0.9]
    return {"items_counted": len(table), "craft_then_disenchant": sorted(made, key=lambda x: -x["net"])[:8],
            "listed_under_90pct_of_value": bought}


def houses(d: Data) -> dict:
    return {n: {h: {"price": d.price(d.item(n, h), house=h), "sure_a_day": round(d.sales(d.item(n, h) or -1, house=h)[1], 1)}
                for h in HOUSES} for n in WATCH}


def own(d: Data, char: str, since: str) -> dict:
    days = json.loads((d.root / "ledger" / "accountant_days.json").read_text()).get(char, {})
    kinds, minutes = defaultdict(lambda: [0, 0]), 0
    for day, row in days.items():
        if day >= since:
            minutes += row.get("min", 0)
            for k, (a, b) in row.get("kinds", {}).items():
                kinds[k][0] += a
                kinds[k][1] += b
    sold = Counter()
    for f in sorted(glob.glob(str(d.root / "ledger" / "events" / "*.jsonl"))):
        for e in map(json.loads, open(f, encoding="utf8")):
            if e.get("e") == "sold":
                n = e.get("name") or re.sub(r"^Auction successful: ", "", e.get("subject", ""))
                sold[re.sub(r" \(\d+\)$", "", n)] += e.get("net", 0) or 0
    hours = minutes / 60
    return {"since": since, "logged_in_hours": round(hours, 1), "kinds_in_out": dict(kinds),
            "quest_and_loot_an_hour": round((kinds["QUEST"][0] + kinds["LOOT"][0]) / hours) if hours else None,
            "sold_total": sum(sold.values()), "sold_top": sold.most_common(12)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--house", type=int, default=114)
    ap.add_argument("--char", default="Edgarr")
    ap.add_argument("--since", default="2026-12-19")
    ap.add_argument("--raid", default="2027-01-12")
    ap.add_argument("--top", type=int, default=30)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    d = Data(a.data, a.house)
    res = {"mooncloth": mooncloth(d, a.raid), "kit": kit(d), "crafts": crafts(d, a.top), "disenchant": disenchant(d),
           "houses": houses(d), "own": own(d, a.char, a.since)}

    m = res["mooncloth"]
    print("== Mooncloth and Felcloth (day medians of the hourly lowest listing, Phoenix days)")
    for n in ("Mooncloth", "Felcloth"):
        ds = m[n]["days"]
        print(f"  {n}: " + " ".join(f"{k[5:]}:{gold(v)}" for k, v in list(ds.items())[::3]))
        print("    by 3-hour block vs the day: " + " ".join(f"{h:02d}h:{v:+.1%}" for h, v in m[n]["block_vs_day"].items()))
        print(f"    the day's lowest hour vs its middle: {m[n]['low_vs_median']:+.1%} ({m[n]['snapshots']} snapshots)")
    print(f"  a cast nets {gold(m['net_now'])} today; trend {m['slopes_per_day'][0]:+.2%} to {m['slopes_per_day'][1]:+.2%} "
          f"a day; in {m['at_raid']['days_ahead']} days: price {gold(m['at_raid']['price'][0])}-"
          f"{gold(m['at_raid']['price'][1])}, net {gold(m['at_raid']['net'][0])}-{gold(m['at_raid']['net'][1])}")
    print("== A raid night")
    for label in ("now", "7_days_ago", "14_days_ago"):
        k = res["kit"][label]
        print(f"  {label}: core {gold(k['core_night'])}, with extras {gold(k['full_night'])}, flask {gold(k['flask'])}; "
              f"weeks: lean {gold(k['lean_week_2_nights'])}, full {gold(k['full_week_3_nights'])}, "
              f"with flasks {gold(k['flask_week_3_nights'])}")
    print("== Crafts (sells less the cut, against reagents)")
    for c in res["crafts"]:
        print(f"  {c['profession'][:5]} {c['craft'][:32]:32s} net {gold(c['net']):>9s} sells {gold(c['sells']):>9s} "
              f"materials {gold(c['materials']):>9s} listed {c['listings'] or 0:4.0f} left/day {c['left_a_day']:6.1f} "
              f"sure/day {c['sure_a_day']:5.1f}")
    de = res["disenchant"]
    print(f"== Disenchanting ({de['items_counted']} items with Forever counts)")
    for c in de["craft_then_disenchant"]:
        print(f"  {c['craft'][:30]:30s} disenchants to {gold(c['disenchants_to'])}, materials {gold(c['materials'])}, "
              f"merchant {gold(c['merchant'])} (n={c['counted']})")
    print(f"  listed under 90% of what they disenchant into: {de['listed_under_90pct_of_value'] or 'none'}")
    print("== Other houses (price / certain sales a day)")
    for n, hs in res["houses"].items():
        print(f"  {n[:28]:28s} " + " ".join(f"{h}:{gold(v['price'])}/{v['sure_a_day']:.0f}" for h, v in hs.items()))
    o = res["own"]
    print(f"== {a.char} since {o['since']}: {o['logged_in_hours']} logged-in hours; quests and loot "
          f"{gold(o['quest_and_loot_an_hour'])} an hour")
    for k, (i, x) in sorted(o["kinds_in_out"].items(), key=lambda kv: -(kv[1][0] + kv[1][1])):
        print(f"  {k:8s} in {gold(i):>9s} out {gold(x):>9s}")
    print(f"  auction sales on record {gold(o['sold_total'])}: " + ", ".join(f"{n} {gold(v)}" for n, v in o["sold_top"][:6]))
    if a.out:
        a.out.write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
