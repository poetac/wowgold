#!/usr/bin/env python3
"""Are the live daily forecasts calibrated? (an audit of the logged and scored forecasts, Dec 14, 2026)

The pipeline logs one set of forecasts a market day for the tracked goods of house 114 (learn/forecasts/, +1, +3,
+7, +14 and +30 days; forecast.log_forecasts) and scores each when its target passes (learn/scores/,
forecast.score_forecasts). This reads both and asks:
  1. Do the 10%-90% bands hold 80% of outcomes, 10% below and 10% above? By horizon, model era, week, price level and
     demand tag.
  2. Is the median biased, and is the bias a steady drift or one event (the target days of the raid unlock)?
  3. Does v2 beat v1 out of sample? The live model was legacy (v1) for the forecasts made up to market day Dec 1 and
     v2 from Dec 3 (the switch merged Dec 2 09:01 UTC; no shadow log exists, since the shadow runs only while the
     live model is legacy). So the two eras are compared on their own, and both engines are also replayed causally
     at every live origin on the data branch's hourly rows of 114 (backtest.live_env: today's calendar, priors and
     settings for both, so the comparison is of the engines, not of the assumptions) and scored on the live actuals.
  4. The instruments: how the scorer measures an actual (the daily fallback against bridging a snapshot gap), how
     many independent observations a table holds (forecast days, and the overlap of horizons on one target day).

Intervals: every range is 90%, two-way (items and days resampled together, research_stats.day_cluster_ci) with the
day being the target's market day (for one horizon it is one-to-one with the forecast day); the forecasts of one day
share that day's market move, so the days, not the rows, are the sample.

Run on a copy of the data branch (never the branch itself):
  cp -r datastore /tmp/ds_calib
  PYTHONPATH=src python research/studies/forecast_calibration.py /tmp/ds_calib [--no-replay] [--out /tmp/fc.json]
Prints the tables of research/studies/2026-12-14-forecast-calibration.md; the JSON holds aggregates only.
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

V2_LIVE_FROM = pd.Timestamp("2026-12-02T09:01:43Z")     # 57d8ad1 (#19) set forecast.model: v2
BOUNDARY_H = 10
RAID_FROM = "2026-12-08"    # the target market days of the raid unlock (calendar raids-dec9) and the days after it
LEVELS = [0, 100, 1_000, 10_000, 100_000, 1e12]
LEVEL_NAMES = ["<1s", "1-10s", "10s-1g", "1-10g", ">10g"]
REPS = 500


# ------------------------------------------------------------------------------------------------ reading
def read_jsonl_dir(d: Path) -> pd.DataFrame:
    rows = []
    for f in sorted(d.glob("*.jsonl*")):
        op = gzip.open if f.suffix == ".gz" else open
        with op(f, "rt", encoding="utf-8") as fh:
            rows += [json.loads(line) for line in fh if line.strip()]
    return pd.DataFrame(rows)


def mday(ts: pd.Series) -> pd.Series:
    return (ts - pd.Timedelta(hours=BOUNDARY_H)).dt.strftime("%Y-%m-%d")


def load_scores(data: Path) -> pd.DataFrame:
    s = read_jsonl_dir(data / "learn" / "scores")
    s["made_ts"] = pd.to_datetime(s["made"], utc=True, format="ISO8601")
    s["target_ts"] = pd.to_datetime(s["target"], utc=True, format="ISO8601")
    s["fday"] = mday(s["made_ts"])
    s["tday"] = mday(s["target_ts"])
    s["model"] = np.where(s["made_ts"] < V2_LIVE_FROM, "v1", "v2")
    s["below"] = s["actual"] < s["p10"]
    s["above"] = s["actual"] > s["p90"]
    s["covered"] = s["covered"].astype(bool)
    s["abs_err"] = s["log_err"].abs()
    s["level"] = pd.cut(s["median"], LEVELS, labels=LEVEL_NAMES)
    s["width"] = np.log(s["p90"] / s["p10"].clip(lower=1))
    return s


def load_hourly(data: Path, house: int = 114, cols: set | None = None) -> pd.DataFrame:
    """The data branch's hourly rows of `house` (tracked items only); `cols` None reads every column the backtest reads."""
    from wowgold.backtest import _KEEP
    keep = cols or _KEEP
    files = sorted((data / "hourly" / str(house)).glob("*/*.csv")) + sorted((data / "hourly" / str(house)).glob("*/*.csv.gz"))
    h = pd.concat([pd.read_csv(f, usecols=lambda c: c in keep) for f in files], ignore_index=True)
    h["ts"] = pd.to_datetime(h["ts"], utc=True, format="ISO8601")
    return h.drop_duplicates(["ts", "item"], keep="last").sort_values(["item", "ts"]).reset_index(drop=True)


