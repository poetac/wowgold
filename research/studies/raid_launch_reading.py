#!/usr/bin/env python3
"""What the Dec 9 raid unlock did to the goods the owner gathers, holds or plans to buy (house 114).

A reading for the plan, not a test: it scores none of E1, C1, C2 or LC4 (research/AGENDA.md), which keep their own
dates and rules. Written Dec 11, 2026 after the owner said "the market moved in extreme ways".

  before   the median hourly lowest listing (min) from Dec 6, 10:00 UTC to the unlock (Dec 9, 23:00 UTC)
  now      the median hourly min over the last 24 hours before --now
  peak     the highest hourly min since the unlock
  sales    sold_lo per measured hour x 24 over the same windows (rows with gap_h > 0; from Dec 1 the buyer's order)
  daily    the median hourly min per market day (10:00 UTC), for the goods named in GOODS

Usage: python3 -I research/studies/raid_launch_reading.py --hourly <data>/hourly/114 --items <data>/static/items.jsonl
       [--now 2026-12-11T16:30Z] [--movers 40]
Prints the named goods, then the biggest movers among goods worth 20s or more with 5 or more sales a day.
"""
import argparse
import glob
import json

import pandas as pd

UNLOCK = "2026-12-09T23:00Z"
GOODS = {
    # the raid shopping list (config/shopping.yaml) and its cheaper mana potion
    13444: "Major Mana Potion", 13443: "Superior Mana Potion", 250341: "Greater Mageblood Elixir",
    20520: "Dark Rune", 249870: "Sage's Tea", 20747: "Lesser Mana Oil", 250333: "Greater Cleric's Elixir",
    250949: "Major Mender's Potion", 13447: "Elixir of the Sages", 13457: "Greater Fire Protection Potion",
    # flasks and their herbs
    13510: "Flask of the Titans", 13511: "Flask of Distilled Wisdom", 13512: "Flask of Supreme Power",
    8846: "Gromsblood", 13463: "Dreamfoil", 13465: "Mountain Silversage", 13464: "Golden Sansam", 8836: "Arthas' Tears",
    8838: "Sungrass", 3356: "Kingsblood", 13468: "Black Lotus",
    # cooldown products and their inputs
    14342: "Mooncloth", 14256: "Felcloth", 12360: "Arcanite Bar", 15407: "Cured Rugged Hide", 7080: "Essence of Water",
    7068: "Elemental Fire",
    # what he skins and fishes
    8170: "Rugged Leather", 14047: "Runecloth", 6358: "Oily Blackmouth", 13422: "Stonescale Eel", 6359: "Firefin Snapper",
    249399: "Frilled Lichen",
    # play-money wagers of Dec 1 (Craftsman's Writs became one-time quests on Dec 8)
    264078: "Craftsman's Writ: Golden Scale Gauntlets",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hourly", required=True)
    ap.add_argument("--items", required=True)
    ap.add_argument("--now", default=None)
    ap.add_argument("--movers", type=int, default=40)
    a = ap.parse_args()

    names = {}
    for line in open(a.items):
        j = json.loads(line)
        if j.get("name"):
            names[j["id"]] = j["name"]
    files = sorted(glob.glob(f"{a.hourly}/2026-12/2026-12-*.csv*"))
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    df["ts"] = pd.to_datetime(df.ts, utc=True)
    now = pd.Timestamp(a.now) if a.now else df.ts.max()
    unlock = pd.Timestamp(UNLOCK)
    df = df[df.ts <= now]

    def window(x):
        g = x.groupby("item")
        m = x[x.gap_h > 0]
        s = m.assign(s=m.sold_lo.clip(lower=0)).groupby("item")[["s", "gap_h"]].sum()
        return pd.DataFrame({"min": g["min"].median(), "sales": s.s / s.gap_h * 24})

    before = window(df[(df.ts >= pd.Timestamp("2026-12-06T10:00Z")) & (df.ts < unlock)])
    last = window(df[df.ts > now - pd.Timedelta(hours=24)])
    t = before.join(last, lsuffix="_before", rsuffix="_now", how="inner")
    t["peak"] = df[df.ts >= unlock].groupby("item")["min"].max()
    t["chg"] = t.min_now / t.min_before - 1
    t["name"] = [names.get(i, GOODS.get(i, str(i))) for i in t.index]
    for c in ("min_before", "min_now", "peak"):
        t[c] = (t[c] / 1e4).round(3)  # gold
    cols = ["name", "min_before", "min_now", "peak", "chg", "sales_before", "sales_now"]
    pd.set_option("display.width", 200)
    print(f"house 114, before = Dec 6 10:00 UTC to the unlock, now = 24 h to {now:%Y-%m-%d %H:%M} UTC; gold")
    print(t.loc[[i for i in GOODS if i in t.index], cols].round(2).to_string())

    df["day"] = (df.ts - pd.Timedelta(hours=10)).dt.strftime("%m-%d")
    d = df[df.item.isin(GOODS)].groupby(["item", "day"])["min"].median().unstack() / 1e4
    d.index = [GOODS[i] for i in d.index]
    d = d[[c for c in d.columns if c >= "12-03"]]
    print("\nmedian hourly lowest listing by market day, gold")
    print(d.round(3).to_string())

    v = t[((t.min_before >= 0.2) | (t.min_now >= 0.2)) & ((t.sales_before >= 5) | (t.sales_now >= 5))]
    print(f"\nbiggest movers ({len(v)} goods of 20s or more with 5 or more sales a day)")
    print(v.sort_values("chg", ascending=False).head(a.movers)[cols].round(2).to_string())
    print(v.sort_values("chg").head(a.movers)[cols].round(2).to_string())


if __name__ == "__main__":
    main()
