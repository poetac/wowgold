#!/usr/bin/env python3
"""When to buy the raid kit and the enchanting materials, and when to list what he sells (study of Dec 14, 2026;
write-up 2026-12-14-buy-timing.md).

The question (owner, Dec 14, "more and deeper and better"): at which day of the week and hour of the day (Phoenix
time) is the floor of each good he buys lowest, and when should he list the herbs, leather and fish he sells? A
cycle only counts if it is learned on one part of the record and predicts another part better than a flat profile.

What it reads
  DATA            a copy of the data branch (never the branch itself): hourly/<house>/<YYYY-MM>/<day>.csv[.gz] for
                  the seven Normal houses, static/items.jsonl (names), backfill/auctionator (the weekday check)
  --archives DIR  optional: the release archives `h<house>_<market day>.csv.gz` (every item, every house, from market
                  day Nov 27); the houses 111, 113, 116, 120 and 124 keep hourly rows in the tree only from Dec 2, so
                  without them those houses start then. Rows of both sources are merged (one row per house, item and
                  snapshot hour).

The floor: `min`, the lowest unit buyout of the snapshot (what the first units cost; the hourly lows behind the
daily `min_med`). The check: `mkt`, the quantity-weighted mean of the cheapest 15% of units (what a bigger buy pays).
Both are read in logs, one value per house, good and UTC hour (two snapshots in one hour are averaged).

Detrending, so that drift does not pass for a cycle
  hour of day   the residual against the good's own centred 24-hour moving mean on its house (a 2x24 mean: 25
                hours, the two ends at half weight), kept only where 21 or more of the 25 hours are there. A centred
                window of exactly one period carries no cycle of its own and removes a straight-line drift exactly.
                Because the Mac sleeps at the same hours, missing hours would bias the mean: two rounds of
                backfitting (the hour profile is taken out before the mean is taken again) correct for it.
  day of week   a day's value is its mean deseasonalised log floor over the Phoenix calendar day (16 hours or more);
                the residual is against the centred 7-day mean of those day values (days d-3 .. d+3, 6 or more of
                the 7 there). Only days with three days on each side get one: Dec 1 to Dec 10.
  the 7-day     the task's own wording: hour profile also read against the centred 7-day (2x168 hours, 60% there)
  check         moving mean, as a check on the 24-hour reading.

The held-out tests (hour of day; written before the profiles were read)
  temporal   learn each good's 24-hour profile on Phoenix days Nov 28 - Dec 5 (all seven houses), test on Dec 6 - 14
  houses     learn on 4 houses, test on the other 3, all 35 splits, same days
  crossed    learn on 4 houses' first half, test on the other 3 houses' second half (35 splits; the strictest)
  Skill = 1 - SSE(residual - profile) / SSE(residual) on the test cells (flat profile = 0 skill). The decision: the
  hour H the training profile calls cheapest and H' it calls dearest; on the test, the mean residual at H minus at
  H' and at H minus the test's all-hour mean (what buying at H saves against a random hour). 90% ranges resample
  whole Phoenix days of the test (the seven houses of a day together), 1,000 draws. A group's profile is the mean of its goods' profiles.
  The bar: a cycle is "real" for a group when its skill is above zero on the temporal and the crossed test and the
  temporal test's H minus H' range is under zero.

Weekday: one week of residual days exists (Dec 1-7) and four more (Dec 8-10 with the reset and the raid unlock in
them), so its held-out test is learn Dec 1-6, test Dec 7-10 on the weekdays both share, and its reading is mostly a
warning. The Auctionator scans of house 114 (full scans of Nov 8-27, the midpoint of the day's lowest and highest
minimum, taken whenever he played) are read against the same centred 7-day mean as a check.

Selling: for herbs, leather and fish, the floor profile (a high floor is the hour to list), the share of the day's
counted sales in each Phoenix hour (sold_lo where gap_h is at most 1.5, from market day Dec 1: the new count) and the
share of new listings (new_qty, the competition arriving), each per measured hour.

Gold: the weekly kit of config/shopping.yaml's raid-week-1 list (two raid nights: 8 Major Mana Potion, 4 Greater
Mageblood Elixir, 4 Dark Rune, 4 Sage's Tea, 2 Lesser Mana Oil; the owner's own document) and the request's example
(10 / 6 / 10 of the first three), priced at house 114's median floor of the last 72 hours. Both are assumptions.

Prints derived tables only: profiles, counts, skills, ranges. Nothing raw is written.

Usage:  PYTHONPATH=src python research/studies/buy_timing.py /tmp/ds --archives /tmp/arch [--json out.json]
"""
from __future__ import annotations

import argparse
import glob
import itertools
import json
import os
from collections import defaultdict

import warnings

import numpy as np
import pandas as pd

warnings.simplefilter("ignore", RuntimeWarning)

HOUSES = [114, 111, 113, 116, 117, 120, 124]
PHX = -7                                    # America/Phoenix, no daylight saving
TRAIN_LAST = "2026-12-05"                   # temporal split, Phoenix days
WEEKS = [                                   # reset weeks (Tuesday 15:00 UTC = 8 am Phoenix)
    ("W0 Nov 28-Dec 1 (pre-reset)", "2026-11-28T00:00Z", "2026-12-01T15:00Z"),
    ("W1 Dec 1-8", "2026-12-01T15:00Z", "2026-12-08T15:00Z"),
    ("W2 Dec 8-14 (raid unlock Dec 9)", "2026-12-08T15:00Z", "2026-12-15T15:00Z"),
]
RAID_UNLOCK = "2026-12-09T23:00Z"           # config/calendar.yaml
DRAWS = 1000
NEED24 = 17 / 25                            # hours present in the 25-hour window (the backfit corrects the rest)
DAY_MIN_HOURS = 10                          # hours a Phoenix day needs for a day value (deseasonalised)
WEEK_NEED = 5                               # of the 7 days of the centred weekly mean
SEED = 20261214

GROUPS: dict[str, list[str]] = {
    "raid kit": ["Major Mana Potion", "Greater Mageblood Elixir", "Dark Rune", "Sage's Tea",
                 "Flask of Distilled Wisdom", "Greater Fire Protection Potion", "Elixir of the Sages",
                 "Lesser Mana Oil", "Brilliant Mana Oil", "Greater Cleric's Elixir", "Major Mender's Potion",
                 "Demonic Rune", "Nightfin Soup", "Runn Tum Tuber Surprise", "Monster Omelet"],
    "enchanting top": ["Large Brilliant Shard", "Illusion Dust", "Greater Eternal Essence", "Nexus Crystal",
                       "Lesser Eternal Essence", "Small Brilliant Shard"],
    "enchanting lower": ["Dream Dust", "Greater Nether Essence", "Lesser Nether Essence", "Large Radiant Shard",
                         "Small Radiant Shard", "Vision Dust", "Greater Mystic Essence", "Lesser Mystic Essence",
                         "Large Glowing Shard", "Small Glowing Shard", "Soul Dust", "Greater Astral Essence",
                         "Lesser Astral Essence", "Large Glimmering Shard", "Small Glimmering Shard", "Strange Dust",
                         "Greater Magic Essence", "Lesser Magic Essence"],
}
SELL_GROUPS = ("herb", "leather", "fish")
BUY_GROUPS = tuple(GROUPS)
KITS = {
    "shopping list (2 nights)": {"Major Mana Potion": 8, "Greater Mageblood Elixir": 4, "Dark Rune": 4,
                                 "Sage's Tea": 4, "Lesser Mana Oil": 2},
    "request example": {"Major Mana Potion": 10, "Greater Mageblood Elixir": 6, "Dark Rune": 10},
}


