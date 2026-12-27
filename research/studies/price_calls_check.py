#!/usr/bin/env python3
"""How the named price calls of Dec 19-26 did, a week on (write-up: 2026-12-27-price-calls.md).

Five reads of house 114's daily rows (market days, `min_med`: the day's median of the hourly lowest listing), each a
derived number only:
  kinds     each kind of good after the Dec 17 hotfix: the "settled within a day" read (Dec 18-19) against now
  goods     the goods the calls named: price by market day from Dec 12, change since Dec 19 and Dec 12, certain sales
  cards     the frozen prediction cards' path so far: log change from the frozen base to the last five market days,
            against q10/q50/q90 (an interim read: the target windows are months away and nothing here scores a card)
  momentum  does a good's move over one week tell the next week's? Correlation over the liquid goods, and how many of
            the goods that moved over 15% kept going
  hours     the raid kit, Felcloth and Mooncloth by three-hour block of the Phoenix day, against the day's median, from
            Dec 19 (out of sample for the Dec 19 and Dec 25 time-of-day calls)

Usage:  python research/studies/price_calls_check.py --data /tmp/ds [--house 114] [--asof 2026-12-26] [--out x.json]
`--data` is a copy of the data branch. Nothing raw is written.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import statistics as st
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

import yaml

HOTFIX_PRE = ("2026-12-14", "2026-12-16")     # market days before the Dec 18 01:04 UTC hotfix post
HOTFIX_READ = ("2026-12-18", "2026-12-19")    # what the Dec 19 read saw
KINDS = {"herbs": ("Herb",), "potions and elixirs": ("Potions", "Potion", "Elixirs", "Elixir"),
         "flasks": ("Flasks", "Flask"), "leather": ("Leather",), "cloth": ("Cloth",), "enchanting": ("Enchanting",),
         "metal and stone": ("Metal & Stone",)}
NAMED = ("Mooncloth", "Felcloth", "Runecloth", "Bolt of Runecloth", "Rune Thread", "Ironweb Spider Silk",
         "Dark Rune", "Major Mana Potion", "Superior Mana Potion", "Greater Mageblood Elixir", "Sage's Tea",
         "Flask of Distilled Wisdom", "Greater Fire Protection Potion", "Pristine Scale", "Fel Leather",
         "Living Essence", "Dark Iron Ore", "Refined Deeprock Salt", "Cured Rugged Hide", "Illusion Dust",
         "Greater Eternal Essence", "Large Brilliant Shard", "Nexus Crystal", "Malleable Essence of Nature",
         "Twisted Nether Wand", "Dreambough Wand", "Lesser Eternal Wand", "Earthenweave Vest",
         "Earthenweave Leggings", "Earthenweave Mantle", "Lesser Mana Oil", "Long Elegant Feather")
KIT = {"Major Mana Potion": 8, "Greater Mageblood Elixir": 4, "Superior Mana Potion": 6, "Dark Rune": 6,
       "Sage's Tea": 4, "Lesser Mana Oil": 2}
PHOENIX = timedelta(hours=-7)


def days_between(a: str, b: str) -> list[str]:
    d0, d1 = date.fromisoformat(a), date.fromisoformat(b)
    return [(d0 + timedelta(days=k)).isoformat() for k in range((d1 - d0).days + 1)]


def num(x) -> float | None:
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


class Data:
    def __init__(self, root: Path, house: int):
        self.root, self.house = root, house
        self.meta: dict[int, dict] = {}
        with open(root / "static" / "items.jsonl", encoding="utf-8") as fh:
            for line in fh:
                j = json.loads(line)
                i = int(j["id"])
                self.meta[i] = {**self.meta.get(i, {}), **{k: v for k, v in j.items() if v is not None}}
        self._daily: dict[int, dict[int, dict[str, dict]]] = {}

    def daily(self, house: int | None = None) -> dict[int, dict[str, dict]]:
        h = house or self.house
        if h not in self._daily:
            rows: dict[int, dict[str, dict]] = defaultdict(dict)
            for f in sorted((self.root / "daily" / str(h)).glob("*.csv*")):
                opener = gzip.open if f.suffix == ".gz" else open
                with opener(f, "rt", encoding="utf-8") as fh:
                    for r in csv.DictReader(fh):
                        rows[int(r["item"])][r["day"]] = r
            self._daily[h] = rows
        return self._daily[h]

    def item(self, name: str) -> int | None:
        d = self.daily()
        ids = [i for i, m in self.meta.items() if m.get("name") == name and i in d]
        return max(ids, key=lambda i: len(d[i])) if ids else None

    def med(self, i: int, days: list[str], house: int | None = None) -> float | None:
        rows = self.daily(house).get(i, {})
        v = [num(rows[d]["min_med"]) for d in days if d in rows and num(rows[d]["min_med"])]
        return st.median(v) if v else None

    def sure(self, i: int, days: list[str]) -> float:
        rows = self.daily().get(i, {})
        v = [max(num(rows[d].get("sold_sure")) or 0, 0) for d in days if d in rows]
        return st.mean(v) if v else 0.0


def kinds(d: Data, asof: str) -> dict:
    now = days_between((date.fromisoformat(asof) - timedelta(days=2)).isoformat(), asof)
    pre, read = days_between(*HOTFIX_PRE), days_between(*HOTFIX_READ)
    out = {}
    for kind, subs in KINDS.items():
        r_read, r_now = [], []
        for i, rows in d.daily().items():
            if d.meta.get(i, {}).get("subclass") not in subs:
                continue
            p0 = d.med(i, pre)
            if not p0 or d.sure(i, now) * p0 / 1e4 < 5:          # 5g or more of certain sales a day
                continue
            a, b = d.med(i, read), d.med(i, now)
            if a and b:
                r_read.append(a / p0)
                r_now.append(b / p0)
        if r_read:
            out[kind] = {"goods": len(r_read), "dec18_19": round(st.median(r_read), 2), "now": round(st.median(r_now), 2)}
    return out


def goods(d: Data, asof: str) -> dict:
    marks = ["2026-12-12", "2026-12-19", "2026-12-21", "2026-12-25", asof]
    out = {}
    for n in NAMED:
        i = d.item(n)
        if i is None:
            continue
        p = {m: d.med(i, [m]) for m in marks}
        last = p[asof]
        out[n] = {"price": {m: round(v) if v else None for m, v in p.items()},
                  "vs_dec19": round(last / p["2026-12-19"] - 1, 3) if last and p["2026-12-19"] else None,
                  "vs_dec12": round(last / p["2026-12-12"] - 1, 3) if last and p["2026-12-12"] else None,
                  "sure_a_day": round(d.sure(i, days_between("2026-12-20", asof)), 1)}
    return out


def cards(d: Data, cards_dir: Path, asof: str) -> list[dict]:
    recent = days_between((date.fromisoformat(asof) - timedelta(days=4)).isoformat(), asof)
    out = []
    for f in sorted(cards_dir.glob("P*.yaml")):
        c = yaml.safe_load(f.read_text())
        fz = c.get("frozen")
        if not fz or c["target"].get("measure") != "log_change":
            continue
        per = {}
        for g, i in fz["ids"].items():
            ch = [math.log(m / b) for h, b in fz["base"][g].items()
                  if b and (m := d.med(int(i), recent, int(h)))]
            if ch:
                per[g] = round(st.mean(ch), 3)
        if not per:
            continue
        now, q = st.median(per.values()), c["forecast"]
        where = "below q10" if now < q["q10"] else "above q90" if now > q["q90"] else "inside"
        out.append({"id": c["id"], "now": round(now, 3), "q10": q["q10"], "q50": q["q50"], "q90": q["q90"],
                    "where": where, "target_ends": str(c["target"]["target_window"][1]), "goods": per})
    return out


def momentum(d: Data, asof: str) -> list[dict]:
    a = date.fromisoformat(asof)
    w = lambda end: days_between((end - timedelta(days=2)).isoformat(), end.isoformat())   # noqa: E731
    out = []
    for label, skip in (("all", ()), ("without herbs and what is brewed from them",
                                      KINDS["herbs"] + KINDS["potions and elixirs"] + KINDS["flasks"])):
        A, B, C = w(a - timedelta(days=14)), w(a - timedelta(days=7)), w(a)
        xs, ys, moved, kept = [], [], 0, 0
        for i in d.daily():
            m = d.meta.get(i, {})
            if m.get("class") not in ("Trade Goods", "Consumable", "Reagent", "Recipe", "Gem") or m.get("subclass") in skip:
                continue
            if d.sure(i, C) < 20:
                continue
            pa, pb, pc = d.med(i, A), d.med(i, B), d.med(i, C)
            if not (pa and pb and pc):
                continue
            x, y = math.log(pb / pa), math.log(pc / pb)
            xs.append(x)
            ys.append(y)
            if abs(x) > 0.15:
                moved += 1
                kept += x * y > 0 and abs(y) > 0.03
        out.append({"goods": label, "n": len(xs), "corr": round(st.correlation(xs, ys), 2), "moved_15pct": moved,
                    "kept_going": kept})
    return out


def hours(d: Data, since: str) -> dict:
    want = {*KIT, "Felcloth", "Mooncloth"}
    ids = {i: m["name"] for i, m in d.meta.items() if m.get("name") in want}
    snap: dict[str, dict[str, float]] = defaultdict(dict)
    for f in sorted((d.root / "hourly" / str(d.house)).glob("*/*.csv")):
        if f.stem < since:
            continue
        with open(f, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if (i := int(r["item"])) in ids:
                    snap[r["ts"]][ids[i]] = float(r["mkt"])
    series: dict[str, dict[datetime, float]] = defaultdict(dict)
    for ts, row in snap.items():
        t = datetime.strptime(ts, "%Y-%m-%dT%H:%MZ") + PHOENIX
        if all(k in row for k in KIT):
            series["raid kit"][t] = sum(row[k] * q for k, q in KIT.items())
        for k in ("Felcloth", "Mooncloth"):
            if k in row:
                series[k][t] = row[k]
    out = {}
    for name, s in series.items():
        by_day = defaultdict(list)
        for t, v in s.items():
            by_day[t.date()].append(v)
        mid = {k: st.median(v) for k, v in by_day.items() if len(v) >= 12}
        blocks = defaultdict(list)
        for t, v in s.items():
            if t.date() in mid:
                blocks[t.hour // 3 * 3].append(math.log(v / mid[t.date()]))
        out[name] = {"days": len(mid), "blocks": {f"{b:02d}h": round(math.exp(st.median(v)) - 1, 3)
                                                   for b, v in sorted(blocks.items())}}
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--house", type=int, default=114)
    ap.add_argument("--asof", default=None, help="last closed market day (default: the newest in the daily rows)")
    ap.add_argument("--cards", type=Path, default=Path(__file__).resolve().parents[1] / "predictions")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    d = Data(a.data, a.house)
    asof = a.asof or max(day for rows in d.daily().values() for day in rows)
    res = {"asof": asof, "kinds": kinds(d, asof), "goods": goods(d, asof), "cards": cards(d, a.cards, asof),
           "momentum": momentum(d, asof), "hours": hours(d, "2026-12-19")}
    g = lambda c: "-" if c is None else f"{c / 1e4:.2f}g" if c >= 1e4 else f"{c / 100:.1f}s"   # noqa: E731
    print(f"== Each kind after the hotfix (price against Dec 14-16), as of {asof}")
    for k, v in res["kinds"].items():
        print(f"  {k:22} goods {v['goods']:4}  Dec 18-19 {v['dec18_19']:.2f}  now {v['now']:.2f}")
    print("== Named goods (min_med by market day)")
    for n, v in res["goods"].items():
        p = v["price"]
        pct = lambda x: "  -  " if x is None else f"{x * 100:+.0f}%"   # noqa: E731
        print(f"  {n:30} " + " ".join(f"{g(x):>8}" for x in p.values())
              + f"  vs Dec 19 {pct(v['vs_dec19']):>5}  vs Dec 12 {pct(v['vs_dec12']):>5}  sure/day {v['sure_a_day']:.0f}")
    print("== Frozen cards so far (interim, not a score)")
    for c in res["cards"]:
        print(f"  {c['id']:32} {c['now']:+.2f} in [{c['q10']:+.2f} {c['q50']:+.2f} {c['q90']:+.2f}] {c['where']}")
    print("== Does last week's move tell next week's?")
    for m in res["momentum"]:
        print(f"  {m['goods']}: {m['n']} goods, corr {m['corr']:+.2f}; {m['kept_going']} of {m['moved_15pct']} "
              f"that moved over 15% kept going")
    print("== By three-hour block of the Phoenix day, against the day's median (from Dec 19)")
    for n, v in res["hours"].items():
        print(f"  {n:10} days {v['days']}: " + " ".join(f"{b}:{x * 100:+.1f}%" for b, x in v["blocks"].items()))
    if a.out:
        a.out.write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