# ------------------------------------------------------------------------------------------------ statistics
def wmedian_stat(v):
    v = np.asarray(v, float)
    order = np.argsort(v)
    vs = v[order]

    def stat(w):
        w = np.asarray(w, float)[:, order]
        c = np.cumsum(w, axis=1)
        half = c[:, -1:] / 2.0
        idx = np.argmax(c >= half, axis=1)
        return vs[idx]
    return stat


def ci(g: pd.DataFrame, col: str, kind: str = "mean"):
    """(estimate, lo, hi) with the two-way day-cluster range (day = target market day)."""
    from wowgold.research_stats import day_cluster_ci, mean_stat
    v = g[col].astype(float).to_numpy()
    if len(v) == 0:
        return (float("nan"),) * 3
    stat = mean_stat(v) if kind == "mean" else wmedian_stat(v)
    with np.errstate(invalid="ignore", divide="ignore"):
        r = day_cluster_ci(g["item"].astype(int).to_numpy(), g["tday"].to_numpy(), stat, reps=REPS)
    rng = r["two_way_range"] or [float("nan")] * 2
    return r["estimate"], rng[0], rng[1]


def fmt(e, lo, hi, pct=True):
    if pct:
        return f"{e:.0%} ({lo:.0%}-{hi:.0%})"
    return f"{e:+.3f} ({lo:+.3f} to {hi:+.3f})"


def calib_rows(s: pd.DataFrame, by: list[str], min_n: int = 40, cis: bool = True) -> list[dict]:
    out = []
    for key, g in s.groupby(by, observed=True):
        if len(g) < min_n:
            continue
        key = key if isinstance(key, tuple) else (key,)
        r = dict(zip(by, [str(k) for k in key]))
        r.update(n=len(g), items=int(g["item"].nunique()), fdays=int(g["fday"].nunique()), tdays=int(g["tday"].nunique()))
        if cis:
            r["covered"] = ci(g, "covered")
            r["below"] = ci(g, "below")
            r["above"] = ci(g, "above")
            r["bias"] = ci(g, "log_err", "median")
        else:
            r["covered"] = (float(g["covered"].mean()),) * 3
            r["below"] = (float(g["below"].mean()),) * 3
            r["above"] = (float(g["above"].mean()),) * 3
            r["bias"] = (float(g["log_err"].median()),) * 3
        r["miss"] = float(np.expm1(g["abs_err"].median()))
        ne = g["naive_err"].dropna()
        both = g.dropna(subset=["naive_err"])
        if len(both) >= 5:
            r["skill"] = 1 - float(both["abs_err"].median()) / max(float(both["naive_err"].abs().median()), 1e-9)
            r["market"] = float(ne.median())
        r["width"] = float(g["width"].median())
        out.append(r)
    return out


