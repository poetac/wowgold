#!/usr/bin/env python3
"""How wide should the forecast bands be? Empirical coverage of the live engine's 50/80/95% bands and a rolling-origin
calibration layer (Dec 14, 2026). Write-up: research/studies/2026-12-14-interval-widths.md.

Stage 1 (cached in --work, about two minutes a house): per Normal house, the live engine (forecast.model v2 with the
live switches, backtest.live_env) replayed causally at one origin per market day (the first snapshot at or after
10:20 UTC, as forecast_v3_race), its +1/+3/+7/+14 day points, and the actual (median mkt within 3 h of the target,
the live scorer's window). Only the columns the study needs are kept: item, horizon, median, p10, p90, actual, the
good's tags.

Stage 2 (seconds): coverage of the 50/80/95% bands by tag group x horizon x house, before and after the calibration
layer (interval_widths_layer.py beside this script: it failed the pre-registered rule, so it is not in src),
fitted with a rolling origin: the widths used at an origin are fitted only on rows of every house whose target time had passed by that origin. Dev = target market days up to DEV_END; test = the last week
(TEST_FROM on), read once after the rule and the options were fixed on dev. Also the live log of house 114
(learn/scores: what the coach really printed), calibrated the same way from the replay rows resolved before each
forecast was made, and the "guidance for new cards" table from the daily rows.

Usage (a copy of the data branch, never the branch; the release archives in their own directory):
  cp -r datastore /tmp/ds_widths
  PYTHONPATH=src python research/studies/interval_widths.py /tmp/ds_widths --archives /tmp/arch \\
      --work /tmp/widths_work [--jobs 2] [--stage dev|test|all]
Prints the write-up's tables; derived numbers only.
"""
from __future__ import annotations

import argparse
import json
import math
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))     # interval_widths_layer, for the worker processes too

HOUSES = (111, 113, 114, 116, 117, 120, 124)
HORIZONS = (1.0, 3.0, 7.0, 14.0)
WINDOW_H = 3.0
DEV_END = "2026-12-07"      # dev: target market days up to here
TEST_FROM = "2026-12-08"    # test: the last week of target days, held out until the end
WARMUP_TO = "2026-11-29"    # origins up to this market day are left out (fit and score): the replay's first two
                            # origins had under 30 hours of archive behind them, which the live engine never has


# ------------------------------------------------------------------------------------------------ stage 1
def race_origins(hourly: pd.DataFrame) -> list[pd.Timestamp]:
    ts = pd.Series(sorted(hourly["ts"].unique()))
    md = (ts - pd.Timedelta(hours=10)).dt.strftime("%Y-%m-%d")
    out = []
    for day, g in ts.groupby(md):
        start = pd.Timestamp(day, tz="UTC") + pd.Timedelta(hours=10, minutes=20)
        after = g[g >= start]
        if len(after):
            out.append(pd.Timestamp(after.iloc[0]))
        elif day == md.iloc[0]:
            out.append(pd.Timestamp(g.iloc[-1]))
    return out


