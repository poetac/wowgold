#!/usr/bin/env python3
"""Why a long collection gap makes the daily sales rate read high, and a gap-aware rate that removes it (study of
Dec 14, 2026; write-up 2026-12-14-gap-aware-sales.md, follows 2026-12-14-collection-gaps.md finding 3).

The mechanism (shown, not assumed): a gap over 6 hours (collect.MAX_DIFF_GAP_HOURS) is not diffed, so the snapshot
after it carries no sales and no hours (gap_h -1). Numerator and denominator lose the same hours together: nothing is
counted twice and nothing is divided by hours it did not measure. The day's rate, sales over `hours_covered` x 24, is
then the measured hours' rate stretched flat over 24 hours. It reads high when the lost hours are quieter than the
day's average (the night) and low when they are busier (the afternoon). For a house total the error is exactly
log(share of the day's sales in the measured hours / share of the day's hours they are); the script checks that
identity on every knock-out.

The estimator: weight each measured hour by its share of a day's sales (an hour-of-day profile of sales, by UTC hour
of the diff's covered hours), so the effective hours of a row of gap g ending at UTC hour k are
24 x sum(share[k-g+1 .. k]) and the rate is sales / effective hours x 24. With a flat profile it is today's rate.
The script computes it as the flat rate times (1 - lost/24) / (1 - share of the lost hours), which is the same thing
when the measured hours tile the day and is exactly flat when no hour of the market day is lost.
Variants: `house` (each house's own profile), `pool` (the seven houses pooled), `pool_tier` (pooled, one profile per
liquidity tier, the tier read from the knocked day's own flat rate), `pool_liquid` / `pool_busy` (pool, applied only to
goods whose flat rate is 3 / 24 a day or more; pool_busy was added after the held-out scoring and is described only).
Result (Dec 14): every variant passes H1, H2, H4, H5 and fails H3 on the held-out days; nothing was added to src/.

Design, pre-registered (PREREG below, written before the held-out days were scored):
  dev days   Nov 28, Nov 29, Dec 3: variants compared leave-one-day-out (profile from the other dev days)
  held out   Dec 4, Dec 5, Dec 11: the profile from the three dev days only; scored once
  masks      collection_gaps.masks(): the 13 real patterns of house 114, night and day blocks of 1-14 hours, the
             split nights. Only masks that lose measured hours (a run over 6 hours, or the day's
             last snapshots) can change; the others are checked equal.
  truth      the full day's flat rate (all snapshots, as the collector and store.daily_from_archive count it)
  error      log((1 + knocked) / (1 + full)) per good (goods listed in 12+ of the full day's snapshots); house total
             log(sum knocked / sum full)
  tiers      by the full day's rate: none (0), slow (<3 a day), mid (3-24), busy (24-240), fast (240+)

Prints derived tables only (and --json writes them).

Usage:  PYTHONPATH=src python research/studies/gap_aware_sales.py --archives /tmp/arch_v3 [--json /tmp/gas.json]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("collection_gaps", HERE / "collection_gaps.py")
cg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cg)

DEV_DAYS = ("2026-11-28", "2026-11-29", "2026-12-03")
HELD_DAYS = ("2026-12-04", "2026-12-05", "2026-12-11")
MAX_GAP = 6.0
DAY_START_UTC = 10                       # a market day starts 10:00 UTC
TIERS = ((-1, 0.5, "none"), (0.5, 3, "slow"), (3, 24, "mid"), (24, 240, "busy"), (240, 1e18, "fast"))
LIQUID = ("mid", "busy", "fast")
VARIANTS = ("flat", "house", "pool", "pool_tier", "pool_liquid", "pool_busy")
POST_HOC = ("pool_busy",)       # added after the held-out days were scored: described, never the candidate

PREREG = """Pre-registered Dec 14, 2026, before the held-out days were scored. Revised once after the dev days (and
still before the held-out days): the gap-aware factor became (1 - lost/24) / (1 - share of the lost hours), so a day
with no lost hour is exactly the flat rate (the first form, sales over profile-weighted hours, moved full days whose
first diff reached into the day before: Dec 3's 3-hour first gap); and a fifth variant, pool_liquid (the pooled
profile applied only to goods whose own flat rate is 3 a day or more), was added because on the dev days the full
correction raised the slow goods' error by 0.011, against H3.
The candidate is, among the variants passing H3-H5 on the dev days (leave one dev day out), the one with the lowest
mean absolute house-total error on the losing masks (real + night + day), rounded to 0.001; ties go to the simpler
(pool, house, pool_liquid, pool_tier). If none passes H3-H5 on dev, the lowest of all.
On the held-out days (Dec 4, 5, 11; profile from the dev days only), over the masks that lose sales, it is better
than flat when all of these hold:
  H1  house totals, real patterns: mean |error| at most half of flat's.
  H2  house totals, night and day blocks pooled: mean |error| at most half of flat's.
  H3  no added noise: in every liquidity tier (slow, mid, busy, fast) the goods' mean absolute error is no more
      than flat's + 0.005, and in busy and fast it is lower than flat's.
  H4  no new bias: in every tier |mean error| no more than flat's + 0.005.
  H5  masks that lose no sales are unchanged (max |difference| under 0.001 in rate log).
