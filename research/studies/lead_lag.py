#!/usr/bin/env python3
"""Do moves on the other six Normal houses lead house 114? (study of Dec 14, 2026; write-up 2026-12-14-lead-lag.md)

The question (owner's session, Dec 14): when a good's floor moves on 4 or more of the other houses, does 114 follow
within hours, by enough that he could act on it (buy before it rises, sell before it falls)? And the reverse: does
114 lead the others, and which house leads most?

What it reads
  DATA            a copy of the data branch (never the branch itself): hourly/<house>/<YYYY-MM>/<day>.csv[.gz] for
                  the seven Normal houses, daily/114 (to rank the traded goods), static/items.jsonl (names)
  --archives DIR  the release archives `h<house>_<market day>.csv.gz` (every item, every house, from market day
                  Nov 27). Rows of both sources are merged (one row per house, item and snapshot).

The goods: the raid kit and the enchanting materials of buy_timing.py, the leathers of hold_sell.GOODS, Runecloth,
Mooncloth, Felcloth, Bolt of Runecloth, and the TOP goods of house 114 by gold traded in December (daily sold_lo x
min_med). A good is kept only where it is liquid on every house (median listings >= MIN_N, seen in >= 60% of the
hours). The house price index: per house and hour, the 10%-trimmed mean over the kept goods of their hourly log changes.

Alignment (the trap of snapshot times and gaps)
  The collector fetches all seven houses in one run, and Blizzard's Last-Modified is the same minute on all of them
  in nearly every hour (the script prints the spread). Each snapshot is put on its UTC hour (floor), two in one hour
  averaged. A change is taken only between two hours both present on that house (a gap leaves no change, never a
  change over the gap). An hour present on 114 but not on the others is not filled: the signal at hour t reads only
  snapshots of hour t and earlier (as of t), the outcome only 114's own later snapshots.

Tests
  1. Lead-lag cross-correlation of hourly log changes, lags -24..24: corr(O_{t-L}, r114_t), O = the median change of
     the other six houses (4 or more present). Changes are z-scored per good, clipped at +-5. Pooled over goods; the
     90% range resamples whole market days.
  2. Granger-style panel: r_H,t on its own lags 1..P and the others' median lags 1..P, house x good fixed effects,
     standard errors clustered by market day; Wald test of the others' lags. Per house as the target, stacked over
     all houses with house fixed effects, and the reverse (O on r114's lags). Pairwise: which house's lags add to
     which house.
  3. The held-out trading test. At an hour t of 114, for lookback k: each other house's k-hour log change; the signal
     fires up (down) when 4 or more other houses moved more than +X (less than -X). Variant "quiet": and 114's own
     k-hour change is within X/2 ("114 has not moved yet"). The outcome: 114's change from t to t+h. Triggers of one
     good do not overlap (after a trigger, the next one is at t+h or later). X and k are learned on the first half
     of the market days (largest mean signed move with 25+ triggers), then read once on the second half. The score:
     hit rate (114 moved the predicted way; an unchanged floor counted apart), the mean signed move, the edge over
     the base rate (the share of all of that good's test-half hours whose h-hour move had that sign), and a 90%
     range by resampling market days. Gold: the signed move times 114's floor times his typical quantity.
  Also: the same on the `mkt` column, and with the raid-unlock days (Dec 8-10 market days) left out.

Prints derived numbers only. Nothing raw is written.

Usage:  PYTHONPATH=src python research/studies/lead_lag.py /tmp/ds --archives /tmp/arch [--json out.json]
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import warnings
from collections import defaultdict

import numpy as np
import pandas as pd

warnings.simplefilter("ignore", RuntimeWarning)

HOUSES = [114, 111, 113, 116, 117, 120, 124]
PRIMARY = 114
TOP = 60                          # goods of 114 by gold traded
INDEX_TOP = 100                   # goods in the house price index (before the liquidity filter)
MIN_N = 3                         # median listings a good needs on every house
MIN_SEEN = 0.6                    # share of hours a good needs on every house
LAGS = 24
P = 3                             # Granger lags
DRAWS = 1000
SEED = 20261214
MIN_HOUSES = 4                    # "moved on 4 or more other houses"
X_GRID = [0.03, 0.05, 0.08, 0.12, 0.20]
K_GRID = [1, 2, 3, 6, 12]
H_GRID = [1, 3, 6, 12, 24]
MIN_TRIG = 25
RAID_DAYS = {"2026-12-08", "2026-12-09", "2026-12-10"}   # market days of the unlock (Dec 9 23:00 UTC) around it

RAID_KIT = ["Major Mana Potion", "Greater Mageblood Elixir", "Dark Rune", "Sage's Tea", "Flask of Distilled Wisdom",
            "Greater Fire Protection Potion", "Elixir of the Sages", "Lesser Mana Oil", "Brilliant Mana Oil",
            "Greater Cleric's Elixir", "Major Mender's Potion", "Demonic Rune", "Nightfin Soup",
            "Runn Tum Tuber Surprise", "Monster Omelet"]
ENCHANTING = ["Large Brilliant Shard", "Illusion Dust", "Greater Eternal Essence", "Nexus Crystal",
              "Lesser Eternal Essence", "Small Brilliant Shard", "Dream Dust", "Greater Nether Essence",
              "Lesser Nether Essence", "Large Radiant Shard", "Small Radiant Shard", "Vision Dust",
              "Greater Mystic Essence", "Lesser Mystic Essence", "Large Glowing Shard", "Small Glowing Shard",
              "Soul Dust", "Greater Astral Essence", "Lesser Astral Essence", "Strange Dust"]
CLOTH = ["Runecloth", "Mooncloth", "Felcloth", "Bolt of Runecloth"]
LEATHER_FALLBACK = ["Thick Leather", "Thick Hide", "Rugged Leather", "Rugged Hide", "Devilsaur Leather",
                    "Heavy Scorpid Scale", "Turtle Scale", "Worn Dragonscale", "Warbear Leather"]
# his typical quantity of one purchase or sale (assumptions: the kit of config/shopping.yaml, a stack otherwise)
QTY = {"raid kit": 4, "enchanting": 10, "leather": 20, "cloth": 20, "top traded": 10}


# ---------------------------------------------------------------------------------------------------------- loading
def leathers() -> list[str]:
    try:
        from wowgold.hold_sell import GOODS
        return list(GOODS["leather"])
    except Exception:
        return LEATHER_FALLBACK


def names_ids(data: str) -> tuple[dict[str, int], dict[int, str]]:
    ids: dict[str, int] = {}
    with open(os.path.join(data, "static", "items.jsonl"), encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            n = d.get("name")
            if n and (n not in ids or int(d["id"]) < ids[n]):
                ids[n] = int(d["id"])
    return ids, {i: n for n, i in ids.items()}


def top_traded(data: str, n: int) -> list[int]:
    p = os.path.join(data, "daily", str(PRIMARY), "2026-12.csv")
    d = pd.read_csv(p, usecols=["day", "item", "sold_lo", "min_med"], encoding="utf-8")
    d = d[(d["sold_lo"] > 0) & (d["min_med"] > 0)]
    g = (d["sold_lo"] * d["min_med"]).groupby(d["item"]).sum().sort_values(ascending=False)
    return [int(i) for i in g.index[:n]]


COLS = ["ts", "item", "min", "mkt", "n"]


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
    df["exact"] = pd.to_datetime(df["ts"], format="%Y-%m-%dT%H:%MZ", utc=True)
    df["t"] = df["exact"].dt.floor("h")
    return df[df["min"] > 0]


# ---------------------------------------------------------------------------------------------------------- arrays
def cube(df: pd.DataFrame, col: str, items: list[int], idx: pd.DatetimeIndex) -> np.ndarray:
    """log price, shape (house, good, hour), NaN where missing."""
    out = np.full((len(HOUSES), len(items), len(idx)), np.nan)
    hpos = {h: k for k, h in enumerate(HOUSES)}
    ipos = {i: k for k, i in enumerate(items)}
    tpos = pd.Series(np.arange(len(idx)), index=idx)
    d = df[df["item"].isin(ipos) & (df[col] > 0)]
    g = d.assign(lp=np.log(d[col].astype(float))).groupby(["house", "item", "t"])["lp"].mean().reset_index()
    out[g["house"].map(hpos).to_numpy(), g["item"].map(ipos).to_numpy(), tpos[g["t"]].to_numpy()] = g["lp"].to_numpy()
    return out


def kchange(lp: np.ndarray, k: int) -> np.ndarray:
    """lp_t - lp_{t-k}, NaN where either end is missing (a gap leaves no change)."""
    out = np.full_like(lp, np.nan)
    out[..., k:] = lp[..., k:] - lp[..., :-k]
    return out


def fchange(lp: np.ndarray, h: int) -> np.ndarray:
    """lp_{t+h} - lp_t."""
    out = np.full_like(lp, np.nan)
    out[..., :-h] = lp[..., h:] - lp[..., :-h]
    return out


def others_median(r: np.ndarray, target: int, need: int = MIN_HOUSES) -> np.ndarray:
    """median over the houses other than `target` (index), NaN where fewer than `need` are present."""
    o = np.delete(r, target, axis=0)
    cnt = np.sum(~np.isnan(o), axis=0)
    med = np.nanmedian(o, axis=0)
    return np.where(cnt >= need, med, np.nan)


def trimmed_mean(x: np.ndarray, axis: int, cut: float = 0.1) -> np.ndarray:
    """mean of the values between the cut and 1-cut quantiles along axis (NaN ignored)."""
    lo = np.nanquantile(x, cut, axis=axis, keepdims=True)
    hi = np.nanquantile(x, 1 - cut, axis=axis, keepdims=True)
    keep = (x >= lo) & (x <= hi)
    return np.nansum(np.where(keep, x, 0.0), axis=axis) / np.maximum(np.sum(keep, axis=axis), 1)


def zscore(x: np.ndarray) -> np.ndarray:
    """per good (axis -2 is the good), clipped at +-5."""
    m = np.nanmean(x, axis=-1, keepdims=True)
    s = np.nanstd(x, axis=-1, keepdims=True)
    return np.clip((x - m) / np.where(s > 0, s, np.nan), -5, 5)


# ---------------------------------------------------------------------------------------------------------- stats
def pooled_corr(a: np.ndarray, b: np.ndarray, day: np.ndarray, rng, draws: int) -> tuple[float, float, float, int]:
    """corr of two (good, hour) arrays pooled; the 90% range resamples market days (hours of one day together)."""
    ok = ~np.isnan(a) & ~np.isnan(b)
    gi, ti = np.nonzero(ok)
    x, y = a[gi, ti], b[gi, ti]
    dd = day[ti]
    days, inv = np.unique(dd, return_inverse=True)
    S = np.zeros((len(days), 6))
    for col, v in enumerate((x, y, x * y, x * x, y * y, np.ones_like(x))):
        S[:, col] = np.bincount(inv, weights=v, minlength=len(days))

    def corr(s):
        n = s[5]
        mx, my = s[0] / n, s[1] / n
        cov = s[2] / n - mx * my
        return cov / np.sqrt((s[3] / n - mx * mx) * (s[4] / n - my * my))
    c = corr(S.sum(axis=0))
    bs = [corr(S[rng.integers(0, len(days), len(days))].sum(axis=0)) for _ in range(draws)]
    return float(c), float(np.percentile(bs, 5)), float(np.percentile(bs, 95)), int(len(x))


def ols_cluster(y: np.ndarray, X: np.ndarray, groups: np.ndarray, cl: np.ndarray):
    """OLS with fixed effects (demeaned within `groups`) and covariance clustered by `cl`."""
    df = pd.DataFrame(np.column_stack([y, X]))
    dm = df - df.groupby(groups).transform("mean")
    Y = dm.iloc[:, 0].to_numpy()
    Z = dm.iloc[:, 1:].to_numpy()
    XtX_inv = np.linalg.pinv(Z.T @ Z)
    beta = XtX_inv @ Z.T @ Y
    u = Y - Z @ beta
    sc = pd.DataFrame(Z * u[:, None]).groupby(cl).sum().to_numpy()
    G = sc.shape[0]
    n, kk = Z.shape
    adj = G / (G - 1) * (n - 1) / max(n - kk, 1)
    V = adj * XtX_inv @ (sc.T @ sc) @ XtX_inv
    return beta, V, G


def wald(beta, V, ix) -> tuple[float, float]:
    """Wald chi2 of beta[ix] = 0 and its p (chi2 with len(ix) degrees of freedom)."""
    from math import exp
    b = beta[ix]
    W = float(b @ np.linalg.pinv(V[np.ix_(ix, ix)]) @ b)
    q = len(ix)
    # chi2 survival for small integer dof (series form; no scipy)
    if q % 2 == 0:
        s, term = 0.0, 1.0
        for j in range(q // 2):
            if j:
                term *= (W / 2) / j
            s += term
        p = exp(-W / 2) * s
    else:
        from math import erfc, sqrt, pi
        s, term = 0.0, sqrt(W / 2) * 2 / sqrt(pi)
        for j in range((q - 1) // 2):
            s += term
            term *= W / (2 * j + 3)
        p = erfc(sqrt(W / 2)) + exp(-W / 2) * s
    return W, float(min(max(p, 0.0), 1.0))


def granger_rows(r: np.ndarray, o: np.ndarray, own: np.ndarray, day: np.ndarray, p: int):
    """Design rows for y = own_t on own lags and o lags (all (good, hour)). Returns y, X, good index, day."""
    G, T = own.shape
    cols = []
    y = own[:, p:]
    for L in range(1, p + 1):
        cols.append(own[:, p - L:T - L])
    for L in range(1, p + 1):
        cols.append(o[:, p - L:T - L])
    X = np.stack(cols, axis=-1)
    ok = ~np.isnan(y) & np.all(~np.isnan(X), axis=-1)
    gi, ti = np.nonzero(ok)
    return y[gi, ti], X[gi, ti], gi, day[p:][ti]


def hour_rows(own: np.ndarray, o: np.ndarray, p: int) -> np.ndarray:
    """The hour index of each row granger_rows keeps for one series (the same mask, in the same order)."""
    T = len(own)
    ok = ~np.isnan(own[p:])
    for L in range(1, p + 1):
        ok &= ~np.isnan(own[p - L:T - L]) & ~np.isnan(o[p - L:T - L])
    return np.nonzero(ok)[0] + p


def sign_p(k: int, n: int) -> float:
    from math import comb
    return sum(comb(n, j) for j in range(k, n + 1)) / 2 ** n if n else 1.0


def money(c: float) -> str:
    sgn = "-" if c < 0 else ""
    c = abs(int(round(c)))
    g, s, cp = c // 10000, (c // 100) % 100, c % 100
    if g:
        return f"{sgn}{g}g {s}s"
    if s:
        return f"{sgn}{s}s {cp}c"
    return f"{sgn}{cp}c"


def pct(x: float) -> str:
    return f"{(np.exp(x) - 1) * 100:+.1f}%"


# ---------------------------------------------------------------------------------------------------------- the trade test
def triggers(lp: np.ndarray, k: int, X: float, h: int, quiet: bool, target: int = 0,
             hours_ok: np.ndarray | None = None) -> pd.DataFrame:
    """Every non-overlapping trigger of the signal on house `target` (index): good, hour, direction, outcome."""
    ck = kchange(lp, k)
    o = np.delete(ck, target, axis=0)
    up = np.sum(o > X, axis=0)
    dn = np.sum(o < -X, axis=0)
    med = np.nanmedian(o, axis=0)
    own = ck[target]
    f = fchange(lp[target], h)
    d = np.where(up >= MIN_HOUSES, 1, np.where(dn >= MIN_HOUSES, -1, 0))
    d = np.where((up >= MIN_HOUSES) & (dn >= MIN_HOUSES), 0, d)
    fire = (d != 0) & ~np.isnan(own) & ~np.isnan(f)
    if quiet:
        fire &= np.abs(own) < X / 2
    if hours_ok is not None:
        fire &= hours_ok[None, :]
    rows = []
    for g in range(lp.shape[1]):
        last = -10 ** 9
        for t in np.flatnonzero(fire[g]):
            if t >= last + h:
                rows.append((g, t, int(d[g, t]), float(f[g, t]), float(med[g, t]), float(own[g, t]),
                             int(max(up[g, t], dn[g, t]))))
                last = t
    return pd.DataFrame(rows, columns=["g", "t", "dir", "f", "omed", "own", "nh"])


def score(tr: pd.DataFrame, base_up: np.ndarray, base_dn: np.ndarray, day: np.ndarray, rng, draws: int) -> dict:
    """Hit rate, ties, mean signed move, edge over the good's base rate; 90% range resampling market days."""
    if tr.empty:
        return {"n": 0}
    s = tr["dir"] * tr["f"]
    hit = (s > 0).astype(float)
    tie = (tr["f"] == 0).astype(float)
    base = np.where(tr["dir"] > 0, base_up[tr["g"]], base_dn[tr["g"]])
    edge = hit - base
    dd = day[tr["t"].to_numpy()]
    days, inv = np.unique(dd, return_inverse=True)

    def agg(ix):
        w = np.bincount(inv[ix] if ix is not None else inv, minlength=len(days))
        return w

    S = np.column_stack([np.bincount(inv, weights=v, minlength=len(days))
                         for v in (np.ones(len(s)), hit, tie, s.to_numpy(), edge, (s.to_numpy() > 0) | (tie > 0))])
    del agg
    bs = []
    for _ in range(draws):
        pick = S[rng.integers(0, len(days), len(days))].sum(axis=0)
        bs.append((pick[1] / pick[0], pick[3] / pick[0], pick[4] / pick[0]))
    bs = np.array(bs)
    q = lambda c: [float(np.percentile(bs[:, c], 5)), float(np.percentile(bs[:, c], 95))]  # noqa: E731
    nz = int((tr["f"] != 0).sum())
    k = int((s > 0).sum())
    return {"n": int(len(tr)), "days": int(len(days)), "hit": float(hit.mean()), "hit_90": q(0),
            "tie": float(tie.mean()), "hit_of_moved": k / nz if nz else float("nan"), "moved": nz,
            "sign_p_moved": sign_p(k, nz), "mean_signed": float(s.mean()), "mean_signed_90": q(1),
            "median_signed": float(s.median()), "edge": float(edge.mean()), "edge_90": q(2),
            "base": float(np.mean(base))}


