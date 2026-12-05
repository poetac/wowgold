"""Fit the sell-out spike model of the hourly lowest listing (config/spike_model.yaml), for the wager cards' hourly
clock (settings `wagers.sim_clock: hourly`, wagers.simulate_hourly, docs/MODEL.md "The hourly clock").

What it measures, per liquidity bucket (sales a day over the previous 24 snapshots: thin < 3, mid 3-30, liquid >= 30),
on the hourly archives of the DEVELOPMENT houses only (111 113 116 117 120; 114 and 124 are the holdout):

* the usual lowest listing u_t: the median of the item's lowest listing over the previous 24 snapshots (at least 12
  seen; causal: hour t is never part of its own usual), and the excess z_t = log(min_t / u_t);
* a spike onset: z_t >= log 1.5 AND min_t >= 1.5 x min_{t-1} AND z_{t-1} < log 1.5 (a stack sold out or was bought
  and the lowest listing jumped); `p_hour` = onsets / hours not already in a spike;
* its size: the distribution of z_t at onset (log), as quantiles (the simulator samples it by inverse CDF);
* its fade: the median share of the onset's excess left k hours later (k = 1..12, spikes still seen), and the
  half-life of an exponential fitted to k = 1..8 (log-share on k, least squares through the origin);
* dips, the same downward: z_t <= -log 1.5 AND min_t <= min_{t-1} / 1.5 AND z_{t-1} > -log 1.5 (a cheap listing);
* the hourly persistence of the ordinary deviation (lag-1 autocorrelation of z among hours with |z| < log 1.5) and
  its spread (`noise_sd_hour`, robust sd / 0.777: a unit-variance t(4)'s ratio; used when wagers.hourly_noise: fitted);
* the chance an hour has a sale (sold_lo >= 1) by how far the lowest listing stands over its usual (z < log 1.1,
  log 1.1..log 1.5, >= log 1.5): the live odds check's "touched" needs units sold in the hour.

    python -I research/forecast/fit_spikes.py --archives /tmp/arch --houses 111 113 116 117 120 \
        --out config/spike_model.yaml [--until 2026-11-29T10:00Z]

Derived numbers only; the archives are read from a directory outside the repository.
"""

from __future__ import annotations

import argparse
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

HOLDOUT = {114, 124}
UP = math.log(1.5)
MILD = math.log(1.1)
BUCKETS = (("thin", 0.0, 3.0), ("mid", 3.0, 30.0), ("liquid", 30.0, math.inf))
QS = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99, 1.0)
FADE_K = 12


def load(archives: str, house: int, until: pd.Timestamp | None) -> tuple[np.ndarray, np.ndarray, pd.DatetimeIndex]:
    files = sorted(Path(archives).glob(f"h{house}_*.csv.gz"))
    if not files:
        raise SystemExit(f"no archive files for house {house} in {archives}")
    df = pd.concat([pd.read_csv(f, usecols=["ts", "item", "min", "sold_lo"]) for f in files], ignore_index=True)
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    if until is not None:
        df = df[df["ts"] < until]
    df = df[df["min"] > 0]
    mins = df.pivot_table(index="ts", columns="item", values="min", aggfunc="last").sort_index()
    sold = df.pivot_table(index="ts", columns="item", values="sold_lo", aggfunc="last").reindex(
        index=mins.index, columns=mins.columns)
    return mins.to_numpy(float), sold.to_numpy(float), mins.index


def house_stats(M: np.ndarray, S: np.ndarray) -> dict:
    """Per-bucket raw counts and samples for one house (pooled later)."""
    T, N = M.shape
    L = np.log(M)
    usual = pd.DataFrame(L).rolling(24, min_periods=12).median().shift(1).to_numpy()
    z = L - usual
    sales24 = pd.DataFrame(np.nan_to_num(S, nan=0.0)).rolling(24, min_periods=12).sum().shift(1).to_numpy()
    seen24 = pd.DataFrame(np.isfinite(M).astype(float)).rolling(24, min_periods=12).sum().shift(1).to_numpy()
    per_day = sales24 / np.maximum(seen24, 1) * 24
    jump = np.full_like(L, np.nan)
    jump[1:] = L[1:] - L[:-1]
    zprev = np.full_like(z, np.nan)
    zprev[1:] = z[:-1]
    ok = np.isfinite(z) & np.isfinite(zprev) & np.isfinite(jump)
    out = {}
    for name, lo, hi in BUCKETS:
        b = ok & (per_day >= lo) & (per_day < hi)
        up_elig = b & (zprev < UP)
        up_on = up_elig & (z >= UP) & (jump >= UP)
        dn_elig = b & (zprev > -UP)
        dn_on = dn_elig & (z <= -UP) & (jump <= -UP)
        rec = {"hours": int(b.sum()), "up_elig": int(up_elig.sum()), "up_n": int(up_on.sum()),
               "dn_elig": int(dn_elig.sum()), "dn_n": int(dn_on.sum()),
               "up_size": z[up_on], "dn_size": -z[dn_on]}
        for tag, on in (("up", up_on), ("dn", dn_on)):
            tt, ii = np.nonzero(on)
            shares = np.full((len(tt), FADE_K), np.nan)
            for k in range(1, FADE_K + 1):
                t2 = tt + k
                inside = t2 < T
                v = np.full(len(tt), np.nan)
                v[inside] = z[t2[inside], ii[inside]] / z[tt[inside], ii[inside]]
                shares[:, k - 1] = v
            rec[f"{tag}_fade"] = shares
        calm = b & (np.abs(z) < UP) & (np.abs(zprev) < UP)
        rec["ac_x"], rec["ac_y"] = zprev[calm], z[calm]
        sale = np.nan_to_num(S, nan=0.0) >= 1
        for lab, m in (("low", z < MILD), ("mid", (z >= MILD) & (z < UP)), ("high", z >= UP)):
            mm = b & m & np.isfinite(S)
            rec[f"sale_{lab}"] = (int((sale & mm).sum()), int(mm.sum()))
        out[name] = rec
    return out


