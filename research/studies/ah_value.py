#!/usr/bin/env python3
"""Is the auction house tracking paying him? (write-up: 2027-01-02-ah-value.md)

Six reads of his own log (ledger/events on the data branch) against house 114's snapshots, each a derived number only:
  buys      every purchase the addon logged (flips left out) against the good's hourly market: the same hour, the
            7-day median around it, and the 20th percentile of the next 3 days (a patient buyer with a max price)
  gear      gear bought since the gear watch began (Dec 26, 19:00 UTC), matched to its random suffix by the price he
            paid, against that suffix's lowest listing over the 4 days each side (median and 10th percentile)
  posts     each post the addon logged against the lowest listing of the snapshot before it (within 90 minutes)
  alerts    every spike alert sent to his phone: did any unit sell while the lowest stood at half the spike or more,
            within 24 hours
  shopping  the score of every shopping list's "wait" calls (wowgold.shopping.score)
  weeks     gold through the house each week, bought and sold

Usage:  python research/studies/ah_value.py --data /tmp/ds [--since 2027-01-01] [--out x.json]
`--since` keeps his log from that day (UTC) on: the monthly coach passes the first of last month.
`--data` is a copy of the data branch. Nothing raw is written.
"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

import pandas as pd

GEAR_FROM = pd.Timestamp("2026-12-26T19:00Z")   # the gear watch's first hourly rows (PR 202)
G = 10_000.0


def load(data: Path) -> tuple[pd.DataFrame, dict]:
    ev = pd.DataFrame([json.loads(line) for f in sorted(glob.glob(str(data / "ledger/events/*.jsonl")))
                       for line in open(f)])
    ev["ts"] = pd.to_datetime(ev["t"], unit="s", utc=True)
    names: dict[int, dict] = {}
    for line in open(data / "static/items.jsonl"):
        d = json.loads(line)
        names.setdefault(int(d["id"]), {}).update({k: v for k, v in d.items() if v is not None})
    return ev, names


def hourly(data: Path, items: list[int], cols=("ts", "item", "mkt", "min", "sold_sure")) -> pd.DataFrame:
    want = set(int(i) for i in items)
    fr = []
    for f in sorted(glob.glob(str(data / "hourly/114/*/*.csv*"))):
        x = pd.read_csv(f, usecols=list(cols))
        fr.append(x[x["item"].isin(want)])
    h = pd.concat(fr)
    h["ts"] = pd.to_datetime(h["ts"], utc=True)
    return h.sort_values("ts")


def buys(ev, names, data) -> dict:
    b = ev[(ev["e"] == "buy") & (ev.get("flip") != True) & ev["item"].notna()].copy()  # noqa: E712
    b["item"] = b["item"].astype(int)
    h = hourly(data, list(b["item"].unique()))
    by = {i: x for i, x in h.groupby("item")}
    rows = []
    for _, r in b.iterrows():
        x = by.get(r["item"])
        row = {"item": r["item"], "qty": r["qty"], "total": r["total"], "ts": r["ts"],
               "cls": names.get(r["item"], {}).get("class"), "name": names.get(r["item"], {}).get("name")}
        if x is not None:
            w = x[(x.ts > r.ts - pd.Timedelta("3.5D")) & (x.ts < r.ts + pd.Timedelta("3.5D"))]
            nxt = x[(x.ts > r.ts) & (x.ts < r.ts + pd.Timedelta("3D"))]
            row["med7"] = w["mkt"].median() if len(w) else None
            row["ach3"] = nxt["mkt"].quantile(0.2) if len(nxt) > 20 else None
        rows.append(row)
    R = pd.DataFrame(rows)
    c7 = R[R["med7"].notna()]
    ca = R[R["ach3"].notna()]
    over = (c7["total"] - c7["med7"] * c7["qty"])
    worst = (c7.assign(over=over).groupby("name")["over"].sum().sort_values(ascending=False).head(5) / G).round(2)
    return {"gold": round(R["total"].sum() / G, 1), "by_class": (R.groupby("cls")["total"].sum() / G).round(1).to_dict(),
            "priced_gold": round(c7["total"].sum() / G, 1),
            "vs_median_pct": round(100 * (c7["total"].sum() / (c7["med7"] * c7["qty"]).sum() - 1), 1),
            "vs_median_gold": round(over.sum() / G, 1),
            "patient3d_gold": round((ca["total"] - ca["ach3"] * ca["qty"]).sum() / G, 1),
            "patient3d_of": round(ca["total"].sum() / G, 1), "worst": worst.to_dict(), "_frame": R}


def gear(R: pd.DataFrame, data: Path) -> dict:
    g = R[R["cls"].isin(["Armor", "Weapon"]) & (R["ts"] >= GEAR_FROM)]
    want = set(g["item"])
    fr = []
    for f in sorted(glob.glob(str(data / "gear/hourly/114/*/*.csv*"))):
        x = pd.read_csv(f)
        fr.append(x[x["item"].isin(want)])
    if not fr:
        return {}
    Gh = pd.concat(fr)
    Gh["ts"] = pd.to_datetime(Gh["ts"], utc=True)
    grid = sorted(Gh["ts"].unique())
    out, paid, med, p10 = [], 0.0, 0.0, 0.0
    for _, r in g.iterrows():
        unit = r["total"] / r["qty"]
        piv = (Gh[Gh["item"] == r["item"]].pivot_table(index="ts", columns="sfx", values="min", aggfunc="first")
               .reindex(grid).ffill())          # rows are written on change only
        pre = piv[piv.index <= r["ts"]].tail(1)
        if pre.empty:
            continue
        row = pre.iloc[0]
        hit = row[(row - unit).abs() <= max(2, 0.001 * unit)]
        if hit.empty:
            continue
        s = piv[hit.index[0]]
        w = s[(s.index > r["ts"] - pd.Timedelta("4D")) & (s.index < r["ts"] + pd.Timedelta("4D"))]
        paid, med, p10 = paid + unit, med + w.median(), p10 + w.quantile(0.1)
        out.append({"name": r["name"], "paid": round(unit / G, 2), "median": round(w.median() / G, 2),
                    "p10": round(w.quantile(0.1) / G, 2)})
    return {"n": len(out), "paid": round(paid / G, 1), "median": round(med / G, 1), "p10": round(p10 / G, 1),
            "worst": sorted(out, key=lambda o: o["median"] - o["paid"])[:3]}


def posts(ev, data) -> dict:
    p = ev[(ev["e"] == "post") & (ev.get("source") != "auctionator") & ev["item"].notna()].copy()
    p["item"] = p["item"].astype(int)
    h = hourly(data, list(p["item"].unique()))
    by = {i: x for i, x in h.groupby("item")}
    gaps = []
    for _, r in p.iterrows():
        x = by.get(r["item"])
        if x is None:
            continue
        x = x[(x.ts <= r.ts) & (x.ts > r.ts - pd.Timedelta("90min"))].tail(1)
        if len(x):
            gaps.append((r["unit"], x["min"].iloc[0], r["qty"]))
    d = pd.DataFrame(gaps, columns=["unit", "lo", "qty"])
    under = d[d["unit"] < 0.98 * d["lo"]]
    return {"posts": len(p), "with_low": len(d), "under_2pct": len(under),
            "given_away_gold": round(((under["lo"] - under["unit"]) * under["qty"]).sum() / G, 1),
            "expired_mails": int((ev["e"] == "expired").sum()), "sold_mails": int((ev["e"] == "sold").sum()),
            "sold_net_gold": round(ev.loc[ev["e"] == "sold", "net"].sum() / G, 1)}


def alerts(data: Path) -> dict:
    A = [json.loads(line) for f in glob.glob(str(data / "learn/alerts/sent/*")) for line in open(f)]
    sp = [a for a in A if a.get("type") == "spike"]
    h = hourly(data, list({a["item"] for a in sp})) if sp else pd.DataFrame()
    sold = 0
    writs = sum(1 for a in sp if a["name"].startswith("Craftsman's Writ"))
    for a in sp:
        t = pd.Timestamp(a["at"])
        x = h[(h["item"] == a["item"]) & (h.ts > t) & (h.ts < t + pd.Timedelta("24h"))]
        sold += int(x[x["min"] >= 0.5 * a["numbers"]["min"]]["sold_sure"].sum() > 0)
    return {"sent": len(A), "by_type": pd.Series([a.get("type") for a in A]).value_counts().to_dict(),
            "spikes": len(sp), "spikes_sold_within_24h": sold, "spikes_on_writs": writs,
            "feedback": sum(1 for a in A if a.get("label") or a.get("feedback"))}


def shopping_scores(data: Path) -> dict:
    from wowgold import shopping
    rows = [json.loads(line) for f in sorted(glob.glob(str(data / "learn/shopping/*.jsonl"))) for line in open(f)]
    return {lid: shopping.score(rows, lid) for lid in sorted({r.get("list") for r in rows if r.get("list")})}


def weeks(ev) -> dict:
    x = ev.assign(wk=ev["ts"].dt.tz_localize(None).dt.to_period("W").astype(str))
    b = x[(x["e"] == "buy") & (x.get("flip") != True)].groupby("wk")["total"].sum() / G  # noqa: E712
    s = x[x["e"] == "sold"].groupby("wk")["net"].sum() / G
    return pd.DataFrame({"bought": b, "sold": s}).fillna(0).round(1).to_dict("index")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--since", help="YYYY-MM-DD: only his log from this day (UTC)")
    a = ap.parse_args()
    ev, names = load(a.data)
    if a.since:
        ev = ev[ev["ts"] >= pd.Timestamp(a.since, tz="UTC")]
    b = buys(ev, names, a.data)
    R = b.pop("_frame")
    res = {"buys": b, "gear": gear(R, a.data), "posts": posts(ev, a.data), "alerts": alerts(a.data),
           "shopping": shopping_scores(a.data), "weeks": weeks(ev)}
    text = json.dumps(res, indent=1, default=str)
    if a.out:
        a.out.write_text(text)
    print(text)


if __name__ == "__main__":
    main()
