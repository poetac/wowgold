#!/usr/bin/env python3
"""What the collection gaps (the Mac asleep) do to the daily rows, the forecast scores and the cards' valid-day rule
(study of Dec 14, 2026; write-up 2026-12-14-collection-gaps.md).

Collection runs only while the owner's computer is awake, so some market days miss hours: on house 114 Dec 8 had 11
snapshots, Dec 7 15, Dec 9 and Dec 13 17. The question: how far off are a gappy day's daily values (min_med and the
others) from what the full day would have given, is the error a bias (the hours missed are the quiet overnight hours
of Phoenix: are the lows different then?), what does it do to the forecast scores, and is the cards' valid-day rule
(hours_min 18, item_obs_min 12; the factory's 12 / 8) well set.

Method: knock-outs on complete days
  reference days  market days on which every one of the seven Normal houses has 23 or 24 snapshots in the release
                  archives (`h<house>_<day>.csv.gz`, every item): Nov 28, Nov 29, Dec 3, Dec 4, Dec 5, Dec 11
                  (42 house-days). The full day is the truth.
  masks           UTC hours whose snapshots are dropped:
                    real     the 13 gap patterns the record shows on house 114, market days Nov 30 to Dec 13 (each
                             day's missing UTC hours, as seen in the archives and, for Dec 13, the data branch)
                    night    a block of L hours (1..14) from 22:00 Phoenix (05:00 UTC): the Mac asleep overnight
                    day      the same L hours from 12:00 Phoenix (19:00 UTC): the control for "which hours"
                    single   each UTC hour alone (which hours matter most)
  recompute       the daily values exactly as store.daily_from_archive computes them (checked against it on the
                  full days: identical), from item x snapshot matrices. Sales across a dropped run: the kept
                  snapshot after it diffs against the last kept one; within 6 hours it gets the run's sales (the
                  sum of the hourly counts: an upper bound, a diff over a longer gap misses what was listed and
                  sold inside it), beyond 6 hours they are unknown (gap_h -1), as the collector does.
  error           log(knocked / full) per item for the prices; log((1 + knocked) / (1 + full)) for the quantities and
                  the sales rate (sales over hours_covered x 24, analytics.market_view's figure). Items: those listed
                  in 12 or more of the full day's snapshots with a price (what a card or a forecast reads).
  classes         price tier by the full day's min_med (under 1s, 1s-1g, 1g-10g, 10g and up); depth by qty_avg
                  (thin under 5 units listed, mid 5-50, deep over 50).

The scale to compare with: the day-to-day change of min_med between consecutive full days (same item, house) and
the live +1d forecast's median absolute log error (learn/scores).

Cards: a window's value is the median of min_med over its valid days. Windows of 3 and 5 reference days of one house
with one (or two) of them gappy (a real mask): the window value with the gappy day kept, and with it dropped (what
hours_min does when the day fails it), each against the all-full window.

Forecast scores: the scorer's actual is the median mkt within 3 h of the target; with no snapshot within 3 h it
bridges (log interpolation between the snapshots on each side, up to 12 h), else the market day's mkt_avg. On house
114's reference days, gaps of L hours centred on a target: the error of each against the full day's actual.

The gap-aware adjustment tested: the day's median low read after taking out an hour-of-day profile of log(min) (per
house, depth class and Phoenix hour, learned leave-one-day-out on the other reference days), so the hours that are
there stand in for the ones that are not.

Prints derived tables only (and --json writes them); nothing raw.

Usage:  PYTHONPATH=src python research/studies/collection_gaps.py --archives /tmp/arch_v3 --data /tmp/ds_gaps
            [--json /tmp/gaps.json] [--houses 114,117]
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HOUSES = (111, 113, 114, 116, 117, 120, 124)
REF_DAYS = ("2026-11-28", "2026-11-29", "2026-12-03", "2026-12-04", "2026-12-05", "2026-12-11")
PHX = -7                                   # America/Phoenix, UTC-7 all year
# the real gaps of house 114: missing UTC hours per market day (archives; Dec 13 from the data branch's hourly rows)
REAL_MASKS = {
    "2026-11-30": [8, 9], "2026-12-01": [10, 11, 12, 13, 15, 16], "2026-12-02": [6, 8, 9], "2026-12-03": [12],
    "2026-12-05": [14], "2026-12-06": [0, 6, 8], "2026-12-07": [1, 2, 5, 6, 8, 9, 10, 11, 19],
    "2026-12-08": [2, 3, 4, 6, 7, 8, 9, 10, 11, 12, 13, 15, 22], "2026-12-09": [5, 6, 7, 8, 10, 11, 12],
    "2026-12-10": [10, 11, 12], "2026-12-11": [12], "2026-12-12": [5, 6, 8, 9], "2026-12-13": [10, 11, 12, 13, 14, 15],
}
PRICE_COLS = ("min_med", "min_low", "mkt_avg", "mkt_last", "p50_avg")
QTY_COLS = ("qty_avg", "d25_avg", "sale_rate")
ALL_COLS = PRICE_COLS + QTY_COLS
COLS = ("n", "qty", "min", "mkt", "p50", "d25", "sold_lo")
TIERS = ((0, 100, "<1s"), (100, 10_000, "1s-1g"), (10_000, 100_000, "1g-10g"), (100_000, 1e15, ">=10g"))
DEPTHS = ((0, 5, "thin"), (5, 50, "mid"), (50, 1e15, "deep"))
OBS_MIN = 12


def block(start_utc: int, n: int) -> list[int]:
    return [(start_utc + k) % 24 for k in range(n)]


def masks() -> dict[str, tuple[str, list[int]]]:
    out = {f"real {d[5:]}": ("real", h) for d, h in REAL_MASKS.items()}
    for n in range(1, 15):
        out[f"night {n:2d}h"] = ("night", block(5, n))
        out[f"day {n:2d}h"] = ("day", block(19, n))
    # the same night with one or two ticks in it (a run every 6 hours keeps every gap measured)
    out["split 10h"] = ("split", [h for h in block(5, 11) if h != 10])
    out["split 14h"] = ("split", [h for h in block(5, 16) if h not in (10, 15)])
    for h in range(24):
        out[f"single {h:02d}Z"] = ("single", [h])
    return out


# ------------------------------------------------------------------ one house-day as matrices
class HouseDay:
    def __init__(self, path: Path):
        a = pd.read_csv(path, compression="gzip", usecols=["ts", "item", *COLS, "gap_h"])
        a = a.drop_duplicates(["ts", "item"], keep="last")
        for c in (*COLS, "gap_h"):
            a[c] = pd.to_numeric(a[c], errors="coerce")
        snaps = a.drop_duplicates("ts")[["ts", "gap_h"]].sort_values("ts")
        self.ts = list(snaps["ts"])
        self.gap = snaps["gap_h"].to_numpy(float)
        self.hour = np.array([int(t[11:13]) for t in self.ts])
        self.items = np.array(sorted(a["item"].unique()))
        ii = np.searchsorted(self.items, a["item"].to_numpy())
        si = np.searchsorted(np.array(self.ts), a["ts"].to_numpy())
        shape = (len(self.items), len(self.ts))
        listed = a["qty"].fillna(0).to_numpy() > 0
        self.m = {}
        for c in ("n", "qty", "min", "mkt", "p50", "d25"):
            x = np.full(shape, np.nan)
            x[ii[listed], si[listed]] = a[c].to_numpy()[listed]
            self.m[c] = x
        s = np.full(shape, np.nan)
        known = a["sold_lo"].fillna(-1).to_numpy() >= 0
        s[ii[known], si[known]] = a["sold_lo"].to_numpy()[known]
        self.m["sold_lo"] = s

    def daily(self, keep: np.ndarray) -> pd.DataFrame:
        """The daily values from the kept snapshots (boolean over snapshots), as store.daily_from_archive."""
        m = {c: v[:, keep] for c, v in self.m.items()}
        listed = ~np.isnan(m["qty"])
        obs = listed.sum(1)
        with np.errstate(all="ignore"):
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                mk = m["mkt"]
                med_mkt = np.nanmedian(mk, 1)
                typ = mk <= 10 * med_mkt[:, None]
                mkt_t = np.where(typ, mk, np.nan)
                p50_t = np.where(typ, m["p50"], np.nan)
                last_idx = np.where(listed, np.arange(listed.shape[1])[None, :], -1).max(1)
                mkt_last = np.where(last_idx >= 0, mk[np.arange(len(mk)), np.maximum(last_idx, 0)], np.nan)
                out = {
                    "obs": obs,
                    "min_med": np.nanmedian(m["min"], 1), "min_low": np.nanmin(m["min"], 1),
                    "mkt_avg": np.nanmean(mkt_t, 1), "mkt_last": mkt_last, "p50_avg": np.nanmean(p50_t, 1),
                    "qty_avg": np.nanmean(m["qty"], 1), "d25_avg": np.nanmean(m["d25"], 1),
                }
        # sales and hours: each kept snapshot diffs against the last kept one before it
        gap = self.gap
        idx = np.flatnonzero(keep)
        hours, sold = 0.0, np.zeros(len(self.items))
        prev = -1
        for k in idx:
            run = range(prev + 1, k + 1)
            g = gap[list(run)]
            prev = k
            if (g <= 0).any() or g.sum() > 6.0 + 1e-9:
                continue
            hours += float(g.sum())
            sold += np.nansum(self.m["sold_lo"][:, list(run)], 1)
        out["hours"] = np.full(len(self.items), hours)
        out["sale_rate"] = sold / hours * 24 if hours > 0 else np.full(len(self.items), np.nan)
        out["coverage"] = np.full(len(self.items), min(int(keep.sum()), hours, 24.0))
        for c in ("min_low", "mkt_avg", "mkt_last", "p50_avg", "qty_avg", "min_med", "d25_avg"):
            out[c] = np.round(out[c])
        return pd.DataFrame(out, index=self.items)


def classes(full: pd.DataFrame) -> pd.DataFrame:
    t = pd.Series(pd.NA, index=full.index, dtype=object)
    for lo, hi, lab in TIERS:
        t[(full["min_med"] >= lo) & (full["min_med"] < hi)] = lab
    d = pd.Series(pd.NA, index=full.index, dtype=object)
    for lo, hi, lab in DEPTHS:
        d[(full["qty_avg"] >= lo) & (full["qty_avg"] < hi)] = lab
    return pd.DataFrame({"tier": t, "depth": d})


def errors(full: pd.DataFrame, knock: pd.DataFrame, items) -> pd.DataFrame:
    f, k = full.loc[items], knock.reindex(items)
    e = {}
    for c in PRICE_COLS:
        with np.errstate(all="ignore"):
            e[c] = np.where((f[c] > 0) & (k[c] > 0), np.log(k[c] / f[c]), np.nan)
    for c in QTY_COLS:
        with np.errstate(all="ignore"):
            e[c] = np.log((1 + k[c].fillna(0)) / (1 + f[c].fillna(0)))
    return pd.DataFrame(e, index=items)


def summarize(e: pd.Series) -> dict:
    e = e.dropna()
    if not len(e):
        return {"n": 0}
    a = e.abs()
    return {"n": int(len(e)), "mean_abs": round(float(a.mean()), 4), "med_abs": round(float(a.median()), 4), "p90_abs": round(float(a.quantile(0.9)), 4),
            "mean": round(float(e.mean()), 4), "median": round(float(e.median()), 4),
            "over5pct": round(float((a > 0.05).mean()), 3)}


# ------------------------------------------------------------------ the bridge (forecast scores)
def bridge_errors(hd: HouseDay, items_ok: np.ndarray, lengths=(2, 4, 6, 7, 9, 12)) -> list[dict]:
    """Gaps of L hours centred on a target snapshot: the scorer's actual (median mkt within 3 h, else the bridge,
    else the day's mkt_avg) against the full day's actual."""
    mk = hd.m["mkt"][items_ok]
    t = pd.to_datetime(pd.Series(hd.ts), format="%Y-%m-%dT%H:%MZ").to_numpy()
    hrs = (t - t[0]) / np.timedelta64(1, "h")
    n = len(hrs)
    rows = []
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        day_avg = np.nanmean(mk, 1)
        for L in lengths:
            errs = {"window": [], "bridge": [], "daily": []}
            for c in range(n):
                tc = hrs[c]
                full_w = np.abs(hrs - tc) <= 3.0
                truth = np.nanmedian(mk[:, full_w], 1)
                lo, hi = tc - L / 2, tc + L / 2
                kept = ~((hrs >= lo - 1e-9) & (hrs <= hi + 1e-9))
                if kept[: c].sum() == 0 or kept[c:].sum() == 0:
                    continue        # the gap must sit inside the day, with snapshots on both sides
                w = kept & (np.abs(hrs - tc) <= 3.0)
                ok = np.isfinite(truth) & (truth > 0)
                if w.any():
                    est = np.nanmedian(mk[:, w], 1)
                    kind = "window"
                else:
                    b = np.flatnonzero(kept & (hrs < tc) & (hrs >= tc - 12))
                    a = np.flatnonzero(kept & (hrs > tc) & (hrs <= tc + 12))
                    if not len(b) or not len(a):
                        continue
                    # each item's last priced snapshot before and first after (within 12 h)
                    pb = mk[:, b]
                    pa = mk[:, a]
                    jb = np.where(np.isfinite(pb), np.arange(len(b))[None, :], -1).max(1)
                    ja = np.where(np.isfinite(pa), np.arange(len(a))[None, :], len(a)).min(1)
                    has = (jb >= 0) & (ja < len(a))
                    vb = pb[np.arange(len(pb)), np.maximum(jb, 0)]
                    va = pa[np.arange(len(pa)), np.minimum(ja, len(a) - 1)]
                    tb = hrs[b][np.maximum(jb, 0)]
                    ta = hrs[a][np.minimum(ja, len(a) - 1)]
                    wgt = (tc - tb) / (ta - tb)
                    est = np.where(has, np.exp((1 - wgt) * np.log(vb) + wgt * np.log(va)), np.nan)
                    kind = "bridge"
                    errs["daily"].append(np.log(day_avg[ok] / truth[ok]))
                e = np.log(est[ok] / truth[ok])
                errs[kind].append(e)
            for kind, lst in errs.items():
                if lst:
                    x = pd.Series(np.concatenate(lst))
                    rows.append({"gap_h": L, "actual_from": kind, **summarize(x)})
    return rows


# ------------------------------------------------------------------ hour profile and the adjustment
def hour_dev(hd: HouseDay, items_ok: np.ndarray) -> np.ndarray:
    """log(min) of each snapshot minus the item's full-day log median: items x snapshots."""
    x = np.log(hd.m["min"][items_ok])
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return x - np.nanmedian(x, 1)[:, None]