def stage1_house(house: int, data: str, archives: str, work: str) -> str:
    from wowgold import backtest as bt
    from wowgold.forecast import forecast_items

    out = Path(work) / f"replay_h{house}.pkl"
    if out.exists():
        return str(out)
    t0 = time.time()
    env = bt.live_env(house, data=data, cache=str(Path(work) / f"cache_{house}"))
    tracked = {int(i) for i in json.loads((Path(data) / "state" / "tracked.json").read_text(encoding="utf-8"))["items"]}
    full = bt.load_house(house, archives, data, items=tracked)
    last_ts = full["ts"].max()
    tmat = bt.target_matrix(full, "mkt")
    v2_opts = env.setting("forecast.v2") or None
    parts, tags = [], {}
    for now in race_origins(full):
        hz = tuple(h for h in HORIZONS if now + pd.Timedelta(days=h) <= last_ts + pd.Timedelta(hours=WINDOW_H))
        if not hz:
            continue
        hist = full[full["ts"] <= now]
        view = env.build_view(hist)
        if view.empty:
            continue
        _, pts = forecast_items(view, hist, env.calendar, env.priors, now.to_pydatetime(), env.launch,
                                env.market_drift(now), horizons=hz, band_scale=env.band_scale,
                                recurring=env.recurring, drift_mode=str(env.setting("forecast.drift_mode", "legacy")),
                                best_target=str(env.setting("forecast.best_target", "legacy")),
                                best_max_days=float(env.setting("forecast.best_max_days", 14)),
                                model=str(env.setting("forecast.model", "v2")), v2_opts=v2_opts)
        if pts is None or pts.empty:
            continue
        lab = {f"+{h}d": h for h in hz}     # forecast_items labels a float horizon "+1.0d"
        pts = pts[pts["label"].isin(lab)].copy()
        pts["h"] = pts["label"].map(lab).astype(float)
        tgt = {h: now + pd.Timedelta(days=h) for h in hz}
        act = bt.actuals(tmat, list(tgt.values()), WINDOW_H)
        key = pd.MultiIndex.from_arrays([pts["h"].map(tgt).to_numpy(), pts["item"].astype(int).to_numpy()])
        pts["actual"] = act.reindex(key).to_numpy(float)
        pts["origin"] = now
        parts.append(pts[["item", "h", "origin", "median", "p10", "p90", "actual"]])
        if "tags" in view:
            for i, t in view["tags"].items():
                tags.setdefault(int(i), tuple(sorted(t or ())))
    rows = pd.concat(parts, ignore_index=True)
    rows["house"] = int(house)
    with open(out, "wb") as f:
        pickle.dump({"house": house, "rows": rows, "tags": tags, "data_end": str(last_ts),
                     "seconds": round(time.time() - t0, 1)}, f)
    print(f"stage 1 house {house}: {rows['origin'].nunique()} origins, {len(rows)} rows, {time.time() - t0:.0f} s",
          file=sys.stderr, flush=True)
    return str(out)


# ------------------------------------------------------------------------------------------------ stage 2: the frame
def mday(ts) -> pd.Series:
    return (pd.to_datetime(ts, utc=True) - pd.Timedelta(hours=10)).dt.strftime("%Y-%m-%d")


def load_replay(work: str, calendar, wopts: dict) -> pd.DataFrame:
    parts, tags = [], {}
    for h in HOUSES:
        with open(Path(work) / f"replay_h{h}.pkl", "rb") as f:
            st = pickle.load(f)
        parts.append(st["rows"])
        for i, t in st["tags"].items():
            tags.setdefault(int(i), t)
    df = pd.concat(parts, ignore_index=True)
    df = df[(df["actual"] > 0) & (df["median"] > 0) & (df["p10"] > 0) & (df["p90"] > 0)].reset_index(drop=True)
    df["target"] = pd.to_datetime(df["origin"], utc=True) + pd.to_timedelta(df["h"], unit="D")
    df = frame(df, tags, calendar, wopts)
    return df[df["oday"] > WARMUP_TO].reset_index(drop=True)


def frame(df: pd.DataFrame, tags: dict, calendar, wopts: dict) -> pd.DataFrame:
    import interval_widths_layer as W
    df = df.copy()
    df["lm"], df["l10"], df["l90"], df["la"] = (np.log(df[c].astype(float)) for c in ("median", "p10", "p90", "actual"))
    df["tday"] = mday(df["target"])
    df["oday"] = mday(df["origin"])
    df["group"] = df["item"].map(lambda i: W.group_of(tags.get(int(i), ())))
    df["tags"] = df["item"].map(lambda i: tags.get(int(i), ()))
    df["event"] = W.event_window(df["target"], calendar, W.options(wopts))
    df["cluster"] = df["house"].astype(str) + "|" + df["tday"]
    return df


# ------------------------------------------------------------------------------------------------ scores
def wis3(lm, bands: dict, la) -> np.ndarray:
    """WIS with the median and the 50/80/95 intervals (Bracher et al. 2021, K = 3), log scale."""
    tot = 0.5 * np.abs(la - lm)
    for a, (lo, hi) in bands.items():
        al = 1 - a
        tot = tot + al / 2 * ((hi - lo) + 2 / al * np.maximum(lo - la, 0) + 2 / al * np.maximum(la - hi, 0))
    return tot / (len(bands) + 0.5)