def print_table(title: str, rows: list[dict], by: list[str], cis: bool = True) -> None:
    print(f"\n### {title}\n")
    head = by + ["n", "items", "fc days", "inside 10-90", "below p10", "above p90", "median err (log)", "miss", "skill",
                 "band width (log)"]
    print("| " + " | ".join(head) + " |")
    print("|" + "---|" * len(head))
    for r in rows:
        cells = [r[b] for b in by] + [str(r["n"]), str(r["items"]), str(r["fdays"])]
        if cis:
            cells += [fmt(*r["covered"]), fmt(*r["below"]), fmt(*r["above"]), fmt(*r["bias"], pct=False)]
        else:
            cells += [f"{r['covered'][0]:.0%}", f"{r['below'][0]:.0%}", f"{r['above'][0]:.0%}", f"{r['bias'][0]:+.3f}"]
        cells += [f"{r['miss']:.1%}", f"{r['skill']:+.2f}" if "skill" in r else "-", f"{r['width']:.2f}"]
        print("| " + " | ".join(cells) + " |")


# ------------------------------------------------------------------------------------------------ sections
def by_day_table(s: pd.DataFrame) -> list[dict]:
    """Per target market day (every horizon pooled): the median error, the median stayed-put error (the market's own
    move since the forecast) and the coverage. A target day with several horizons is still one market."""
    rows = []
    for d, g in s[s["label"] != "+14d"].groupby("tday"):
        rows.append({"tday": d, "n": len(g), "labels": ",".join(sorted(g["label"].unique(), key=lambda x: int(x[1:-1]))),
                     "bias": float(g["log_err"].median()), "market": float(g["naive_err"].median()),
                     "covered": float(g["covered"].mean()), "below": float(g["below"].mean()), "above": float(g["above"].mean())})
    return rows


def demarket(s: pd.DataFrame) -> list[dict]:
    """Coverage once each forecast day's common error is taken out (the band re-centred on the day's median error):
    if the misses were a market-wide move the bands do not carry, this would bring coverage near 80%."""
    out = []
    for (m, lab), g in s.groupby(["model", "label"]):
        shift = g.groupby("fday")["log_err"].transform("median")
        e = g["log_err"] - shift
        lo = np.log(g["p10"].clip(lower=1) / g["median"])
        hi = np.log(g["p90"] / g["median"])
        out.append({"model": m, "label": lab, "n": len(g), "covered": float(g["covered"].mean()),
                    "covered_demarket": float(((e >= lo) & (e <= hi)).mean())})
    return out


def band_factor(g: pd.DataFrame, target: float = 0.8) -> float:
    """The factor on both half-widths (in log, around the median) that puts `target` of the actuals inside."""
    lo = np.log(g["median"] / g["p10"].clip(lower=1)).to_numpy()
    hi = np.log(g["p90"] / g["median"]).to_numpy()
    e = g["log_err"].to_numpy()
    ok = (lo > 0) & (hi > 0)
    z = np.where(e >= 0, e / np.where(ok, hi, 1), -e / np.where(ok, lo, 1))[ok]
    return float(np.quantile(z, target))


def band_factors(s: pd.DataFrame) -> list[dict]:
    from wowgold.research_stats import t_ppf
    out = []
    for (m, lab), g in s.groupby(["model", "label"]):
        per_day = np.array([band_factor(gg) for _, gg in g.groupby("tday") if len(gg) >= 100])
        k = band_factor(g)
        r = {"model": m, "label": lab, "n": len(g), "fdays": int(g["fday"].nunique()), "factor": k}
        if len(per_day) >= 3:
            hw = t_ppf(0.95, len(per_day) - 1) * per_day.std(ddof=1) / math.sqrt(len(per_day))
            r["range"] = (float(per_day.mean() - hw), float(per_day.mean() + hw))
        out.append(r)
    return out