def phx(h_utc: np.ndarray) -> np.ndarray:
    return (h_utc + PHX) % 24


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--archives", required=True)
    ap.add_argument("--data", required=True, help="a copy of the data branch (daily rows, learn/scores)")
    ap.add_argument("--houses", default=",".join(map(str, HOUSES)))
    ap.add_argument("--json")
    args = ap.parse_args()
    houses = [int(h) for h in args.houses.split(",")]
    arch = Path(args.archives)
    M = masks()
    res: dict = {"ref_days": list(REF_DAYS), "houses": houses}

    pooled: dict[str, list[pd.DataFrame]] = {"real": [], "night": [], "day": [], "split": []}
    by_mask: list[dict] = []
    singles: list[dict] = []
    fulls: dict[tuple[int, str], pd.DataFrame] = {}
    devs: dict[tuple[int, str], tuple[np.ndarray, np.ndarray, pd.Series]] = {}
    windows_in: dict[tuple[int, str, str], pd.Series] = {}      # (house, day, mask) -> knocked min_med (real)
    bridge_rows: list[dict] = []
    obs_rows: list[pd.DataFrame] = []
    check = None
    for h in houses:
        for day in REF_DAYS:
            p = arch / f"h{h}_{day}.csv.gz"
            if not p.exists():
                continue
            hd = HouseDay(p)
            allk = np.ones(len(hd.ts), bool)
            full = hd.daily(allk)
            if check is None:       # the recompute equals store.daily_from_archive on the full day
                from wowgold.store import daily_from_archive
                ref = daily_from_archive(p, day).set_index("item")
                cmn = full.index.intersection(ref.index)
                check = {c: float((full.loc[cmn, c].fillna(-9) != ref.loc[cmn, c].fillna(-9)).mean())
                         for c in ("obs", "min_med", "min_low", "mkt_avg", "mkt_last", "p50_avg", "qty_avg", "d25_avg")}
                check["hours"] = [float(full["hours"].iloc[0]), float(ref["hours_covered"].iloc[0])]
                res["recompute_mismatch_share"] = check
            fulls[(h, day)] = full
            ok = full.index[(full["obs"] >= OBS_MIN) & (full["min_med"] > 0)]
            cl = classes(full).loc[ok]
            okmask = np.isin(hd.items, ok)
            devs[(h, day)] = (hour_dev(hd, okmask), hd.hour, cl["depth"])
            for name, (kind, hrs) in M.items():
                keep = ~np.isin(hd.hour, hrs)
                if keep.all() and kind != "single":
                    continue
                kd = hd.daily(keep)
                e = errors(full, kd, ok)
                cov = float(kd["coverage"].iloc[0])
                if kind == "single":
                    singles.append({"utc": hrs[0], "house": h, "day": day,
                                    **{c: float(e[c].abs().mean()) for c in ALL_COLS},
                                    **{f"{c}_mean": float(e[c].mean()) for c in ("min_med", "mkt_avg", "min_low")}})
                    continue
                e = e.join(cl)
                e["mask"], e["house"], e["day"], e["coverage"] = name, h, day, cov
                e["dropped"] = int((~keep).sum())
                e["rate_full"] = full["sale_rate"].reindex(ok).to_numpy()
                e["obs_k"] = kd["obs"].reindex(ok).fillna(0).to_numpy()
                pooled[kind].append(e)
                by_mask.append({"mask": name, "kind": kind, "house": h, "day": day, "coverage": cov,
                                "hours": float(kd["hours"].iloc[0]), "kept": int(keep.sum()),
                                "fall_below_obs12": float((kd["obs"].reindex(ok).fillna(0) < OBS_MIN).mean()),
                                "sales_total": float(np.log(np.nansum(kd["sale_rate"].reindex(ok).fillna(0))
                                                            / np.nansum(full["sale_rate"].reindex(ok).fillna(0)))),
                                **{c: float(e[c].abs().median()) for c in ALL_COLS}})
                if kind == "real":
                    windows_in[(h, day, name)] = kd["min_med"]
            # the knocked obs against error, every item listed at all (the item_obs_min question)
            for name in ("real 12-07", "real 12-08", "real 12-09", "real 12-13", "night  9h", "night 12h"):
                kind, hrs = M[name]
                keep = ~np.isin(hd.hour, hrs)
                kd = hd.daily(keep)
                okall = full.index[(full["min_med"] > 0) & (kd["min_med"].reindex(full.index) > 0)]
                ee = np.log(kd.loc[okall, "min_med"] / full.loc[okall, "min_med"])
                obs_rows.append(pd.DataFrame({"obs_k": kd.loc[okall, "obs"].to_numpy(), "err": ee.to_numpy(),
                                              "obs_full": full.loc[okall, "obs"].to_numpy()}))
            if h == 114:
                okb = np.isin(hd.items, full.index[full["obs"] >= 20])
                for r in bridge_errors(hd, okb):
                    bridge_rows.append({**r, "day": day})
            print(f"  {h} {day}: {len(hd.ts)} snapshots, {len(ok)} items", file=sys.stderr)

    real = pd.concat(pooled["real"])
    night = pd.concat(pooled["night"])
    dayb = pd.concat(pooled["day"])

    # 1. the real patterns, every column
    res["real_by_column"] = {c: summarize(real[c]) for c in ALL_COLS}
    res["real_by_mask_min_med"] = {m: {**summarize(g["min_med"]), "coverage": float(g["coverage"].median()),
                                       "dropped": int(g["dropped"].median())}
                                   for m, g in real.groupby("mask")}
    # 2. by class (real masks)
    res["real_by_tier"] = {c: {t: summarize(g[c]) for t, g in real.groupby("tier")} for c in ("min_med", "mkt_avg", "min_low")}
    res["real_by_depth"] = {c: {t: summarize(g[c]) for t, g in real.groupby("depth")} for c in ("min_med", "mkt_avg", "min_low", "qty_avg", "sale_rate")}
    # 3. night against day blocks, by hours dropped
    bmk = pd.DataFrame(by_mask)
    res["sales_total_by_mask"] = bmk.groupby("mask")["sales_total"].median().round(4).to_dict()
    liq = pd.concat([real, night, dayb])
    liq = liq[liq["rate_full"] >= 24]
    res["sale_rate_liquid_by_mask"] = {m: summarize(g["sale_rate"]) for m, g in liq.groupby("mask")}
    sp_ = pd.concat(pooled["split"])
    res["split"] = {m: {c: summarize(g[c]) for c in ("min_med", "mkt_avg", "sale_rate")} for m, g in sp_.groupby("mask")}
    for m in ("night 10h", "night 14h"):
        g = night[night["mask"] == m]
        res["split"][m] = {c: summarize(g[c]) for c in ("min_med", "mkt_avg", "sale_rate")}
    res["split_coverage"] = bmk[bmk["kind"].isin(["split", "night"])].groupby("mask")[["coverage", "hours"]].median().to_dict("index")
    res["blocks"] = {}
    for kind, df in (("night", night), ("day", dayb)):
        res["blocks"][kind] = {int(n): {c: summarize(g[c]) for c in ("min_med", "mkt_avg", "min_low", "sale_rate")}
                               for n, g in df.groupby("dropped")}
    # 4. error by coverage (real + night + day blocks pooled)
    allm = pd.concat([real, night, dayb])
    bins = [0, 9, 12, 15, 18, 21, 25]
    allm["cov_bin"] = pd.cut(allm["coverage"], bins, right=False).astype(str)
    res["by_coverage"] = {b: {c: summarize(g[c]) for c in ("min_med", "mkt_avg", "sale_rate")}
                          for b, g in allm.groupby("cov_bin")}
    # 5. the items falling under 12 obs, by mask kind and coverage
    bm = pd.DataFrame(by_mask)
    res["fall_below_obs12_by_coverage"] = bm.assign(cb=pd.cut(bm["coverage"], bins, right=False).astype(str)) \
        .groupby("cb")["fall_below_obs12"].median().round(3).to_dict()
    # 6. error against the knocked obs (all items listed, real/night masks)
    ob = pd.concat(obs_rows)
    ob["ob"] = pd.cut(ob["obs_k"], [0, 4, 8, 12, 16, 25], right=False).astype(str)
    res["min_med_by_obs_k"] = {b: summarize(g["err"]) for b, g in ob.groupby("ob")}
    # 7. single hours
    sg = pd.DataFrame(singles)
    sg["phx"] = phx(sg["utc"])
    res["single_hour"] = sg.groupby("utc").agg(phx=("phx", "first"), min_med=("min_med", "mean"),
                                               min_med_mean=("min_med_mean", "mean"), mkt_avg=("mkt_avg", "mean"),
                                               min_low=("min_low", "mean"), sale_rate=("sale_rate", "mean")) \
        .round(5).reset_index().to_dict("records")

    # 8. the hour profile of the lows (do overnight lows differ?), Phoenix hour, by depth and tier
    prof_rows = []
    for (h, day), (dv, hr, depth) in devs.items():
        cl = classes(fulls[(h, day)]).loc[depth.index]
        for j in range(dv.shape[1]):
            col = dv[:, j]
            prof_rows.append(pd.DataFrame({"phx": phx(hr[j]), "dev": col, "depth": depth.to_numpy(),
                                           "tier": cl["tier"].to_numpy(), "house": h, "day": day}))
    pr = pd.concat(prof_rows).dropna(subset=["dev"])
    res["profile_all"] = pr.groupby("phx")["dev"].agg(["mean", "median"]).round(4).reset_index().to_dict("records")
    res["profile_depth"] = pr.groupby(["depth", "phx"])["dev"].mean().round(4).unstack(0).reset_index().to_dict("records")
    res["profile_tier"] = pr.groupby(["tier", "phx"])["dev"].mean().round(4).unstack(0).reset_index().to_dict("records")
    night_h = [22, 23, 0, 1, 2, 3, 4, 5, 6, 7, 8]
    pr["band"] = np.where(pr["phx"].isin(night_h), "night 22-08", "day 09-21")
    res["profile_band"] = {f"{d} {b}": round(float(g["dev"].mean()), 4)
                           for (d, b), g in pr.groupby(["depth", "band"])}
    res["profile_band_house"] = {f"{h} {b}": round(float(g["dev"].mean()), 4)
                                 for (h, b), g in pr.groupby(["house", "band"])}

    # 9. the gap-aware adjustment: hour profile learned leave-one-day-out (house x depth x Phoenix hour)
    adj_rows = []
    for (h, day), (dv, hr, depth) in devs.items():
        train = pr[(pr["house"] == h) & (pr["day"] != day)]
        prof = train.groupby(["depth", "phx"])["dev"].mean()
        P = np.zeros_like(dv)
        ph = phx(hr)
        dep = depth.to_numpy()
        for j in range(dv.shape[1]):
            P[:, j] = [prof.get((d, ph[j]), 0.0) if isinstance(d, str) else 0.0 for d in dep]
        x = dv          # log(min) - full median: the full-day truth is 0
        for name, (kind, hrs) in M.items():
            if kind not in ("real", "night"):
                continue
            keep = ~np.isin(hr, hrs)
            if keep.all():
                continue
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                raw = np.nanmedian(x[:, keep], 1)
                adj = np.nanmedian(x[:, keep] - P[:, keep], 1) + np.nanmedian(np.where(np.isnan(x), np.nan, P), 1)
            adj_rows.append(pd.DataFrame({"kind": kind, "mask": name, "raw": raw, "adj": adj, "depth": dep}))
    ad = pd.concat(adj_rows)
    res["adjustment"] = {k: {"raw": summarize(g["raw"]), "adj": summarize(g["adj"])} for k, g in ad.groupby("kind")}
    res["adjustment_depth"] = {f"{k} {d}": {"raw": summarize(g["raw"]), "adj": summarize(g["adj"])}
                               for (k, d), g in ad[ad["kind"] == "real"].groupby(["kind", "depth"])}

    # 10. cards: windows of 3 and 5 reference days with gappy days kept or dropped
    rng = np.random.default_rng(20261214)
    win_rows = []
    real_names = [m for m in M if M[m][0] == "real"]
    for h in houses:
        days = [d for d in REF_DAYS if (h, d) in fulls]
        for size, n_bad in ((3, 1), (5, 1), (5, 2), ("3c", 1)):
            combos = [tuple(d for d in ("2026-12-03", "2026-12-04", "2026-12-05") if d in days)] if size == "3c" \
                else list(itertools.combinations(days, size))
            for combo in combos:
                for _ in range(6):
                    if len(combo) < 3:
                        continue
                    bad = list(rng.choice(combo, n_bad, replace=False))
                    mk = [str(rng.choice(real_names)) for _ in bad]
                    F = pd.concat([fulls[(h, d)]["min_med"].rename(d) for d in combo], axis=1)
                    F = F[(pd.concat([fulls[(h, d)]["obs"].rename(d) for d in combo], axis=1) >= OBS_MIN).all(axis=1)]
                    F = F[(F > 0).all(axis=1)]
                    K = F.copy()
                    for d, m in zip(bad, mk):
                        K[d] = windows_in.get((h, d, m), fulls[(h, d)]["min_med"]).reindex(F.index)
                    truth = F.median(axis=1)
                    keep = K.median(axis=1)
                    drop = F.drop(columns=bad).median(axis=1)
                    with np.errstate(all="ignore"):
                        win_rows.append(pd.DataFrame({"size": size, "bad": n_bad,
                                                      "kept": np.log(keep / truth), "dropped": np.log(drop / truth)}))
    wr = pd.concat(win_rows)
    res["windows"] = {f"{s} days{' (Dec 3-5)' if s == '3c' else ''}, {b} gappy": {"kept": summarize(g["kept"]), "dropped": summarize(g["dropped"])}
                      for (s, b), g in wr.groupby(["size", "bad"])}

    # 11. the scale: day-to-day change of min_med between consecutive full days, and the live forecast's error
    scale = []
    for h in houses:
        for a, b in (("2026-11-28", "2026-11-29"), ("2026-12-03", "2026-12-04"), ("2026-12-04", "2026-12-05")):
            if (h, a) in fulls and (h, b) in fulls:
                fa, fb = fulls[(h, a)], fulls[(h, b)]
                ok = fa.index[(fa["obs"] >= OBS_MIN) & (fa["min_med"] > 0)].intersection(
                    fb.index[(fb["obs"] >= OBS_MIN) & (fb["min_med"] > 0)])
                cl = classes(fa).loc[ok]
                scale.append(pd.DataFrame({"chg": np.log(fb.loc[ok, "min_med"] / fa.loc[ok, "min_med"]),
                                           "mkt": np.log(fb.loc[ok, "mkt_avg"] / fa.loc[ok, "mkt_avg"]),
                                           "tier": cl["tier"], "depth": cl["depth"]}))
    sc = pd.concat(scale)
    res["day_to_day"] = {"min_med": summarize(sc["chg"]), "mkt_avg": summarize(sc["mkt"]),
                         "by_tier": {t: summarize(g["chg"]) for t, g in sc.groupby("tier")},
                         "by_depth": {t: summarize(g["chg"]) for t, g in sc.groupby("depth")}}
    sp = Path(args.data) / "learn" / "scores" / "2026-12.jsonl"
    if sp.exists():
        s = pd.read_json(sp, lines=True)
        res["live_scores"] = {lab: {"n": int(len(g)), "med_abs_log_err": round(float(g["log_err"].abs().median()), 4),
                                    "share_daily": round(float((g["actual_from"] == "daily").mean()), 3),
                                    "share_bridge": round(float((g["actual_from"] == "hourly_bridge").mean()), 4)}
                              for lab, g in s.groupby("label")}
    res["bridge"] = pd.DataFrame(bridge_rows).groupby(["gap_h", "actual_from"]).agg(
        n=("n", "sum"), med_abs=("med_abs", "median"), p90_abs=("p90_abs", "median"), mean=("mean", "median")) \
        .round(4).reset_index().to_dict("records") if bridge_rows else []

    # 12. what the rule drops on the record: coverage per market day, every house
    from wowgold.predictions import coverage
    from wowgold.store import Store
    st = Store(Path(args.data), Path(args.data) / ".cache")
    cov_tab = {}
    for h in houses:
        d = st.load_daily(h, months=2)
        d = d[d["day"] >= "2026-11-28"]
        cov_tab[h] = {k: float(v) for k, v in coverage(d).items()}
    res["coverage_record"] = cov_tab

    txt = json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    if args.json:
        Path(args.json).write_text(txt)
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