def bands_of(df: pd.DataFrame, f: dict | None = None) -> dict:
    """{level: (lo, hi)} log bands: the engine's implied ones (f None) or with factors f[level] (arrays)."""
    from interval_widths_layer import LEVELS, Z, Z80
    out = {}
    for a in LEVELS:
        b = Z[a] / Z80 * (1.0 if f is None else f[a])
        out[a] = (df["lm"] - b * (df["lm"] - df["l10"]), df["lm"] + b * (df["l90"] - df["lm"]))
    return out


def score_frame(df: pd.DataFrame, f: dict | None, tag: str) -> pd.DataFrame:
    from wowgold.backtest import wis
    b = bands_of(df, f)
    out = pd.DataFrame(index=df.index)
    for a, (lo, hi) in b.items():
        out[f"cov{int(a * 100)}_{tag}"] = ((df["la"] >= lo) & (df["la"] <= hi)).astype(float)
    lo, hi = b[0.8]
    out[f"below_{tag}"] = (df["la"] < lo).astype(float)
    out[f"wis_{tag}"] = wis(lo.to_numpy(), df["lm"].to_numpy(), hi.to_numpy(), df["la"].to_numpy())
    out[f"wis3_{tag}"] = wis3(df["lm"], b, df["la"])
    out[f"w80_{tag}"] = hi - lo
    return out


def rolling(df: pd.DataFrame, fit_rows: pd.DataFrame, wopts: dict, lag_h: float = 3.0, by: str = "oday",
            when=None) -> dict:
    """Factors for every row of `df`, each fitted only on `fit_rows` resolved before that row's forecast was made:
    one fit per `by` day, at the earliest origin of the day minus `lag_h` (the actual needs 3 h after the target)."""
    import interval_widths_layer as W
    from interval_widths_layer import LEVELS
    when = when if when is not None else df["origin"]
    f = {a: np.ones(len(df)) for a in LEVELS}
    t0 = pd.to_datetime(when, utc=True)
    pos = {k: np.flatnonzero((df[by] == k).to_numpy()) for k in sorted(df[by].unique())}
    for k, idx in pos.items():
        now = t0.iloc[idx].min() - pd.Timedelta(hours=lag_h)
        w = W.fit(fit_rows, now, wopts)
        sub = df.iloc[idx]
        for a in LEVELS:
            f[a][idx] = w.factors(sub["h"].to_numpy(), sub["group"].to_numpy(), a, sub["event"].to_numpy())
    return f


def block_ci(df: pd.DataFrame, num: str, den: str | None = None, reps: int = 1000, block: int = 3, seed: int = 0):
    """sum(num) / sum(den) (or the mean of num), 90% moving-block bootstrap over target market days."""
    g = df.groupby("tday")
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


def pct(x):
    return f"{100 * x:.0f}%"


# ------------------------------------------------------------------------------------------------ tables
def table_cov(df: pd.DataFrame, sc: pd.DataFrame, keys: list[str], tags=("b", "a"), min_n: int = 200) -> list[str]:
    j = pd.concat([df[list(dict.fromkeys(keys + ["tday"]))], sc], axis=1)
    head = "| " + " | ".join(keys) + " | n | days | " + " | ".join(
        f"50% {t} | 80% {t} | 95% {t}" for t in tags) + " | WIS b | WIS a | ratio |"
    out = [head, "|" + "---|" * (len(keys) + 3 + 3 * len(tags) + 2)]
    for k, g in j.groupby(keys):
        if len(g) < min_n:
            continue
        k = k if isinstance(k, tuple) else (k,)
        cells = []
        for t in tags:
            cells += [pct(g[f"cov50_{t}"].mean()), pct(g[f"cov80_{t}"].mean()), pct(g[f"cov95_{t}"].mean())]
        wb, wa = g[f"wis_{tags[0]}"].mean(), g[f"wis_{tags[-1]}"].mean()
        out.append("| " + " | ".join(str(x) for x in k) + f" | {len(g)} | {g['tday'].nunique()} | " + " | ".join(cells)
                   + f" | {wb:.4f} | {wa:.4f} | {wa / wb:.3f} |")
    return out


