#!/usr/bin/env python3
"""Does a rise already made count against an event's lift? (research/AGENDA.md, test E1: stated Nov 30, 2026)

The forecast puts an event's lift on top of today's level. For the Dec 9 raids the prior's ramp began on Nov 24 and
peaks the day before the unlock. A good that has already risen more than the ramp says it should have by today is
forecast to rise by the whole rest of the ramp anyway; a good that has not moved is forecast the same rest. If
markets run ahead of events (research/history/patterns.md, pattern 4), the first kind should rise less from here.
Whether it does is a question with one number in it: the slope b in

    y = a + b * x      x = how far a good rose from the ramp's start to today (log)
                       y = how far it rises from today to the prior's peak (log)

b = 0 is the forecast as it is (the rest of the lift comes whatever was made); b = -1 is a lift anchored to the level
before the ramp (what was made is gone from what is left). Goods with no raid tag over the same days say how much of
a negative slope is prices coming back to their own level, raid or not.

Two stages, so the first cannot be tuned to the second:
  --freeze   (Nov 30) x for every commodity on house 114, written to research/studies/data/run_up_2026-11-30.csv.
             Groups: "raid" = a raid tag whose ramp ends the day before the unlock (the test's group), "raid_later"
             = raid tags that peak on the day or after it, "control" = no raid tag
  --score    (Dec 9 or later) y, the slopes with 90% ranges from resampling items, and the verdict by the rule in
             the agenda

Prices are lowest listings, like the run-up check of Nov 29 (research/history/scripts/november_events.py, part 5):
  base   the owner's Auctionator scans of Nov 22 to 25 (the midpoint of a day's lowest and highest minimum), the
         median over the days seen; two days or more, and a median of 20 units or more listed
  today  the API's hourly lowest listing on Nov 30, in two halves that share no hour: A = the 12 hours to 05:26 UTC,
         B = the 12 hours after, to 17:26 UTC. x ends at A and y starts at B, so an error in "today's price" cannot
         sit in both with opposite signs and make a slope of its own.
  peak   the median hourly lowest listing of the 24 hours to Dec 8, 15:00 UTC (the prior's peak)

Run (a copy of the data branch, never the branch itself):
  WOWGOLD_DATA=/tmp/ds python research/studies/run_up_before_the_raids.py --freeze
  WOWGOLD_DATA=/tmp/ds python research/studies/run_up_before_the_raids.py --score
"""
import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "src"))
from wowgold import auctionator as A  # noqa: E402
from wowgold.config import Paths  # noqa: E402
from wowgold.forecast import item_effect  # noqa: E402
from wowgold.pipeline import load_context  # noqa: E402

FROZEN = HERE / "data" / "run_up_2026-11-30.csv"
BASE_DAYS = ["2026-11-22", "2026-11-23", "2026-11-24", "2026-11-25"]
A_END, B_END = pd.Timestamp("2026-11-30T05:26Z"), pd.Timestamp("2026-11-30T17:26Z")
PEAK_END = pd.Timestamp("2026-12-08T15:00Z")
EVENT = "raids-dec9"
REPS = 4000


def hour_win(hourly: pd.DataFrame, t0, t1) -> pd.DataFrame:
    w = hourly[(hourly["ts"] > t0) & (hourly["ts"] <= t1) & (hourly["min"] > 0)]
    return w.groupby("item").agg(p=("min", "median"), n=("ts", "nunique"))