def fallback_check(s: pd.DataFrame, hourly: pd.DataFrame) -> dict:
    """The rows the scorer measured on a market day's average (`actual_from: daily`) although the item has hourly
    snapshots: what bridging the gap (forecast.bridge_actual) reads instead."""
    from wowgold.forecast import bridge_actual
    d = s[s["actual_from"] == "daily"].copy()
    by_item = {i: g for i, g in hourly.groupby("item")}
    vals = []
    for r in d.itertuples():
        g = by_item.get(int(r.item))
        vals.append(bridge_actual(g, r.target_ts) if g is not None else None)
    d["bridged"] = [np.nan if v is None else v for v in vals]
    b = d.dropna(subset=["bridged"]).copy()
    b["err_b"] = np.log(b["bridged"].clip(lower=1)) - np.log(b["median"].clip(lower=1))
    b["cov_b"] = (b["bridged"] >= b["p10"]) & (b["bridged"] <= b["p90"])
    sets = []
    for (lab, fd), g in b.groupby(["label", "fday"]):
        if len(g) < 50:
            continue
        sets.append({"label": lab, "fday": fd, "target": str(g["target_ts"].iloc[0])[:16], "n": len(g),
                     "bias_daily": float(g["log_err"].median()), "bias_bridged": float(g["err_b"].median()),
                     "cov_daily": float(g["covered"].mean()), "cov_bridged": float(g["cov_b"].mean())})
    return {"daily_rows": len(d), "bridgeable": len(b),
            "gap_daily_vs_bridged": float((np.log(b["actual"].clip(lower=1)) - np.log(b["bridged"])).abs().median()) if len(b) else None,
            "sets": sets}


def overlap(s: pd.DataFrame) -> dict:
    """Horizons that share a target day share its market: the correlation, over target days, of the median errors of
    +1d and +3d (and +3d and +7d) forecasts aimed at the same day."""
    p = s.groupby(["tday", "label"])["log_err"].median().unstack()
    out = {}
    for a, b in (("+1d", "+3d"), ("+3d", "+7d"), ("+1d", "+7d")):
        if a in p and b in p:
            both = p[[a, b]].dropna()
            if len(both) >= 4:
                out[f"{a}~{b}"] = {"days": len(both), "corr": float(np.corrcoef(both[a], both[b])[0, 1])}
    return out


# ------------------------------------------------------------------------------------------------ the replay
def replay(data: Path, s: pd.DataFrame, cache: Path, horizons=(1, 3, 7)) -> pd.DataFrame:
    """legacy and v2 at every live origin (the live `made` times), causally on the data branch's hourly rows, paired
    with the live scored rows (same item, horizon, origin) and so with the same actual."""
    from wowgold import backtest as bt
    env = bt.live_env(114, data=data, cache=cache)
    h = load_hourly(data)
    out = []
    for made in sorted(s["made_ts"].unique()):
        now = pd.Timestamp(made)
        hist = h[(h["ts"] <= now) & (h["ts"] > now - pd.Timedelta(days=21))]
        if hist.empty:
            continue
        view = env.build_view(hist)
        env.drift = env.market_drift(now)
        for m in ("legacy", "v2"):
            p = env.engine(view, hist, now, horizons, model=m)
            p = p.assign(model=m, made_ts=now, label=[f"+{int(x)}d" for x in p["h"]])
            out.append(p[["item", "label", "made_ts", "model", "median", "p10", "p90"]])
    rp = pd.concat(out, ignore_index=True).pivot_table(index=["item", "label", "made_ts"], columns="model",
                                                       values=["median", "p10", "p90"])
    rp.columns = [f"{a}_{b}" for a, b in rp.columns]
    rp = rp.reset_index()
    live = s[["item", "label", "made_ts", "fday", "tday", "model", "actual", "median", "p10", "p90", "log_err",
              "naive_err", "covered"]]
    j = live.merge(rp, on=["item", "label", "made_ts"], how="inner")
    la = np.log(j["actual"].clip(lower=1))
    for m in ("legacy", "v2"):
        j[f"err_{m}"] = la - np.log(j[f"median_{m}"].clip(lower=1))
        j[f"cov_{m}"] = ((j["actual"] >= j[f"p10_{m}"]) & (j["actual"] <= j[f"p90_{m}"])).astype(float)
        j[f"w_{m}"] = np.log(j[f"p90_{m}"] / j[f"p10_{m}"].clip(lower=1))
    j["gain"] = j["err_legacy"].abs() - j["err_v2"].abs()        # > 0: v2 closer
    return j