def base_rates(lp: np.ndarray, h: int, hours: np.ndarray, target: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """per good: share of the hours in `hours` (bool) whose h-hour move on the target was up, and down."""
    f = fchange(lp[target], h)[:, hours]
    ok = ~np.isnan(f)
    n = np.maximum(ok.sum(axis=1), 1)
    return (np.nansum(f > 0, axis=1) / n), (np.nansum(f < 0, axis=1) / n)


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

    ids, name = names_ids(a.data)
    groups: dict[str, list[int]] = {}
    for g, names in (("raid kit", RAID_KIT), ("enchanting", ENCHANTING), ("leather", leathers()), ("cloth", CLOTH)):
        groups[g] = [ids[n] for n in names if n in ids]
    top = top_traded(a.data, INDEX_TOP)
    named = {i for v in groups.values() for i in v}
    groups["top traded"] = [i for i in top[:TOP] if i not in named]
    want = set(named) | set(top)
    df = read_rows(a.data, a.archives, want)
    print(f"# rows {len(df):,}; UTC {df['t'].min():%Y-%m-%d %H:00} to {df['t'].max():%Y-%m-%d %H:00}")

    # ---- alignment: snapshot minutes across houses, gaps per house
    snap = df.drop_duplicates(["house", "exact"])[["house", "exact", "t"]]
    per_hour = snap.groupby("t")["exact"].agg(["min", "max", "size"])
    spread = (per_hour["max"] - per_hour["min"]).dt.total_seconds() / 60
    idx = pd.date_range(df["t"].min(), df["t"].max(), freq="h")
    print("\n## Alignment")
    print(f"  UTC hours in the span: {len(idx)}; hours with a snapshot on any house: {len(per_hour)}")
    print(f"  spread of the snapshot minute across the houses within an hour: median {spread.median():.0f} min, "
          f"95th pct {spread.quantile(.95):.0f}, max {spread.max():.0f}; hours with two snapshots on a house: "
          f"{int((snap.groupby(['house', 't']).size() > 1).sum())}")
    present = snap.drop_duplicates(["house", "t"]).pivot_table(index="t", columns="house", values="exact",
                                                                 aggfunc="size").reindex(idx).notna()
    cov = {int(h): int(present[h].sum()) for h in HOUSES}
    all7 = int(present.all(axis=1).sum())
    only = {int(h): int((present[h] & ~present.drop(columns=h).any(axis=1)).sum()) for h in HOUSES}
    miss_alone = {int(h): int((~present[h] & present.drop(columns=h).sum(axis=1).ge(4)).sum()) for h in HOUSES}
    print(f"  hours present per house: {cov}; all seven: {all7}")
    print(f"  hours a house is missing while 4+ others are present: {miss_alone}")
    size = df.groupby(["house", "t"])["n"].sum().groupby("house").median()
    print("  median listings a snapshot over the goods read (a house's size): " +
          ", ".join(f"{int(h)} {int(v):,}" for h, v in size.items()))
    out["alignment"] = {"span_h": len(idx), "spread_med": float(spread.median()), "spread_p95":
                        float(spread.quantile(.95)), "present": cov, "all7": all7, "missing_alone": miss_alone,
                        "only": only}

    # ---- liquidity filter
    stats = df.groupby(["house", "item"]).agg(nmed=("n", "median"), seen=("t", "nunique"))
    ok_items = []
    for i in sorted(want):
        try:
            s = stats.xs(i, level="item")
        except KeyError:
            continue
        if len(s) == len(HOUSES) and (s["nmed"] >= MIN_N).all() and (s["seen"] >= MIN_SEEN * len(idx)).all():
            ok_items.append(i)
    items = ok_items
    gof = {}
    for g, v in groups.items():
        for i in v:
            if i in items and i not in gof:
                gof[i] = g
    for i in items:
        gof.setdefault(i, "index only")
    kept = defaultdict(int)
    for i in items:
        kept[gof[i]] += 1
    print(f"\n## Goods kept (liquid on all seven houses): {len(items)} -- " +
          ", ".join(f"{g} {kept[g]}/{len(groups.get(g, []))}" if g in groups else f"{g} {kept[g]}" for g in
                    list(groups) + ["index only"]))
    print("  " + "; ".join(f"{g}: " + ", ".join(name.get(i, str(i)) for i in items if gof[i] == g)
                           for g in ("raid kit", "enchanting", "leather", "cloth")))
    out["goods"] = {g: [name.get(i, str(i)) for i in items if gof[i] == g] for g in set(gof.values())}

    day = np.array([(t - pd.Timedelta(hours=10)).strftime("%Y-%m-%d") for t in idx])
    udays = sorted(set(day))
    half = udays[len(udays) // 2]
    train_h = day < half
    test_h = ~train_h
    print(f"  market days {udays[0]} to {udays[-1]} ({len(udays)}); learn < {half} <= test")
    out["split"] = {"first": udays[0], "last": udays[-1], "test_from": half}

    for col in ("min", "mkt"):
        lp = cube(df, col, items, idx)
        res = analyse(lp, items, gof, name, idx, day, train_h, test_h, rng, a.draws, col, verbose=(col == "min"))
        out[col] = res
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, default=float)


def analyse(lp, items, gof, name, idx, day, train_h, test_h, rng, draws, col, verbose=True) -> dict:
    res: dict = {}
    print(f"\n# ================================ column `{col}` ================================")
    r = kchange(lp, 1)
    rz = zscore(r)
    t114 = HOUSES.index(PRIMARY)
    gidx = defaultdict(list)
    for k, i in enumerate(items):
        gidx[gof[i]].append(k)

    # ---- the house price index (10%-trimmed mean over goods of the hourly change)
    cnt = np.sum(~np.isnan(r), axis=1)
    # (a median would read 0 in most hours: more than half the goods' floors do not move in a given hour)
    hidx = np.where(cnt >= 0.5 * len(items), trimmed_mean(np.clip(r, -0.5, 0.5), axis=1), np.nan)  # (house, hour)
    if verbose:
        print("\n   house index: share of hours it is exactly 0, by house: " + ", ".join(
            f"{h} {np.mean(hidx[k][~np.isnan(hidx[k])] == 0):.0%}" for k, h in enumerate(HOUSES)))

    # ---- 1. cross-correlation
    print("\n## 1. Lead-lag correlation of hourly log changes, corr(others' median at t-L, 114 at t), z per good")
    print("   L>0: the others lead; L<0: 114 leads. 90% range resamples market days.")
    o = others_median(rz, t114)
    own = rz[t114]
    rows = []
    for L in range(-LAGS, LAGS + 1):
        if L >= 0:
            aa, bb = o[:, :o.shape[1] - L], own[:, L:]
            dd = day[L:]
        else:
            aa, bb = o[:, -L:], own[:, :own.shape[1] + L]
            dd = day[:len(day) + L]
        c, lo, hi, n = pooled_corr(aa, bb, dd, rng, draws // 4 if abs(L) > 6 else draws)
        rows.append((L, c, lo, hi, n))
    # the same for the price index (one series)
    io = others_median(hidx[:, None, :], t114)[0]
    i114 = hidx[t114]
    irows = {}
    for L in range(-LAGS, LAGS + 1):
        if L >= 0:
            x, y = io[:len(io) - L], i114[L:]
        else:
            x, y = io[-L:], i114[:len(i114) + L]
        m = ~np.isnan(x) & ~np.isnan(y)
        irows[L] = float(np.corrcoef(x[m], y[m])[0, 1]) if m.sum() > 10 else float("nan")
    # own autocorrelation of 114 (the mean reversion that colours lag 1)
    ac = {}
    for L in (1, 2, 3, 6, 24):
        c, *_ = pooled_corr(own[:, :-L], own[:, L:], day[L:], rng, 50)
        ac[L] = c
    if verbose:
        print("     L    goods corr  [90%]            n      index corr")
        for L, c, lo, hi, n in rows:
            if abs(L) <= 6 or L in (-24, -12, 12, 24) or abs(L) in (8, 10):
                print(f"   {L:+3d}   {c:+.3f}  [{lo:+.3f}, {hi:+.3f}]  {n:7d}   {irows[L]:+.3f}")
        print("   114's own autocorrelation of hourly changes: " + ", ".join(f"lag {L} {c:+.3f}" for L, c in ac.items()))
    lead = sum(c for L, c, *_ in rows if 1 <= L <= 6)
    lag = sum(c for L, c, *_ in rows if -6 <= L <= -1)
    print(f"   sum over lags 1-6: others lead {lead:+.3f}; 114 leads {lag:+.3f}; lag 0 {rows[LAGS][1]:+.3f}")
    res["xcorr"] = {L: {"c": c, "lo": lo, "hi": hi, "n": n, "index": irows[L]} for L, c, lo, hi, n in rows}
    res["autocorr114"] = ac

    # per group at lags 0..3
    print("   by group (lags 0, 1, 2, 3, and -1):")
    for g, ks in gidx.items():
        vals = []
        for L in (0, 1, 2, 3, -1):
            if L >= 0:
                c, lo, hi, _ = pooled_corr(o[ks, :o.shape[1] - L], own[ks, L:], day[L:], rng, 200)
            else:
                c, lo, hi, _ = pooled_corr(o[ks, 1:], own[ks, :-1], day[:-1], rng, 200)
            vals.append(f"{c:+.3f} [{lo:+.2f},{hi:+.2f}]")
        print(f"     {g:12s} ({len(ks):2d}): " + "  ".join(vals))

    # ---- 2. Granger-style panel
    print(f"\n## 2. Granger-style panel: r_house,t on its own lags 1-{P} and the other houses' median lags 1-{P}")
    print("   z-scored changes, house x good fixed effects, clustered by market day; Wald test of the others' lags")
    gr = {}
    Ys, Xs, Gs, Cs = [], [], [], []
    for hk, h in enumerate(HOUSES):
        oh = others_median(rz, hk)
        y, X, gi, dd = granger_rows(rz, oh, rz[hk], day, P)
        beta, V, G = ols_cluster(y, X, gi, dd)
        W, p = wald(beta, V, list(range(P, 2 * P)))
        s = beta[P:].sum()
        se = float(np.sqrt(np.ones(P) @ V[P:, P:] @ np.ones(P)))
        gr[h] = {"others_sum": float(s), "se": se, "W": W, "p": p, "own": [float(b) for b in beta[:P]],
                 "n": int(len(y)), "days": G}
        Ys.append(y)
        Xs.append(X)
        Gs.append(gi + hk * 10000)
        Cs.append(dd)
        if verbose or h == PRIMARY:
            print(f"   target {h}: others' lags sum {s:+.3f} (se {se:.3f}), Wald {W:6.1f}, p {p:.2g}; own lags "
                  + " ".join(f"{b:+.3f}" for b in beta[:P]) + f"; n {len(y):,}")
    beta, V, G = ols_cluster(np.concatenate(Ys), np.concatenate(Xs), np.concatenate(Gs), np.concatenate(Cs))
    W, p = wald(beta, V, list(range(P, 2 * P)))
    se = float(np.sqrt(np.ones(P) @ V[P:, P:] @ np.ones(P)))
    print(f"   stacked (all seven, house x good FE): others' lags {' '.join(f'{b:+.3f}' for b in beta[P:])}, sum "
          f"{beta[P:].sum():+.3f} (se {se:.3f}), Wald {W:.1f}, p {p:.2g}")
    gr["stacked"] = {"others": [float(b) for b in beta[P:]], "sum": float(beta[P:].sum()), "se": se, "W": W, "p": p}
    # reverse: others' median on its own lags and 114's lags
    o114 = others_median(rz, t114)
    y, X, gi, dd = granger_rows(rz, rz[t114], o114, day, P)
    beta, V, G = ols_cluster(y, X, gi, dd)
    W, p = wald(beta, V, list(range(P, 2 * P)))
    se = float(np.sqrt(np.ones(P) @ V[P:, P:] @ np.ones(P)))
    print(f"   reverse (others' median on 114's lags): sum {beta[P:].sum():+.3f} (se {se:.3f}), Wald {W:.1f}, "
          f"p {p:.2g}")
    gr["reverse"] = {"sum": float(beta[P:].sum()), "se": se, "W": W, "p": p}
    # pairwise: does house A's lags add to house B (own lags controlled)
    pair = np.full((len(HOUSES), len(HOUSES)), np.nan)
    pairt = np.full_like(pair, np.nan)
    for bk in range(len(HOUSES)):
        for ak in range(len(HOUSES)):
            if ak == bk:
                continue
            y, X, gi, dd = granger_rows(rz, rz[ak], rz[bk], day, P)
            beta, V, _ = ols_cluster(y, X, gi, dd)
            se = float(np.sqrt(np.ones(P) @ V[P:, P:] @ np.ones(P)))
            pair[ak, bk] = beta[P:].sum()
            pairt[ak, bk] = beta[P:].sum() / se
    if verbose:
        print("   pairwise: sum of house A's lag coefficients on house B (row A leads column B), t in brackets")
        print("          " + " ".join(f"{h:>13d}" for h in HOUSES))
        for ak, h in enumerate(HOUSES):
            print(f"   {h:4d}  " + " ".join("            -" if ak == bk else
                                           f"{pair[ak, bk]:+.3f} [{pairt[ak, bk]:+4.1f}]"
                                           for bk in range(len(HOUSES))))
    outl = np.nanmean(pair, axis=1)
    inl = np.nanmean(pair, axis=0)
    print("   net lead (mean out - mean in): " + ", ".join(f"{h} {outl[k] - inl[k]:+.3f}"
                                                         for k, h in enumerate(HOUSES)))
    gr["pairwise"] = {f"{HOUSES[a]}->{HOUSES[b]}": [float(pair[a, b]), float(pairt[a, b])]
                      for a in range(len(HOUSES)) for b in range(len(HOUSES)) if a != b}
    gr["net_lead"] = {int(h): float(outl[k] - inl[k]) for k, h in enumerate(HOUSES)}
    res["granger"] = gr

    # ---- 2b. out of sample: does the others' state add to 114's own past, fitted on the first half?
    print("\n## 2b. Out of sample (fit on the first half, read on the second): next-hour change of the target")
    print("   features: own lags 1-3, own deviation from its trailing 24 h mean (A); + others' median lags 1-3 (B);")
    print("   + others' median deviation from their trailing 24 h means (C). Raw log changes, clipped at +-0.5.")
    print("   R2 is out of sample; 'top decile' = the 10% of test hours with the largest |prediction|: share moved")
    print("   the predicted way among those that moved, and the mean signed move")
    oos = {}
    for hk, h in enumerate(HOUSES):
        o_ = oos_compare(lp, hk, day, train_h, test_h, rng, draws)
        oos[h] = o_
        if verbose or h == PRIMARY:
            print(f"   target {h}: R2 A {o_['A']['r2']:+.4f}, B {o_['B']['r2']:+.4f}, C {o_['C']['r2']:+.4f}; "
                  f"C - A {o_['C_minus_A']:+.4f} [{o_['C_minus_A_90'][0]:+.4f}, {o_['C_minus_A_90'][1]:+.4f}]; "
                  f"others' dev coef {o_['coef_odev']:+.3f}, own dev {o_['coef_dev']:+.3f}; top decile A "
                  f"{o_['A']['top_hit']:.0%} {pct(o_['A']['top_signed'])}, C {o_['C']['top_hit']:.0%} "
                  f"{pct(o_['C']['top_signed'])}")
    res["oos"] = oos

    # ---- 2c. the house price index alone (one series per house)
    print("\n## 2c. The house price index (trimmed mean hourly change over the kept goods): Granger, clustered by day")
    ihz = hidx
    io_ = others_median(ihz[:, None, :], t114)
    y, X, gi, dd = granger_rows(None, io_[0][None], ihz[t114][None], day, P)
    beta, V, G = ols_cluster(y, X, gi, dd)
    W, p = wald(beta, V, list(range(P, 2 * P)))
    print(f"   114 on own lags {' '.join(f'{b:+.3f}' for b in beta[:P])} and the others' index lags "
          f"{' '.join(f'{b:+.3f}' for b in beta[P:])}: Wald {W:.1f}, p {p:.2g}, n {len(y)}")
    # the same with hour-of-day fixed effects (the daily cycle that every house shares)
    yy_, XX_, _, dd2 = granger_rows(None, io_[0][None], ihz[t114][None], day, P)
    hours_of = np.array([t.hour for t in idx])
    tt = hour_rows(ihz[t114], io_[0], P)
    bh, Vh, _ = ols_cluster(yy_, XX_, hours_of[tt], dd2)
    Wh, ph = wald(bh, Vh, list(range(P, 2 * P)))
    print(f"   with hour-of-day fixed effects: the others' index lags {' '.join(f'{b:+.3f}' for b in bh[P:])}, "
          f"Wald {Wh:.1f}, p {ph:.2g}")
    y, X, gi, dd = granger_rows(None, ihz[t114][None], io_[0][None], day, P)
    beta2, V2, _ = ols_cluster(y, X, gi, dd)
    W2, p2 = wald(beta2, V2, list(range(P, 2 * P)))
    print(f"   reverse, others' index on 114's lags {' '.join(f'{b:+.3f}' for b in beta2[P:])}: Wald {W2:.1f}, "
          f"p {p2:.2g}")
    ac_o = [float(np.corrcoef(io_[0][:-L][m], io_[0][L:][m])[0, 1]) for L in (1, 2)
            for m in [~np.isnan(io_[0][:-L]) & ~np.isnan(io_[0][L:])]]
    print(f"   the others' index autocorrelation at lags 1 and 2: {ac_o[0]:+.3f}, {ac_o[1]:+.3f} (a common factor"
          f" that persists shows up as a 'lead' at lag 1 in the correlation table)")
    # out of sample on the index: fit on the first half, the next hour's 114 index change on the second
    yy = np.full_like(ihz[t114], np.nan)
    yy[:-1] = ihz[t114][1:]
    Xi = np.column_stack([ihz[t114], io_[0]])
    oki = ~np.isnan(yy) & np.all(~np.isnan(Xi), axis=1)
    r2s = {}
    for nm, cols in (("own", [0]), ("own+others", [0, 1])):
        trm, tem = oki & train_h, oki & test_h
        A_ = np.column_stack([np.ones(trm.sum()), Xi[trm][:, cols]])
        b_ = np.linalg.lstsq(A_, yy[trm], rcond=None)[0]
        pr_ = np.column_stack([np.ones(tem.sum()), Xi[tem][:, cols]]) @ b_
        yt_ = yy[tem]
        r2s[nm] = float(1 - np.sum((yt_ - pr_) ** 2) / np.sum((yt_ - yt_.mean()) ** 2))
        r2s[nm + "_sign"] = float((np.sign(pr_) == np.sign(yt_))[yt_ != 0].mean())
    print(f"   out of sample, the next hour of 114's index: R2 own lag {r2s['own']:+.3f}, with the others' "
          f"{r2s['own+others']:+.3f}; sign right (moved hours) {r2s['own_sign']:.0%} and {r2s['own+others_sign']:.0%}"
          f"; a typical hourly index move is {pct(float(np.nanmedian(np.abs(ihz[t114]))))} in size")
    res["index_oos"] = r2s
    res["index_granger"] = {"others": [float(b) for b in beta[P:]], "W": W, "p": p, "hod_others":
                            [float(b) for b in bh[P:]], "W_hod": Wh, "p_hod": ph,
                            "reverse": [float(b) for b in beta2[P:]], "W_rev": W2, "p_rev": p2, "ac_others": ac_o}

    # ---- 3. held-out trading test
    print(f"\n## 3. Held-out trading test on 114: {MIN_HOUSES}+ other houses moved more than X over the last k hours")
    print("   learn X, k on the first half (largest mean signed move, 25+ triggers), read once on the second half")
    trade = {}
    for quiet in (False, True):
        for h in H_GRID:
            bu, bd = base_rates(lp, h, train_h, t114)
            best = None
            grid_rows = []
            for k in K_GRID:
                for X in X_GRID:
                    tr = triggers(lp, k, X, h, quiet, t114, train_h)
                    if len(tr) < MIN_TRIG:
                        continue
                    s = (tr["dir"] * tr["f"]).mean()
                    grid_rows.append((k, X, len(tr), s))
                    if best is None or s > best[3]:
                        best = (k, X, len(tr), s)
            if best is None:
                continue
            k, X, ntr, s_tr = best
            tu, td = base_rates(lp, h, test_h, t114)
            te = triggers(lp, k, X, h, quiet, t114, test_h)
            sc = score(te, tu, td, day, rng, draws)
            tr_sc = score(triggers(lp, k, X, h, quiet, t114, train_h), bu, bd, day, rng, 100)
            key = f"{'quiet' if quiet else 'any'}_h{h}"
            trade[key] = {"k": k, "X": X, "train": tr_sc, "test": sc}
            tag = "114 quiet" if quiet else "any 114"
            if sc.get("n"):
                print(f"   {tag:9s} h={h:2d}: learned k={k:2d} X={X:.0%} (train n {ntr}, signed {pct(s_tr)}, hit "
                      f"{tr_sc['hit']:.0%}) -> test n {sc['n']} on {sc['days']} days: hit {sc['hit']:.0%} "
                      f"[{sc['hit_90'][0]:.0%}, {sc['hit_90'][1]:.0%}], unchanged {sc['tie']:.0%}, of moved "
                      f"{sc['hit_of_moved']:.0%} (p {sc['sign_p_moved']:.2g}), base {sc['base']:.0%}, edge "
                      f"{sc['edge']:+.0%} [{sc['edge_90'][0]:+.0%}, {sc['edge_90'][1]:+.0%}], signed "
                      f"{pct(sc['mean_signed'])} [{pct(sc['mean_signed_90'][0])}, {pct(sc['mean_signed_90'][1])}]")
            else:
                print(f"   {tag:9s} h={h:2d}: learned k={k} X={X:.0%}, no test triggers")
    res["trade"] = trade

    # the rule as the question words it, fixed before any reading: 4+ other houses moved 10% in 6 hours, 114 quiet
    allh = np.ones(len(day), bool)
    print("\n   the question's own rule, not learned (k = 6, X = 10%, 114 quiet), every market day:")
    pre = {}
    for h in (3, 6, 12, 24):
        tu, td = base_rates(lp, h, allh, t114)
        sc = score(triggers(lp, 6, 0.10, h, True, t114, allh), tu, td, day, rng, draws)
        pre[h] = sc
        if sc.get("n"):
            print(f"     h={h:2d}: n {sc['n']} on {sc['days']} days, hit {sc['hit']:.0%} [{sc['hit_90'][0]:.0%}, "
                  f"{sc['hit_90'][1]:.0%}], of moved {sc['hit_of_moved']:.0%}, base {sc['base']:.0%}, edge "
                  f"{sc['edge']:+.0%} [{sc['edge_90'][0]:+.0%}, {sc['edge_90'][1]:+.0%}], signed "
                  f"{pct(sc['mean_signed'])}, median {pct(sc['median_signed'])}")
    res["prespecified_k6_X10"] = pre
    for quiet in (True, False):
        te = triggers(lp, 6, 0.10, 6, quiet, t114, allh)
        te["group"] = [gof[items[g]] for g in te["g"]]
        price = np.exp(lp[t114])
        te["gold"] = [d_ * (np.exp(f_) - 1) * price[g, t] * QTY.get(gof[items[g]], 10)
                      for d_, f_, g, t in zip(te["dir"], te["f"], te["g"], te["t"])]
        tu, td = base_rates(lp, 6, allh, t114)
        print(f"     by group, h = 6, {'114 quiet' if quiet else 'any 114'} (gold: signed move x 114's floor x his "
              f"quantity, a trigger):")
        bygrp = {}
        for g, sub in te.groupby("group"):
            sc = score(sub.reset_index(drop=True), tu, td, day, rng, 300)
            bygrp[g] = {**sc, "gold_mean": float(sub["gold"].mean()), "gold_median": float(sub["gold"].median())}
            print(f"       {g:12s}: n {sc['n']:3d}, of moved {sc['hit_of_moved']:.0%}, edge {sc['edge']:+.0%} "
                  f"[{sc['edge_90'][0]:+.0%}, {sc['edge_90'][1]:+.0%}], signed {pct(sc['mean_signed'])} "
                  f"(median {pct(sc['median_signed'])}), gold mean {money(sub['gold'].mean())}, median "
                  f"{money(sub['gold'].median())}")
        res[f"prespecified_groups_{'quiet' if quiet else 'any'}"] = bygrp

    # the full grid on the test half, quiet variant (so the reader sees whether any cell works at all)
    if verbose:
        print("\n   every cell on the test half (quiet variant, h = 6): k x X -> n, hit of moved, mean signed")
        tu, td = base_rates(lp, 6, test_h, t114)
        cells = {}
        for k in K_GRID:
            line = []
            for X in X_GRID:
                te = triggers(lp, k, X, 6, True, t114, test_h)
                if te.empty:
                    line.append("       -          ")
                    continue
                s = te["dir"] * te["f"]
                nz = (te["f"] != 0).sum()
                hm = (s > 0).sum() / nz if nz else float("nan")
                cells[f"k{k}_X{X}"] = [int(len(te)), float(hm), float(s.mean())]
                line.append(f"{len(te):4d} {hm:4.0%} {pct(s.mean()):>7s}")
            print(f"     k={k:2d}: " + " | ".join(line))
        res["test_grid_quiet_h6"] = cells

    # by group and direction, on the test half, at the learned cell of quiet h=6
    best6 = trade.get("quiet_h6")
    if best6:
        te = triggers(lp, best6["k"], best6["X"], 6, True, t114, test_h)
        te["group"] = [gof[items[g]] for g in te["g"]]
        print(f"   quiet h=6 at the learned k={best6['k']} X={best6['X']:.0%}, test half, by group and direction:")
        for (g, d), sub in te.groupby(["group", "dir"]):
            s = sub["dir"] * sub["f"]
            nz = (sub["f"] != 0).sum()
            print(f"     {g:12s} {'up' if d > 0 else 'down':4s}: n {len(sub):3d}, hit of moved "
                  f"{((s > 0).sum() / nz if nz else float('nan')):.0%}, unchanged {(sub['f'] == 0).mean():.0%}, "
                  f"signed {pct(s.mean())}")
        # gold for his quantities: signed move x floor x quantity
        price = np.exp(lp[t114])
        te["gold"] = [te_dir * (np.exp(fv) - 1) * price[g, t] * QTY.get(gof[items[g]], 10)
                      for te_dir, fv, g, t in zip(te["dir"], te["f"], te["g"], te["t"])]
        ndays = len(set(day[test_h]))
        res["gold_quiet_h6"] = {"per_trigger_mean": float(te["gold"].mean()), "per_trigger_median":
                                float(te["gold"].median()), "triggers_per_day": len(te) / ndays,
                                "total_per_day": float(te["gold"].sum() / ndays)}
        print(f"   in gold (his quantities, {QTY}): mean {money(te['gold'].mean())} a trigger, median "
              f"{money(te['gold'].median())}; {len(te) / ndays:.1f} triggers a day over all kept goods; "
              f"{money(te['gold'].sum() / ndays)} a day if he acted on every one")

    # ---- raid-unlock days left out (quiet, h = 6), and the index
    nr = np.array([d not in RAID_DAYS for d in day])
    for h in (3, 6):
        b = trade.get(f"quiet_h{h}")
        if not b:
            continue
        tu, td = base_rates(lp, h, test_h & nr, t114)
        te = triggers(lp, b["k"], b["X"], h, True, t114, test_h & nr)
        sc = score(te, tu, td, day, rng, draws)
        if sc.get("n"):
            print(f"   without the raid-unlock market days (Dec 8-10), quiet h={h}: n {sc['n']}, hit "
                  f"{sc['hit']:.0%}, of moved {sc['hit_of_moved']:.0%}, edge {sc['edge']:+.0%} "
                  f"[{sc['edge_90'][0]:+.0%}, {sc['edge_90'][1]:+.0%}], signed {pct(sc['mean_signed'])}")
            res[f"no_raid_quiet_h{h}"] = sc

    # ---- reverse direction and each house as the target: the same learned rule, quiet, h = 6
    print("\n## 4. The same held-out test with each house as the target (quiet, h = 6; X and k learned per house)")
    per_house = {}
    for hk, hh in enumerate(HOUSES):
        bu, bd = base_rates(lp, 6, train_h, hk)
        best = None
        for k in K_GRID:
            for X in X_GRID:
                tr = triggers(lp, k, X, 6, True, hk, train_h)
                if len(tr) >= MIN_TRIG:
                    s = (tr["dir"] * tr["f"]).mean()
                    if best is None or s > best[2]:
                        best = (k, X, s)
        if not best:
            continue
        tu, td = base_rates(lp, 6, test_h, hk)
        sc = score(triggers(lp, best[0], best[1], 6, True, hk, test_h), tu, td, day, rng, 300)
        per_house[hh] = {"k": best[0], "X": best[1], **sc}
        if sc.get("n"):
            print(f"   target {hh}: k={best[0]:2d} X={best[1]:.0%}: test n {sc['n']}, hit {sc['hit']:.0%}, of moved "
                  f"{sc['hit_of_moved']:.0%}, unchanged {sc['tie']:.0%}, edge {sc['edge']:+.0%} "
                  f"[{sc['edge_90'][0]:+.0%}, {sc['edge_90'][1]:+.0%}], signed {pct(sc['mean_signed'])}")
    res["per_house_quiet_h6"] = per_house

    # does 114 alone lead the others? signal: 114 moved > X in k hours; outcome: the others' median over h
    print("\n   114 as the leader: 114 moved more than X in k hours, the others' median had not (within X/2);")
    print("   outcome: the others' median change over the next 6 hours (learned on the first half)")
    om = np.stack([np.nanmedian(np.delete(lp, t114, axis=0) - np.nanmedian(np.delete(lp, t114, axis=0), axis=-1,
                                                                            keepdims=True), axis=0)])
    # the others' median log level (each house centred on its own mean, so levels do not mix)
    lead_lp = np.concatenate([om, lp[t114][None]], axis=0)       # index 0: others' median, 1: 114
    best = None
    for k in K_GRID:
        for X in X_GRID:
            tr = rev_triggers(lead_lp, k, X, 6, train_h)
            if len(tr) >= MIN_TRIG:
                s = (tr["dir"] * tr["f"]).mean()
                if best is None or s > best[2]:
                    best = (k, X, s, len(tr))
    if best:
        tu, td = base_rates(lead_lp, 6, test_h, 0)
        sc = score(rev_triggers(lead_lp, best[0], best[1], 6, test_h), tu, td, day, rng, 300)
        print(f"   learned k={best[0]} X={best[1]:.0%} (train n {best[3]}, signed {pct(best[2])}) -> test n "
              f"{sc.get('n', 0)}, hit {sc.get('hit', float('nan')):.0%}, of moved "
              f"{sc.get('hit_of_moved', float('nan')):.0%}, edge {sc.get('edge', float('nan')):+.0%} "
              f"[{sc.get('edge_90', [np.nan] * 2)[0]:+.0%}, {sc.get('edge_90', [np.nan] * 2)[1]:+.0%}], signed "
              f"{pct(sc.get('mean_signed', float('nan')))}")
        res["reverse_trade"] = {"k": best[0], "X": best[1], **sc}
    return res


def trailing_dev(lp: np.ndarray, w: int = 24, need: int = 16) -> np.ndarray:
    """lp_t minus the mean of lp over t-w..t-1 (only the past), NaN with fewer than `need` of the w hours."""
    x = np.where(np.isnan(lp), 0.0, lp)
    c = (~np.isnan(lp)).astype(float)
    cs = np.concatenate([np.zeros(lp.shape[:-1] + (1,)), np.cumsum(x, axis=-1)], axis=-1)
    cc = np.concatenate([np.zeros(lp.shape[:-1] + (1,)), np.cumsum(c, axis=-1)], axis=-1)
    T = lp.shape[-1]
    out = np.full_like(lp, np.nan)
    for t in range(w, T):
        n = cc[..., t] - cc[..., t - w]
        m = (cs[..., t] - cs[..., t - w]) / np.where(n > 0, n, np.nan)
        out[..., t] = np.where(n >= need, lp[..., t] - m, np.nan)
    return out


def oos_compare(lp: np.ndarray, hk: int, day: np.ndarray, train_h: np.ndarray, test_h: np.ndarray, rng,
                draws: int) -> dict:
    """Next-hour change of house hk: own past (A), + others' lagged changes (B), + others' deviation (C)."""
    r = np.clip(kchange(lp, 1), -0.5, 0.5)
    dev = np.clip(trailing_dev(lp), -1, 1)
    o = others_median(r, hk)
    od = others_median(dev, hk)
    y = np.full_like(r[hk], np.nan)
    y[:, :-1] = r[hk][:, 1:]                       # the change from t to t+1, features as of t
    feats = {"lag1": r[hk], "lag2": np.roll(r[hk], 1, axis=1), "lag3": np.roll(r[hk], 2, axis=1), "dev": dev[hk],
             "o1": o, "o2": np.roll(o, 1, axis=1), "o3": np.roll(o, 2, axis=1), "odev": od}
    for k in ("lag2", "lag3", "o2", "o3"):
        feats[k][:, :3] = np.nan
    sets = {"A": ["lag1", "lag2", "lag3", "dev"], "B": ["lag1", "lag2", "lag3", "dev", "o1", "o2", "o3"],
            "C": ["lag1", "lag2", "lag3", "dev", "o1", "o2", "o3", "odev"]}
    allf = sets["C"]
    F = np.stack([feats[k] for k in allf], axis=-1)
    ok = ~np.isnan(y) & np.all(~np.isnan(F), axis=-1)
    tr = ok & train_h[None, :]
    te = ok & test_h[None, :]
    out: dict = {}
    preds = {}
    for name_, cols in sets.items():
        ix = [allf.index(c) for c in cols]
        Xtr = np.column_stack([np.ones(tr.sum()), F[tr][:, ix]])
        b = np.linalg.lstsq(Xtr, y[tr], rcond=None)[0]
        Xte = np.column_stack([np.ones(te.sum()), F[te][:, ix]])
        pr = Xte @ b
        preds[name_] = pr
        yt = y[te]
        r2 = 1 - np.sum((yt - pr) ** 2) / np.sum((yt - yt.mean()) ** 2)
        cut = np.quantile(np.abs(pr), 0.9)
        top = np.abs(pr) >= cut
        s = np.sign(pr[top]) * yt[top]
        moved = yt[top] != 0
        out[name_] = {"r2": float(r2), "top_hit": float((s[moved] > 0).mean()) if moved.any() else float("nan"),
                      "top_signed": float(s.mean()), "n": int(te.sum())}
        if name_ == "C":
            out["coef_odev"] = float(b[1 + allf.index("odev")])
            out["coef_dev"] = float(b[1 + allf.index("dev")])
    yt = y[te]
    dd = day[np.nonzero(te)[1]]
    days, inv = np.unique(dd, return_inverse=True)
    ea = np.bincount(inv, weights=(yt - preds["A"]) ** 2, minlength=len(days))
    ec = np.bincount(inv, weights=(yt - preds["C"]) ** 2, minlength=len(days))
    tot = np.bincount(inv, weights=(yt - yt.mean()) ** 2, minlength=len(days))
    bs = []
    for _ in range(draws):
        pk = rng.integers(0, len(days), len(days))
        bs.append((ea[pk].sum() - ec[pk].sum()) / tot[pk].sum())
    out["C_minus_A"] = out["C"]["r2"] - out["A"]["r2"]
    out["C_minus_A_90"] = [float(np.percentile(bs, 5)), float(np.percentile(bs, 95))]
    return out


def rev_triggers(ll: np.ndarray, k: int, X: float, h: int, hours_ok: np.ndarray) -> pd.DataFrame:
    """114 (row 1) moved more than X over k hours while the others' median (row 0) moved within X/2."""
    c = kchange(ll, k)
    f = fchange(ll[0], h)
    d = np.where(c[1] > X, 1, np.where(c[1] < -X, -1, 0))
    fire = (d != 0) & (np.abs(c[0]) < X / 2) & ~np.isnan(f) & hours_ok[None, :]
    rows = []
    for g in range(ll.shape[1]):
        last = -10 ** 9
        for t in np.flatnonzero(fire[g]):
            if t >= last + h:
                rows.append((g, t, int(d[g, t]), float(f[g, t])))
                last = t
    return pd.DataFrame(rows, columns=["g", "t", "dir", "f"])


if __name__ == "__main__":
    main()