# ---------------------------------------------------------------------------------------------------------- loading
def sell_goods() -> dict[str, list[str]]:
    try:
        from wowgold.hold_sell import GOODS
        return {k: list(v) for k, v in GOODS.items()}
    except Exception:                       # the package is not on the path: the study's own copy of the list
        return {"herb": ["Sungrass", "Blindweed", "Purple Lotus", "Arthas' Tears", "Ghost Mushroom", "Gromsblood",
                         "Golden Sansam", "Dreamfoil", "Mountain Silversage", "Plaguebloom", "Icecap", "Black Lotus"],
                "leather": ["Thick Leather", "Rugged Leather", "Devilsaur Leather", "Heavy Scorpid Scale",
                            "Turtle Scale", "Worn Dragonscale", "Warbear Leather", "Rugged Hide", "Thick Hide"],
                "fish": ["Raw Spotted Yellowtail", "Oily Blackmouth", "Firefin Snapper", "Raw Rockscale Cod",
                         "Raw Greater Sagefish", "Raw Mithril Head Trout", "Stonescale Eel", "Raw Redgill",
                         "Raw Nightfin Snapper", "Raw Sunscale Salmon", "Raw Whitescale Salmon"]}


def resolve(data: str) -> tuple[dict[int, tuple[str, str]], list[str]]:
    """item id -> (group, name); the lowest id where two share a name (the prediction cards' rule)."""
    groups = dict(GROUPS)
    groups.update(sell_goods())
    want = {n: g for g, names in groups.items() for n in names}
    ids: dict[str, int] = {}
    with open(os.path.join(data, "static", "items.jsonl"), encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            n = d.get("name")
            if n in want and (n not in ids or int(d["id"]) < ids[n]):
                ids[n] = int(d["id"])
    missing = sorted(set(want) - set(ids))
    return {i: (want[n], n) for n, i in ids.items()}, missing


COLS = ["ts", "item", "min", "mkt", "d25", "qty", "sold_lo", "new_qty", "gap_h"]


def read_rows(data: str, archives: str | None, items: set[int]) -> pd.DataFrame:
    paths: list[tuple[int, str]] = []
    for h in HOUSES:
        paths += [(h, p) for p in sorted(glob.glob(os.path.join(data, "hourly", str(h), "*", "*.csv*")))]
        if archives:
            paths += [(h, p) for p in sorted(glob.glob(os.path.join(archives, f"h{h}_*.csv.gz")))]
    parts = []
    for h, p in paths:
        df = pd.read_csv(p, usecols=lambda c: c in COLS, encoding="utf-8")
        df = df[df["item"].isin(items)]
        if len(df):
            df["house"] = h
            parts.append(df)
    df = pd.concat(parts, ignore_index=True)
    df = df.drop_duplicates(["house", "item", "ts"], keep="last")
    df["t"] = pd.to_datetime(df["ts"], format="%Y-%m-%dT%H:%MZ", utc=True).dt.floor("h")
    df = df[(df["min"] > 0) & (df["qty"] > 0)]
    return df


# ---------------------------------------------------------------------------------------------------------- series
def centred_mean(v: np.ndarray, half: int, need: float) -> np.ndarray:
    """2 x (2*half) centred moving mean of v (NaN = missing): 2*half+1 points, the ends at half weight."""
    n = len(v)
    w = np.ones(2 * half + 1)
    w[0] = w[-1] = 0.5
    ok = ~np.isnan(v)
    x = np.where(ok, v, 0.0)
    num = np.convolve(x, w, mode="same")
    den = np.convolve(ok.astype(float), w, mode="same")
    cnt = np.convolve(ok.astype(float), np.ones(2 * half + 1), mode="same")
    out = np.where((cnt >= need * (2 * half + 1)) & (den > 0), num / np.maximum(den, 1e-9), np.nan)
    out[:half] = np.nan
    out[n - half:] = np.nan
    return out


def grid(df: pd.DataFrame, col: str) -> dict[tuple[int, int], pd.Series]:
    """(house, item) -> log price on a full hourly UTC grid."""
    t0, t1 = df["t"].min(), df["t"].max()
    idx = pd.date_range(t0, t1, freq="h")
    out = {}
    g = df.assign(lp=np.log(df[col].astype(float))).groupby(["house", "item", "t"])["lp"].mean()
    for (h, i), s in g.groupby(level=[0, 1]):
        out[(h, i)] = s.droplevel([0, 1]).reindex(idx)
    return out


def residuals(series: dict, half: int, need: float, rounds: int = 2) -> pd.DataFrame:
    """Residuals against the centred moving mean, backfitted for the hour profile (per item, pooled over houses)."""
    prof: dict[int, np.ndarray] = defaultdict(lambda: np.zeros(24))
    rows = None
    for _ in range(rounds + 1):
        parts = []
        for (h, i), s in series.items():
            v = s.to_numpy()
            hrs = ((s.index.hour + PHX) % 24).to_numpy()
            seas = prof[i][hrs]
            m = centred_mean(v - seas, half, need)
            r = v - m
            ok = ~np.isnan(r)
            if ok.any():
                parts.append(pd.DataFrame({"house": h, "item": i, "t": s.index[ok], "r": r[ok], "lp": v[ok]}))
        rows = pd.concat(parts, ignore_index=True)
        rows["hour"] = (rows["t"].dt.hour + PHX) % 24
        p = rows.groupby(["item", "hour"])["r"].mean().unstack().reindex(columns=range(24)).fillna(0.0)
        p = p.sub(p.mean(axis=1), axis=0)
        prof = defaultdict(lambda: np.zeros(24), {i: p.loc[i].to_numpy() for i in p.index})
    rows["day"] = (rows["t"] + pd.Timedelta(hours=PHX)).dt.strftime("%Y-%m-%d")
    rows["wd"] = pd.to_datetime(rows["day"]).dt.dayofweek
    return rows, prof


# ---------------------------------------------------------------------------------------------------------- profiles
def item_profile(rows: pd.DataFrame) -> pd.DataFrame:
    """item x hour mean residual, centred (mean over hours 0); each house weighs the same."""
    hp = rows.groupby(["item", "house", "hour"])["r"].mean().groupby(["item", "hour"]).mean().unstack()
    hp = hp.reindex(columns=range(24))
    return hp.sub(hp.mean(axis=1), axis=0)


def group_profile(prof: pd.DataFrame, ids: list[int]) -> pd.Series | None:
    ids = [i for i in ids if i in prof.index]
    if not ids:
        return None
    return prof.loc[ids].mean(axis=0)


def skill_and_decision(train: pd.DataFrame, test: pd.DataFrame, ids: list[int], rng, draws: int = DRAWS,
                       use_group: bool = True) -> dict:
    """Train the profile, score it on the test cells of the goods ids."""
    tr = train[train["item"].isin(ids)]
    te = test[test["item"].isin(ids)]
    if tr.empty or te.empty:
        return {}
    ip = item_profile(tr).fillna(0.0)
    gp = group_profile(ip, ids)
    if use_group:
        pred = gp.to_numpy()[te["hour"].to_numpy()]
    else:
        pmat = ip.reindex(te["item"].unique()).fillna(0.0)
        pred = np.array([pmat.at[i, h] if i in pmat.index else 0.0 for i, h in zip(te["item"], te["hour"])])
    r = te["r"].to_numpy()
    sse_flat = float(np.sum(r ** 2))
    sse = float(np.sum((r - pred) ** 2))
    best, worst = int(gp.idxmin()), int(gp.idxmax())
    # the decision, on the test: per (house, day) block, mean over goods at H, at H', and over all hours
    blk = te.groupby(["house", "day", "hour"])["r"].mean().unstack()
    blk = blk.reindex(columns=range(24))
    b = blk[best].to_numpy()
    w = blk[worst].to_numpy()
    a = blk.mean(axis=1).to_numpy()

    def stat(ix):
        bb, ww, aa = b[ix], w[ix], a[ix]
        return np.nanmean(bb) - np.nanmean(ww), np.nanmean(bb) - np.nanmean(aa)
    d_bw, d_ba = stat(np.arange(len(b)))
    sk, bw, ba = [], [], []
    # resample whole Phoenix days (the seven houses of a day together) for the ranges
    keys = te[["house", "day"]].drop_duplicates().to_numpy()
    err = pd.Series((r - pred) ** 2).groupby(te["day"].to_numpy()).sum()
    flat = pd.Series(r ** 2).groupby(te["day"].to_numpy()).sum().reindex(err.index)
    be, bf = err.to_numpy(), flat.to_numpy()
    bday = blk.index.get_level_values("day").to_numpy()
    days = np.unique(bday)
    rows_of = {d: np.flatnonzero(bday == d) for d in days}
    dpos = {d: k for k, d in enumerate(err.index)}
    for _ in range(draws):
        pick = days[rng.integers(0, len(days), len(days))]
        ix = np.concatenate([rows_of[d] for d in pick])
        x, y = stat(ix)
        bw.append(x)
        ba.append(y)
        jx = np.array([dpos[d] for d in pick if d in dpos])
        if len(jx):
            sk.append(1 - be[jx].sum() / bf[jx].sum())
    q = lambda v: [float(np.nanpercentile(v, 5)), float(np.nanpercentile(v, 95))]  # noqa: E731
    return {"skill": 1 - sse / sse_flat, "skill_90": q(sk), "best": best, "worst": worst,
            "train_amp": float(gp.max() - gp.min()), "test_best_minus_worst": float(d_bw),
            "test_best_minus_worst_90": q(bw), "test_best_minus_avg": float(d_ba),
            "test_best_minus_avg_90": q(ba), "cells": int(len(te)), "blocks": int(len(keys))}


def window3(p: np.ndarray) -> np.ndarray:
    """Mean of each 3-hour window starting at hour h (wrapping)."""
    return np.array([p[[h, (h + 1) % 24, (h + 2) % 24]].mean() for h in range(24)])


def good_test(train: pd.DataFrame, test: pd.DataFrame, item: int) -> dict | None:
    """One good: the cheapest and dearest 3-hour windows learned on train, read on test per (house, day) block."""
    tr = train[train["item"] == item]
    te = test[test["item"] == item]
    if tr["day"].nunique() < 4 or te["day"].nunique() < 3:
        return None
    p = tr.groupby(["house", "hour"])["r"].mean().groupby("hour").mean().reindex(range(24))
    p = (p - p.mean()).fillna(0.0).to_numpy()
    w3 = window3(p)
    lo, hi = int(w3.argmin()), int(w3.argmax())
    lo_h = [lo, (lo + 1) % 24, (lo + 2) % 24]
    hi_h = [hi, (hi + 1) % 24, (hi + 2) % 24]
    blk = te.groupby(["house", "day", "hour"])["r"].mean().unstack().reindex(columns=range(24))
    a_lo = blk[lo_h].mean(axis=1)
    a_hi = blk[hi_h].mean(axis=1)
    dm = blk.mean(axis=1)
    both = a_lo.notna() & a_hi.notna()
    if both.sum() < 5:
        return None
    return {"lo": lo, "hi": hi, "train_swing": float(w3[hi] - w3[lo]),
            "test_lo_minus_hi": float((a_lo - a_hi)[both].mean()),
            "test_lo_minus_day": float((a_lo - dm)[a_lo.notna()].mean()),
            "test_hi_minus_day": float((a_hi - dm)[a_hi.notna()].mean()), "blocks": int(both.sum())}


def sign_p(k: int, n: int) -> float:
    """One-sided binomial p of k or more successes out of n at one half."""
    from math import comb
    return sum(comb(n, j) for j in range(k, n + 1)) / 2 ** n if n else 1.0


def boot_days(x: pd.Series, rng, draws: int) -> list[float]:
    """90% range of the mean of x (indexed by house and day), resampling whole Phoenix days: the seven houses of
    one day move together (one event, one evening), so a day is the unit, not a house-day."""
    x = x.dropna()
    if x.empty:
        return [float("nan"), float("nan")]
    days = x.index.get_level_values(-1)
    per = x.groupby(days).agg(["sum", "count"])
    sm, ct = per["sum"].to_numpy(), per["count"].to_numpy()
    k = len(per)
    bs = []
    for _ in range(max(draws, 1)):
        ix = rng.integers(0, k, k)
        bs.append(sm[ix].sum() / ct[ix].sum())
    return [float(np.percentile(bs, 5)), float(np.percentile(bs, 95))]


def permutation_amp(rows: pd.DataFrame, ids: list[int], rng, draws: int = 200) -> tuple[float, float]:
    """The group profile's amplitude, and its 95th percentile when hours are shuffled within each house-day."""
    sub = rows[rows["item"].isin(ids)]
    gp = group_profile(item_profile(sub).fillna(0.0), ids)
    amp = float(gp.max() - gp.min())
    keys = sub.groupby(["house", "item", "day"]).ngroup().to_numpy()
    order = np.argsort(keys, kind="stable")
    hrs = sub["hour"].to_numpy()[order]
    ks = keys[order]
    bounds = np.flatnonzero(np.diff(ks)) + 1
    segs = np.split(np.arange(len(ks)), bounds)
    null = []
    base = sub.iloc[order].copy()
    for _ in range(draws):
        h2 = hrs.copy()
        for s in segs:
            h2[s] = rng.permutation(h2[s])
        base["hour"] = h2
        g = group_profile(item_profile(base).fillna(0.0), ids)
        null.append(float(g.max() - g.min()))
    return amp, float(np.percentile(null, 95))


def pct(x: float) -> str:
    return f"{(np.exp(x) - 1) * 100:+.1f}%"


def phx(h: int) -> str:
    return f"{(h % 12) or 12}{'am' if h < 12 else 'pm'}"


def money(c: float) -> str:
    c = int(round(c))
    s = "-" if c < 0 else ""
    c = abs(c)
    g, s_, cp = c // 10000, (c // 100) % 100, c % 100
    if g:
        return f"{s}{g}g {s_}s"
    if s_:
        return f"{s}{s_}s {cp}c"
    return f"{s}{cp}c"


# ---------------------------------------------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--archives")
    ap.add_argument("--json")
    ap.add_argument("--draws", type=int, default=DRAWS)
    a = ap.parse_args()
    rng = np.random.default_rng(SEED)
    out: dict = {}

    meta, missing = resolve(a.data)
    gids: dict[str, list[int]] = defaultdict(list)
    for i, (g, _) in meta.items():
        gids[g].append(i)
    name = {i: n for i, (_, n) in meta.items()}
    print(f"# goods resolved: {len(meta)}; not found by name: {', '.join(missing) or 'none'}")

    df = read_rows(a.data, a.archives, set(meta))
    print(f"# rows {len(df):,}; UTC hours {df['t'].min():%Y-%m-%d %H:00} to {df['t'].max():%Y-%m-%d %H:00}")

    # ---- coverage: snapshot hours per house and per Phoenix hour of day
    snap = df.groupby(["house", "t"]).size().reset_index()[["house", "t"]]
    snap["hour"] = (snap["t"].dt.hour + PHX) % 24
    span_h = int((df["t"].max() - df["t"].min()) / pd.Timedelta(hours=1)) + 1
    print("\n## Coverage: snapshot hours collected (of", span_h, "in the span)")
    cov = snap.groupby("house").agg(hours=("t", "size"), first=("t", "min"), last=("t", "max"))
    for h, r in cov.iterrows():
        print(f"  house {h}: {r['hours']:4d} hours, {r['first']:%b %d %H:00}Z to {r['last']:%b %d %H:00}Z")
    days_span = span_h / 24
    byh = snap[snap["house"] == 114].groupby("hour").size().reindex(range(24), fill_value=0)
    print("  house 114 snapshots per Phoenix hour of day (about", round(days_span, 1), "days in the span):")
    print("   " + " ".join(f"{phx(h):>5}" for h in range(24)))
    print("   " + " ".join(f"{int(byh[h]):5d}" for h in range(24)))
    out["coverage"] = {"by_house": {int(h): int(r["hours"]) for h, r in cov.iterrows()},
                       "114_by_phx_hour": [int(byh[h]) for h in range(24)], "span_hours": span_h}

    results: dict = {}
    for col in ("min", "mkt"):
        ser = grid(df, col)
        r24, _ = residuals(ser, 12, NEED24)
        r168, _ = residuals(ser, 84, 0.6)
        results[col] = (r24, r168)
    r24, r168 = results["min"]
    out["cells"] = {"r24": int(len(r24)), "r168": int(len(r168))}

    # residual hours per Phoenix hour actually used
    used = r24[r24["house"] == 114].groupby("hour")["t"].nunique().reindex(range(24), fill_value=0)
    print(f"  house 114 hours with a 24-hour residual ({round(NEED24 * 25)}+ of 25 hours around them), per Phoenix hour:")
    print("   " + " ".join(f"{int(used[h]):5d}" for h in range(24)))

    # ---- hour-of-day profiles per group (min, 24h); check columns (mkt, 7-day)
    print("\n## Hour of day: floor against the centred 24-hour mean (Phoenix time), group = mean of its goods")
    print("   each house weighs the same; amplitude = dearest hour minus cheapest; null95 = the 95th percentile")
    print("   of the amplitude with hours shuffled inside each house-good-day (what noise alone gives)")
    prof = {c: (item_profile(results[c][0]), item_profile(results[c][1])) for c in results}
    out["hour_profiles"] = {}
    groups = list(BUY_GROUPS) + list(SELL_GROUPS)
    for g in groups:
        ids = gids[g]
        gp = group_profile(prof["min"][0].fillna(0.0), ids)
        g7 = group_profile(prof["min"][1].fillna(0.0), ids)
        gm = group_profile(prof["mkt"][0].fillna(0.0), ids)
        amp, null95 = permutation_amp(r24, ids, rng, draws=100)
        lo, hi = int(gp.idxmin()), int(gp.idxmax())
        # house agreement: correlation of each house's group profile with the other six houses' mean
        hp = r24[r24["item"].isin(ids)].groupby(["house", "item", "hour"])["r"].mean().groupby(
            ["house", "hour"]).mean().unstack().reindex(columns=range(24))
        agree = []
        for h in hp.index:
            others = hp.drop(index=h).mean(axis=0)
            agree.append(float(np.corrcoef(hp.loc[h].fillna(0), others.fillna(0))[0, 1]))
        print(f"\n  {g} ({len([i for i in ids if i in prof['min'][0].index])} goods): cheapest {phx(lo)} "
              f"({pct(gp[lo])}), dearest {phx(hi)} ({pct(gp[hi])}); amplitude {pct(amp)} vs null95 {pct(null95)};"
              f" houses agree {np.median(agree):.2f} (median r, each house vs the other six)")
        print("   hour " + " ".join(f"{phx(h):>5}" for h in range(24)))
        print("   min  " + " ".join(f"{gp[h] * 100:+5.1f}" for h in range(24)))
        print("   7day " + " ".join(f"{g7[h] * 100:+5.1f}" for h in range(24)))
        print("   mkt  " + " ".join(f"{gm[h] * 100:+5.1f}" for h in range(24)))
        out["hour_profiles"][g] = {"min_24h": [round(float(x), 4) for x in gp], "min_7d": [round(float(x), 4) for x in g7],
                                   "mkt_24h": [round(float(x), 4) for x in gm], "amp": amp, "null95": null95,
                                   "cheapest": lo, "dearest": hi, "house_agree": float(np.median(agree))}

    # ---- per good: cheapest and dearest 3-hour window (raid kit and enchanting), by week
    print("\n## Per good (floor, 24-hour residual): best and worst 3-hour windows, and the swing, by reset week")
    print("   window = mean of three Phoenix hours starting at the hour named; weeks as in WEEKS")
    out["per_good"] = {}
    ip_all = prof["min"][0]
    for g in BUY_GROUPS + SELL_GROUPS:
        print(f"\n  {g}")
        for i in sorted(gids[g], key=lambda i: name[i]):
            if i not in ip_all.index:
                continue
            p = ip_all.loc[i].fillna(0).to_numpy()
            w3 = np.array([p[[h, (h + 1) % 24, (h + 2) % 24]].mean() for h in range(24)])
            lo, hi = int(w3.argmin()), int(w3.argmax())
            wk = []
            for label, s, e in WEEKS:
                sub = r24[(r24["item"] == i) & (r24["t"] >= pd.Timestamp(s)) & (r24["t"] < pd.Timestamp(e))]
                if len(sub) < 24 * 2:
                    wk.append(None)
                    continue
                pw = sub.groupby(["house", "hour"])["r"].mean().groupby("hour").mean().reindex(range(24)).fillna(0)
                pw = pw - pw.mean()
                ww = np.array([pw.to_numpy()[[h, (h + 1) % 24, (h + 2) % 24]].mean() for h in range(24)])
                wk.append(float(ww[hi] - ww[lo]))
            nh = r24[r24["item"] == i]["house"].nunique()
            cells = int((r24["item"] == i).sum())
            wks = " ".join("   n/a" if x is None else f"{x * 100:+5.1f}%" for x in wk)
            print(f"   {name[i]:<32} cheap {phx(lo):>4}-{phx((lo + 3) % 24):<4} dear {phx(hi):>4}-{phx((hi + 3) % 24):<4}"
                  f" swing {(w3[hi] - w3[lo]) * 100:5.1f}%  by week {wks}  ({nh} houses, {cells} cells)")
            out["per_good"][name[i]] = {"group": g, "cheap3": lo, "dear3": hi, "swing": float(w3[hi] - w3[lo]),
                                        "by_week": wk, "houses": int(nh), "cells": cells}

    # ---- held-out tests
    print("\n## Held-out tests (hour of day, floor = min, 24-hour residual, the group's mean profile)")
    print("   skill = 1 - SSE(profile)/SSE(flat) on the test cells; H = cheapest hour learned, H' = dearest;")
    print("   test(H-H') and test(H-avg) = what the learned hour saved on the test, log points; [90% range]")
    out["tests"] = {}
    tr_t = r24[r24["day"] <= TRAIN_LAST]
    te_t = r24[r24["day"] > TRAIN_LAST]
    for g in groups:
        ids = gids[g]
        res = {"temporal": skill_and_decision(tr_t, te_t, ids, rng, a.draws)}
        hs, cr = [], []
        for train_h in itertools.combinations(HOUSES, 4):
            test_h = [h for h in HOUSES if h not in train_h]
            hs.append(skill_and_decision(r24[r24["house"].isin(train_h)], r24[r24["house"].isin(test_h)], ids, rng, 0))
            cr.append(skill_and_decision(tr_t[tr_t["house"].isin(train_h)], te_t[te_t["house"].isin(test_h)], ids,
                                         rng, 0))
        for label, lst in (("houses", hs), ("crossed", cr)):
            lst = [x for x in lst if x]
            res[label] = {"skill_median": float(np.median([x["skill"] for x in lst])),
                          "skill_pos": sum(x["skill"] > 0 for x in lst), "splits": len(lst),
                          "bw_median": float(np.median([x["test_best_minus_worst"] for x in lst])),
                          "ba_median": float(np.median([x["test_best_minus_avg"] for x in lst])),
                          "bw_neg": sum(x["test_best_minus_worst"] < 0 for x in lst)}
        # the same, each good's own profile (no pooling) on the temporal split
        res["temporal_own"] = skill_and_decision(tr_t, te_t, ids, rng, 0, use_group=False)
        t = res["temporal"]
        real = (t["skill"] > 0 and res["crossed"]["skill_median"] > 0 and t["test_best_minus_worst_90"][1] < 0)
        res["real"] = bool(real)
        out["tests"][g] = res
        print(f"\n  {g}: temporal (learn Nov 28-Dec 5, test Dec 6-14): skill {t['skill']:+.3f} "
              f"[{t['skill_90'][0]:+.3f}, {t['skill_90'][1]:+.3f}]; learned H {phx(t['best'])}, H' {phx(t['worst'])}"
              f" (train swing {t['train_amp'] * 100:.1f}%); test H-H' {t['test_best_minus_worst'] * 100:+.1f}% "
              f"[{t['test_best_minus_worst_90'][0] * 100:+.1f}, {t['test_best_minus_worst_90'][1] * 100:+.1f}],"
              f" H-avg {t['test_best_minus_avg'] * 100:+.1f}% [{t['test_best_minus_avg_90'][0] * 100:+.1f}, "
              f"{t['test_best_minus_avg_90'][1] * 100:+.1f}]; {t['cells']:,} cells, {t['blocks']} house-days")
        print(f"    each good's own profile (temporal): skill {res['temporal_own']['skill']:+.3f}")
        for label in ("houses", "crossed"):
            x = res[label]
            print(f"    {label}: skill median {x['skill_median']:+.3f} (above 0 in {x['skill_pos']}/{x['splits']}),"
                  f" test H-H' median {x['bw_median'] * 100:+.1f}% (under 0 in {x['bw_neg']}/{x['splits']}),"
                  f" H-avg median {x['ba_median'] * 100:+.1f}%")
        print(f"    bar (temporal and crossed skill > 0, temporal H-H' range under 0): {'MET' if real else 'not met'}")

    # ---- per good, held out: each good's own cheapest 3-hour window
    print("\n## Per good, held out: each good's own cheapest and dearest 3-hour window, learned and then read")
    print("   temporal = learn Nov 28-Dec 5 on all houses, read Dec 6-14; crossed = learn on 4 houses' first half,")
    print("   read on the other 3 houses' second half (median over the 35 splits). lo-hi = the learned cheap window")
    print("   minus the learned dear window on the test (under 0: the cycle held); lo-day = cheap window minus the day.")
    out["per_good_test"] = {}
    for g in groups:
        print(f"\n  {g}")
        rows_g = []
        for i in sorted(gids[g], key=lambda i: name[i]):
            t = good_test(tr_t, te_t, i)
            if t is None:
                continue
            cr = []
            for train_h in itertools.combinations(HOUSES, 4):
                test_h = [h for h in HOUSES if h not in train_h]
                x = good_test(tr_t[tr_t["house"].isin(train_h)], te_t[te_t["house"].isin(test_h)], i)
                if x:
                    cr.append(x["test_lo_minus_hi"])
            t["crossed_lo_minus_hi"] = float(np.median(cr)) if cr else float("nan")
            t["crossed_neg"] = int(sum(c < 0 for c in cr))
            t["crossed_n"] = len(cr)
            out["per_good_test"][name[i]] = dict(t, group=g)
            rows_g.append(t)
            print(f"   {name[i]:<32} learned cheap {phx(t['lo']):>4}-{phx((t['lo'] + 3) % 24):<4} dear "
                  f"{phx(t['hi']):>4}-{phx((t['hi'] + 3) % 24):<4} (train swing {t['train_swing'] * 100:4.1f}%): test lo-hi "
                  f"{t['test_lo_minus_hi'] * 100:+5.1f}%, lo-day {t['test_lo_minus_day'] * 100:+5.1f}%; crossed lo-hi "
                  f"{t['crossed_lo_minus_hi'] * 100:+5.1f}% ({t['crossed_neg']}/{t['crossed_n']} under 0); "
                  f"{t['blocks']} house-days")
        if rows_g:
            k = sum(r["test_lo_minus_hi"] < 0 for r in rows_g)
            kc = sum(r["crossed_lo_minus_hi"] < 0 for r in rows_g)
            med = float(np.median([r["test_lo_minus_hi"] for r in rows_g]))
            medd = float(np.median([r["test_lo_minus_day"] for r in rows_g]))
            sw = float(np.median([r["train_swing"] for r in rows_g]))
            out.setdefault("per_good_group", {})[g] = {"n": len(rows_g), "neg": k, "p": sign_p(k, len(rows_g)),
                                                       "crossed_neg": kc, "p_crossed": sign_p(kc, len(rows_g)),
                                                       "median_lo_minus_hi": med, "median_lo_minus_day": medd,
                                                       "median_train_swing": sw}
            print(f"   => {k}/{len(rows_g)} goods held on the temporal test (sign p {sign_p(k, len(rows_g)):.3f}),"
                  f" {kc}/{len(rows_g)} on the crossed (p {sign_p(kc, len(rows_g)):.3f}); median test lo-hi "
                  f"{med * 100:+.1f}% (train swing {sw * 100:.1f}%: kept {(-med / sw * 100) if sw else 0:.0f}%), "
                  f"lo-day {medd * 100:+.1f}%")

    # windows a 10-minute player can use: six fixed blocks of the day, learned on one half and read on the other
    print("\n## Six blocks of the day (Phoenix): learned on Nov 28-Dec 5, read on Dec 6-14; and each reset week")
    print("   value = the block's mean residual minus its house-day's mean, over goods; [90% range, whole days drawn]")
    wins = {"2-5am": [2, 3, 4], "5-9am": [5, 6, 7, 8], "9am-1pm": [9, 10, 11, 12], "1-6pm": [13, 14, 15, 16, 17],
            "6-10pm": [18, 19, 20, 21], "10pm-2am": [22, 23, 0, 1]}
    out["windows"] = {}

    def block_table(sub: pd.DataFrame) -> pd.DataFrame:
        blk = sub.groupby(["house", "day", "hour"])["r"].mean().unstack().reindex(columns=range(24))
        dm = blk.mean(axis=1)
        return pd.DataFrame({w: blk[h].mean(axis=1) - dm for w, h in wins.items()})

    for g in groups:
        ids = gids[g]
        lt = block_table(tr_t[tr_t["item"].isin(ids)])
        tt_ = block_table(te_t[te_t["item"].isin(ids)])
        lm, tm = lt.mean(), tt_.mean()
        lo_w, hi_w = lm.idxmin(), lm.idxmax()
        dif_s = (tt_[lo_w] - tt_[hi_w]).dropna()
        dif = dif_s.to_numpy()
        ci = boot_days(dif_s, rng, a.draws)
        wk = {}
        for label, s0, e0 in WEEKS:
            sub = r24[(r24["item"].isin(ids)) & (r24["t"] >= pd.Timestamp(s0)) & (r24["t"] < pd.Timestamp(e0))]
            wk[label.split()[0]] = block_table(sub).mean().to_dict()
        out["windows"][g] = {"learn": lm.to_dict(), "test": tm.to_dict(), "learned_cheap": lo_w, "learned_dear": hi_w,
                             "test_cheap_minus_dear": float(np.mean(dif)) if len(dif) else None,
                             "test_cheap_minus_dear_90": ci,
                             "by_week": wk}
        print(f"\n  {g}: learned cheapest {lo_w}, dearest {hi_w}; on the test {lo_w} minus {hi_w} "
              f"{np.mean(dif) * 100:+.1f}% [{ci[0] * 100:+.1f}, {ci[1] * 100:+.1f}]"
              f" ({len(dif)} house-days)")
        print("   " + " " * 9 + " ".join(f"{w:>9}" for w in wins))
        print("   learn    " + " ".join(f"{lm[w] * 100:+9.1f}" for w in wins))
        print("   test     " + " ".join(f"{tm[w] * 100:+9.1f}" for w in wins))
        for k, v in wk.items():
            print(f"   {k:<8} " + " ".join(f"{v[w] * 100:+9.1f}" for w in wins))

    # ---- the evening rule, per good he buys: 6-10 pm against the rest of the same house-day
    print("\n## The evening rule per good he buys: the 6-10 pm floor against the rest of the same house-day")
    print("   (6-10 pm is the raid kit's dearest block on the learning half; read here per good, on every day, by week,")
    print("   on the test half alone, and with the mkt column; houses = how many of the 7 have a dearer evening)")
    r24m = results["mkt"][0]
    out["evening"] = {}

    def evening_gap(sub: pd.DataFrame) -> pd.Series:
        ev_ = sub["hour"].isin(wins["6-10pm"])
        e = sub[ev_].groupby(["house", "day"])["r"].mean()
        o = sub[~ev_].groupby(["house", "day"])["r"].mean()
        return (e - o).dropna()

    print("   test = Dec 6-14 only (the held-out half); pre = before the raid unlock (Nov 28 - Dec 9 4 pm)")
    print(f"   {'good':<32} {'all days':>18} {'W0':>6} {'W1':>6} {'W2':>6} {'test':>18} {'pre-unlock':>18} {'mkt':>6} houses")
    for g in ("raid kit", "enchanting top"):
        for i in sorted(gids[g], key=lambda i: name[i]):
            sub = r24[r24["item"] == i]
            if sub.empty:
                continue
            gap = evening_gap(sub)
            if len(gap) < 10:
                continue
            v = gap.to_numpy()
            ci_all = boot_days(gap, rng, a.draws)
            wk = []
            for label, s0, e0 in WEEKS:
                x = evening_gap(sub[(sub["t"] >= pd.Timestamp(s0)) & (sub["t"] < pd.Timestamp(e0))])
                wk.append(float(x.mean()) if len(x) >= 3 else float("nan"))
            tst = evening_gap(sub[sub["day"] > TRAIN_LAST])
            tci = boot_days(tst, rng, a.draws)
            pre_s = evening_gap(sub[sub["t"] < pd.Timestamp(RAID_UNLOCK)])
            pre = pre_s.to_numpy()
            pci = boot_days(pre_s, rng, a.draws)
            mk = evening_gap(r24m[r24m["item"] == i])
            hpos = int((gap.groupby(level=0).mean() > 0).sum())
            out["evening"][name[i]] = {"mean": float(v.mean()), "ci90": ci_all,
                                       "weeks": wk, "test": float(tst.mean()), "mkt": float(mk.mean()), "houses_dearer": hpos,
                                       "test_ci90": tci,
                                       "pre_unlock": float(pre.mean()),
                                       "pre_unlock_ci90": pci,
                                       "house_days": int(len(v))}
            print(f"   {name[i]:<32} {v.mean() * 100:+5.1f}% [{ci_all[0] * 100:+4.1f},{ci_all[1] * 100:+4.1f}]"
                  f" {wk[0] * 100:+6.1f} {wk[1] * 100:+6.1f} {wk[2] * 100:+6.1f}"
                  f" {tst.mean() * 100:+5.1f} [{tci[0] * 100:+4.1f},{tci[1] * 100:+4.1f}]"
                  f" {pre.mean() * 100:+5.1f} [{pci[0] * 100:+4.1f},{pci[1] * 100:+4.1f}]"
                  f" {mk.mean() * 100:+6.1f}"
                  f"   {hpos}/7  ({len(v)} house-days)")

    # ---- day of week
    print("\n## Day of week (Phoenix days): day value against the centred 7-day mean of day values")
    # every hourly value (not only those with a 24-hour residual), deseasonalised with the backfitted hour profile
    dv = df.assign(lp=np.log(df["min"].astype(float))).groupby(["house", "item", "t"])["lp"].mean().reset_index()
    dv["hour"] = (dv["t"].dt.hour + PHX) % 24
    dv["day"] = (dv["t"] + pd.Timedelta(hours=PHX)).dt.strftime("%Y-%m-%d")
    ip = prof["min"][0].fillna(0.0)
    pv = ip.stack()
    pv.index.names = ["item", "hour"]
    dv = dv.merge(pv.rename("p").reset_index(), on=["item", "hour"], how="left")
    dv["lp_ds"] = dv["lp"] - dv["p"].fillna(0.0)
    dd = dv.groupby(["house", "item", "day"]).agg(v=("lp_ds", "mean"), n=("lp_ds", "size")).reset_index()
    dd = dd[dd["n"] >= DAY_MIN_HOURS]
    wrows = []
    for (h, i), s in dd.groupby(["house", "item"]):
        s = s.set_index(pd.to_datetime(s["day"]))["v"]
        full = s.reindex(pd.date_range(s.index.min(), s.index.max(), freq="D"))
        v = full.to_numpy()
        m = np.full(len(v), np.nan)
        for k in range(3, len(v) - 3):
            win = v[k - 3:k + 4]
            if np.sum(~np.isnan(win)) >= WEEK_NEED:
                m[k] = np.nanmean(win)
        rr = v - m
        for d, x in zip(full.index, rr):
            if not np.isnan(x):
                wrows.append((h, i, d.strftime("%Y-%m-%d"), d.dayofweek, x))
    wd = pd.DataFrame(wrows, columns=["house", "item", "day", "wd", "r"])
    names_wd = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    days_used = sorted(wd["day"].unique())
    print(f"   residual days: {days_used[0]} to {days_used[-1]} ({len(days_used)} days; each weekday seen "
          f"{', '.join(f'{names_wd[k]} {sum(pd.Timestamp(d).dayofweek == k for d in days_used)}' for k in range(7))})")
    print("   day-by-day group residual (mean over goods and houses, %), so an event shows as a day, not a weekday:")
    print("   " + " " * 17 + " ".join(f"{pd.Timestamp(d):%a%d}" for d in days_used))
    out["weekday"] = {"days": days_used, "by_day": {}, "test": {}}
    for g in groups:
        s = wd[wd["item"].isin(gids[g])]
        byday = s.groupby(["day", "house"])["r"].mean().groupby("day").mean().reindex(days_used)
        out["weekday"]["by_day"][g] = [None if np.isnan(x) else round(float(x), 4) for x in byday]
        print(f"   {g:<17}" + " ".join(f"{x * 100:+5.1f}" for x in byday))
    # weekday held-out: learn Dec 1-6 (Tue..Sun), test Dec 7-10 (Mon..Thu): the weekdays both share are Tue-Thu
    print("   held-out: learn Dec 1-6, test Dec 7-10 on the weekdays both have (Tue, Wed, Thu):")
    for g in groups:
        s = wd[wd["item"].isin(gids[g])]
        tr = s[s["day"] <= "2026-12-06"].groupby(["wd", "house"])["r"].mean().groupby("wd").mean()
        te = s[s["day"] >= "2026-12-07"]
        common = sorted(set(tr.index) & set(te["wd"]))
        if len(common) < 2:
            print(f"   {g:<17} too few shared weekdays")
            continue
        te_cells = te[te["wd"].isin(common)]
        pred = tr.reindex(common)
        pred = pred - pred.mean()
        # per (house, day) block: residual centred over the common weekdays of the test
        blk = te_cells.groupby(["house", "day"]).agg(r=("r", "mean"), wd=("wd", "first")).reset_index()
        blk["r"] = blk["r"] - blk.groupby("house")["r"].transform("mean")
        pr = pred.reindex(blk["wd"]).to_numpy()
        sk = 1 - np.sum((blk["r"] - pr) ** 2) / np.sum(blk["r"] ** 2)
        lo, hi = int(pred.idxmin()), int(pred.idxmax())
        tm = blk.groupby("wd")["r"].mean()
        out["weekday"]["test"][g] = {"skill": float(sk), "learn_cheapest": names_wd[lo], "learn_dearest": names_wd[hi],
                                     "test_cheap_minus_dear": float(tm.get(lo, np.nan) - tm.get(hi, np.nan))}
        print(f"   {g:<17} skill {sk:+.2f}; learned cheapest {names_wd[lo]}, dearest {names_wd[hi]}; on the test "
              f"{names_wd[lo]} minus {names_wd[hi]}: {(tm.get(lo, np.nan) - tm.get(hi, np.nan)) * 100:+.1f}%")

    # Auctionator weekday check, 114, Nov 6-26
    print("\n## Day of week on house 114 from the Auctionator scans (full scans, Nov 8-27; his own scan times)")
    print("   full scans only (2,000 items or more in the day's file); level = midpoint of the day's lowest and highest")
    print("   minimum (auctionator.as_daily's rule); against the centred 7-day mean (5 of 7 days there)")
    paths = sorted(glob.glob(os.path.join(a.data, "backfill", "auctionator", "*", "2026-11-*.csv")))
    if paths:
        parts = []
        for p_ in paths:
            d = pd.read_csv(p_, encoding="utf-8")
            if len(d) >= 2000:
                d["day"] = os.path.basename(p_)[:10]
                parts.append(d[d["item"].isin(set(meta))])
        d = pd.concat(parts, ignore_index=True)
        d["mid"] = (d["min_low"].astype(float) + d["min_high"].astype(float)) / 2
        d = d[(d["mid"] > 0) & (d["day"] < "2026-11-28")]
        full_days = sorted(d["day"].unique())
        print(f"   scan days: {len(full_days)} ({', '.join(pd.Timestamp(x).strftime('%a %d') for x in full_days)})")
        rows = []
        for i, s_ in d.groupby("item"):
            s_ = s_.set_index(pd.to_datetime(s_["day"]))["mid"]
            full = np.log(s_.reindex(pd.date_range("2026-11-06", "2026-11-27", freq="D")))
            v = full.to_numpy()
            for k in range(3, len(v) - 3):
                win = v[k - 3:k + 4]
                if np.sum(~np.isnan(win)) >= WEEK_NEED and not np.isnan(v[k]):
                    rows.append((i, full.index[k].dayofweek, full.index[k].strftime("%Y-%m-%d"), v[k] - np.nanmean(win)))
        aw = pd.DataFrame(rows, columns=["item", "wd", "day", "r"])
        out["weekday"]["auctionator_114"] = {}
        print("   " + " " * 17 + " ".join(f"{n:>6}" for n in names_wd) + "   (n days each)")
        for g in groups:
            s = aw[aw["item"].isin(gids[g])]
            if s.empty:
                continue
            m = s.groupby(["wd", "item"])["r"].mean().groupby("wd").mean().reindex(range(7))
            nd = s.groupby("wd")["day"].nunique().reindex(range(7), fill_value=0)
            # split halves: the weekday profile to Nov 17 against the one after
            a1 = s[s["day"] <= "2026-11-17"].groupby(["wd", "item"])["r"].mean().groupby("wd").mean().reindex(range(7))
            a2 = s[s["day"] > "2026-11-17"].groupby(["wd", "item"])["r"].mean().groupby("wd").mean().reindex(range(7))
            ok = ~(a1.isna() | a2.isna())
            rr = float(np.corrcoef(a1[ok], a2[ok])[0, 1]) if ok.sum() >= 4 else float("nan")
            out["weekday"]["auctionator_114"][g] = {"profile": [None if np.isnan(x) else round(float(x), 4) for x in m],
                                                    "split_half_r": rr}
            print(f"   {g:<17}" + " ".join("     -" if np.isnan(x) else f"{x * 100:+6.1f}" for x in m) +
                  f"   ({'/'.join(str(int(x)) for x in nd)}); split halves agree r = {rr:+.2f}")

    # ---- selling: sales share and new listings by Phoenix hour (from market day Dec 1)
    print("\n## Selling: when buyers buy and when sellers post (Phoenix hour; per measured snapshot; Dec 1 10:00Z on)")
    print("   sales = sold_lo share of the day per hour (1/24 = 4.2% is flat); new = new_qty share; floor = 24h profile")
    sl = df[(df["t"] >= pd.Timestamp("2026-12-01T10:00Z")) & (df["gap_h"] > 0) & (df["gap_h"] <= 1.5)].copy()
    sl["hour"] = (sl["t"].dt.hour + PHX) % 24
    out["selling"] = {}
    for g in list(SELL_GROUPS) + list(BUY_GROUPS):
        s = sl[sl["item"].isin(gids[g])]
        # per house: units per measured snapshot hour, then share of the day
        per = s.groupby(["house", "hour"]).agg(sold=("sold_lo", "sum"), new=("new_qty", "sum"))
        nsnap = s.groupby(["house", "hour"])["t"].nunique()
        per = per.div(nsnap, axis=0)
        sold = per["sold"].unstack().reindex(columns=range(24))
        new = per["new"].unstack().reindex(columns=range(24))
        sold = sold.div(sold.sum(axis=1), axis=0).mean(axis=0)
        new = new.div(new.sum(axis=1), axis=0).mean(axis=0)
        fp = out["hour_profiles"][g]["min_24h"]
        out["selling"][g] = {"sales_share": [round(float(x), 4) for x in sold], "new_share": [round(float(x), 4) for x in new]}
        print(f"\n  {g}: busiest sales {phx(int(sold.idxmax()))} ({sold.max() * 100:.1f}%), quietest "
              f"{phx(int(sold.idxmin()))} ({sold.min() * 100:.1f}%)")
        print("   hour  " + " ".join(f"{phx(h):>5}" for h in range(24)))
        print("   sales " + " ".join(f"{sold[h] * 100:5.1f}" for h in range(24)))
        print("   new   " + " ".join(f"{new[h] * 100:5.1f}" for h in range(24)))
        print("   floor " + " ".join(f"{fp[h] * 100:+5.1f}" for h in range(24)))

    # ---- raid unlock week by itself
    print("\n## The raid unlock week (W2, Dec 8 reset to Dec 14) against the two weeks before, hour profile of each group")
    out["weeks"] = {}
    for g in groups:
        line = []
        out["weeks"][g] = {}
        prs = []
        for label, s, e in WEEKS:
            sub = r24[(r24["item"].isin(gids[g])) & (r24["t"] >= pd.Timestamp(s)) & (r24["t"] < pd.Timestamp(e))]
            if sub.empty:
                prs.append(None)
                continue
            gp = group_profile(item_profile(sub).fillna(0.0), gids[g])
            prs.append(gp)
            out["weeks"][g][label] = {"cheapest": int(gp.idxmin()), "dearest": int(gp.idxmax()),
                                      "amp": float(gp.max() - gp.min())}
            line.append(f"{label.split()[0]}: cheap {phx(int(gp.idxmin()))} dear {phx(int(gp.idxmax()))} "
                        f"swing {(gp.max() - gp.min()) * 100:.1f}%")
        cors = []
        for x, y in itertools.combinations([p for p in prs if p is not None], 2):
            cors.append(float(np.corrcoef(x, y)[0, 1]))
        out["weeks"][g]["corr"] = cors
        print(f"  {g:<17} " + "; ".join(line) + f"; week-to-week r {', '.join(f'{c:+.2f}' for c in cors)}")

    # ---- gold
    print("\n## Gold for his weekly kit (house 114 floor, median of the last 72 hours; kit quantities are assumptions)")
    print("   held out = each good's learned cheap 3-hour window on the test half (Dec 6-14): against the day's mean")
    print("   and against its learned dear window; the evening rule = buying outside 6-10 pm instead of inside it, test")
    last = df[(df["house"] == 114) & (df["t"] > df["t"].max() - pd.Timedelta(hours=72))]
    price = last.groupby("item")["min"].median()
    nid = {n: i for i, n in name.items()}
    ev = te_t.groupby(["item", "house", "day"]).apply(
        lambda x: x.loc[x["hour"].isin(wins["6-10pm"]), "r"].mean() - x.loc[~x["hour"].isin(wins["6-10pm"]), "r"].mean(),
        include_groups=False).groupby("item").mean()
    out["gold"] = {}
    for kit, lines in KITS.items():
        total = vs_day = vs_dear = evening = ev_all = ev_pre = 0.0
        for n, q in lines.items():
            i = nid.get(n)
            if i is None or i not in price.index:
                continue
            c = float(price[i]) * q
            total += c
            t = out["per_good_test"].get(n)
            if t:
                vs_day += c * (1 - np.exp(t["test_lo_minus_day"]))
                vs_dear += c * (1 - np.exp(t["test_lo_minus_hi"]))
            if i in ev.index and not np.isnan(ev[i]):
                evening += c * (1 - np.exp(-ev[i]))
            e_ = out["evening"].get(n)
            if e_:
                ev_all += c * (1 - np.exp(-e_["mean"]))
                ev_pre += c * (1 - np.exp(-e_["pre_unlock"]))
        out["gold"][kit] = {"cost": total, "held_out_vs_day": vs_day, "held_out_vs_dear": vs_dear,
                            "outside_evening": evening, "outside_evening_all_days": ev_all,
                            "outside_evening_pre_unlock": ev_pre}
        print(f"  {kit}: costs {money(total)} a week. Held out, each good's cheap window saved {money(vs_day)} against"
              f" a random hour and {money(vs_dear)} against its dear window; buying outside 6-10 pm instead of in it: "
              f"{money(evening)} on the test half, {money(ev_all)} on every day, {money(ev_pre)} before the raid unlock")
        print("    " + ", ".join(f"{n} {money(price[nid[n]])} (evening {ev.get(nid[n], np.nan) * 100:+.1f}%)"
                                 for n in lines if nid.get(n) in price.index))

    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, default=float)


if __name__ == "__main__":
    main()