def freeze() -> pd.DataFrame:
    ctx = load_context(Paths())
    st, meta, uni = ctx.store, ctx.meta, ctx.universe
    ev = next(e for e in ctx.calendar.events if e.id == EVENT)
    profiles = ctx.priors.tag_profiles(ev.type)
    raid_tags = {t for t, p in profiles.items() if p.runup * float((ev.emphasis or {}).get(t, 1.0)) > 0}
    # the tags whose ramp ends the day before the unlock (consumables, the raid roles, fire resistance, herbs): the
    # peak window is theirs. The others peak on the day or after it and are scored as a second group.
    eve_tags = {t for t in raid_tags if profiles[t].peak_days == -1}
    scan = A.load_backfill(st)
    scan = scan.assign(day=scan["day"].astype(str), mid=(scan["min_low"] + scan["min_high"]) / 2)
    scan = scan[scan["day"].isin(BASE_DAYS) & (scan["mid"] > 0)]
    base = scan.groupby("item").agg(p_base=("mid", "median"), q=("qty", "median"), n=("day", "nunique"))
    base = base[(base["n"] >= 2) & (base["q"] >= 20)]
    hourly = st.load_hourly(114, days=3, end=B_END.to_pydatetime())
    a = hour_win(hourly, A_END - pd.Timedelta(hours=12), A_END)
    b = hour_win(hourly, A_END, B_END)
    j = base.join(a[a["n"] >= 8].rename(columns={"p": "p_a"})[["p_a"]], how="inner")
    j = j.join(b[b["n"] >= 8].rename(columns={"p": "p_b"})[["p_b"]], how="inner")
    rows = []
    for item, r in j.iterrows():
        m = meta.get(int(item)) or {}
        if m.get("class_id") not in (0, 7):          # consumables and trade goods, like the Nov 29 check
            continue
        tags = set(uni.tags_for(int(item), meta))
        mine = sorted(tags & raid_tags)
        other = sorted(tags & set(profiles)) if not mine else []
        if other:                                     # a raid tag whose prior expects no rise: neither group
            continue
        t_a = (A_END - pd.Timedelta(hours=6)).to_pydatetime()
        rows.append({
            "item": int(item), "name": str(m.get("name") or ""),
            "group": "raid" if set(mine) & eve_tags else "raid_later" if mine else "control",
            "tags": "|".join(mine), "p_base": int(round(r["p_base"])), "p_a": int(round(r["p_a"])),
            "p_b": int(round(r["p_b"])), "x": round(float(np.log(r["p_a"] / r["p_base"])), 4),
            "made_by_prior": round(float(item_effect(set(mine), [ev], ctx.priors, t_a)[0]), 4) if mine else 0.0,
            "lift_at_peak": round(max((profiles[t].runup * float((ev.emphasis or {}).get(t, 1.0)) for t in mine),
                                      default=0.0), 4),
        })
    out = pd.DataFrame(rows).sort_values(["group", "item"]).reset_index(drop=True)
    return out


def boot_slope(x: np.ndarray, y: np.ndarray, rng) -> dict:
    """Least-squares slope of y on x with a 90% range from resampling items; also the top third of x against the
    bottom third (difference of the medians of y)."""
    def slope(ix):
        xs, ys = x[ix], y[ix]
        v = xs.var()
        return float(((xs - xs.mean()) * (ys - ys.mean())).mean() / v) if v > 0 else np.nan

    def thirds(ix):
        xs, ys = x[ix], y[ix]
        lo, hi = np.quantile(xs, [1 / 3, 2 / 3])
        top, bot = ys[xs >= hi], ys[xs <= lo]
        return float(np.median(top) - np.median(bot)) if len(top) and len(bot) else np.nan

    n = len(x)
    all_ix = np.arange(n)
    draws = rng.integers(0, n, (REPS, n))
    bs = np.array([slope(d) for d in draws])
    ts = np.array([thirds(d) for d in draws])
    return {"n": int(n), "slope": round(slope(all_ix), 3), "slope_lo90": round(float(np.nanpercentile(bs, 5)), 3),
            "slope_hi90": round(float(np.nanpercentile(bs, 95)), 3), "top_minus_bottom_third": round(thirds(all_ix), 3),
            "thirds_lo90": round(float(np.nanpercentile(ts, 5)), 3), "thirds_hi90": round(float(np.nanpercentile(ts, 95)), 3),
            "_draws": bs}


