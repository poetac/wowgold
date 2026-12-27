#!/usr/bin/env python3
"""The mage's Alchemy 225 -> 275 (and 300), priced on house 114, and whether the Arcanite transmute pays it back.

Write-up: research/studies/2026-12-27-mage-arcanite.md. Reads a copy of the data branch (WOWGOLD_DATA, default
./datastore): daily/114/<month>.csv, hourly/114/<month>/<day>.csv, static/items.jsonl, static/client/items.jsonl.
Prints derived numbers only.

Prices: "now" = median of the hourly market price (`mkt`) over the last 24 hours of snapshots;
"7d" = median of the last seven daily `mkt_avg`. A crafted good sold back is valued at the better of the AH price
after the 5% cut and the merchant price from the client tables (`s`), and only counted if it sells (see the
write-up: the AH figure is an upper bound for goods that sell a few a day).

Route: chosen step by step from Forever's own skill colours (client table SkillLineAbility, build 1.60.1.71619,
via wago.tools: TrivialSkillLineRankLow = turns yellow, TrivialSkillLineRankHigh = turns grey, green halfway).
A craft gives a point every time while orange, then with chance (grey - skill) / (grey - yellow). At each skill
point the recipe with the lowest expected cash per point (materials less the merchant price of what it makes) is
taken; the auction value of the crafts is reported beside it as the upside. Learn skills: recipe items from the
client's item table (`rr`); trainer recipes (Greater Mana, Greater Intellect, Greater Agility, Detect Undead,
Stonescale Oil) at their original-game learn skills, which the client cannot show (trainer data is server-side;
their yellow and grey values equal the original game's).

Run: WOWGOLD_DATA=/tmp/ds python research/studies/mage_alchemy_275.py [--day 2026-12-27]
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import os
import statistics as st
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HOUSE = 114
CUT = 0.95
BUFFER = 1.25
DS = Path(os.environ.get("WOWGOLD_DATA", "datastore"))

CV, LV = "Crystal Vial", "Leaded Vial"
STONE = [("Iron Bar", 4), ("Black Vitriol", 1), ("Purple Lotus", 4), ("Firebloom", 4)]   # 225 -> 226, orange
# recipe: (learn, yellow, grey, reagents, made per craft)
RECIPES = {
    "Greater Mana Potion": (205, 220, 260, [("Khadgar's Whisker", 1), ("Goldthorn", 1), (LV, 1)], 1),
    "Draught of Detect Undead": (230, 245, 285, [("Arthas' Tears", 1), (CV, 1)], 1),
    "Elixir of Greater Intellect": (235, 250, 290, [("Blindweed", 1), ("Khadgar's Whisker", 1), (CV, 1)], 1),
    "Elixir of Greater Agility": (240, 255, 295, [("Sungrass", 1), ("Goldthorn", 1), (CV, 1)], 1),
    "Stonescale Oil": (250, 250, 260, [("Stonescale Eel", 1), (LV, 1)], 2),
    "Major Discolored Healing Potion": (250, 290, 330, [(CV, 1), ("Plaguebloom", 1), ("Murloc Eye", 1)], 1),
    "Superior Mana Potion": (260, 275, 315, [("Sungrass", 1), ("Blindweed", 1), (CV, 1)], 1),
    "Elixir of Greater Defense": (265, 280, 320, [("Stonescale Oil", 2), ("Sungrass", 1), (CV, 1)], 1),
}
# recipes and fees for the chosen route (g): stone recipe 80s (Pestlezugg; 1.31g on the AH), Elixir of Superior
# Defense (teaches Greater Defense; 1.3g at a merchant, ~1.6g on the AH), trainer fees not read (allow 50s)
FEES = {"Recipe: Philosopher's Stone": 0.80, "Recipe: Elixir of Superior Defense": 1.61, "trainer fees (not read)": 0.50}
FIXED = {"Artisan Alchemy (Rogvar, Stonard / Shurome, Felwood)": 5.0, "Recipe: Transmute Arcanite (Pestlezugg)": 5.0}
TRANSMUTES = {"Arcanite Bar": ("Thorium Bar", "Arcane Crystal"), "Legionite Bar": ("Heavy Thorium Bar", "Fel Crystal")}


def load(day: date):
    names: dict[str, list[int]] = collections.defaultdict(list)
    sell: dict[int, int] = {}
    for line in open(DS / "static/client/items.jsonl"):
        r = json.loads(line)
        sell[r["id"]] = r.get("s") or 0
        names[r["n"].lower()].append(r["id"])
    month = day.strftime("%Y-%m")
    daily: dict[int, dict] = collections.defaultdict(dict)
    for r in csv.DictReader(open(DS / f"daily/{HOUSE}/{month}.csv")):
        daily[int(r["item"])][r["day"]] = r
    hourly: dict[int, list] = collections.defaultdict(list)
    for d in (day - timedelta(days=1), day):
        f = DS / f"hourly/{HOUSE}/{d.strftime('%Y-%m')}/{d.isoformat()}.csv"
        if f.exists():
            for r in csv.DictReader(open(f)):
                hourly[int(r["item"])].append(r)
    return names, sell, daily, hourly


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", default=datetime.now(timezone.utc).date().isoformat())
    a = ap.parse_args()
    day = date.fromisoformat(a.day)
    names, sell, daily, hourly = load(day)
    last = max((r["ts"] for rows in hourly.values() for r in rows), default="")
    opened = (datetime.fromisoformat(last[:19]) - timedelta(hours=24)).isoformat()[:13] if last else "9999"
    def iid(n: str) -> int:
        ids = names[n.lower()]
        live = [i for i in ids if i in daily or i in hourly]
        return (live or ids)[0]

    def price(n: str, key: str) -> float:
        i = iid(n)
        hr = [float(r["mkt"]) for r in hourly.get(i, []) if r["ts"][:13] >= opened and r.get("mkt")]
        days = sorted(daily.get(i, {}))[-7:]
        wk = st.median(float(daily[i][d]["mkt_avg"]) for d in days) if days else 0.0
        v = (st.median(hr) if hr else wk) if key == "now" else wk
        return v / 10000

    def sold(n: str) -> float:
        i = iid(n)
        days = sorted(daily.get(i, {}))[-7:]
        return st.median(float(daily[i][d]["sold_sure"]) for d in days) if days else 0.0

    def chance(rec: str, skill: int) -> float:
        learn, yellow, grey = RECIPES[rec][:3]
        if skill < learn:
            return 0.0
        return 1.0 if skill < yellow else max(0.0, (grey - skill) / (grey - yellow))

    for key in ("now", "7d"):
        print(f"\n== prices: {key} ==")

        def cash(rec: str, key: str = key) -> float:
            return sum(q * price(n, key) for n, q in RECIPES[rec][3])

        def vend(rec: str) -> float:
            return RECIPES[rec][4] * sell[iid(rec)] / 10000

        def ah(rec: str, key: str = key) -> float:
            return RECIPES[rec][4] * max(price(rec, key) * CUT, sell[iid(rec)] / 10000)

        stone = sum(q * price(n, key) for n, q in STONE)
        for a, b in ((226, 275), (275, 300)):
            steps: list[list] = []
            mats = net = upside = 0.0
            for skill in range(a, b):
                rec = min((r for r in RECIPES if chance(r, skill) > 0),
                          key=lambda r: (cash(r) - vend(r)) / chance(r, skill))
                n = 1 / chance(rec, skill)
                mats += cash(rec) * n
                net += (cash(rec) - vend(rec)) * n
                upside += (cash(rec) - ah(rec)) * n
                if steps and steps[-1][0] == rec:
                    steps[-1][2], steps[-1][3] = skill + 1, steps[-1][3] + n
                else:
                    steps.append([rec, skill, skill + 1, n])
            for rec, x, y, n in steps:
                print(f"  {x}-{y:<4d} ~{n:4.1f} x {rec:32s} {cash(rec):.3f}g each, sells {sold(rec):.0f}/day")
            print(f"  {a}-{b}: materials {mats:.2f}g; net {net:.2f}g if sold to a merchant, {upside:.2f}g on the AH")
        print(f"  stone (225-226) {stone:.2f}g; recipes and fees {sum(FEES.values()):.2f}g; fixed {sum(FIXED.values()):.2f}g")
        for bar, (base, crystal) in TRANSMUTES.items():
            m = price(bar, key) * CUT - price(base, key) - price(crystal, key)
            print(f"  {bar:14s} {price(bar, key):6.2f}g - {base} {price(base, key):.2f}g - {crystal}"
                  f" {price(crystal, key):.2f}g = {m:.2f}g a cast after the cut; bars sold {sold(bar):.0f}/day")

    print("\n== Arcanite margin by market day (daily mkt_avg) ==")
    xs, ys = [], []
    bar, thor, cry = iid("Arcanite Bar"), iid("Thorium Bar"), iid("Arcane Crystal")
    for k, d in enumerate(sorted(daily[bar])):
        if d in daily[thor] and d in daily[cry]:
            m = (float(daily[bar][d]["mkt_avg"]) * CUT - float(daily[thor][d]["mkt_avg"])
                 - float(daily[cry][d]["mkt_avg"])) / 10000
            xs.append(k)
            ys.append(m)
            print(f"  {d} {m:6.2f}g")
    x, y = xs[-14:], ys[-14:]
    mx, my = sum(x) / len(x), sum(y) / len(y)
    slope = sum((p - mx) * (q - my) for p, q in zip(x, y)) / sum((p - mx) ** 2 for p in x)
    print(f"  last 14 market days: mean {my:.2f}g, slope {slope:+.2f}g a day")


if __name__ == "__main__":
    main()
