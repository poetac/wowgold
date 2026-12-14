#!/usr/bin/env python3
"""P2 read: listing length, post size and posting hour on the first five full market days from Dec 3
(research/AGENDA.md, P2 and its "How it is read", written before the reading).

It runs `post_timing.py`'s made-up posts over the archives given, keeps the posts started on the named market days
and the goods he posted in the window, and reads three contrasts with 90% ranges that draw whole market days:
  length  value per unit sold (and share sold) of a 24-hour listing minus an 8-hour one, at 2 hours of sales
  cap     value per unit sold at 2 hours of sales minus at 8 hours, on 24-hour listings (8-hour ones beside it)
  hour    evening (7 pm to midnight Phoenix) minus the other hours, 24-hour listings of 2 hours of sales
each under the three sales readings (sure, mid, count), for house 114 and the seven houses pooled.

Usage:  PYTHONPATH=src python research/studies/p2_listing_length.py --archives /tmp/arch --data /tmp/ds \
            --raw /tmp/raw --days 2026-12-03,2026-12-04,2026-12-05,2026-12-06,2026-12-10 \
            --posted-from 2026-11-27T10:00Z --posted-to 2026-12-11T10:00Z --out p2.json
Nothing raw is written: contrasts, ranges and counts.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import post_timing as pt  # noqa: E402

DRAWS, SEED = 2000, 11


def per_day(g: pd.DataFrame) -> pd.DataFrame:
    """Sums per market day: units sold, posted, and value (paid after the cut less deposits lost)."""
    s = g.assign(val=g["rev"] - g["lost"]).groupby("day")[["got", "q", "val"]].sum()
    s["posts"] = g.groupby("day").size()
    return s


def ratios(s: pd.DataFrame) -> tuple[float, float]:
    got = s["got"].sum()
    return (float(s["val"].sum() / got) if got else np.nan, float(got / s["q"].sum()) if s["q"].sum() else np.nan)


def contrast(a: pd.DataFrame, b: pd.DataFrame, days: list[str]) -> dict:
    """a minus b, value per unit sold and share sold, pooled ratio of sums; the range draws whole days."""
    da, db = per_day(a).reindex(days).fillna(0), per_day(b).reindex(days).fillna(0)
    va, fa = ratios(da)
    vb, fb = ratios(db)
    rng = np.random.default_rng(SEED)
    dv, dfl = [], []
    for _ in range(DRAWS):
        pick = rng.integers(0, len(days), len(days))
        xa, xb = da.iloc[pick], db.iloc[pick]
        ra, rb = ratios(xa), ratios(xb)
        dv.append(ra[0] - rb[0])
        dfl.append(ra[1] - rb[1])
    r4 = lambda x: round(float(x), 4)  # noqa: E731
    per = {d: [r4(ratios(da.loc[[d]])[0] - ratios(db.loc[[d]])[0]) if da.loc[d, "got"] and db.loc[d, "got"]
               else None] for d in days}
    return {"value_a": r4(va), "value_b": r4(vb), "value_diff": r4(va - vb),
            "value_range": [r4(x) for x in np.nanpercentile(dv, [5, 95])],
            "fill_a": r4(fa), "fill_b": r4(fb), "fill_diff": r4(fa - fb),
            "fill_range": [r4(x) for x in np.nanpercentile(dfl, [5, 95])],
            "value_diff_by_day": {d: v[0] for d, v in per.items()},
            "posts_a": int(len(a)), "posts_b": int(len(b)), "goods": int(pd.concat([a, b])["item"].nunique())}


def read(sim: pd.DataFrame, days: list[str]) -> dict:
    out = {}
    for reading, r in sim.groupby("reading"):
        res = {
            "length_24h_minus_8h": contrast(r[(r["D"] == 24) & (r["hs"] == 2)], r[(r["D"] == 8) & (r["hs"] == 2)],
                                            days),
            "cap_2h_minus_8h_on_24h": contrast(r[(r["D"] == 24) & (r["hs"] == 2)],
                                               r[(r["D"] == 24) & (r["hs"] == 8)], days),
            "cap_2h_minus_8h_on_8h": contrast(r[(r["D"] == 8) & (r["hs"] == 2)], r[(r["D"] == 8) & (r["hs"] == 8)],
                                              days),
        }
        s24 = r[(r["D"] == 24) & (r["hs"] == 2)]
        res["evening_minus_other"] = contrast(s24[s24["phx"].isin(pt.EVENING)], s24[~s24["phx"].isin(pt.EVENING)],
                                              days)
        out[reading] = res
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--archives", required=True, type=Path)
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--raw", type=Path)
    ap.add_argument("--days", required=True, help="comma-separated market days (YYYY-MM-DD)")
    ap.add_argument("--posted-from", required=True)
    ap.add_argument("--posted-to", required=True)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    days = a.days.split(",")
    res = pt.run(a.archives, a.data, a.raw)
    sim = res.pop("_sim")
    posts = pt.his_posts(a.data)
    t = pd.to_datetime(posts["t"], unit="s", utc=True)
    posted = set(posts.loc[(t >= pd.Timestamp(a.posted_from)) & (t < pd.Timestamp(a.posted_to)), "item"])
    sim = sim[sim["day"].isin(days) & sim["item"].isin(posted)]
    missing = sorted(set(days) - set(sim["day"]))
    if missing:
        # a post's 24 hours must end inside the archives: a day whose next day is not archived yet has no posts
        sys.exit(f"no made-up posts on {', '.join(missing)}: the archives must reach 24 hours past each day")
    out = {"days": days, "days_with_posts": sorted(sim["day"].unique()),
           "goods": int(sim["item"].nunique()), "goods_114": int(sim.loc[sim["house"] == 114, "item"].nunique()),
           "chain_share_by_kind": res.get("chain_share_by_kind"),
           "pooled": read(sim, days), "house_114": read(sim[sim["house"] == 114], days)}
    text = json.dumps(out, indent=1, default=str)
    if a.out:
        a.out.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