def per_tag(df: pd.DataFrame, sc: pd.DataFrame, top: int = 16, tag: str = "b") -> list[str]:
    """Coverage of the engine's 80% band by single tag (a good counts under every tag it has) x horizon."""
    cnt = pd.Series([t for ts in df["tags"] for t in ts if t != "curated"]).value_counts()
    tags = [t for t in cnt.index[:top]]
    hs = sorted(df["h"].unique())
    out = ["| tag | " + " | ".join(f"+{h:g}d 80% (50%, 95%)" for h in hs) + " |", "|---|" + "---|" * len(hs)]
    for t in tags:
        m = df["tags"].map(lambda ts, t=t: t in ts).to_numpy()
        cells = []
        for h in hs:
            mm = m & (df["h"] == h).to_numpy()
            if mm.sum() < 100:
                cells.append("-")
                continue
            s = sc[mm]
            cells.append(f"{pct(s[f'cov80_{tag}'].mean())} ({pct(s[f'cov50_{tag}'].mean())}, {pct(s[f'cov95_{tag}'].mean())})")
        out.append(f"| {t} | " + " | ".join(cells) + " |")
    return out


def summary_rows(df, sc, label: str) -> list[str]:
    out = []
    j = pd.concat([df[["h", "tday"]], sc], axis=1)
    for h, g in j.groupby("h"):
        r = block_ci(g, "wis_a", "wis_b")
        r3 = block_ci(g, "wis3_a", "wis3_b")
        out.append(f"| {label} | +{h:g}d | {len(g)} | {g['tday'].nunique()} | "
                   f"{pct(g['cov50_b'].mean())} -> {pct(g['cov50_a'].mean())} | "
                   f"{pct(g['cov80_b'].mean())} -> {pct(g['cov80_a'].mean())} | "
                   f"{pct(g['cov95_b'].mean())} -> {pct(g['cov95_a'].mean())} | "
                   f"{g['wis_b'].mean():.4f} -> {g['wis_a'].mean():.4f} | {r[0]:.3f} ({r[1]:.3f}-{r[2]:.3f}) | "
                   f"{r3[0]:.3f} ({r3[1]:.3f}-{r3[2]:.3f}) | {g['w80_b'].median():.2f} -> {g['w80_a'].median():.2f} |")
    return out


SUMMARY_HEAD = ["| split | horizon | n | target days | 50% before -> after | 80% | 95% | WIS (80%, log) | WIS ratio (90%) "
                "| WIS 3-band ratio (90%) | median 10-90 width |",
                "|---|---|---|---|---|---|---|---|---|---|---|"]


GRID = {"window_days": (7.0, 14.0, 28.0), "k_clusters": (5.0, 20.0, 80.0)}
SCORED_H = (1.0, 3.0, 7.0)


def objective(df: pd.DataFrame, sc: pd.DataFrame) -> float:
    """The pre-registered choice on dev: the mean over +1/+3/+7 of the mean 3-band WIS (all three levels scored)."""
    j = pd.concat([df[["h"]], sc], axis=1)
    return float(j.groupby("h")["wis3_a"].mean().mean())


