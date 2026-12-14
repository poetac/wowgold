"""When each tier first appeared on house 114 (Auctionator backfill, any scan), and its quantity then: the speed of
Normal's leveling crowd, the clock the Hardcore templates stretch. Derived numbers only."""
import argparse
import sys

import pandas as pd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--groups", required=True)
    a = ap.parse_args()
    sys.path.insert(0, a.src)
    from wowgold import auctionator as A
    from wowgold.store import Store
    bf = A.load_backfill(Store(a.data, "/tmp/wg-cache"))
    bf["item"] = bf["item"].astype(int)
    full = bf.groupby("day").size()
    full = set(full[full >= 3000].index)
    g = pd.read_csv(a.groups, encoding="utf-8")
    g = g[~g.group.str.startswith("card")].drop_duplicates("id")
    rows = []
    for _, r in g.iterrows():
        x = bf[bf.item == r.id].sort_values("day")
        xf = x[x.day.isin(full)]
        rows.append({"group": r.group, "band": r.band, "item": r["item"], "ilvl": r.item_level,
                     "first_full_scan": xf.day.iloc[0] if len(xf) else None,
                     "qty_then": int(xf.qty.iloc[0]) if len(xf) else None,
                     "qty_nov25_27": int(x[x.day >= "2026-11-25"].qty.median()) if (x.day >= "2026-11-25").any() else None})
    out = pd.DataFrame(rows)
    with pd.option_context("display.width", 200, "display.max_rows", 300):
        print(out[out.group.isin(["cloth", "ore", "herb", "leather", "endgame", "enchanting"])].to_string(index=False))


if __name__ == "__main__":
    main()
