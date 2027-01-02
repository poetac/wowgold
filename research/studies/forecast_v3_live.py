#!/usr/bin/env python3
"""Should v3 (the shadow since Dec 14, 2026) become the live forecast, and does the strict fallback still pay?
Write-up: 2027-01-02-forecast-v3-live.md.

Every number is read from the scored logs (learn/scores for the live v2, learn/scores_v3 for the shadow), each row a
forecast scored against a price that came after it was made. The live rows are read the way the scorecard reads them
(weak_forecast_fixes.frame: forecast_scorecard.frame_from_scores, with_baselines, score_rows); v3's rows are joined
on item, horizon and time made, so both engines are scored on the same forecasts. Reads:

  1. per kind of good and horizon: v2's and v3's mean WIS against the better baseline (no change or weekday), the
     scorecard's day-block verdict at 90%, and each band's coverage (target 80%)
  2. the same on the goods in his own log (bought, posted or sold)
  3. the strict fallback simulated day by day as the scorecard runs it (28 days of resolved rows before each day,
     the same verdict): what he would have seen under no_edge (today's rule), harms, and off, for v2 and v3
  4. two fixes on top of v3, each fitted only on rows resolved before the day it is scored on: a band calibrated per
     kind of good, and a median moved by the kind of good's recent miss
  5. v3 against v2 in the first and second half of the days, and herbs / raid consumables before and after Dec 24

Usage:  python research/studies/forecast_v3_live.py --data /tmp/ds [--now 2027-01-02T06:00Z]
`--data` is a copy of the data branch. Derived numbers only.
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import weak_forecast_fixes as wff  # noqa: E402

from wowgold.backtest import wis  # noqa: E402
from wowgold.research import forecast_day_blocks  # noqa: E402

warnings.filterwarnings("ignore")
HS = (1, 3, 7)


def verdict(s: pd.Series, H: int) -> str | None:
    b = forecast_day_blocks(s, H, 0.9)
    if b["lo"] is None:
        return None
    return "BEATS" if b["hi"] < 0 else "WORSE" if b["lo"] > 0 else "tie"


def joined(data: Path, now: datetime) -> pd.DataFrame:
    d = wff.frame(data, now)
    d["label"] = d["label"].astype(str)
    rows = [json.loads(line) for f in sorted(glob.glob(str(data / "learn/scores_v3/*.jsonl"))) for line in open(f)]
    v = pd.DataFrame(rows)
    v["made"] = pd.to_datetime(v["made"], utc=True, format="ISO8601")
    v = v[["item", "label", "made", "median", "p10", "p90", "scale"]].rename(
        columns={"median": "m3", "p10": "lo3", "p90": "hi3"})
    m = d.merge(v, on=["item", "label", "made"], how="inner")
    m["l3"] = np.log(m["m3"])
    m["w3"] = wis(np.log(m["lo3"]).to_numpy(), m["l3"].to_numpy(), np.log(m["hi3"]).to_numpy(), m["la"].to_numpy())
    m["c3"] = (m["la"] >= np.log(m["lo3"])) & (m["la"] <= np.log(m["hi3"]))
    m["c2"] = (m["la"] >= m["llo"]) & (m["la"] <= m["lhi"])
    return m[m["H"].isin(HS)]


def versus(m: pd.DataFrame) -> pd.DataFrame:
    out = []
    for (g, H), x in m.groupby(["group", "H"]):
        D = x.groupby("day")[["w_fc", "w3", "w_nc", "w_ss"]].mean()
        base = D["w_nc"] if D["w_nc"].mean() <= D["w_ss"].mean() else D["w_ss"]
        out.append({"kind": g, "h": H, "days": len(D), "rows": len(x),
                    "v2": round(D["w_fc"].mean() / base.mean(), 2), "v2 verdict": verdict(D["w_fc"] - base, H),
                    "v3": round(D["w3"].mean() / base.mean(), 2), "v3 verdict": verdict(D["w3"] - base, H),
                    "v3 vs v2": verdict(D["w3"] - D["w_fc"], H),
                    "band v2": round(x["c2"].mean(), 2), "band v3": round(x["c3"].mean(), 2)})
    return pd.DataFrame(out)


def his_items(data: Path) -> set[int]:
    ev = [json.loads(line) for f in sorted(glob.glob(str(data / "ledger/events/*.jsonl"))) for line in open(f)]
    return {int(e["item"]) for e in ev if e.get("e") in ("buy", "post", "posted", "sold") and e.get("item")}


def fallback(m: pd.DataFrame, col: str, mode: str, window: int = 28) -> pd.DataFrame:
    out = []
    for (g, H), x in m.groupby(["group", "H"]):
        for day, t in x.groupby("day"):
            t0 = t["made"].min()
            past = x[(x["resolved"] <= t0) & (x["resolved"] >= t0 - pd.Timedelta(days=window))]
            shown = col
            if mode != "off" and past["day"].nunique() >= 5 and len(past) >= 40:
                P = past.groupby("day")[[col, "w_nc", "w_ss"]].mean()
                b = "w_nc" if P["w_nc"].mean() <= P["w_ss"].mean() else "w_ss"
                v = verdict(P[col] - P[b], H)
                if v == "WORSE" or (mode == "no_edge" and v == "tie"):
                    shown = b
            out.append({"kind": g, "h": H, "day": day, "shown": t[shown].mean(), "nc": t["w_nc"].mean()})
    return pd.DataFrame(out)


def fixes(m: pd.DataFrame) -> pd.DataFrame:
    m = m.assign(z=(m["la"] - m["l3"]) / m["scale"], qlo=(np.log(m["lo3"]) - m["l3"]) / m["scale"],
                 qhi=(np.log(m["hi3"]) - m["l3"]) / m["scale"])
    res = []
    for (g, H), x in m.groupby(["group", "H"]):
        rows = []
        for day, t in x.groupby("day"):
            t0 = t["made"].min()
            past = x[(x["resolved"] <= t0) & (x["resolved"] >= t0 - pd.Timedelta(days=14))]
            if past["day"].nunique() < 3 or len(past) < 40:
                continue
            k = len(past) / (len(past) + 200)          # shrunk toward v3's own quantiles
            q10 = k * past["z"].quantile(.1) + (1 - k) * t["qlo"]
            q90 = k * past["z"].quantile(.9) + (1 - k) * t["qhi"]
            kind = wis((t["l3"] + q10 * t["scale"]).to_numpy(), t["l3"].to_numpy(),
                       (t["l3"] + q90 * t["scale"]).to_numpy(), t["la"].to_numpy())
            b = k * float(np.median(past["la"] - past["l3"]))
            bias = wis((t["l3"] + b + t["qlo"] * t["scale"]).to_numpy(), (t["l3"] + b).to_numpy(),
                       (t["l3"] + b + t["qhi"] * t["scale"]).to_numpy(), t["la"].to_numpy())
            rows.append({"day": day, "v3": t["w3"].mean(), "kind_band": kind.mean(), "recent_miss": bias.mean()})
        if not rows:
            continue
        R = pd.DataFrame(rows).set_index("day")
        res.append({"kind": g, "h": H, "days": len(R),
                    "band per kind": round(R["kind_band"].mean() / R["v3"].mean(), 3),
                    "band verdict": verdict(R["kind_band"] - R["v3"], H),
                    "recent miss": round(R["recent_miss"].mean() / R["v3"].mean(), 3),
                    "miss verdict": verdict(R["recent_miss"] - R["v3"], H)})
    return pd.DataFrame(res)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", required=True)
    ap.add_argument("--now", default=None)
    a = ap.parse_args()
    now = datetime.fromisoformat(a.now.replace("Z", "+00:00")) if a.now else datetime.now(timezone.utc)
    data = Path(a.data)
    m = joined(data, now)
    pd.set_option("display.width", 250)
    print(f"rows {len(m)}, forecast days {m['day'].min()} .. {m['day'].max()}")
    print("\n1. v2 and v3 against the better baseline (WIS ratio, below 1 is better)")
    print(versus(m).to_string(index=False))
    mine = m[m["item"].isin(his_items(data))]
    print(f"\n2. his goods: {mine['item'].nunique()} items, {len(mine)} rows")
    for H in HS:
        y = mine[mine["H"] == H]
        D = y.groupby("day")[["w_fc", "w3", "w_nc"]].mean()
        print(f"  +{H}d v2 {D['w_fc'].mean() / D['w_nc'].mean():.2f} ({verdict(D['w_fc'] - D['w_nc'], H)})"
              f"  v3 {D['w3'].mean() / D['w_nc'].mean():.2f} ({verdict(D['w3'] - D['w_nc'], H)})"
              f"  v3 vs v2 {verdict(D['w3'] - D['w_fc'], H)}  band v2 {y['c2'].mean():.2f} v3 {y['c3'].mean():.2f}")
    print("\n3. what he sees under each fallback (WIS / no change, by horizon)")
    for name, col in (("v2", "w_fc"), ("v3", "w3")):
        for mode in ("no_edge", "harms", "off"):
            R = fallback(m, col, mode)
            by = R.groupby("h").apply(lambda z: round(z["shown"].mean() / z["nc"].mean(), 3)).to_dict()
            k3 = R[R["h"] == 3].groupby("kind").apply(lambda z: round(z["shown"].mean() / z["nc"].mean(), 2))
            print(f"  {name} {mode:8s} {by}  +3d cloth {k3.get('cloth')} herbs {k3.get('herbs')}"
                  f" raid consumables {k3.get('raid consumables')} event goods {k3.get('event goods')}")
    print("\n4. fixes on top of v3 (WIS / v3's, fitted before each day)")
    print(fixes(m).to_string(index=False))
    print("\n5. v3 / v2 WIS by half of the days")
    days = sorted(m["day"].unique())
    first = set(days[: len(days) // 2])
    for lab, x in (("first", m[m["day"].isin(first)]), ("second", m[~m["day"].isin(first)])):
        print(f"  {lab} half ({x['day'].min()}..{x['day'].max()}):",
              x.groupby("H").apply(lambda z: round(z["w3"].mean() / z["w_fc"].mean(), 3)).to_dict())
    print("   herbs and raid consumables, WIS / no change, before and after Dec 24")
    for g in ("herbs", "raid consumables"):
        for H in HS:
            for lab, x in (("to Dec 23", m[(m["group"] == g) & (m["H"] == H) & (m["day"] <= "2026-12-23")]),
                           ("from Dec 24", m[(m["group"] == g) & (m["H"] == H) & (m["day"] >= "2026-12-24")])):
                if len(x):
                    print(f"  {g} +{H}d {lab}: days {x['day'].nunique()} v2 {x['w_fc'].mean() / x['w_nc'].mean():.2f}"
                          f" v3 {x['w3'].mean() / x['w_nc'].mean():.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
