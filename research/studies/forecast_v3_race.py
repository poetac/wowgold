#!/usr/bin/env python3
"""Forecast v3 (candidate) against v2: a rolling-origin race on the seven Normal houses (Dec 14, 2026).

v3 is src/wowgold/forecast_v3.py: v2's median (optionally with its event + drift move shrunk toward no-change) and a
band from each good's own realized volatility, calibrated on v3's own resolved forecasts, with an event cell for
targets near a major calendar event. Write-up: research/studies/2026-12-14-forecast-v3-race.md.

The walk, per house, strictly causal:
  * origins: one per market day, the first snapshot at or after 10:20 UTC (the live forecasts are made just after
    the 10:00 day start); for market day Nov 27, whose API rows start Nov 28 07:26, its last snapshot;
  * at each origin the hourly rows up to it (`hist`), the view the live run builds (backtest.live_env: today's
    calendar, priors and settings, forecast.model v2 with its live switches), v2's points at +1, +3 and +7 days;
  * v3: forecast_v3.apply on those points with the realized scale from `hist` and a calibration fitted on the
    rows of earlier origins of the same house whose target had passed by this origin (fit_calibration drops any
    other row);
  * the actual: the median mkt within 3 hours of the target (the live scorer's window), from the archive and the
    data branch's later rows.

Score: WIS on log prices (backtest.wis), coverage of the 10-90 band; ratios and coverage with 90% intervals from a
moving-block bootstrap over target market days (blocks of 3 days, the houses resampled together: they share the
calendar). Overfitting guard: v3's options are chosen on houses 111, 113 and 116 (dev) and reported on 114, 117,
120 and 124 (held out); a second guard chooses them on the first half of the origins (all houses) and reports the
second half.

Usage (a copy of the data branch, never the branch itself; the archives of the releases archive-2026-11 and -12
in their own directory):
  cp -r datastore /tmp/ds_v3
  PYTHONPATH=src python research/studies/forecast_v3_race.py /tmp/ds_v3 --archives /tmp/arch_v3 \\
      --work /tmp/v3work [--jobs 3] [--out /tmp/v3work/race.json]
Stage 1 (v2 at every origin, about 2 minutes a house; 13 minutes in all with --jobs 3) is cached in --work;
stage 2 (the choice of options and the scores) reads the cache. Prints the tables of the write-up; the JSON
holds aggregates only.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HOUSES = (111, 113, 114, 116, 117, 120, 124)
DEV = (111, 113, 116)
HELD = (114, 117, 120, 124)
HORIZONS = (1.0, 3.0, 7.0)
WINDOW_H = 3.0
LEVEL_EDGES = (1_000, 10_000, 100_000)
LEVEL_NAMES = ("<10s", "10s-1g", "1-10g", ">10g")
RAID_FROM = "2026-12-08"
EVENT_TAGS = ("event_driven", "resist_fire", "dungeon_drop", "farm_elemental", "elixir")
SLOW = ("gear", "epic", "world_drop", "bag")
# the realized-scale variants computed in stage 1 (options of forecast_v3.realized_scale)
SCALE_GRID = {"vol_days": (4.0, 7.0, 10.0, 14.0, 21.0), "estimator": ("mad", "mean_abs"),
              "k_items": (1.0, 3.0, 10.0), "beta": (0.0, 0.1, 0.2, 0.35, 0.5)}
SMOOTH_H = 6


def scale_key(o: dict) -> tuple:
    return tuple(o[k] for k in SCALE_GRID)


# ------------------------------------------------------------------------------------------------ stage 1
def race_origins(hourly: pd.DataFrame) -> list[pd.Timestamp]:
    ts = pd.Series(sorted(hourly["ts"].unique()))
    md = (ts - pd.Timedelta(hours=10)).dt.strftime("%Y-%m-%d")
    out = []
    for day, g in ts.groupby(md):
        start = pd.Timestamp(day, tz="UTC") + pd.Timedelta(hours=10, minutes=20)
        after = g[g >= start]
        out.append(pd.Timestamp(after.iloc[0]) if len(after) else None)
        if out[-1] is None:
            out[-1] = pd.Timestamp(g.iloc[-1]) if day == md.iloc[0] else None
    return [o for o in out if o is not None]


def stage1_house(house: int, data: str, archives: str, work: str) -> str:
    from wowgold import backtest as bt
    from wowgold import forecast_v3 as v3
    from wowgold.forecast import forecast_items

    out = Path(work) / f"stage1_h{house}.pkl"
    if out.exists():
        return str(out)
    t0 = time.time()
    env = bt.live_env(house, data=data, cache=str(Path(work) / f"cache_{house}"))
    tracked = {int(i) for i in json.loads((Path(data) / "state" / "tracked.json").read_text(encoding="utf-8"))["items"]}
    full = bt.load_house(house, archives, data, items=tracked)
    last_ts = full["ts"].max()
    tmat = bt.target_matrix(full, "mkt")
    v2_opts = env.setting("forecast.v2") or None
    origins = race_origins(full)
    recs = []
    for now in origins:
        hz = tuple(h for h in HORIZONS if now + pd.Timedelta(days=h) <= last_ts + pd.Timedelta(hours=WINDOW_H))
        if not hz:
            continue
        hist = full[full["ts"] <= now]
        view = env.build_view(hist)
        if view.empty:
            continue
        drift = env.market_drift(now)
        summ, pts = forecast_items(view, hist, env.calendar, env.priors, now.to_pydatetime(), env.launch, drift,
                                   horizons=hz, band_scale=env.band_scale, recurring=env.recurring,
                                   drift_mode=str(env.setting("forecast.drift_mode", "legacy")),
                                   best_target=str(env.setting("forecast.best_target", "legacy")),
                                   best_max_days=float(env.setting("forecast.best_max_days", 14)),
                                   model="v2", v2_opts=v2_opts)
        if pts is None or pts.empty:
            continue
        pts = pts[pts["label"].isin({f"+{h}d" for h in hz})].reset_index(drop=True)
        grid = v3.smoothed_grid(hist, now, SMOOTH_H)
        scales = {}
        for vals in itertools.product(*SCALE_GRID.values()):
            o = dict(zip(SCALE_GRID, vals), smooth_h=SMOOTH_H)
            scales[vals] = v3.realized_scale(hist, now, hz, levels=summ["level"].astype(float), opts=o, grid=grid)
        tgt = {h: now + pd.Timedelta(days=h) for h in hz}
        act = bt.actuals(tmat, list(tgt.values()), WINDOW_H)
        when = [tgt[min(tgt, key=lambda x, d=d: abs(x - d))] for d in pts["h_days"].astype(float)]
        key = pd.MultiIndex.from_arrays([np.array(when, dtype=object), pts["item"].astype(int).to_numpy()])
        pts["actual"] = act.reindex(key).to_numpy(float)
        vcols = [c for c in ("tags", "cap") if c in view]
        recs.append({"origin": now, "summary": summ, "points": pts, "view": view[vcols].copy(), "scales": scales})
    with open(out, "wb") as f:
        pickle.dump({"house": house, "recs": recs, "seconds": round(time.time() - t0, 1),
                     "items": int(full["item"].nunique()), "data_end": str(last_ts)}, f)
    print(f"stage 1 house {house}: {len(recs)} origins, {time.time() - t0:.0f} s", file=sys.stderr, flush=True)
    return str(out)


# ------------------------------------------------------------------------------------------------ stage 2: v3 at every origin
def run_v3(st: dict, env, opts: dict) -> pd.DataFrame:
    """v3 at every origin of one house, the calibration from earlier origins' resolved rows only. Returns the scored
    rows of both engines (one row per item, horizon and origin)."""
    from wowgold import forecast_v3 as v3
    o = v3.options(opts)
    past = []
    out = []
    for rec in st["recs"]:
        now = rec["origin"]
        res = pd.concat(past, ignore_index=True) if past else None
        cal = v3.fit_calibration(res, now, o)
        sc = rec["scales"][scale_key(o)]
        _, p = v3.apply(rec["view"], None, env.calendar, env.priors, now.to_pydatetime(), rec["summary"],
                        rec["points"], opts=o, calib=cal, recurring=env.recurring, scales=sc)
        p = p.assign(origin=now, shrink=cal.shrink)
        out.append(p)
        ok = p["actual"] > 0
        past.append(pd.DataFrame({
            "target": pd.to_datetime(p.loc[ok, "target"], utc=True), "h": p.loc[ok, "h_days"].astype(float),
            "lmed_v2": np.log(p.loc[ok, "median_v2"].astype(float).clip(lower=1)), "move": p.loc[ok, "move"],
            "scale": p.loc[ok, "scale"], "scale_n": p.loc[ok, "scale_n"], "event": p.loc[ok, "event"], "slow": p.loc[ok, "slow"],
            "median": p.loc[ok, "median"], "la": np.log(p.loc[ok, "actual"].astype(float))}))
    return pd.concat(out, ignore_index=True)


def scored(st: dict, v3rows: pd.DataFrame, house: int) -> pd.DataFrame:
    from wowgold.backtest import wis
    v2 = pd.concat([r["points"].assign(origin=r["origin"]) for r in st["recs"]], ignore_index=True)
    j = v2[["item", "label", "origin", "h_days", "median", "p10", "p90", "actual"]].merge(
        v3rows[["item", "label", "origin", "median", "p10", "p90", "event", "slow", "scale", "median_v2"]],
        on=["item", "label", "origin"], suffixes=("_2", "_3"))
    j = j[(j["actual"] > 0) & (j["median_2"] > 0) & (j["median_3"] > 0)].copy()
    la = np.log(j["actual"].astype(float))
    for e in ("2", "3"):
        lo = np.log(j[f"p10_{e}"].astype(float).clip(lower=1))
        md = np.log(j[f"median_{e}"].astype(float))
        hi = np.log(j[f"p90_{e}"].astype(float).clip(lower=1))
        j[f"wis_{e}"] = wis(lo, md, hi, la)
        j[f"cov_{e}"] = ((j["actual"] >= j[f"p10_{e}"]) & (j["actual"] <= j[f"p90_{e}"])).astype(float)
        j[f"below_{e}"] = (j["actual"] < j[f"p10_{e}"]).astype(float)
        j[f"ae_{e}"] = (md - la).abs()
        j[f"w_{e}"] = hi - lo
    # v2's band shifted onto v3's median: the median change alone (an ablation)
    shift = np.log(j["median_3"].astype(float)) - np.log(j["median_2"].astype(float))
    lo = np.log(j["p10_2"].astype(float).clip(lower=1)) + shift
    hi = np.log(j["p90_2"].astype(float).clip(lower=1)) + shift
    j["wis_m"] = wis(lo, np.log(j["median_3"].astype(float)), hi, la)
    j["house"] = house
    j["h"] = j["h_days"].round().astype(int)
    j["tday"] = (pd.to_datetime(j["origin"], utc=True) + pd.to_timedelta(j["h"], unit="D")
                 - pd.Timedelta(hours=10)).dt.strftime("%Y-%m-%d")
    j["oday"] = (pd.to_datetime(j["origin"], utc=True) - pd.Timedelta(hours=10)).dt.strftime("%Y-%m-%d")
    j["lvl"] = np.searchsorted(LEVEL_EDGES, j["median_2"].astype(float).to_numpy())
    return j


# ------------------------------------------------------------------------------------------------ bootstrap
def block_boot(df: pd.DataFrame, num: str, den: str | None, reps: int = 2000, block: int = 3, seed: int = 0,
               day: str = "tday") -> tuple[float, float, float]:
    """sum(num) / sum(den) (den None: the mean of num) with a 90% moving-block bootstrap interval over `day`s."""
    g = df.groupby(day)
    days = sorted(g.groups)
    a = g[num].sum().reindex(days).to_numpy()
    b = g[den].sum().reindex(days).to_numpy() if den else g.size().reindex(days).to_numpy().astype(float)
    est = a.sum() / b.sum()
    n = len(days)
    if n < 2:
        return est, float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    L = min(block, n)
    starts = np.arange(n - L + 1)
    k = math.ceil(n / L)
    vals = np.empty(reps)
    for r in range(reps):
        s = rng.choice(starts, size=k)
        idx = (s[:, None] + np.arange(L)[None, :]).ravel()[:n]
        vals[r] = a[idx].sum() / b[idx].sum()
    return float(est), float(np.quantile(vals, 0.05)), float(np.quantile(vals, 0.95))


def objective(rows: pd.DataFrame) -> float:
    """The choice's criterion: the mean over horizons of v3's mean WIS (log)."""
    return float(rows.groupby("h")["wis_3"].mean().mean())


# ------------------------------------------------------------------------------------------------ main
def fmt_ci(t, pct=False):
    e, lo, hi = t
    if pct:
        return f"{100 * e:.0f}% ({100 * lo:.0f}-{100 * hi:.0f})"
    return f"{e:.3f} ({lo:.3f}-{hi:.3f})"


def choose(stages: dict, envs: dict, houses, base: dict, steps: list, day_filter=None, log=None) -> tuple[dict, list]:
    """Coordinate search: each step tries its values with the others at the best so far, on `houses` (and, with
    `day_filter`, on target days it accepts) by `objective`."""
    best = dict(base)
    trail = []
    cache = {}

    def score(o):
        k = json.dumps(o, sort_keys=True, default=list)
        if k not in cache:
            parts = []
            for h in houses:
                r = scored(stages[h], run_v3(stages[h], envs[h], o), h)
                if day_filter is not None:
                    r = r[r["tday"].map(day_filter)]
                parts.append(r)
            cache[k] = objective(pd.concat(parts, ignore_index=True))
        return cache[k]

    cur = score(best)
    trail.append(("base", None, round(cur, 5)))
    for name, values in steps:
        res = {}
        for v in values:
            o = dict(best, **{name: v})
            res[json.dumps(v, default=list)] = score(o)
        vbest = min(values, key=lambda v: res[json.dumps(v, default=list)])
        best[name] = vbest
        cur = res[json.dumps(vbest, default=list)]
        trail.append((name, vbest, {k: round(x, 5) for k, x in res.items()}))
        if log:
            print(f"  {name}: {vbest}  {trail[-1][2]}", file=log, flush=True)
    return best, trail


STEPS = [
    ("vol_days", list(SCALE_GRID["vol_days"])),     # each step tries its values with the others at the best so far
    ("estimator", list(SCALE_GRID["estimator"])),
    ("k_items", list(SCALE_GRID["k_items"])),
    ("beta", list(SCALE_GRID["beta"])),
    ("mix_v2", [0.0, 0.25, 0.5, 0.75]),
    ("event_sd", [0.0, 1.0]),
    ("cells", [(), ("event",), ("level",), ("slow",), ("event", "level"), ("event", "slow"),
               ("event", "level", "slow")]),
    ("min_cal_n", [0, 24, 72]),
    ("cal_days", [5.0, 10.0, 21.0]),
    ("k_cell", [50.0, 200.0, 800.0, 3200.0]),
    ("k0", [50.0, 200.0, 800.0, 3200.0]),
    ("c0", [1.0, 1.25, 1.5]),
    ("shrink", [1.0, 0.75, 0.5, 0.25, 0.0]),
    ("shrink_mode", ["fixed", "online"]),
]


def report(rows: pd.DataFrame, title: str, reps: int) -> list[dict]:
    out = []
    print(f"\n### {title}\n")
    print("| horizon | n | target days | WIS v2 | WIS v3 | v3/v2 (90%) | band part v3/v2 | median only | inside v2 "
          "| inside v3 | below/above v3 | width v2 | width v3 | days v3 better |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for h, g in rows.groupby("h"):
        r = block_boot(g, "wis_3", "wis_2", reps)
        rm = block_boot(g, "wis_m", "wis_2", reps)
        ri = block_boot(g.assign(i2=g["wis_2"] - g["ae_2"] / 3, i3=g["wis_3"] - g["ae_3"] / 3), "i3", "i2", reps)
        c2 = block_boot(g, "cov_2", None, reps)
        c3 = block_boot(g, "cov_3", None, reps)
        bd = g.groupby("tday")[["wis_2", "wis_3"]].sum()
        better = int((bd["wis_3"] < bd["wis_2"]).sum())
        below = float(g["below_3"].mean())
        above = float(1 - g["cov_3"].mean() - below)
        d = {"h": int(h), "n": int(len(g)), "days": int(g["tday"].nunique()), "wis_v2": float(g["wis_2"].mean()),
             "wis_v3": float(g["wis_3"].mean()), "ratio": r, "ratio_median_only": rm, "ratio_interval_part": ri, "cov_v2": c2, "cov_v3": c3,
             "below_v3": below, "above_v3": above, "w_v2": float(g["w_2"].median()), "w_v3": float(g["w_3"].median()),
             "days_better": better}
        out.append(d)
        print(f"| +{int(h)}d | {d['n']} | {d['days']} | {d['wis_v2']:.4f} | {d['wis_v3']:.4f} | {fmt_ci(r)} | "
              f"{ri[0]:.3f} | {rm[0]:.3f} | {fmt_ci(c2, True)} | {fmt_ci(c3, True)} | {100 * below:.0f}% / {100 * above:.0f}% | "
              f"{d['w_v2']:.2f} | {d['w_v3']:.2f} | {better}/{d['days']} |")
    return out


def breakdown(rows: pd.DataFrame, by: str, names=None, title="") -> list[dict]:
    print(f"\n### {title}\n")
    print("| group | n | items | inside v2 | inside v3 | WIS v3/v2 | width v2 | width v3 |")
    print("|---|---|---|---|---|---|---|---|")
    out = []
    for k, g in rows.groupby(by):
        nm = names[k] if names is not None else k
        d = {"group": str(nm), "n": int(len(g)), "items": int(g["item"].nunique()), "cov_v2": float(g["cov_2"].mean()),
             "cov_v3": float(g["cov_3"].mean()), "ratio": float(g["wis_3"].sum() / g["wis_2"].sum()),
             "w_v2": float(g["w_2"].median()), "w_v3": float(g["w_3"].median())}
        out.append(d)
        print(f"| {nm} | {d['n']} | {d['items']} | {100 * d['cov_v2']:.0f}% | {100 * d['cov_v3']:.0f}% | "
              f"{d['ratio']:.3f} | {d['w_v2']:.2f} | {d['w_v3']:.2f} |")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("data", type=Path, help="a copy of the data branch")
    ap.add_argument("--archives", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--reps", type=int, default=2000)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    a.work.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        paths = list(ex.map(stage1_house, HOUSES, [str(a.data)] * 7, [str(a.archives)] * 7, [str(a.work)] * 7))
    print(f"stage 1 done in {time.time() - t0:.0f} s", file=sys.stderr, flush=True)
    from wowgold import backtest as bt
    stages = {}
    for p in paths:
        with open(p, "rb") as f:
            st = pickle.load(f)
        stages[st["house"]] = st
    envs = {h: bt.live_env(h, data=str(a.data), cache=str(a.work / f"cache_{h}")) for h in HOUSES}
    base = dict(UNTUNED)

    print("\nchoosing on the dev houses", file=sys.stderr, flush=True)
    best, trail = choose(stages, envs, DEV, base, STEPS, log=sys.stderr)
    print(f"chosen on dev: {best}", file=sys.stderr, flush=True)
    rows = {h: scored(stages[h], run_v3(stages[h], envs[h], best), h) for h in HOUSES}
    held = pd.concat([rows[h] for h in HELD], ignore_index=True)
    dev = pd.concat([rows[h] for h in DEV], ignore_index=True)
    res = {"chosen_dev": best, "trail_dev": trail}
    print("\n## v3 chosen on the dev houses")
    print("options: " + json.dumps(best, default=list))
    res["held"] = report(held, "Held-out houses 114, 117, 120, 124 (pooled)", a.reps)
    res["dev"] = report(dev, "Dev houses 111, 113, 116 (in sample, for reference)", a.reps)
    res["by_house"] = {}
    for h in HELD:
        res["by_house"][h] = report(rows[h], f"House {h}", a.reps)
    allr = pd.concat(rows.values(), ignore_index=True)
    # by window, price level, tag class, event cell (held-out houses)
    held = held.assign(window=np.where(held["tday"] >= RAID_FROM, "raid window (targets Dec 8+)", "before (targets to Dec 7)"))
    res["by_window"] = breakdown(held, ["window", "h"], None, "Held out, by target window and horizon")
    res["by_day"] = breakdown(held[held["h"] <= 3], ["h", "tday"], None, "Held out, +1d and +3d, by target market day")
    res["by_level"] = breakdown(held, "lvl", dict(enumerate(LEVEL_NAMES)), "Held out, by price level (v2 median)")
    res["by_event"] = breakdown(held, "event", {0: "calm", 1: "near an event", 2: "near and touched"},
                                "Held out, by v3's event cell")
    tags = {}
    for h in HELD:
        for rec in stages[h]["recs"]:
            for i, t in rec["view"]["tags"].items():
                tags.setdefault(int(i), set(t or []))
    def tclass(i):
        t = tags.get(int(i), set())
        if t & set(EVENT_TAGS):
            return "event-touched tags"
        if t & set(SLOW):
            return "gear, epic, world drop, bag"
        return "other"
    held["tclass"] = held["item"].map(tclass)
    res["by_tag"] = breakdown(held, "tclass", None, "Held out, by tag class")
    # the time split: choose on the first half of the target days (all houses), report the second half
    days = sorted(allr["tday"].unique())
    cut = days[len(days) // 2]
    print(f"\nchoosing on target days before {cut}", file=sys.stderr, flush=True)
    best_t, trail_t = choose(stages, envs, HOUSES, base, STEPS, day_filter=lambda d: d < cut, log=sys.stderr)
    rows_t = pd.concat([scored(stages[h], run_v3(stages[h], envs[h], best_t), h) for h in HOUSES], ignore_index=True)
    print("\n## v3 chosen on the first half of the target days")
    print(f"options: {json.dumps(best_t, default=list)}; split at target day {cut}")
    res["chosen_time"] = best_t
    res["trail_time"] = trail_t
    res["time_second_half"] = report(rows_t[rows_t["tday"] >= cut], f"All houses, target days {cut} on", a.reps)
    # the starting point of the search (no choice at all), held out
    rows_d = pd.concat([scored(stages[h], run_v3(stages[h], envs[h], base), h) for h in HELD], ignore_index=True)
    print("\n## v3 untuned (the search's starting point)")
    res["untuned_held"] = report(rows_d, "Held-out houses, untuned", a.reps)
    # the event terms the other way round from the choice: added when it left them out, taken out when it kept them
    if "event" in best["cells"] or best["event_sd"] > 0:
        nb = dict(best, cells=tuple(c for c in best["cells"] if c != "event"), event_sd=0.0)
        title = "without its event terms"
    else:
        nb = dict(best, cells=("event", *best["cells"]), event_sd=1.0)
        title = "with the event terms added (the event cell and the priors' sd)"
    rows_n = pd.concat([scored(stages[h], run_v3(stages[h], envs[h], nb), h) for h in HELD], ignore_index=True)
    print(f"\n## v3 chosen on dev, {title}")
    print("options: " + json.dumps(nb, default=list))
    res["event_flip_held"] = report(rows_n, f"Held-out houses, {title}", a.reps)
    # before any forecast of its own has resolved (a new shadow): the prior's quantiles at every origin
    po = dict(best, k0=1e12, k_cell=1e12, shrink_mode="fixed")
    rows_p = pd.concat([scored(stages[h], run_v3(stages[h], envs[h], po), h) for h in HELD], ignore_index=True)
    print("\n## v3 chosen on dev, with the prior's band only (no calibration on resolved forecasts)")
    res["prior_only_held"] = report(rows_p, "Held-out houses, prior only (+-1.2816 scales)", a.reps)
    # the median's share of the event and drift move, every value with the rest as chosen
    res["shrink_held"] = {}
    print("\n### Held out: the median's share of v2's event and drift move (the rest as chosen; fixed)\n")
    print("| share kept | WIS v3/v2 +1d | +3d | +7d |")
    print("|---|---|---|---|")
    for sv in (1.0, 0.5, 0.0):
        o = dict(best, shrink=sv, shrink_mode="fixed")
        rr = pd.concat([scored(stages[h], run_v3(stages[h], envs[h], o), h) for h in HELD], ignore_index=True)
        cells = [block_boot(g, "wis_m", "wis_2", a.reps) for _, g in rr.groupby("h")]
        res["shrink_held"][sv] = cells
        print(f"| {sv:g} | " + " | ".join(fmt_ci(c) for c in cells) + " |")
    res["info"] = {h: {"origins": len(stages[h]["recs"]), "items": stages[h]["items"],
                       "first": str(stages[h]["recs"][0]["origin"]), "last": str(stages[h]["recs"][-1]["origin"]),
                       "data_end": stages[h]["data_end"]} for h in HOUSES}
    print("\n### Origins\n")
    for h, i in res["info"].items():
        print(f"- {h}: {i['origins']} origins ({i['first'][:16]} to {i['last'][:16]}), {i['items']} goods, data to {i['data_end'][:16]}")
    print(f"\n{time.time() - t0:.0f} s", file=sys.stderr)
    if a.out:
        a.out.write_text(json.dumps(res, indent=1, default=lambda x: list(x) if isinstance(x, tuple) else str(x)),
                         encoding="utf-8")
    return 0


# the search's starting point: forecast_v3's options as first written (round 1), fixed here so that a change of the
# module's defaults does not move the search
UNTUNED = {"vol_days": 7.0, "estimator": "mad", "k_items": 3.0, "beta": 0.5, "mix_v2": 0.0, "event_sd": 0.0,
           "cells": ("event",), "min_cal_n": 0, "cal_days": 10.0, "k_cell": 200.0, "k0": 200.0, "c0": 1.0,
           "shrink": 1.0, "shrink_mode": "fixed"}


if __name__ == "__main__":
    sys.exit(main())