def dev(df: pd.DataFrame, base: dict) -> dict:
    d = df[(df["tday"] <= DEV_END) & df["h"].isin(SCORED_H)].reset_index(drop=True)
    fit_rows = df     # fit reads only rows resolved before each origin: dev rows never see a test target
    print(f"dev rows {len(d)}, target days {d['tday'].min()} to {d['tday'].max()}, event rows {int(d['event'].sum())}")
    res = {}
    for wd in GRID["window_days"]:
        for k in GRID["k_clusters"]:
            o = dict(base, window_days=wd, k_clusters=k)
            f = rolling(d, fit_rows, o)
            sc = pd.concat([score_frame(d, None, "b"), score_frame(d, f, "a")], axis=1)
            res[(wd, k)] = objective(d, sc)
            print(f"  window {wd:>4g} d, k {k:>3g}: dev objective {res[(wd, k)]:.5f}", flush=True)
    b = score_frame(d, None, "b")
    print(f"  engine as it is: {objective(d, pd.concat([b, b.rename(columns=lambda c: c[:-1] + 'a')], axis=1)):.5f}")
    best = min(res, key=lambda x: (round(res[x], 5), abs(x[0] - 14.0)))     # a tie goes to the middle window
    o = dict(base, window_days=best[0], k_clusters=best[1])
    f = rolling(d, fit_rows, o)
    sc = pd.concat([score_frame(d, None, "b"), score_frame(d, f, "a")], axis=1)
    print(f"chosen on dev: window {best[0]:g} d, k {best[1]:g}")
    print("\n".join(SUMMARY_HEAD + summary_rows(d, sc, "dev")))
    return o


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--archives", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--stage", choices=("dev", "test", "all"), default="all")
    a = ap.parse_args(argv)
    _WORK["work"] = a.work
    Path(a.work).mkdir(parents=True, exist_ok=True)
    todo = [h for h in HOUSES if not (Path(a.work) / f"replay_h{h}.pkl").exists()]
    if todo:
        with ProcessPoolExecutor(max(1, a.jobs)) as ex:
            list(ex.map(stage1_house, todo, [a.data] * len(todo), [a.archives] * len(todo), [a.work] * len(todo)))
    from wowgold.calendar import Calendar
    from wowgold.config import REPO_ROOT
    cal = Calendar.load(REPO_ROOT / "config" / "calendar.yaml")
    base = {"mode": "conformal"}
    df = load_replay(a.work, cal, base)
    print(f"replay: {len(df)} scored points, {df['item'].nunique()} goods, houses {sorted(df['house'].unique())}, "
          f"origins {df['oday'].min()} to {df['oday'].max()}, targets to {df['tday'].max()}")
    if a.stage in ("dev", "all"):
        chosen = dev(df, base)
        if any(chosen.get(k) != CHOSEN[k] for k in GRID):
            print(f"NOTE: dev now picks {chosen}; the pre-registered options are {CHOSEN} (the test keeps those)")
    if a.stage in ("test", "all"):
        test(df, dict(base, **CHOSEN), cal, a.data)
        guidance(a.data, a.work)
    return 0


CHOSEN: dict = {"window_days": 14.0, "k_clusters": 5.0, "event": True}     # fixed on dev (pre-registration)


def verdict(t: pd.DataFrame, sc: pd.DataFrame) -> tuple[bool, list[str]]:
    j = pd.concat([t[["h", "tday"]], sc], axis=1)
    j = j[j["h"].isin(SCORED_H)]
    notes, ok_a, ok_b = [], True, True
    for h, g in j.groupby("h"):
        cb, ca = g["cov80_b"].mean(), g["cov80_a"].mean()
        good = abs(ca - 0.8) < abs(cb - 0.8) or (abs(ca - 0.8) <= 0.02 and abs(cb - 0.8) <= 0.02)
        ok_a &= good
        r = g["wis_a"].mean() / g["wis_b"].mean()
        ok_b &= r < 1.0
        notes.append(f"+{h:g}d: 80% {pct(cb)} -> {pct(ca)} ({'closer' if good else 'not closer'}); WIS ratio {r:.3f}")
    for lv in (50, 95):
        cb, ca = j[f"cov{lv}_b"].mean(), j[f"cov{lv}_a"].mean()
        good = abs(ca - lv / 100) < abs(cb - lv / 100)
        ok_a &= good
        notes.append(f"pooled {lv}%: {pct(cb)} -> {pct(ca)} ({'closer' if good else 'not closer'})")
    e, lo, hi = block_ci(j, "wis_a", "wis_b")
    ok_b &= hi < 1.0
    notes.append(f"pooled WIS ratio {e:.3f} (90% {lo:.3f}-{hi:.3f})")
    notes.append(f"(a) coverage: {'met' if ok_a else 'NOT met'}; (b) log WIS: {'met' if ok_b else 'NOT met'}")
    return ok_a and ok_b, notes