"""


def tier_of(rate: np.ndarray) -> np.ndarray:
    out = np.full(len(rate), "none", dtype=object)
    for lo, hi, lab in TIERS:
        out[(rate >= lo) & (rate < hi)] = lab
    return out


class Day:
    """One house-day: per snapshot its UTC hour, gap and the goods' sales; the full day's truth."""

    def __init__(self, hd: "cg.HouseDay"):
        self.hour = hd.hour
        self.gap = hd.gap
        self.items = hd.items
        self.sold = np.nan_to_num(hd.m["sold_lo"], nan=0.0)          # unknown (-1 rows) are NaN in the matrix
        full = hd.daily(np.ones(len(hd.ts), bool))
        self.ok = (full["obs"].to_numpy() >= cg.OBS_MIN) & (full["min_med"].to_numpy() > 0)
        self.truth = self.rate(np.ones(len(hd.ts), bool), None)[0]
        self.tier = tier_of(self.truth)

    def runs(self, keep: np.ndarray):
        """Measured rows of the kept snapshots: (the market day's UTC hour labels it covers, hours, item sales, hour
        labels in all) per kept snapshot. Label k: the hour ending at the snapshot of UTC hour k."""
        prev = -1
        for k in np.flatnonzero(keep):
            run = list(range(prev + 1, k + 1))
            prev = k
            g = self.gap[run]
            if (g <= 0).any() or g.sum() > MAX_GAP + 1e-9:
                continue
            labels, n_all = [], 0
            for j in run:
                n = max(1, int(round(self.gap[j])))
                n_all += n
                a = (self.hour[j] - DAY_START_UTC) % 24          # hours since the market day began
                # the hours a diff reaches back into the day before (the day's first snapshot after a gap) are not
                # this day's: they would count an hour of the day twice
                labels += [(self.hour[j] - i) % 24 for i in range(n) if a - i >= 0]
            yield labels, float(g.sum()), self.sold[:, run].sum(1), n_all

    def rate(self, keep: np.ndarray, share, min_rate: float = 0.0) -> tuple[np.ndarray, float, float]:
        """(rate a day per good, measured hours, the factor applied). share: None (flat), a 24-vector, or a dict
        tier -> 24-vector (the tier read from the flat rate first). The gap-aware rate is the flat one times
        (1 - lost/24) / (1 - share of the lost hours): the hours of the market day no measured row covers are worth
        their profile share instead of 1/24 each. No hour lost: exactly the flat rate. min_rate: goods whose flat
        rate is under it keep the flat rate."""
        sold = np.zeros(len(self.items))
        hours = 0.0
        covered: set[int] = set()
        for labels, h, s, _ in self.runs(keep):
            sold += s
            hours += h
            covered |= set(labels)
        if hours <= 0:
            return np.full(len(self.items), np.nan), 0.0, float("nan")
        flat = sold / hours * 24
        lost = [u for u in range(24) if u not in covered]
        if share is None or not lost:
            return flat, hours, 1.0

        def factor(vec):
            sl = float(np.sum(vec[lost]))
            return (1 - len(lost) / 24) / max(1 - sl, 0.05)

        if isinstance(share, dict):
            t = tier_of(flat)
            fac = np.ones(len(self.items))
            for lab_t, vec in share.items():
                fac[t == lab_t] = factor(vec)
            f_one = float("nan")
        else:
            f_one = factor(share)
            fac = np.full(len(self.items), f_one)
        fac = np.where(flat >= min_rate, fac, 1.0)
        return flat * fac, hours, f_one

    def hour_sales(self) -> tuple[np.ndarray, dict]:
        """The full day's sales by UTC hour label (a diff over g hours spread evenly), all goods and by tier."""
        tot = np.zeros(24)
        by = {lab: np.zeros(24) for _, _, lab in TIERS}
        for labels, _, s, n_all in self.runs(np.ones(len(self.gap), bool)):
            w = 1.0 / n_all
            for lab in labels:
                tot[lab] += w * s[self.ok].sum()
                for t in by:
                    by[t][lab] += w * s[self.ok & (self.tier == t)].sum()
        return tot, by


