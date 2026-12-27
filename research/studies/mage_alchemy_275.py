#!/usr/bin/env python3
"""The mage's Alchemy 225 -> 275 (and 300), priced on house 114, and whether the Arcanite transmute pays it back.

Write-up: research/studies/2026-12-27-mage-arcanite.md. Reads a copy of the data branch (WOWGOLD_DATA, default
./datastore): daily/114/<month>.csv, hourly/114/<month>/<day>.csv, static/items.jsonl, static/client/items.jsonl.
Prints derived numbers only.

Prices: "now" = median of the hourly market price (`mkt`) since the last market day opened (10:00 UTC);
"7d" = median of the last seven daily `mkt_avg`. A crafted good sold back is valued at the better of the AH price
after the 5% cut and the merchant price from the client tables (`s`), and only counted if it sells (see the
write-up: the AH figure is an upper bound for goods that sell a few a day).

Routes (crafts per step):
  A  Wowhead's Forever Alchemy guide (updated Nov 3, 2026): Philosopher's Stone, Greater Mana Potion,
     Draught of Detect Undead, Superior Mana Potion, Major Discolored Healing Potion.
  B  wow-professions' Forever guide: stone, Nature Protection Potion, Elixir of Greater Intellect and Greater
     Agility, Stonescale Oil, Elixir of Greater Defense.
  C  the pick: A's first step (Greater Mana at Halsey, Undercity) then B from 240, so no bind-on-pickup recipe
     needs a trip (Nature Protection binds on pickup: Booty Bay or Gadgetzan; Major Discolored: a Silverpine quest).
Both guides give the craft counts; the skill colours of trainer recipes are not in our client tables, so each
route also gets a +25% herb buffer (BUFFER) for yellow crafts that give no point.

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
STONE = ("225-226", 1, [("Iron Bar", 4), ("Black Vitriol", 1), ("Purple Lotus", 4), ("Firebloom", 4)], None, 0)
ROUTES = {
    "A to 275 (Wowhead guide)": (
        [STONE,
         ("226-240", 20, [("Khadgar's Whisker", 1), ("Goldthorn", 1), (LV, 1)], "Greater Mana Potion", 1),
         ("240-260", 23, [("Arthas' Tears", 1), (CV, 1)], "Draught of Detect Undead", 1),
         ("260-270", 10, [("Sungrass", 1), ("Blindweed", 1), (CV, 1)], "Superior Mana Potion", 1),
         ("270-275", 6, [(CV, 1), ("Plaguebloom", 1), ("Murloc Eye", 1)], "Major Discolored Healing Potion", 1)],
        # recipe/fee: stone recipe 80s (Pestlezugg); Detect Undead trainer fee not read (allow 1g);
        # Superior Mana recipe 1.2g at a vendor (client price) or ~1.5g on the AH; Major Discolored 10s (BoP)
        {"Recipe: Philosopher's Stone": 0.80, "Detect Undead fee (not read)": 1.00,
         "Recipe: Superior Mana Potion": 1.20, "Recipe: Major Discolored Healing Potion": 0.10},
    ),
    "B to 275 (wow-professions)": (
        [STONE,
         ("226-235", 31, [("Liferoot", 1), ("Stranglekelp", 1), (LV, 1)], "Nature Protection Potion", 1),
         ("235-240", 5, [("Blindweed", 1), ("Khadgar's Whisker", 1), (CV, 1)], "Elixir of Greater Intellect", 1),
         ("240-250", 10, [("Sungrass", 1), ("Goldthorn", 1), (CV, 1)], "Elixir of Greater Agility", 1),
         ("250-260", 47, [("Stonescale Eel", 1), (LV, 1)], "Stonescale Oil", 2),
         ("260-265", 9, [("Sungrass", 1), ("Goldthorn", 1), (CV, 1)], "Elixir of Greater Agility", 1),
         ("265-275", 10, [("Stonescale Oil", 2), ("Sungrass", 1), (CV, 1)], "Elixir of Greater Defense", 1)],
        {"Recipe: Philosopher's Stone": 0.80, "Recipe: Nature Protection Potion": 0.20,
         "Recipe: Elixir of Superior Defense": 1.30, "trainer fees (not read)": 0.50},
    ),
    "C to 275 (pick: no BoP recipe)": (
        [STONE,
         ("226-240", 20, [("Khadgar's Whisker", 1), ("Goldthorn", 1), (LV, 1)], "Greater Mana Potion", 1),
         ("240-250", 10, [("Sungrass", 1), ("Goldthorn", 1), (CV, 1)], "Elixir of Greater Agility", 1),
         ("250-260", 47, [("Stonescale Eel", 1), (LV, 1)], "Stonescale Oil", 2),
         ("260-265", 9, [("Sungrass", 1), ("Goldthorn", 1), (CV, 1)], "Elixir of Greater Agility", 1),
         ("265-275", 10, [("Stonescale Oil", 2), ("Sungrass", 1), (CV, 1)], "Elixir of Greater Defense", 1)],
        {"Recipe: Philosopher's Stone": 0.80, "Recipe: Elixir of Superior Defense (AH)": 1.61,
         "trainer fees (not read)": 0.50},
    ),
    "A 275-300 (Legacy point)": (
        [("275-300", 25, [(CV, 1), ("Plaguebloom", 1), ("Murloc Eye", 1)], "Major Discolored Healing Potion", 1)],
        {},
    ),
}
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
    opened = (datetime.combine(day, datetime.min.time()) + timedelta(hours=10)).isoformat()[:13]
    if datetime.now(timezone.utc).date() == day and datetime.now(timezone.utc).hour < 10:
        opened = (datetime.combine(day - timedelta(days=1), datetime.min.time()) + timedelta(hours=10)).isoformat()[:13]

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

    for key in ("now", "7d"):
        print(f"\n== prices: {key} ==")
        for route, (steps, fees) in ROUTES.items():
            mats = back = 0.0
            for rng, crafts, reag, out, oq in steps:
                c = sum(q * price(n, key) for n, q in reag) * crafts
                b = 0.0
                if out:
                    b = crafts * oq * max(price(out, key) * CUT, sell[iid(out)] / 10000)
                mats += c
                back += b
                print(f"  {route:28s} {rng:8s} {crafts:3d}x {out or 'Philosopher' + chr(39) + 's Stone':34s}"
                      f" mats {c:5.2f}g  back {b:5.2f}g  (sells {sold(out) if out else 0:.0f}/day)")
            f = sum(fees.values())
            print(f"  {route:28s} mats {mats:.2f}g (x{BUFFER} buffer {mats * BUFFER:.2f}g) + recipes/fees {f:.2f}g;"
                  f" back {back:.2f}g; net {mats * BUFFER + f - back:.2f}g")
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
    print(f"  fixed before the first cast: {sum(FIXED.values()):.2f}g ({', '.join(FIXED)})")


if __name__ == "__main__":
    main()