def live_log(data: str, df: pd.DataFrame, tags: dict, cal, o: dict) -> None:
    """The live engine's own logged forecasts (house 114, learn/scores), before and after the layer, fitted (i) on the
    seven-house replay rows and (ii) on the live log itself (what the live step would read), each resolved before
    the forecast was made."""
    import interval_widths_layer as W
    from wowgold.store import Store
    import tempfile
    st = Store(Path(data), Path(tempfile.mkdtemp(prefix="widths_")))
    rows = pd.DataFrame(st.read_scores(months=3))
    rows = rows[rows["label"].astype(str).str.match(r"^\+(1|3|7|14)d$")].copy()
    for c in ("median", "p10", "p90", "actual"):
        rows[c] = pd.to_numeric(rows[c], errors="coerce")
    rows = rows[(rows[["median", "p10", "p90", "actual"]] > 0).all(axis=1)].reset_index(drop=True)
    rows["h"] = rows["label"].str.slice(1, -1).astype(float)
    rows["origin"] = pd.to_datetime(rows["made"], utc=True, format="ISO8601")
    rows["target"] = pd.to_datetime(rows["target"], utc=True, format="ISO8601")
    rows["house"] = 114
    lv = frame(rows[["item", "h", "origin", "target", "median", "p10", "p90", "actual", "house"]], tags, cal, o)
    lv["era"] = np.where(lv["oday"] >= "2026-12-03", "v2", "v1")
    print(f"live log: {len(lv)} scored forecasts, made {lv['oday'].min()} to {lv['oday'].max()}, "
          f"targets to {lv['tday'].max()}")
    f_rep = rolling(lv, df, o)
    # (ii) the live log alone: what the live step reads (one house)
    f_own = {a: np.ones(len(lv)) for a in W.LEVELS}
    for k in sorted(lv["oday"].unique()):
        idx = np.flatnonzero((lv["oday"] == k).to_numpy())
        now = lv["origin"].iloc[idx].min() - pd.Timedelta(hours=3)
        w = W.fit(lv, now, o)
        sub = lv.iloc[idx]
        for a in W.LEVELS:
            f_own[a][idx] = w.factors(sub["h"].to_numpy(), sub["group"].to_numpy(), a, sub["event"].to_numpy())
    for name, f in (("fitted on the seven-house replay", f_rep), ("fitted on the live log itself", f_own)):
        sc = pd.concat([score_frame(lv, None, "b"), score_frame(lv, f, "a")], axis=1)
        print(f"\n#### Live log of 114, {name}")
        print("\n".join(SUMMARY_HEAD))
        for split, m in (("v2, Dec 8-14", (lv["era"] == "v2") & (lv["tday"] >= TEST_FROM)),
                         ("v2, all", lv["era"] == "v2"), ("v1 (to Dec 1)", lv["era"] == "v1")):
            m = m.to_numpy()
            print("\n".join(summary_rows(lv[m].reset_index(drop=True), sc[m].reset_index(drop=True), split)))
    sc = pd.concat([score_frame(lv, None, "b"), score_frame(lv, f_rep, "a")], axis=1)
    m = (lv["era"] == "v2").to_numpy()
    print("\n#### Live log of 114 (v2 era), 80% band by group x horizon; after = fitted on the replay")
    print("\n".join(table_cov(lv[m].reset_index(drop=True), sc[m].reset_index(drop=True), ["group", "h"], min_n=150)))


