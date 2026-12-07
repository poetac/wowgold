#!/usr/bin/env python3
"""What happens to a post in its first hour (research/AGENDA.md P1), read from the listing-fates recorder.

`learn/fates/<house>/<YYYY-MM>.csv` keeps, for every counted hour of every house, the fate of each listing of the
earlier snapshot (taken, partial, pulled, lapsed, passed, stood) and the posts of the hour (born), as counts per
cell (kind, band, pos, age; src/wowgold/fates.py). No listing, price or item id is in it, so the unit that repeats
is the market day (10:00 UTC to 10:00 UTC): every share here is a ratio of sums over a day's hours, and its 90%
ranges come from resampling whole market days (`day_range`) and from a t-interval on the per-day shares (`t_range`).

What it reads (commodities only, `kind` c; market days with at least --min-hours recorded hours on house 114, and
of those only the hours whose two snapshots are at most 1.5 hours apart, so "within the hour" means an hour):
  check  the recorder's own check, first: for each market day of the reading, the raw pair of house 114
         (`raw114_<day>`, `rawb114_<day>` of the release raw-YYYY-MM, given with --raw) recounted with
         `fates.listing_fates` must equal the stored cells of the hour that ends at the second snapshot, with age
         pooled. Any difference stops the reading (the verdicts are not printed).
  P1a    x = the share of listings first in line at the lowest (band eq1, pos 1) taken or partly taken within the
         hour; y = the same for those second to fifth at the lowest (eq1, 2-5). Holds if the range of x - y is
         above zero pooled, on house 114 and on at least 6 of 7 houses; fails if it includes zero pooled and on 114.
  P1b    fresh listings first in line at the lowest (eq1, 1, fresh): the share passed within the hour, the share
         that stood (nothing new ahead of it, untouched) and the share taken or partly taken. No bar.
  P1c    the posts of the hour (born) by band: under the lowest (lt1), at it (eq1), above it (le1.05 to gt2), and
         posts of goods that had none (none, beside). No bar.
  P1d    in the cells at the lowest (eq1, every pos), listings pulled from behind the walk against listings taken
         from its front: pulled / taken, and pulled / (pulled + taken), per pos. No bar.

Input: --data a copy of the data branch, --raw a directory (outside the repository) of the raw pairs. Output: shares
and counts only, printed as JSON and written with --out.

Run:  PYTHONPATH=src python research/studies/listing_fates.py --data /tmp/ds --raw /tmp/raw --out /tmp/p1.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from wowgold.fates import COUNTS, KEYS, listing_fates
from wowgold.research_stats import t_ppf

HOUSES = (111, 113, 114, 116, 117, 120, 124)
HOME = 114
MAX_GAP = 1.5
LEVEL = 0.9


def market_day(ts: pd.Series) -> pd.Series:
    t = pd.to_datetime(ts, utc=True, format="%Y-%m-%dT%H:%MZ")
    return (t - pd.Timedelta(hours=10)).dt.strftime("%Y-%m-%d")


def load_cells(data: Path, house: int) -> pd.DataFrame:
    frames = []
    for f in sorted((data / "learn" / "fates" / str(house)).glob("*.csv*")):
        try:
            frames.append(pd.read_csv(f, dtype={"pos": str, "age": str, "band": str, "kind": str}))
        except (pd.errors.EmptyDataError, pd.errors.ParserError, OSError, EOFError):
            continue
    if not frames:
        return pd.DataFrame()
    d = pd.concat(frames, ignore_index=True).drop_duplicates(["ts"] + KEYS, keep="last")
    d["day"] = market_day(d["ts"])
    d["house"] = house
    return d


def hours_per_day(d: pd.DataFrame) -> dict[str, int]:
    if d.empty:
        return {}
    h = d.groupby("day")["ts"].nunique()
    return {k: int(v) for k, v in h.items()}


# --------------------------------------------------------------------------------------------- the recorder's check
def recorder_check(data: Path, raw: Path, days: list[str], house: int = HOME) -> dict:
    stored = load_cells(data, house)
    out = {}
    for day in days:
        month = day[:7]
        fa, fb = raw / f"raw{house}_{day}.csv.gz", raw / f"rawb{house}_{day}.csv.gz"
        if not (fa.exists() and fb.exists()):
            out[day] = {"status": "no raw pair", "release": f"raw-{month}"}
            continue
        a, b = pd.read_csv(fa), pd.read_csv(fb)
        ts_b = str(b["ts"].iloc[0])
        mine = listing_fates(a, b)
        s = stored[stored["ts"] == ts_b]
        if s.empty:
            out[day] = {"status": "no stored hour", "ts": ts_b}
            continue
        keys = ["kind", "band", "pos"]
        m = mine.groupby(keys)[COUNTS].sum()
        t = s.groupby(keys)[COUNTS].sum()
        j = m.join(t, how="outer", lsuffix="_raw", rsuffix="_stored").fillna(0)
        diff = sum(int((j[f"{c}_raw"] != j[f"{c}_stored"]).sum()) for c in COUNTS)
        out[day] = {"status": "equal" if diff == 0 else "differs", "ts": ts_b, "cells": int(len(j)),
                    "differing_values": diff, "listings": int(m["n"].sum())}
    return out


# ------------------------------------------------------------------------------------------------- shares, ranges
def _share(num: pd.Series, den: pd.Series, days: list[str], draws: np.ndarray | None) -> dict:
    """num and den: per market day sums. The share pooled over the days, per day, and the two day-level ranges."""
    n = num.reindex(days, fill_value=0).to_numpy(dtype=float)
    d = den.reindex(days, fill_value=0).to_numpy(dtype=float)
    est = float(n.sum() / d.sum()) if d.sum() else float("nan")
    per = {k: (round(float(a / b), 4) if b else None) for k, a, b in zip(days, n, d)}
    out = {"share": round(est, 4), "count": int(n.sum()), "of": int(d.sum()), "per_day": per}
    if draws is not None and d.sum():
        nn, dd = draws @ n, draws @ d
        ok = dd > 0
        out["day_range"] = [round(float(np.quantile(nn[ok] / dd[ok], q)), 4) for q in ((1 - LEVEL) / 2, (1 + LEVEL) / 2)]
    out["t_range"] = _t_range([v for v in per.values() if v is not None])
    return out


def _t_range(v: list[float]) -> list[float] | None:
    if len(v) < 2:
        return None
    a = np.asarray(v, dtype=float)
    h = t_ppf((1 + LEVEL) / 2, len(a) - 1) * a.std(ddof=1) / np.sqrt(len(a))
    return [round(float(a.mean() - h), 4), round(float(a.mean() + h), 4)]


def _diff(x_num, x_den, y_num, y_den, days, draws) -> dict:
    """x - y with x, y ratios of per-day sums; ranges from the same day draws and from the per-day differences."""
    xn, xd, yn, yd = (s.reindex(days, fill_value=0).to_numpy(dtype=float) for s in (x_num, x_den, y_num, y_den))
    est = float(xn.sum() / xd.sum() - yn.sum() / yd.sum())
    per = {k: round(float(a / b - c / e), 4) for k, a, b, c, e in zip(days, xn, xd, yn, yd) if b and e}
    out = {"x_minus_y": round(est, 4), "per_day": per}
    if draws is not None:
        v = (draws @ xn) / (draws @ xd) - (draws @ yn) / (draws @ yd)
        v = v[np.isfinite(v)]
        out["day_range"] = [round(float(np.quantile(v, q)), 4) for q in ((1 - LEVEL) / 2, (1 + LEVEL) / 2)]
    out["t_range"] = _t_range(list(per.values()))
    rngs = [r for r in (out.get("day_range"), out["t_range"]) if r]
    out["above_zero"] = bool(rngs) and all(r[0] > 0 for r in rngs)
    out["includes_zero"] = any(r[0] <= 0 <= r[1] for r in rngs)
    return out


def _day_draws(n_days: int, reps: int = 4000, seed: int = 7) -> np.ndarray | None:
    if n_days < 2:
        return None
    rng = np.random.default_rng(seed)
    return rng.multinomial(n_days, np.full(n_days, 1 / n_days), size=reps).astype(float)


def read_house(d: pd.DataFrame, days: list[str], draws) -> dict:
    c = d[(d["kind"] == "c") & (d["gap_h"] <= MAX_GAP) & d["day"].isin(days)]
    eq1 = c["band"] == "eq1"
    first, next4 = eq1 & (c["pos"] == "1"), eq1 & (c["pos"] == "2-5")
    c = c.assign(hit=c["taken_n"] + c["partial_n"])
    g = lambda m, col: c[m].groupby("day")[col].sum()  # noqa: E731
    out = {"hours": {k: int(v) for k, v in c.groupby("day")["ts"].nunique().items()}}
    out["P1a"] = {"x_first": _share(g(first, "hit"), g(first, "n"), days, draws),
                  "y_second_to_fifth": _share(g(next4, "hit"), g(next4, "n"), days, draws),
                  "diff": _diff(g(first, "hit"), g(first, "n"), g(next4, "hit"), g(next4, "n"), days, draws)}
    fresh = first & (c["age"] == "fresh")
    out["P1b"] = {k: _share(g(fresh, col), g(fresh, "n"), days, draws)
                  for k, col in (("passed", "passed_n"), ("stood", "stood_n"), ("taken_or_partial", "hit"))}
    born = g(c["born_n"] > 0, "born_n")
    has_low = c["band"] != "none"
    out["P1c"] = {"posts": int(c["born_n"].sum()),
                  "under": _share(g(c["band"] == "lt1", "born_n"), g(has_low, "born_n"), days, draws),
                  "at": _share(g(eq1, "born_n"), g(has_low, "born_n"), days, draws),
                  "above": _share(g(has_low & ~c["band"].isin(["lt1", "eq1"]), "born_n"), g(has_low, "born_n"),
                                  days, draws),
                  "no_book_before": _share(g(c["band"] == "none", "born_n"), born, days, draws)}
    p1d = {}
    for pos in ("1", "2-5", "6+", "all"):
        m = eq1 if pos == "all" else eq1 & (c["pos"] == pos)
        pulled, taken = g(m, "pulled_n"), g(m, "taken_n")
        p1d[pos] = {"pulled": int(pulled.sum()), "taken": int(taken.sum()),
                    "pulled_per_taken": round(float(pulled.sum() / taken.sum()), 4) if taken.sum() else None,
                    "pulled_share": _share(pulled, pulled.add(taken, fill_value=0), days, draws)}
    out["P1d"] = p1d
    return out


def report(data: Path, raw: Path | None, min_hours: int = 20, days: list[str] | None = None) -> dict:
    cells = {h: load_cells(data, h) for h in HOUSES}
    home_hours = hours_per_day(cells[HOME])
    if days is None:
        days = sorted(k for k, v in home_hours.items() if v >= min_hours)
    out: dict = {"days": days, "home_hours": home_hours, "max_gap_h": MAX_GAP, "kind": "c"}
    out["check"] = recorder_check(data, raw, days) if raw is not None else {"status": "no --raw given"}
    ok = raw is not None and all(v.get("status") == "equal" for v in out["check"].values())
    out["check_passed"] = ok
    draws = _day_draws(len(days))
    per_house = {h: read_house(cells[h], days, draws) for h in HOUSES if not cells[h].empty}
    pooled = read_house(pd.concat([cells[h] for h in per_house], ignore_index=True), days, draws)
    out["houses"] = {str(h): v for h, v in per_house.items()}
    pooled["hours"] = "per house"
    out["pooled"] = pooled
    pos = [h for h, v in per_house.items() if v["P1a"]["diff"]["above_zero"]]
    if not ok:
        verdict = "not read: the recorder's check did not pass"
    elif (pooled["P1a"]["diff"]["above_zero"] and str(HOME) in map(str, pos) and len(pos) >= 6):
        verdict = "holds"
    elif pooled["P1a"]["diff"]["includes_zero"] and per_house[HOME]["P1a"]["diff"]["includes_zero"]:
        verdict = "fails"
    else:
        verdict = "undecided"
    out["P1a_verdict"] = {"verdict": verdict, "houses_above_zero": len(pos), "houses": len(per_house)}
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--raw", type=Path)
    ap.add_argument("--min-hours", type=int, default=20)
    ap.add_argument("--days", nargs="*")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    r = report(a.data, a.raw, a.min_hours, a.days)
    s = json.dumps(r, indent=1)
    print(s)
    if a.out:
        a.out.write_text(s + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
