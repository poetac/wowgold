"""The Normal card's null: how far the Normal leveling basket moves against house 114's own level over two weeks
with no Hardcore launch (the spread the card's quantiles must cover).

Per-good log change of a 3-day base median to a 7-day target median starting 10 days after the base ends (the
template's L-5..L-3 to L+7..L+13), minus the house control (median log change of every item with 20+ listed in
both windows). Backfill (Auctionator mid) before Nov 28, API min_med from Nov 28; windows never straddle the splice.
Derived numbers only.
"""
import argparse
import sys
from datetime import date, timedelta

import numpy as np
import pandas as pd


def days(a, n):
    d = date.fromisoformat(a)
    return [(d + timedelta(k)).isoformat() for k in range(n)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--groups", required=True)
    a = ap.parse_args()
    sys.path.insert(0, a.src)
    from wowgold import auctionator as A
    from wowgold.store import Store
    s = Store(a.data, "/tmp/wg-cache")
    bf = A.load_backfill(s)
    bf["item"] = bf["item"].astype(int)
    bf["p"] = (bf.min_low.astype(float) + bf.min_high.astype(float)) / 2
    qmed = bf.groupby("item")["qty"].transform("median")
    bf = bf[~((qmed >= 8) & (bf["qty"] < 0.25 * qmed))].rename(columns={"qty": "q"})
    api = s.load_daily(114)
    cov = api.groupby("day")["hours_covered"].max()
    api = api[api.day.isin(cov[cov >= 18].index) & (pd.to_numeric(api.min_med, errors="coerce") > 0)]
    api = api.assign(p=api.min_med.astype(float), q=api.qty_avg.astype(float))
    g = pd.read_csv(a.groups, encoding="utf-8")
    basket = set(g[g.group == "card_normal_leveling"].id)
    rows = []
    for src, d, starts in (("bf", bf, ["2026-11-08", "2026-11-11", "2026-11-13", "2026-11-15"]),
                           ("api", api, ["2026-11-28", "2026-11-29"])):
        for b0 in starts:
            base = days(b0, 3)
            tgt = days((date.fromisoformat(base[-1]) + timedelta(10)).isoformat(), 7)
            w0, w1 = d[d.day.isin(base)], d[d.day.isin(tgt)]
            if w1.day.nunique() < 3:
                continue
            p0, p1 = w0.groupby("item").p.median(), w1.groupby("item").p.median()
            q0, q1 = w0.groupby("item").q.median(), w1.groupby("item").q.median()
            ok = [i for i in p0.index if q0.get(i, 0) >= 20 and q1.get(i, 0) >= 20 and i in p1.index]
            ctrl = float(np.median(np.log(p1[ok]) - np.log(p0[ok])))
            for i in basket:
                if i in p0.index and i in p1.index:
                    rows.append({"src": src, "base0": b0, "tgt": f"{tgt[0]}..{tgt[-1]}({w1.day.nunique()}d)",
                                 "item": i, "abs": float(np.log(p1[i] / p0[i])), "ctrl": ctrl})
    r = pd.DataFrame(rows)
    r["rel"] = r["abs"] - r["ctrl"]
    per = r.groupby(["src", "base0", "tgt"]).agg(n=("rel", "size"), ctrl=("ctrl", "first"), basket_med_rel=("rel", "median"),
                                                 q10=("rel", lambda v: v.quantile(.1)), q90=("rel", lambda v: v.quantile(.9)))
    print(per.round(3).to_string())
    late = r[r.src == "api"]
    print("API era (Normal 3+ weeks old), per-good rel change: q10 %.2f q50 %.2f q90 %.2f (n=%d)"
          % (late.rel.quantile(.1), late.rel.median(), late.rel.quantile(.9), len(late)))
    print("all windows, per-good rel change: q10 %.2f q50 %.2f q90 %.2f (n=%d)"
          % (r.rel.quantile(.1), r.rel.median(), r.rel.quantile(.9), len(r)))


if __name__ == "__main__":
    main()