def test(df: pd.DataFrame, o: dict, cal, data: str) -> None:
    import interval_widths_layer as W
    t = df[df["tday"] >= TEST_FROM].reset_index(drop=True)
    print(f"\n### Test: {len(t)} rows, target days {t['tday'].min()} to {t['tday'].max()}, "
          f"event rows {int(t['event'].sum())}")
    f = rolling(t, df, o)
    sc = pd.concat([score_frame(t, None, "b"), score_frame(t, f, "a")], axis=1)
    print("\n".join(SUMMARY_HEAD + summary_rows(t, sc, "test")))
    ok, notes = verdict(t, sc)
    print("\nVERDICT (pre-registered rule): " + ("BETTER" if ok else "NOT BETTER"))
    for n in notes:
        print("  " + n)
    j = pd.concat([t[["h", "tday"]], sc], axis=1)
    j3 = j[j["h"].isin(SCORED_H)]
    e3 = block_ci(j3, "wis3_a", "wis3_b")
    print(f"  pooled 3-band WIS ratio {e3[0]:.3f} (90% {e3[1]:.3f}-{e3[2]:.3f})")
    # ablations, read beside the rule
    for name, oo in (("event multiplier off", dict(o, event=False)), ("no pooling across groups (k 0.001)",
                     dict(o, k_clusters=0.001)), ("one factor per horizon (k 1e6)", dict(o, k_clusters=1e6))):
        ff = rolling(t, df, oo)
        s2 = pd.concat([score_frame(t, None, "b"), score_frame(t, ff, "a")], axis=1)
        jj = pd.concat([t[["h", "tday"]], s2], axis=1)
        jj = jj[jj["h"].isin(SCORED_H)]
        e = block_ci(jj, "wis_a", "wis_b")
        print(f"  ablation, {name}: pooled WIS ratio {e[0]:.3f} ({e[1]:.3f}-{e[2]:.3f}), "
              f"80% {pct(jj['cov80_a'].mean())}, 50% {pct(jj['cov50_a'].mean())}, 95% {pct(jj['cov95_a'].mean())}")
    print("\n#### Test by house x horizon")
    print("\n".join(table_cov(t, sc, ["house", "h"])))
    print("\n#### Test by tag group x horizon")
    print("\n".join(table_cov(t, sc, ["group", "h"])))
    print("\n#### Test, near a major event or not, x horizon")
    print("\n".join(table_cov(t.assign(near=np.where(t["event"], "near", "calm")), sc, ["near", "h"])))
    print("\n#### Test by target day (80% band, all horizons)")
    print("\n".join(table_cov(t, sc, ["tday"])))
    # the engine's coverage, every out-of-sample day (dev and test), by tag x horizon and group x horizon x house
    a = df.reset_index(drop=True)
    sa = score_frame(a, None, "b")
    print("\n#### The engine as it is, every day (Dec 1-14): coverage by single tag x horizon (80%, in brackets 50%, 95%)")
    print("\n".join(per_tag(a, sa)))
    print("\n#### The engine as it is, every day: coverage by tag group x horizon x house (80%)")
    j = pd.concat([a[["group", "h", "house"]], sa], axis=1)
    pv = j.pivot_table(index=["group", "h"], columns="house", values="cov80_b")
    print("| group | h | " + " | ".join(str(c) for c in pv.columns) + " |\n|---|---|" + "---|" * len(pv.columns))
    for (g, h), r in pv.iterrows():
        print(f"| {g} | +{h:g}d | " + " | ".join("-" if pd.isna(x) else pct(x) for x in r) + " |")
    # the factors as of the data's end (what the layer would use now)
    w = W.fit(df, df["target"].max(), o)
    print(f"\n#### Factors at the data's end ({w.n} resolved rows): 50% / 80% / 95%, per tag group (all = pooled)")
    groups = ["all"] + [g for g, _ in W.GROUPS] + ["other"]
    print("| group | " + " | ".join(f"+{h:g}d" for h in w.horizons) + " |\n|---|" + "---|" * len(w.horizons))
    for g in groups:
        cells = []
        for h in w.horizons:
            if g == "all":
                cells.append(" / ".join(f"{w.base[(h, a)]:.2f}" for a in W.LEVELS))
            else:
                cells.append(" / ".join(f"{w.factor(h, g, a):.2f}" for a in W.LEVELS))
        print(f"| {g} | " + " | ".join(cells) + " |")
    print("event multiplier: " + ", ".join(f"+{h:g}d {a:.0%} {v:.2f}" for (h, a), v in sorted(w.event.items())))
    tags = {}
    for h in HOUSES:
        with open(Path(a_work(df)) / f"replay_h{h}.pkl", "rb") as fh:
            for i, tt in pickle.load(fh)["tags"].items():
                tags.setdefault(int(i), tt)
    live_log(data, df, tags, cal, o)


_WORK = {}


def a_work(_df):
    return _WORK["work"]


