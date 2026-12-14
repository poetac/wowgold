#!/usr/bin/env python3
"""Red team of rounds 7-9 (Dec 15, 2026): a reduced re-run of the forecast v3 race, with two checks.

Write-up: research/studies/2026-12-15-redteam-rounds-7-9.md (R1-R3).

1. The headline: v3 (forecast_v3.DEFAULT_OPTS, the options the race chose) against v2 on held-out houses, from the
   race's own stage 1 (forecast_v3_race.stage1_house) on a fresh work directory: per house and horizon, the WIS
   ratio (sums) and coverage. Compared with table 2 of 2026-12-14-forecast-v3-race.md.
2. The calibration guard: the race lets a past forecast into the calibration once its target time is <= the origin,
   but its actual is the median of the snapshots within 3 h 5 min AFTER the target as well (backtest.actuals), so
   up to ~3 h of prices after the origin reach the band. The strict variant admits a row only once target + 3 h 5 min
   <= origin (what the live scorer can know). Same rows scored.
3. Same rows, same actuals: the v2 and v3 frames are paired on (item, label, origin) and both must have an actual;
   the check prints how many v2 rows had an actual but no v3 row (and the reverse).

Usage (a copy of the data branch and the archives, read only; derived numbers only):
  PYTHONPATH=src python research/studies/redteam_r79_v3check.py /tmp/ds_copy --archives /tmp/arch_v3 \
      --work /tmp/rt10_v3work --houses 114 117 [--jobs 2]
"""
from __future__ import annotations

import argparse
import json
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forecast_v3_race as race  # noqa: E402

TOL = pd.Timedelta(hours=race.WINDOW_H) + pd.Timedelta(minutes=5)


def run_v3_guard(st: dict, env, opts: dict, lag: pd.Timedelta) -> pd.DataFrame:
    """race.run_v3 with the calibration admitting a row only once target + lag <= origin."""
    from wowgold import forecast_v3 as v3
    o = v3.options(opts)
    past, out = [], []
    for rec in st["recs"]:
        now = rec["origin"]
        res = pd.concat(past, ignore_index=True) if past else None
        if res is not None:
            # shift the target the guard reads by the actual's window: fit_calibration keeps target <= now
            res = res.assign(target=res["target"] + lag)
        cal = v3.fit_calibration(res, now, o)
        sc = rec["scales"][race.scale_key(o)]
        _, p = v3.apply(rec["view"], None, env.calendar, env.priors, now.to_pydatetime(), rec["summary"],
                        rec["points"], opts=o, calib=cal, recurring=env.recurring, scales=sc)
        p = p.assign(origin=now, shrink=cal.shrink)
        out.append(p)
        ok = p["actual"] > 0
        past.append(pd.DataFrame({
            "target": pd.to_datetime(p.loc[ok, "target"], utc=True), "h": p.loc[ok, "h_days"].astype(float),
            "lmed_v2": np.log(p.loc[ok, "median_v2"].astype(float).clip(lower=1)), "move": p.loc[ok, "move"],
            "scale": p.loc[ok, "scale"], "scale_n": p.loc[ok, "scale_n"], "event": p.loc[ok, "event"],
            "slow": p.loc[ok, "slow"], "median": p.loc[ok, "median"],
            "la": np.log(p.loc[ok, "actual"].astype(float))}))
    return pd.concat(out, ignore_index=True)


def summarize(rows: pd.DataFrame) -> dict:
    out = {}
    for h, g in rows.groupby("h"):
        r = race.block_boot(g, "wis_3", "wis_2", 1000)
        out[int(h)] = {"n": int(len(g)), "ratio": [round(x, 4) for x in r],
                       "cov_v2": round(float(g["cov_2"].mean()), 3), "cov_v3": round(float(g["cov_3"].mean()), 3)}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("data", type=Path)
    ap.add_argument("--archives", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--houses", type=int, nargs="+", default=[114, 117])
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args(argv)
    a.work.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        paths = list(ex.map(race.stage1_house, a.houses, [str(a.data)] * len(a.houses),
                            [str(a.archives)] * len(a.houses), [str(a.work)] * len(a.houses)))
    from wowgold import backtest as bt
    from wowgold import forecast_v3 as v3
    res = {}
    for p in paths:
        st = pickle.load(open(p, "rb"))
        h = st["house"]
        env = bt.live_env(h, data=str(a.data), cache=str(a.work / f"cache_{h}"))
        o = dict(v3.DEFAULT_OPTS)
        base = race.scored(st, race.run_v3(st, env, o), h)
        strict = race.scored(st, run_v3_guard(st, env, o, TOL), h)
        v2 = pd.concat([r["points"].assign(origin=r["origin"]) for r in st["recs"]], ignore_index=True)
        v2a = v2[v2["actual"] > 0]
        res[h] = {"as_raced": summarize(base), "strict_guard": summarize(strict),
                  "v2_rows_with_actual": int(len(v2a)), "paired_rows": int(len(base)),
                  "unpaired_v2_rows": int(len(v2a) - len(base))}
        print(json.dumps({h: res[h]}, indent=1), flush=True)
    (a.work / "rt10_v3check.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
