#!/usr/bin/env python3
"""Do buyers take the cheapest listing first and, at an equal price, the newest? (research/AGENDA.md, test S1)

The sales count in src/wowgold/snapshot.py walks a good's listings in that order from market day Dec 1, 2026. The
order was read off one hour: the two raw snapshots of house 114 on Nov 29, 10:26 and 11:26 UTC. This script is the
check, written so it can be run on any other pair (`raw<house>_<day>.csv.gz` and `rawb<house>_<day>.csv.gz` from the
monthly `raw-YYYY-MM` release, downloaded into a directory outside the repository).

A certain fill is a listing present in both snapshots with fewer units in the second: somebody bought part of it,
and no cancel can explain that. If buyers take the cheapest first and the newest (the highest listing id) at an
equal price, then for every good with a certain fill
  A  no listing cheaper than the fill stands unchanged in the second snapshot;
  B  the listings at the fill's price that are newer than the filled one are gone;
  C  the listings at the fill's price that are older, and long-dated so they cannot have run out, mostly stand.

The first pair (Nov 29): 391 goods with a certain fill. A: 0 of 3,727 cheaper listings unchanged. B: 1,218 of
1,218 newer listings gone. C: 155 of 2,946 older long-dated listings gone (5.3%).

The bar for a second pair, written on Nov 30 before one existed: the order holds if unchanged cheaper listings are
under 1% of the cheaper ones (A), at least 95% of the newer listings at the fill's price are gone (B), and the
older long-dated ones went at under a third of the newer ones' rate (C). If A or B fails, the walk in
snapshot.diff_snapshots is wrong for that hour and the new sales series needs another look before it is used.

Run:  python research/studies/buyers_order.py --first raw114_2026-11-30.csv.gz --second rawb114_2026-11-30.csv.gz
"""
import argparse
import json

import pandas as pd

LONG = ("LONG", "VERY_LONG")


def check(first: pd.DataFrame, second: pd.DataFrame) -> dict:
    """The three counts for one pair of raw snapshots (columns id, item, qty, unit, tl)."""
    j = first.merge(second[["id", "qty"]], on="id", how="left", suffixes=("", "_b"))
    j["gone"] = j["qty_b"].isna()
    j["cut"] = ~j["gone"] & (j["qty_b"] < j["qty"])
    j["same"] = ~j["gone"] & (j["qty_b"] == j["qty"])
    fills = j[j["cut"]]
    if fills.empty:
        return {"goods_with_a_certain_fill": 0}
    price = fills.groupby("item")["unit"].max().rename("fill_price")          # the dearest listing a buyer reached
    at = fills.join(price, on="item")
    newest = at[at["unit"] == at["fill_price"]].groupby("item")["id"].max().rename("fill_id")
    x = j.join(price, on="item", how="inner").join(newest, on="item")
    cheaper = x[x["unit"] < x["fill_price"]]
    level = x[(x["unit"] == x["fill_price"]) & ~x["cut"]]
    newer = level[level["id"] > level["fill_id"]]
    older = level[(level["id"] < level["fill_id"]) & level["tl"].isin(LONG)]
    out = {
        "goods_with_a_certain_fill": int(price.shape[0]), "certain_fills": int(len(fills)),
        "cheaper_listings": int(len(cheaper)), "cheaper_unchanged": int(cheaper["same"].sum()),
        "newer_at_the_fills_price": int(len(newer)), "newer_gone": int(newer["gone"].sum()),
        "older_long_dated_at_the_fills_price": int(len(older)), "older_gone": int(older["gone"].sum()),
    }
    a = out["cheaper_unchanged"] / out["cheaper_listings"] if out["cheaper_listings"] else None
    b = out["newer_gone"] / out["newer_at_the_fills_price"] if out["newer_at_the_fills_price"] else None
    c = out["older_gone"] / out["older_long_dated_at_the_fills_price"] if out["older_long_dated_at_the_fills_price"] else None
    out.update(share_cheaper_unchanged=None if a is None else round(a, 4), share_newer_gone=None if b is None else round(b, 4),
               share_older_gone=None if c is None else round(c, 4))
    if a is None or b is None or c is None:
        out["verdict"] = "too few listings to say"
    elif a < 0.01 and b >= 0.95 and c < b / 3:
        out["verdict"] = "the order holds"
    else:
        out["verdict"] = "the order does not hold on this pair: look at snapshot.diff_snapshots before using the new series"
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--first", required=True)
    ap.add_argument("--second", required=True)
    a = ap.parse_args()
    print(json.dumps(check(pd.read_csv(a.first), pd.read_csv(a.second)), indent=2))


if __name__ == "__main__":
    main()