def replay_tables(j: pd.DataFrame) -> dict:
    from wowgold.research_stats import day_cluster_ci, mean_stat
    rows, fid = [], []
    for (era, lab), g in j.groupby(["model", "label"]):
        with np.errstate(invalid="ignore", divide="ignore"):
            r = day_cluster_ci(g["item"].astype(int).to_numpy(), g["tday"].to_numpy(), mean_stat(g["gain"].to_numpy()), reps=REPS)
        rows.append({"era": era, "label": lab, "n": len(g), "fdays": int(g["fday"].nunique()),
                     "miss_legacy": float(np.expm1(g["err_legacy"].abs().median())),
                     "miss_v2": float(np.expm1(g["err_v2"].abs().median())),
                     "naive_miss": float(np.expm1(g["naive_err"].abs().median())),
                     "cov_legacy": float(g["cov_legacy"].mean()), "cov_v2": float(g["cov_v2"].mean()),
                     "w_legacy": float(g["w_legacy"].median()), "w_v2": float(g["w_v2"].median()),
                     "gain": r["estimate"], "gain_range": r["two_way_range"], "gain_t": r["t_range"],
                     "v2_better_days": int(sum(v > 0 for v in r["per_day"].values())), "days": r["days"]})
        live_m = "legacy" if era == "v1" else "v2"
        d = (np.log(g["median"].clip(lower=1)) - np.log(g[f"median_{live_m}"].clip(lower=1))).abs()
        fid.append({"era": era, "label": lab, "replayed": live_m, "median_gap": float(d.median()),
                    "p90_gap": float(d.quantile(0.9)), "cov_live": float(g["covered"].mean()),
                    "cov_replay": float(g[f"cov_{live_m}"].mean())})
    return {"rows": rows, "fidelity": fid}