def norm(v: np.ndarray) -> np.ndarray:
    v = np.maximum(np.asarray(v, float), 0)
    if v.sum() <= 0:
        return np.full(24, 1 / 24)
    # a share never under a fifth of flat: an hour with no sales in the training days still counts a little
    v = v / v.sum()
    v = np.maximum(v, 0.2 / 24)
    return v / v.sum()


def profiles(days: dict, train: list[tuple[int, str]]) -> dict:
    """The variants' profiles from the training house-days."""
    out = {"flat": {}, "house": {}, "pool": None, "pool_tier": None}
    pool = np.zeros(24)
    pool_t = {lab: np.zeros(24) for _, _, lab in TIERS}
    per_house: dict[int, np.ndarray] = {}
    for key in train:
        tot, by = days[key]["hs"]
        # each day weighs the same: its own shares
        pool += tot / max(tot.sum(), 1)
        per_house[key[0]] = per_house.get(key[0], np.zeros(24)) + tot / max(tot.sum(), 1)
        for t in pool_t:
            pool_t[t] += by[t] / max(by[t].sum(), 1)
    out["pool"] = norm(pool)
    tier_vec = {t: norm(v) for t, v in pool_t.items()}
    # the tier of a good with no sales reads as none: the pooled profile serves it (it changes nothing at zero)
    tier_vec["none"] = out["pool"]
    out["pool_tier"] = tier_vec
    out["house"] = {h: norm(v) for h, v in per_house.items()}
    return out


