#!/usr/bin/env python3
"""Can a simple fix make the forecast beat "no change" where the scorecard says it does not (cloth, herbs, event
goods)? Write-up: 2026-12-21-weak-forecast-fixes.md.

The live scored log (learn/scores, engine v2) is read the way the scorecard reads it (forecast_scorecard.
frame_from_scores, with_baselines, score_rows: the same rows, baselines and WIS). Three fixes are tried on each kind
of good at +1, +3 and +7 days:
  shrink   the forecast's move from the base scaled by k (0 = no change), its 10-90 band scaled by w around the
           new point
  nc_wide  no change with its own band scaled by w
  revert   move a share a of the way from the base to the good's median daily `mkt_avg` of the 7 market days before
           the forecast day, with no change's band scaled by w
Each fix's parameters are chosen per forecast day on the rows that had resolved before that day's first forecast
(an expanding window, the same rule the baselines follow), then scored on that day's rows: every score is out of
sample. The days go through research.forecast_day_blocks against the better baseline (no change or weekday), as the
scorecard's verdicts do. The report also gives the in-sample coverage of event goods' band when it is widened.

Usage:  python research/studies/weak_forecast_fixes.py --data /tmp/ds [--now 2026-12-21T23:33Z]
`--data` is a copy of the data branch. Derived numbers only.
"""
from __future__ import annotations

import argparse
import itertools
from datetime import datetime, timezone
from pathlib import Path
import tempfile

import numpy as np
import pandas as pd

from wowgold import forecast_scorecard as fsc
from wowgold.backtest import wis
from wowgold.calibrate_fit import load_universe
from wowgold.metadata import apply_client_vendor
from wowgold.research import forecast_day_blocks
from wowgold.store import Store

GROUPS = ("cloth", "herbs", "event goods")
HORIZONS = (1, 3, 7)
GRID = {"shrink": list(itertools.product([0, .25, .5, .75, 1], [.75, 1, 1.25, 1.5, 2, 2.5, 3])),
        "nc_wide": [(w,) for w in [.6, .75, .9, 1, 1.25, 1.5, 2]],
        "revert": list(itertools.product([0, .15, .3, .5, .75], [.75, 1, 1.25, 1.5]))}


def frame(data: Path, now: datetime) -> pd.DataFrame:
    st = Store(data, Path(tempfile.mkdtemp()))
    meta = apply_client_vendor(st.load_items_meta(), st)
    uni = load_universe(meta)
    df = fsc.frame_from_scores(st.read_scores(months=2), lambda i: uni.tags_for(i, meta), model="v2", now=now)
    d = fsc.score_rows(fsc.with_baselines(df))
    files = sorted((data / "daily" / "114").glob("*.csv*"))
    dl = pd.concat([pd.read_csv(f, usecols=["day", "item", "mkt_avg"]) for f in files])
    piv = np.log(dl[dl["mkt_avg"] > 0].pivot_table(index="day", columns="item", values="mkt_avg").sort_index())
    l7 = piv.rolling(7, min_periods=4).median().shift(1).stack().rename("l7").reset_index()   # days D-7..D-1
    d = d.merge(l7, on=["day", "item"], how="left")
    d["l7"] = d["l7"].fillna(d["lb"])
    d["made"] = pd.to_datetime(d["made"], utc=True)
    d["resolved"] = pd.to_datetime(d["target"], utc=True) + fsc.LAG
    return d


def band(g: pd.DataFrame, name: str, p: tuple) -> tuple:
    lb, lm, llo, lhi, l7, nlo, nhi = (g[c].to_numpy(float) for c in ("lb", "lm", "llo", "lhi", "l7", "nc_lo", "nc_hi"))
    if name == "shrink":
        k, w = p
        pt = lb + k * (lm - lb)
        return pt + w * (llo - lm), pt, pt + w * (lhi - lm)
    if name == "nc_wide":
        (w,) = p
        return lb + w * nlo, lb, lb + w * nhi
    a, w = p
    pt = lb + a * (l7 - lb)
    return pt + w * nlo, pt, pt + w * nhi


def score(g: pd.DataFrame, name: str, p: tuple) -> np.ndarray:
    lo, pt, hi = band(g, name, p)
    return wis(lo, pt, hi, g["la"].to_numpy(float))


def verdict(diff: pd.Series, H: int) -> str:
    b = forecast_day_blocks(diff, H, 0.9)
    if b["lo"] is None:
        return "too little data"
    return "BEATS" if b["hi"] < 0 else "WORSE" if b["lo"] > 0 else "no edge"


def run(d: pd.DataFrame) -> list[dict]:
    out = []
    for grp in GROUPS:
        for H in HORIZONS:
            g = d[(d["group"] == grp) & (d["H"] == H)]
            rows = []
            for day, t in g.groupby("day"):
                past = g[g["resolved"] <= t["made"].min()]
                if past["day"].nunique() < 3:
                    continue
                r = {"day": day, "n": len(t), "nc": t["w_nc"].mean(), "ss": t["w_ss"].mean(), "fc": t["w_fc"].mean()}
                for name, grid in GRID.items():
                    best = min(grid, key=lambda p: score(past, name, p).mean())
                    r[name], r[name + "_p"] = score(t, name, best).mean(), best
                rows.append(r)
            if not rows:
                continue
            R = pd.DataFrame(rows).set_index("day")
            bk = "nc" if R["nc"].mean() <= R["ss"].mean() else "ss"
            res = {"group": grp, "h": H, "days": len(R), "rows": int(R["n"].sum()), "baseline": bk}
            for name in ("fc", *GRID):
                res[name] = (round(R[name].mean() / R[bk].mean(), 3), verdict(R[name] - R[bk], H))
                if name != "fc":
                    res[name + "_vs_fc"] = verdict(R[name] - R["fc"], H)
                    res[name + "_last"] = R[name + "_p"].iloc[-1]
            out.append(res)
    return out


def coverage(d: pd.DataFrame, grp: str = "event goods", H: int = 1) -> list[tuple]:
    g = d[(d["group"] == grp) & (d["H"] == H)]
    rows = []
    for w in (1, 1.5, 2, 2.5, 3):
        lo, hi = g["lm"] + w * (g["llo"] - g["lm"]), g["lm"] + w * (g["lhi"] - g["lm"])
        cov = float(((g["la"] >= lo) & (g["la"] <= hi)).mean())
        ratio = float(wis(lo.to_numpy(), g["lm"].to_numpy(), hi.to_numpy(), g["la"].to_numpy()).mean() / g["w_nc"].mean())
        rows.append((w, round(cov, 3), round(ratio, 3)))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", required=True)
    ap.add_argument("--now", default=None, help="the scorecard's clock (default: now, UTC)")
    a = ap.parse_args()
    now = datetime.fromisoformat(a.now.replace("Z", "+00:00")) if a.now else datetime.now(timezone.utc)
    d = frame(Path(a.data), now)
    for r in run(d):
        print(r)
    print("event goods +1 d, band widened (w, coverage, WIS / no change):", coverage(d))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