# ------------------------------------------------------------------------------------------------ guidance for cards
def guidance(data: str, work: str) -> None:
    """The 10-90 width (log) of one good's change from a 3-day base window to a 3-day target window H days later,
    from the daily rows of the seven houses (valid day: 12+ snapshots), pooled over goods, start days and houses,
    absolute and against the house's own level (the median good's change). A width at H > 12 days is the fit
    w = a * H^beta on the measured H, carried out: the archive cannot show it."""
    import interval_widths_layer as W
    tags = {}
    for h in HOUSES:
        with open(Path(work) / f"replay_h{h}.pkl", "rb") as fh:
            for i, tt in pickle.load(fh)["tags"].items():
                tags.setdefault(int(i), tt)
    Hs = (3, 5, 7, 10, 12)
    recs = []
    for house in HOUSES:
        d = pd.concat([pd.read_csv(p) for p in sorted((Path(data) / "daily" / str(house)).glob("*.csv*"))],
                      ignore_index=True)
        d = d[d["item"].isin(tags) & (d["obs"] >= 12) & (d["mkt_avg"] > 0)]
        # liquid goods only (what a card names): valid on 90% of the days, 20+ listed on the median day
        nday = d["day"].nunique()
        st = d.groupby("item").agg(n=("day", "nunique"), q=("qty_avg", "median"))
        liquid = st.index[(st["n"] >= 0.9 * nday) & (st["q"] >= 20)]
        d = d[d["item"].isin(liquid)]
        x = d.pivot_table(index="day", columns="item", values="mkt_avg").sort_index()
        x = np.log(x)
        days = list(x.index)
        base = x.rolling(3, min_periods=2).median()                  # window ending on day i
        tgt = x.rolling(3, center=True, min_periods=2).median()     # window i-1..i+1
        for H in Hs:
            for i in range(len(days)):
                j = i + H
                if j >= len(days):
                    break
                ch = tgt.iloc[j] - base.iloc[i]
                ch = ch.dropna()
                if len(ch) < 50:
                    continue
                lvl = float(ch.median())
                recs.append(pd.DataFrame({"house": house, "H": H, "item": ch.index.astype(int),
                                          "abs": ch.to_numpy(), "ctl": ch.to_numpy() - lvl}))
    g = pd.concat(recs, ignore_index=True)
    g["group"] = g["item"].map(lambda i: W.group_of(tags.get(int(i), ())))
    out = {}
    print(f"\n({g.groupby('house')['item'].nunique().sum()} liquid house-goods; "
          f"goods per group: {g.groupby('group')['item'].nunique().to_dict()})")
    print("\n### Guidance for new cards: 10-90 width (log, against the house level) of a good's change, base 3 days -> "
          "target 3 days H days later. pooled = across the group's goods (a card whose quantiles apply to several "
          "goods); own = the median good's own width across houses and start days (a one-good card)")
    print_h = " | ".join(f"{H} d pooled / own" for H in Hs)
    print(f"| group | goods | {print_h} | beta | 1 mo | 1 q | 2 q | 1 y |")
    print("|---|---|" + "---|" * (len(Hs) + 5))
    for grp in ["all"] + [x for x, _ in W.GROUPS] + ["other"]:
        s = g if grp == "all" else g[g["group"] == grp]
        if s.empty:
            continue
        ws, cells = {}, []
        for H in Hs:
            u = s[s["H"] == H]
            if len(u) < 200:
                cells.append("-")
                continue
            wc = float(np.quantile(u["ctl"], 0.9) - np.quantile(u["ctl"], 0.1))
            own = u.groupby(["item"])["ctl"].agg(lambda v: v.quantile(0.9) - v.quantile(0.1) if len(v) >= 14 else np.nan)
            ws[H] = wc
            cells.append(f"{wc:.2f} / {float(own.median()):.2f}")
        row = f"| {grp} | {s['item'].nunique()} | " + " | ".join(cells)
        if len(ws) >= 3:
            lh, lw = np.log(list(ws)), np.log(list(ws.values()))
            beta, la_ = np.polyfit(lh, lw, 1)
            ext = [math.exp(la_) * H ** beta for H in (30, 91, 182, 365)]
            out[grp] = {"beta": round(float(beta), 3), "ext": [round(v, 3) for v in ext],
                        "measured": {int(k): round(v, 3) for k, v in ws.items()}}
            row += f" | {beta:.2f} | " + " | ".join(f"{v:.2f}" for v in ext)
        print(row + " |")
    with open(Path(work) / "guidance.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)


if __name__ == "__main__":
    sys.exit(main())