# ------------------------------------------------------------------------------------------------ main
def tags_for_items(data: Path, items, cache: Path) -> dict[int, set]:
    from wowgold import backtest as bt
    env = bt.live_env(114, data=data, cache=cache)
    return {int(i): set(env.universe.tags_for(int(i), env.meta)) for i in items}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("data", type=Path, help="a copy of the data branch")
    ap.add_argument("--no-replay", action="store_true", help="skip the causal replay of both engines")
    ap.add_argument("--cache", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None, help="write the aggregates as JSON")
    a = ap.parse_args(argv)
    cache = a.cache or Path(tempfile.mkdtemp(prefix="fc_calib_"))
    s = load_scores(a.data)
    s = s.dropna(subset=["log_err"])
    res: dict = {}
    print(f"scored forecasts: {len(s)} rows, {s['item'].nunique()} items, forecast days {s['fday'].min()} to "
          f"{s['fday'].max()} ({s['fday'].nunique()}), targets to {s['tday'].max()}; actual_from "
          f"{s['actual_from'].value_counts().to_dict()}")
    st = json.loads((a.data / "state" / "scored_until.json").read_text(encoding="utf-8"))
    print(f"unscored (expired, no data): {st.get('unscored')}; pending: {len(st.get('pending') or [])}")
    print(s.groupby(["fday", "label"]).size().unstack().fillna(0).astype(int).to_string())

    order = {"+1d": 1, "+3d": 3, "+7d": 7, "+14d": 14, "+30d": 30}
    s = s.sort_values(["label"], key=lambda c: c.map(order))
    r1 = calib_rows(s, ["model", "label"])
    r1.sort(key=lambda r: (r["model"], order[r["label"]]))
    print_table("1. By model era and horizon", r1, ["model", "label"])
    res["by_model_horizon"] = r1

    s["week"] = s["target_ts"].dt.strftime("%G-W%V")
    r2 = calib_rows(s[s["label"] != "+14d"], ["label", "week"])
    r2.sort(key=lambda r: (order[r["label"]], r["week"]))
    print_table("2. By horizon and target week (+1d to +7d)", r2, ["label", "week"])
    res["by_week"] = r2

    r3 = calib_rows(s[s["label"].isin(["+1d", "+3d", "+7d"])], ["model", "level"])
    print_table("3. By forecast price level (+1d to +7d pooled; day = target day)", r3, ["model", "level"])
    res["by_level"] = r3

    tags = tags_for_items(a.data, s["item"].unique(), cache)
    v2 = s[(s["model"] == "v2") & s["label"].isin(["+1d", "+3d"])]
    tag_rows = []
    for tag in sorted({t for ts in tags.values() for t in ts}):
        g = v2[v2["item"].map(lambda i, t=tag: t in tags.get(int(i), set()))]
        if g["item"].nunique() < 8 or len(g) < 200:
            continue
        for r in calib_rows(g.assign(tag=tag), ["tag", "label"], cis=True):
            tag_rows.append(r)
    tag_rows.sort(key=lambda r: r["covered"][0])
    print_table("4. v2 era, by demand tag (+1d and +3d; tags with 8+ items)", tag_rows, ["tag", "label"])
    res["by_tag"] = tag_rows

    bd = by_day_table(s)
    print("\n### 5. By target market day (+1d to +7d pooled): the error against the market's own move\n")
    print("| target day | horizons | n | median err | stayed-put move | inside | below | above |\n|---|---|---|---|---|---|---|---|")
    for r in bd:
        print(f"| {r['tday']} | {r['labels']} | {r['n']} | {r['bias']:+.3f} | {r['market']:+.3f} | {r['covered']:.0%} | "
              f"{r['below']:.0%} | {r['above']:.0%} |")
    x = pd.DataFrame(bd)
    res["by_target_day"] = bd
    res["bias_vs_market_corr"] = float(np.corrcoef(x["bias"], x["market"])[0, 1])
    x2 = x.iloc[1:]     # the first target day's stayed-put price is an Auctionator scan day's, not a snapshot
    res["bias_vs_market_corr_from_day2"] = float(np.corrcoef(x2["bias"], x2["market"])[0, 1])
    print(f"\ncorrelation over target days of the median error and the market's move: {res['bias_vs_market_corr']:.2f}; "
          f"without the first target day {res['bias_vs_market_corr_from_day2']:.2f}")

    print("\n### 6. The +14d forecasts (the 'run 9% low' finding)\n")
    f14 = s[s["label"] == "+14d"]
    for fd, g in f14.groupby("fday"):
        print(f"- made market day {fd}, target {str(g['target_ts'].iloc[0])[:16]}: n {len(g)}, median err "
              f"{g['log_err'].median():+.3f}, stayed-put move {g['naive_err'].median():+.3f}, inside {g['covered'].mean():.0%}")
    res["h14"] = {"fdays": int(f14["fday"].nunique()), "n": len(f14), "bias": float(f14["log_err"].median())}

    dm = demarket(s)
    print("\n### 7. Coverage with each forecast day's common error taken out\n")
    print("| model | horizon | n | inside | inside, day's median error removed |\n|---|---|---|---|---|")
    for r in sorted(dm, key=lambda r: (r["model"], order[r["label"]])):
        print(f"| {r['model']} | {r['label']} | {r['n']} | {r['covered']:.1%} | {r['covered_demarket']:.1%} |")
    res["demarket"] = dm

    print("\n### 7b. v2 bands before and in the raid window (target market days from RAID_FROM on)\n")
    print("| window | horizon | n | target days | inside | below | above | band factor for 80% |\n|---|---|---|---|---|---|---|---|")
    v2r = s[s["model"] == "v2"].assign(win=lambda d: np.where(d["tday"] < RAID_FROM, "before", "raid window"))
    res["v2_windows"] = []
    for (w, lab), g in sorted(v2r.groupby(["win", "label"]), key=lambda kv: (kv[0][0], order[kv[0][1]])):
        r = {"window": w, "label": lab, "n": len(g), "tdays": int(g["tday"].nunique()), "covered": float(g["covered"].mean()),
             "below": float(g["below"].mean()), "above": float(g["above"].mean()), "factor": band_factor(g)}
        res["v2_windows"].append(r)
        print(f"| {w} | {lab} | {r['n']} | {r['tdays']} | {r['covered']:.0%} | {r['below']:.0%} | {r['above']:.0%} | {r['factor']:.2f} |")

    bf = band_factors(s)
    print("\n### 8. The band factor that would have held 80% (on both half-widths, in log)\n")
    print("| model | horizon | n | fc days | factor | 90% range over target days |\n|---|---|---|---|---|---|")
    for r in sorted(bf, key=lambda r: (r["model"], order[r["label"]])):
        rg = f"{r['range'][0]:.2f}-{r['range'][1]:.2f}" if "range" in r else "-"
        print(f"| {r['model']} | {r['label']} | {r['n']} | {r['fdays']} | {r['factor']:.2f} | {rg} |")
    res["band_factor"] = bf

    hourly = load_hourly(a.data, cols={"ts", "item", "mkt"})
    fb = fallback_check(s, hourly)
    print(f"\n### 9. The scorer's daily fallback\n\n{fb['daily_rows']} rows scored on a market day's average; "
          f"{fb['bridgeable']} of them had snapshots on both sides of the gap within 12 h; median |log| gap between the "
          f"two actuals {fb['gap_daily_vs_bridged']:.3f}.\n")
    print("| horizon | made (market day) | target | n | median err, daily | bridged | inside, daily | bridged |\n|---|---|---|---|---|---|---|---|")
    for r in fb["sets"]:
        print(f"| {r['label']} | {r['fday']} | {r['target']} | {r['n']} | {r['bias_daily']:+.3f} | {r['bias_bridged']:+.3f} | "
              f"{r['cov_daily']:.0%} | {r['cov_bridged']:.0%} |")
    res["fallback"] = fb

    ov = overlap(s)
    print("\n### 10. Overlapping horizons: the same target day's market\n")
    for k, v in ov.items():
        print(f"- {k}: correlation of the target-day median errors {v['corr']:+.2f} over {v['days']} target days")
    res["overlap"] = ov

    if not a.no_replay:
        j = replay(a.data, s[s["label"].isin(["+1d", "+3d", "+7d"])], cache)
        rt = replay_tables(j)
        print("\n### 11. Both engines replayed at every live origin, scored on the live actuals\n")
        print("| era | horizon | n | fc days | miss legacy | miss v2 | stayed put | inside legacy | inside v2 | width legacy | "
              "width v2 | v2 gain (log, 90% two-way) | days v2 closer |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for r in sorted(rt["rows"], key=lambda r: (r["era"], order[r["label"]])):
            g = r["gain_range"]
            print(f"| {r['era']} | {r['label']} | {r['n']} | {r['fdays']} | {r['miss_legacy']:.1%} | {r['miss_v2']:.1%} | "
                  f"{r['naive_miss']:.1%} | {r['cov_legacy']:.0%} | {r['cov_v2']:.0%} | {r['w_legacy']:.2f} | {r['w_v2']:.2f} | "
                  f"{r['gain']:+.4f} ({g[0]:+.4f} to {g[1]:+.4f}) | {r['v2_better_days']}/{r['days']} |")
        print("\nReplay fidelity (the replayed live engine against what was logged):\n")
        print("| era | horizon | engine | median |log gap| of medians | 90th pct | inside, logged | inside, replayed |\n|---|---|---|---|---|---|---|")
        for r in sorted(rt["fidelity"], key=lambda r: (r["era"], order[r["label"]])):
            print(f"| {r['era']} | {r['label']} | {r['replayed']} | {r['median_gap']:.3f} | {r['p90_gap']:.3f} | "
                  f"{r['cov_live']:.0%} | {r['cov_replay']:.0%} |")
        res["replay"] = rt

    if a.out:
        a.out.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
