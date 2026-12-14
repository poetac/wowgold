"""Forever Normal's launch path on house 114, by group: log change from the launch scan to later windows.

Sources: Auctionator backfill (Nov 6-27, the owner's scans; day level = midpoint of the day's lowest and highest
minimum, partial looks dropped as auctionator.as_daily drops them) and the API daily rows (min_med) from Nov 28.
L = market day Nov 4 (launch 23:00 UTC). Windows are medians over their days per item. The two sources measure the
price differently, so the API windows are shifted by the splice offset (median log ratio API Nov 28 / backfill Nov
27 over commodities with 20+ listed), printed with its spread. Output: derived numbers only (no raw rows).
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

WINDOWS = {  # name: (source, days, days after launch)
    "L+4": ("bf", ["2026-11-08"], "4"),
    "L+7": ("bf", ["2026-11-11"], "7"),
    "L+13..15": ("bf", ["2026-11-17", "2026-11-18", "2026-11-19"], "13-15"),
    "L+14..20": ("bf", ["2026-11-18", "2026-11-19", "2026-11-20", "2026-11-22", "2026-11-23", "2026-11-24"], "14-20"),
    "L+19..21": ("bf", ["2026-11-23", "2026-11-24", "2026-11-25"], "19-21"),
    "L+24..26": ("api", ["2026-11-28", "2026-11-29", "2026-11-30"], "24-26"),
    "L+28..30": ("api", ["2026-12-02", "2026-12-03", "2026-12-04"], "28-30"),
    "L+28..34": ("api", ["2026-12-02", "2026-12-03", "2026-12-04", "2026-12-05", "2026-12-06", "2026-12-07",
                         "2026-12-08"], "28-34"),
    "L+35..37": ("api", ["2026-12-09", "2026-12-10", "2026-12-11"], "35-37"),
    "L+36..38": ("api", ["2026-12-10", "2026-12-11", "2026-12-12"], "36-38"),
}


def load(src, data):
    sys.path.insert(0, src)
    from wowgold import auctionator as A
    from wowgold.store import Store
    s = Store(data, "/tmp/wg-cache")
    bf = A.load_backfill(s)
    bf["item"] = bf["item"].astype(int)
    bf["mid"] = (bf.min_low.astype(float) + bf.min_high.astype(float)) / 2
    # Only the full scans (3,000+ goods seen that day): the partial days are quick searches. Unlike
    # auctionator.as_daily, a thin quantity is not dropped as a partial look: at launch the high tiers really were thin.
    n = bf.groupby("day").size()
    n0 = len(bf)
    bf = bf[bf.day.isin(n[n >= 3000].index)]
    dropped = n0 - len(bf)
    api = s.load_daily(114)
    api = api[pd.to_numeric(api.min_med, errors="coerce") > 0].copy()
    api["min_med"] = api.min_med.astype(float)
    return bf, api, dropped


def window(bf, api, name):
    src, days, _ = WINDOWS[name]
    if src == "bf":
        w = bf[bf.day.isin(days)]
        return w.groupby("item")["mid"].median(), w.groupby("item")["qty"].median()
    w = api[api.day.isin(days)]
    return w.groupby("item")["min_med"].median(), w.groupby("item")["qty_avg"].median()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--groups", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--base", default="L+4", choices=["L+4", "L+7"])
    a = ap.parse_args()
    BASE = a.base
    bf, api, dropped = load(a.src, a.data)
    out = {"base": BASE, "rows_of_partial_days_dropped": int(dropped)}
    cov = api.groupby("day")["hours_covered"].max()
    out["api_hours"] = {d: float(cov.get(d, float("nan"))) for n, (s, ds, _) in WINDOWS.items() if s == "api" for d in ds}
    out["bf_items_per_day"] = {d: int(v) for d, v in bf.groupby("day").size().items()}

    # splice: API Nov 28 (min_med) against backfill Nov 27 (mid), commodities with 20+ listed in both
    b27 = bf[bf.day == "2026-11-27"].set_index("item")
    a28 = api[api.day == "2026-11-28"].set_index("item")
    j = b27.join(a28, how="inner", rsuffix="_api")
    j = j[(j.qty >= 20) & (j.qty_avg >= 20)]
    r = np.log(j.min_med / j.mid)
    off = float(r.median())
    out["splice"] = {"n": int(len(r)), "median": round(off, 3), "q25": round(float(r.quantile(.25)), 3),
                     "q75": round(float(r.quantile(.75)), 3)}

    W = {n: window(bf, api, n) for n in WINDOWS}
    for n, (s, _, _) in WINDOWS.items():
        if s == "api":
            W[n] = (np.exp(np.log(W[n][0]) - off), W[n][1])

    # whole-house level: median log change of every item with 20+ listed in both windows
    p0, q0 = W[BASE]
    house = {}
    for n in WINDOWS:
        if n in ("L+4", BASE):
            continue
        p1, q1 = W[n]
        ok = (q0 >= 20) & (q1.reindex(q0.index) >= 20)
        idx = q0[ok.fillna(False)].index
        ch = (np.log(p1.reindex(idx)) - np.log(p0.reindex(idx))).dropna()
        house[n] = {"n": int(len(ch)), "median": round(float(ch.median()), 3)}
    out["house"] = house

    g = pd.read_csv(a.groups, encoding="utf-8")
    rows = []
    for _, it in g.iterrows():
        i = int(it.id)
        b = p0.get(i)
        row = {"group": it.group, "band": it.band, "item": it["item"], "base_c": None if b is None or b != b else round(b)}
        for n in WINDOWS:
            if n in ("L+4", BASE):
                continue
            x = W[n][0].get(i)
            row[n] = None if (b is None or x is None or b != b or x != x) else round(float(np.log(x / b)), 3)
        rows.append(row)
    items = pd.DataFrame(rows)
    items.to_csv(Path(a.out) / f"items_path_{BASE}.csv", index=False, encoding="utf-8")
    later = [n for n in WINDOWS if n not in ("L+4", BASE)]
    agg = []
    for (grp, band), d in items.groupby(["group", "band"], sort=True):
        r = {"group": grp, "band": band, "goods": len(d), "at_base": int(d.base_c.notna().sum())}
        for n in later:
            v = d[n].dropna()
            r[n] = round(float(v.median()), 2) if len(v) else None
            r[n + "_n"] = int(len(v))
        agg.append(r)
    for grp, d in items.groupby("group"):
        r = {"group": grp, "band": "ALL", "goods": len(d), "at_base": int(d.base_c.notna().sum())}
        for n in later:
            v = d[n].dropna()
            r[n] = round(float(v.median()), 2) if len(v) else None
            r[n + "_n"] = int(len(v))
            if len(v) >= 4:
                r[n + "_iqr"] = [round(float(v.quantile(.25)), 2), round(float(v.quantile(.75)), 2)]
        agg.append(r)
    A = pd.DataFrame(agg)
    A.to_csv(Path(a.out) / f"group_path_{BASE}.csv", index=False, encoding="utf-8")
    (Path(a.out) / f"summary_{BASE}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))
    show = ["group", "band", "goods", "at_base"] + later
    with pd.option_context("display.width", 250, "display.max_rows", 200):
        print(A[show].to_string(index=False))


if __name__ == "__main__":
    main()