def score(days: dict, test: list[tuple[int, str]], prof: dict, M: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Per good errors (tier, variant, mask) and house totals, on the test house-days."""
    rows, tots = [], []
    for key in test:
        d: Day = days[key]["day"]
        ok = d.ok
        for name, (kind, hrs) in M.items():
            if kind == "single":
                continue
            keep = ~np.isin(d.hour, hrs)
            if keep.all():
                continue
            flat, hours, _ = d.rate(keep, None)
            loses = _loses_hours(d, keep)
            ests = {"flat": flat, "house": d.rate(keep, prof["house"].get(key[0], prof["pool"]))[0],
                    "pool": d.rate(keep, prof["pool"])[0], "pool_tier": d.rate(keep, prof["pool_tier"])[0],
                    "pool_liquid": d.rate(keep, prof["pool"], min_rate=3.0)[0],
                    "pool_busy": d.rate(keep, prof["pool"], min_rate=24.0)[0]}
            f = d.truth[ok]
            for v, est in ests.items():
                k = np.nan_to_num(est[ok], nan=0.0)
                e = np.log((1 + k) / (1 + f))
                rows.append(pd.DataFrame({"house": key[0], "day": key[1], "mask": name, "kind": kind, "loses": loses,
                                          "variant": v, "tier": d.tier[ok], "err": e}))
                tot = {"house": key[0], "day": key[1], "mask": name, "kind": kind, "loses": loses, "variant": v,
                       "hours": hours, "total_err": float(np.log(k.sum() / f.sum()))}
                for t in ("slow", "mid", "busy", "fast"):        # each tier's own total: the bias without log(1+x)
                    m = d.tier[ok] == t
                    tot[f"sum_{t}"] = float(np.log(k[m].sum() / f[m].sum())) if f[m].sum() > 0 and k[m].sum() > 0 else np.nan
                tots.append(tot)
    return pd.concat(rows, ignore_index=True), pd.DataFrame(tots)


def _covered(d: Day, keep: np.ndarray) -> set[int]:
    out: set[int] = set()
    for labels, _, _, _ in d.runs(keep):
        out |= set(labels)
    return out


def _loses_hours(d: Day, keep: np.ndarray) -> bool:
    """Some hour the full day measured is not measured: a run over 6 hours, or the day's last snapshots missing (no
    later snapshot of the day diffs across them)."""
    return bool(_covered(d, np.ones(len(d.gap), bool)) - _covered(d, keep))


def summ(e: pd.Series) -> dict:
    e = e.dropna()
    if not len(e):
        return {"n": 0}
    return {"n": int(len(e)), "mean_abs": round(float(e.abs().mean()), 4), "mean": round(float(e.mean()), 4),
            "p90_abs": round(float(e.abs().quantile(0.9)), 4)}


def tables(rows: pd.DataFrame, tots: pd.DataFrame) -> dict:
    los = rows[rows["loses"]]
    tl = tots[tots["loses"]]
    out = {"house_total": {}, "tiers": {}, "tiers_real": {}, "unchanged_max_diff": None, "by_mask_total": {}}
    for v in VARIANTS:
        g = tl[tl["variant"] == v]
        out["house_total"][v] = {
            "real": summ(g[g["kind"] == "real"]["total_err"]),
            "night": summ(g[g["kind"] == "night"]["total_err"]),
            "day": summ(g[g["kind"] == "day"]["total_err"]),
            "night_day": summ(g[g["kind"].isin(["night", "day"])]["total_err"]),
            "split": summ(g[g["kind"] == "split"]["total_err"]),
            "all": summ(g[g["kind"].isin(["real", "night", "day"])]["total_err"]),
        }
        r = los[(los["variant"] == v) & los["kind"].isin(["real", "night", "day"])]
        out["tiers"][v] = {t: summ(r[r["tier"] == t]["err"]) for _, _, t in TIERS}
        rr = los[(los["variant"] == v) & (los["kind"] == "real")]
        out["tiers_real"][v] = {t: summ(rr[rr["tier"] == t]["err"]) for _, _, t in TIERS}
        out["by_mask_total"][v] = tl[tl["variant"] == v].groupby("mask")["total_err"].mean().round(4).to_dict()
        g3 = g[g["kind"].isin(["real", "night", "day"])]
        out.setdefault("tier_totals", {})[v] = {t: summ(g3[f"sum_{t}"]) for t in ("slow", "mid", "busy", "fast")}
    nl = rows[~rows["loses"]]
    base = nl[nl["variant"] == "flat"]["err"].to_numpy()
    out["unchanged_max_diff"] = round(max([float(np.abs(nl[nl["variant"] == v]["err"].to_numpy() - base).max())
                                           for v in VARIANTS[1:]] + [0.0]), 6) if len(base) else 0.0
    return out


def judge(t: dict, cand: str) -> dict:
    ht, tr = t["house_total"], t["tiers"]
    h1 = ht[cand]["real"]["mean_abs"] <= 0.5 * ht["flat"]["real"]["mean_abs"]
    h2 = ht[cand]["night_day"]["mean_abs"] <= 0.5 * ht["flat"]["night_day"]["mean_abs"]
    h3 = all(tr[cand][x]["mean_abs"] <= tr["flat"][x]["mean_abs"] + 0.005 for x in ("slow", "mid", "busy", "fast")) and \
        all(tr[cand][x]["mean_abs"] < tr["flat"][x]["mean_abs"] for x in ("busy", "fast"))
    h4 = all(abs(tr[cand][x]["mean"]) <= abs(tr["flat"][x]["mean"]) + 0.005 for x in ("slow", "mid", "busy", "fast"))
    h5 = t["unchanged_max_diff"] < 0.001
    return {"candidate": cand, "H1": h1, "H2": h2, "H3": h3, "H4": h4, "H5": h5, "pass": all((h1, h2, h3, h4, h5))}


def mechanism(days: dict, M: dict) -> dict:
    """The identity: house-total error = log(share of sales in measured hours) - log(share of hours measured)."""
    worst = 0.0
    night = []
    for (h, day), v in days.items():
        d: Day = v["day"]
        tot, _ = v["hs"]
        night.append(float(tot[[(u - cg.PHX) % 24 for u in range(22, 33)]].sum() / tot.sum()))   # 22:00-08:59 PHX
        full_runs = list(d.runs(np.ones(len(d.gap), bool)))
        H = sum(r[1] for r in full_runs)
        S = sum(r[2][d.ok].sum() for r in full_runs)
        for name, (kind, hrs) in M.items():
            if kind not in ("real", "night", "day"):
                continue
            keep = ~np.isin(d.hour, hrs)
            rs = list(d.runs(keep))
            if not rs:
                continue
            Hk = sum(r[1] for r in rs)
            Sk = sum(r[2][d.ok].sum() for r in rs)
            obs = np.log((Sk / Hk) / (S / H))
            pred = np.log(Sk / S) - np.log(Hk / H)
            worst = max(worst, abs(obs - pred))
    return {"identity_max_abs_diff": worst, "night_share_of_sales_11h": summ(pd.Series(night)),
            "night_share_of_hours_11h": round(11 / 24, 4)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--archives", required=True)
    ap.add_argument("--houses", default=",".join(map(str, cg.HOUSES)))
    ap.add_argument("--json")
    ap.add_argument("--stage", choices=("dev", "held", "both"), default="both")
    args = ap.parse_args()
    houses = [int(h) for h in args.houses.split(",")]
    M = cg.masks()
    arch = Path(args.archives)
    days: dict = {}
    for h in houses:
        for day in DEV_DAYS + HELD_DAYS:
            p = arch / f"h{h}_{day}.csv.gz"
            if p.exists():
                d = Day(cg.HouseDay(p))
                days[(h, day)] = {"day": d, "hs": d.hour_sales()}
                print(f"  {h} {day}", file=sys.stderr)
    res: dict = {"prereg": PREREG, "mechanism": mechanism(days, M)}
    prof_dev = profiles(days, [k for k in days if k[1] in DEV_DAYS])
    res["profile_pool_dev_phx"] = {int((u + cg.PHX) % 24): round(float(prof_dev["pool"][u] * 24), 3) for u in range(24)}

    # dev: leave one dev day out
    dev_rows, dev_tots = [], []
    for day in DEV_DAYS:
        prof = profiles(days, [k for k in days if k[1] in DEV_DAYS and k[1] != day])
        r, t = score(days, [k for k in days if k[1] == day], prof, M)
        dev_rows.append(r)
        dev_tots.append(t)
    dev = tables(pd.concat(dev_rows), pd.concat(dev_tots))
    res["dev"] = dev
    order = ["pool", "house", "pool_liquid", "pool_tier"]          # simplest first
    passing = [v for v in order if all(judge(dev, v)[x] for x in ("H3", "H4", "H5"))] or order
    cand = min(passing, key=lambda v: (round(dev["house_total"][v]["all"]["mean_abs"], 3), order.index(v)))
    res["dev_candidate"] = cand
    res["dev_judge"] = judge(dev, cand)
    if args.stage in ("held", "both"):
        r, t = score(days, [k for k in days if k[1] in HELD_DAYS], prof_dev, M)
        held = tables(r, t)
        res["held"] = held
        res["held_judge"] = judge(held, cand)
        res["held_judge_all"] = {v: judge(held, v) for v in order + list(POST_HOC)}
    txt = json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    if args.json:
        Path(args.json).write_text(txt)
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