def describe(f: pd.DataFrame) -> dict:
    out = {}
    for g, d in f.groupby("group"):
        out[g] = {"n": int(len(d)), "x_median": round(float(d["x"].median()), 3),
                  "x_q25": round(float(d["x"].quantile(.25)), 3), "x_q75": round(float(d["x"].quantile(.75)), 3)}
    r = f[f["group"] == "raid"]
    ctrl = float(f.loc[f["group"] == "control", "x"].median())
    rel = r["x"] - ctrl
    out["raid"].update({
        "x_median_vs_control": round(float(rel.median()), 3),
        "prior_made_by_now_median": round(float(r["made_by_prior"].median()), 3),
        "prior_lift_at_peak_median": round(float(r["lift_at_peak"].median()), 3),
        "share_above_what_the_prior_says_by_now": round(float((rel > r["made_by_prior"]).mean()), 3),
        "share_above_the_whole_lift": round(float((rel > r["lift_at_peak"]).mean()), 3),
        "share_below_zero": round(float((rel < 0).mean()), 3)})
    half = float((np.log(f["p_b"] / f["p_a"])).abs().median())
    out["half_day_to_half_day_abs_median"] = round(half, 3)      # how noisy "today's price" is
    return out


def score(f: pd.DataFrame) -> dict:
    ctx = load_context(Paths())
    hourly = ctx.store.load_hourly(114, days=3, end=PEAK_END.to_pydatetime())
    peak = hour_win(hourly, PEAK_END - pd.Timedelta(hours=24), PEAK_END)
    peak = peak[peak["n"] >= 12]
    j = f.set_index("item").join(peak.rename(columns={"p": "p_peak"})[["p_peak"]], how="inner")
    j["y"] = np.log(j["p_peak"] / j["p_b"])
    rng = np.random.default_rng(20261130)
    res = {"peak_window_end": str(PEAK_END), "scored": int(len(j)), "frozen": int(len(f))}
    draws = {}
    for g in ("raid", "raid_later", "control"):
        d = j[j["group"] == g]
        if len(d) < 20:
            res[g] = {"n": int(len(d)), "note": "under 20 goods: no slope"}
            continue
        s = boot_slope(d["x"].to_numpy(float), d["y"].to_numpy(float), rng)
        draws[g] = s.pop("_draws")
        s["y_median"] = round(float(d["y"].median()), 3)
        res[g] = s
    if "raid" in draws and "control" in draws:
        diff = draws["raid"] - draws["control"]
        res["raid_minus_control_slope"] = {"diff": round(res["raid"]["slope"] - res["control"]["slope"], 3),
                                           "lo90": round(float(np.nanpercentile(diff, 5)), 3),
                                           "hi90": round(float(np.nanpercentile(diff, 95)), 3)}
        res["verdict"] = verdict(res["raid"], res["control"], res["raid_minus_control_slope"])
    return res


def verdict(r: dict, c: dict, d: dict) -> str:
    """The rule of research/AGENDA.md (E1), written on Nov 30 before any outcome existed. First line that applies."""
    if r["slope"] <= -0.5 and r["slope_hi90"] < -0.25 and d["hi90"] < 0:
        return "anchor: propose counting the rise since the ramp began against the lift (a finding)"
    if c["slope"] <= -0.25 and c["slope_hi90"] < 0:
        return "every good comes back: propose shading every forecast's level (a finding), raid or not"
    if -0.25 < r["slope_lo90"] and r["slope_hi90"] < 0.25:
        return "dropped: what was made says nothing about what is left"
    return "undecided: repeat at the next event with a prior"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--score", action="store_true")
    ap.add_argument("--out", default=os.environ.get("OUT", "."))
    a = ap.parse_args()
    if a.freeze:
        if FROZEN.exists() and not os.environ.get("E1_REFREEZE"):
            sys.exit(f"{FROZEN} exists: x is frozen. It is not written twice.")
        f = freeze()
        FROZEN.parent.mkdir(parents=True, exist_ok=True)
        f.to_csv(FROZEN, index=False)
        print(json.dumps(describe(f), indent=2))
        print(f"wrote {len(f)} goods to {FROZEN}")
    if a.score:
        f = pd.read_csv(FROZEN, keep_default_na=False)
        res = score(f)
        Path(a.out).mkdir(parents=True, exist_ok=True)
        (Path(a.out) / "run_up_before_the_raids.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        print(json.dumps(res, indent=2))
    if not (a.freeze or a.score):
        f = pd.read_csv(FROZEN, keep_default_na=False)
        print(json.dumps(describe(f), indent=2))


if __name__ == "__main__":
    main()