def half_life(shares: np.ndarray) -> tuple[float, list[float]]:
    med = [float(np.nanmedian(shares[:, k])) if np.isfinite(shares[:, k]).sum() >= 10 else float("nan")
           for k in range(shares.shape[1])]
    ks = np.arange(1, 9, dtype=float)
    r = np.array(med[:8])
    keep = np.isfinite(r) & (r > 0.01) & (r < 1.0)
    if keep.sum() < 2:
        return 6.0, med
    slope = float(np.sum(ks[keep] * np.log(r[keep])) / np.sum(ks[keep] ** 2))
    hl = -math.log(2) / slope if slope < 0 else 48.0
    return float(min(max(hl, 0.5), 48.0)), med


def fit(archives: str, houses: list[int], until: str | None = None) -> dict:
    bad = HOLDOUT & set(houses)
    if bad:
        raise SystemExit(f"holdout houses {sorted(bad)}: fit on development houses only")
    cut = pd.Timestamp(until) if until else None
    if cut is not None and cut.tzinfo is None:
        cut = cut.tz_localize("UTC")
    per = []
    first, last = None, None
    for h in houses:
        M, S, idx = load(archives, h, cut)
        first = idx.min() if first is None else min(first, idx.min())
        last = idx.max() if last is None else max(last, idx.max())
        per.append(house_stats(M, S))
    buckets = {}
    for name, lo, hi in BUCKETS:
        rs = [p[name] for p in per]
        def cat(k, rs=rs):
            return np.concatenate([r[k] for r in rs])

        b = {"sales_per_day": [lo, None if math.isinf(hi) else hi], "hours": int(sum(r["hours"] for r in rs))}
        for tag in ("up", "dn"):
            n, e = sum(r[f"{tag}_n"] for r in rs), sum(r[f"{tag}_elig"] for r in rs)
            size = cat(f"{tag}_size")
            hl, med = half_life(np.concatenate([r[f"{tag}_fade"] for r in rs]))
            b["spike" if tag == "up" else "dip"] = {
                "p_hour": round(n / max(e, 1), 5), "onsets": int(n),
                "size_q": [round(float(np.quantile(size, q)), 4) for q in QS] if len(size) >= 20 else None,
                "half_life_h": round(hl, 2),
                "left_after_k_hours": [None if not np.isfinite(x) else round(x, 3) for x in med]}
        x, y = cat("ac_x"), cat("ac_y")
        rho = float(np.corrcoef(x, y)[0, 1]) if len(x) > 100 else 0.5
        b["noise_rho_hour"] = round(min(max(rho, 0.0), 0.95), 3)
        # the ordinary hourly wobble's spread (calm hours): robust sd / 0.777, the robust-to-plain sd ratio of a
        # unit-variance Student t with 4 degrees of freedom (the simulation's tails); wagers.hourly_noise: fitted
        rsd = 1.4826 * float(np.median(np.abs(y - np.median(y)))) if len(y) > 100 else float("nan")
        b["noise_sd_hour"] = round(max(rsd / 0.777, 0.005), 4) if np.isfinite(rsd) else None
        b["p_sale_hour"] = {}
        for lab in ("low", "mid", "high"):
            k = sum(r[f"sale_{lab}"][0] for r in rs)
            n = sum(r[f"sale_{lab}"][1] for r in rs)
            b["p_sale_hour"][lab] = round((k + 1) / (n + 2), 4)
        buckets[name] = b
    return {"fitted": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "houses": sorted(int(h) for h in houses),
            "data_from": first.strftime("%Y-%m-%dT%H:%MZ"), "data_to": last.strftime("%Y-%m-%dT%H:%MZ"),
            "q_levels": list(QS), "spike_ratio": 1.5, "sale_bands": [round(MILD, 4), round(UP, 4)],
            "buckets": buckets}


def to_yaml(res: dict) -> str:
    import yaml

    head = ("# Sell-out spike model of the hourly lowest listing: read by wowgold.wagers when settings "
            "wagers.sim_clock is hourly\n"
            "# (docs/MODEL.md \"The hourly clock\"). Produced by research/forecast/fit_spikes.py on the development "
            "houses only.\n# Do not edit by hand: refit. Sizes are log excess over the usual lowest listing (median of "
            "the previous 24 h).\n")
    return head + yaml.safe_dump(res, sort_keys=False, default_flow_style=None, width=140)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--archives", required=True)
    ap.add_argument("--houses", type=int, nargs="+", default=[111, 113, 116, 117, 120])
    ap.add_argument("--until", default=None, help="only snapshots before this time (a causal fit for a time split)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    res = fit(a.archives, a.houses, a.until)
    Path(a.out).write_text(to_yaml(res), encoding="utf-8")
    print(to_yaml(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
