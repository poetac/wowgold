#!/usr/bin/env python3
"""The swarm's one scorer: every model is judged here, the same way (rules in research/swarm/README.md).

A model is one Python file:

    NAME = "bookkeeper-walls"            # short and unique
    HORIZONS = (6,)                      # the horizons (hours) it claims, from 1, 3, 6, 12: fewer claims, fewer tries
    def fit(history, static):            # optional: learn from the houses it may learn from; return anything
        ...
    def score(past, static, state):      # called at each decision hour with every row up to that hour, nothing later
        return pandas.Series             # index (house, item); higher = expected to rise more over the horizon

`past` and `history` are long tables, one row per (house, item, hour): house, item, t (hours since 2026-11-01 UTC),
n, qty, min, mkt, p10, p25, p50, d5, d10, d25, cost10, sold_lo, sold_hi, new_qty (docs/DATA.md says what each is).
`static` holds "recipes", "vendor" (what a merchant sells each good for) and "meta" (names, classes).

What is predicted: the log change of an item's market value (`mkt`, the mean of the cheapest 15% of units) on its
house from the decision hour to `horizon` hours later, minus the median change of that house's liquid items over the
same hours. Only liquid rows are scored (10+ listings, 50+ units at the decision hour).

What is reported, per horizon:
  ic            mean Spearman correlation of score and outcome across items, per house and hour
  ic_t          the same as a t statistic across decision hours (hours overlap, so read it as a screen, not a proof)
  ic_resid      the correlation left after the two first known effects are taken out of the score as straight
                lines: the item's gap to the same item on the other houses (`gap`) and its own change over the
                last 6 hours (`rev`). Kept for the record: the red team showed a bent version of a known effect
                still scores here.
  ic_binned     the stricter one: the correlation left inside fifths of each known effect, with a third added: the
                price against the item's own earlier hours (`usual`). This is "beyond known" on the board.
  top_net       a buy of the top tenth at the market value, sold `horizon` hours later after the house's cut (5%,
                15% on the neutral houses): median, and how often it won, against the same for every scored row
  top_hard      the same buy as a player could make it: one snapshot late, sold at the lowest listing, and only
                where 5+ units sat within 5% of the low and the good sold about one an hour
  bottom_fell   the sell side: how often the lowest listing of the bottom tenth fell 5% or more over the horizon,
                against every scored row
  by_house      ic per house

With --ranges (research/AGENDA.md, rule 7) each horizon also carries `ranges`, and nothing above changes:
  ic_t_hac, ic_binned_t_hac   the two t's with a Newey-West variance over `horizon` hours of overlap
  ic_item_swap, ic_binned_item_swap
                the ic and ic_binned against the same scores handed to other items of the house, the same swap at
                every hour: p_upper and z. A score that stays put lines up by chance with the slow part of the moves
                for hours at once, which the t across hours counts as many draws (measured on a synthetic market,
                tests/test_harness_planted.py: ic_binned_t passes |t| > 2 for about a third of such scores that
                know nothing, its Newey-West version for a fifth, ic_t for one in seven); the swap keeps that and
                stays honest (3%)
  ic_days       the ic of each market day by itself

Modes
  dev    leave one house out among the houses in --dev: fit on the others, score the one left out, pool
  exam   fit on --dev, score the houses in --vault (the orchestrator runs this once per frozen model, nobody else)

    PYTHONPATH=src python research/swarm/harness.py dev --model /tmp/swarm/work/x/model.py --dev /tmp/swarm/dev/arch \\
        --data /tmp/ds --out /tmp/swarm/work/x/results.json
"""
from __future__ import annotations

import argparse
import glob
import importlib.util
import json
import math
import os
import re
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

COLS = ["ts", "item", "n", "qty", "min", "mkt", "p10", "p25", "p50", "d5", "d10", "d25", "cost10", "sold_lo", "sold_hi", "new_qty"]
ALL_HORIZONS = (1, 3, 6, 12)
MIN_N, MIN_QTY = 10, 50       # a row is scored only when this liquid at the decision hour
WARMUP = 6                    # hours of history before the first decision
CUT = 0.05
NEUTRAL = {116, 117, 118, 121, 125}      # the neutral houses keep 15% of a sale
NEUTRAL_CUT = 0.15
KNOWN_EFFECTS = ("gap", "rev", "usual")
EPOCH = pd.Timestamp("2026-11-01")
MIN_GROUP = 30                # items in a (house, hour) for it to count


# ---------------------------------------------------------------------------------------------- data
def load(*dirs: str) -> pd.DataFrame:
    parts = []
    for d in dirs:
        for p in sorted(glob.glob(os.path.join(d, "h*_*.csv.gz"))):
            m = re.search(r"h(\d+)_", os.path.basename(p))
            f = pd.read_csv(p, usecols=COLS)
            f["house"] = np.int16(m.group(1))
            ts = pd.to_datetime(f["ts"], utc=True).dt.tz_localize(None)
            f["t"] = ((ts - EPOCH).dt.total_seconds() // 3600).astype(np.int32)
            parts.append(f.drop(columns="ts"))
    if not parts:
        raise SystemExit(f"no archives in {dirs}")
    df = pd.concat(parts, ignore_index=True)
    df = df[df["mkt"] > 0].drop_duplicates(["house", "item", "t"], keep="last")
    for c in df.columns:
        if c not in ("house", "t"):
            df[c] = df[c].astype(np.int32 if c == "item" else np.float32)
    return df.sort_values(["house", "t", "item"]).reset_index(drop=True)


def load_static(data: str) -> dict:
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / "src"))
    from wowgold import metadata
    from wowgold.store import Store

    store = Store(Path(data), Path(os.environ.get("WOWGOLD_CACHE", "/tmp/wowgold-swarm-cache")))
    recipes = [r for r in metadata.load_recipes(store)
               if r.get("source") != "wow-classic-items" and "DNT" not in str(r.get("profession"))
               and r.get("crafted_item") and r.get("reagents")]
    vendor = {int(k): float(v) for k, v in (store.read_json("static/vendor_prices.json", {}) or {}).items() if v}
    return {"recipes": recipes, "vendor": vendor, "meta": store.load_items_meta()}


def outcomes(df: pd.DataFrame, h: int) -> pd.DataFrame:
    """Per liquid (house, item, hour): raw and y (the market value's move over h hours, plain and against the
    house), low (the lowest listing's own move), late (bought one snapshot later at the market value, sold at the
    lowest listing h hours after that) and fill (5+ units within 5% of the low, and about one sold an hour)."""
    keys = ["house", "item", "t"]
    d = df.sort_values(keys)
    sold6 = d.groupby(["house", "item"])["sold_lo"].rolling(6, min_periods=3).sum().reset_index(level=[0, 1], drop=True)
    d = d.assign(sold6=sold6.reindex(d.index))
    cur = d.loc[(d["n"] >= MIN_N) & (d["qty"] >= MIN_QTY), keys + ["mkt", "min", "d5", "sold6"]]

    def at(col: str, name: str, shift: int) -> pd.DataFrame:
        x = df[keys + [col]].rename(columns={col: name})
        return x.assign(t=x["t"] - shift)

    o = cur.merge(at("mkt", "fwd", h), on=keys).merge(at("min", "fwd_min", h), on=keys, how="left")
    o = o.merge(at("mkt", "in1", 1), on=keys, how="left").merge(at("min", "out1", h + 1), on=keys, how="left")
    f = lambda c: o[c].astype(float)          # noqa: E731
    o["raw"] = np.log(f("fwd") / f("mkt"))
    o["y"] = o["raw"] - o.groupby(["house", "t"])["raw"].transform("median")
    o["low"] = np.log(f("fwd_min") / f("min"))
    o["late"] = np.log(f("out1") / f("in1"))
    o["fill"] = (o["d5"] >= 5) & (o["sold6"] >= 6)
    return o[keys + ["raw", "y", "low", "late", "fill"]]


def usual_table(df: pd.DataFrame) -> pd.DataFrame:
    """The third known effect: below the item's own median market value over its earlier hours on its house
    (six or more of them): positive. Only earlier hours are used."""
    d = df[["house", "item", "t", "mkt"]].sort_values(["house", "item", "t"])
    d = d.assign(lp=np.log(d["mkt"].astype(float)))
    d["prev"] = d.groupby(["house", "item"])["lp"].shift(1)
    before = d.groupby(["house", "item"])["prev"].expanding(min_periods=6).median().reset_index(level=[0, 1], drop=True)
    return d[["house", "item", "t"]].assign(usual=(before.reindex(d.index) - d["lp"]).to_numpy())


# ---------------------------------------------------------------------------------------------- the two known effects
def latest(past: pd.DataFrame) -> pd.DataFrame:
    return past[past["t"] == past["t"].max()]


def gap_score(past: pd.DataFrame) -> pd.Series:
    """Cheap against the same item on the other houses right now (each house's own level taken out): positive."""
    now = latest(past)
    lp = np.log(now["mkt"].astype(float))
    lp = lp - lp.groupby(now["house"]).transform("median")
    others = lp.groupby(now["item"]).transform("median")
    count = lp.groupby(now["item"]).transform("count")
    s = (others - lp).where(count >= 3)
    return pd.Series(s.to_numpy(), index=pd.MultiIndex.from_frame(now[["house", "item"]])).dropna()


def rev_score(past: pd.DataFrame, back: int = 6) -> pd.Series:
    """Fell over the last `back` hours: positive (a move in the market value tends to come back)."""
    t = past["t"].max()
    now = past.loc[past["t"] == t, ["house", "item", "mkt"]].set_index(["house", "item"])["mkt"]
    old = past.loc[past["t"] == t - back, ["house", "item", "mkt"]].set_index(["house", "item"])["mkt"]
    return (-np.log(now.astype(float) / old.reindex(now.index).astype(float))).dropna()


# ---------------------------------------------------------------------------------------------- running a model
def load_model(path: str):
    spec = importlib.util.spec_from_file_location(f"swarm_model_{abs(hash(path))}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "score"):
        raise SystemExit(f"{path}: a model needs score(past, static, state)")
    return mod


def run(model, df: pd.DataFrame, static: dict, fit_houses: list[int], score_houses: list[int], h: int,
        learned: pd.DataFrame | None = None) -> pd.DataFrame:
    """Outcomes of the scored houses joined with the model's score and the two known effects, hour by hour.
    The model sees the fit houses and the scored houses up to the decision hour, never later. With `learned` (the
    rows a frozen model was fitted on, from earlier days) nothing in `df` is learned from: every house in it is scored
    on days the model never saw."""
    if learned is not None:
        seen = df[df["house"].isin(score_houses)]
        state = model.fit(learned[learned["house"].isin(fit_houses)].copy(), static) if hasattr(model, "fit") else None
    else:
        seen = df[df["house"].isin(set(fit_houses) | set(score_houses))]
        state = model.fit(seen[seen["house"].isin(fit_houses)].copy(), static) if hasattr(model, "fit") else None
    out = outcomes(seen[seen["house"].isin(score_houses)], h)
    first = int(seen["t"].min()) + WARMUP
    rows = []
    for t in sorted(int(x) for x in out["t"].unique() if x >= first):
        past = seen[seen["t"] <= t]
        s = model.score(past, static, state)
        cols = {"s": s, "gap": gap_score(past), "rev": rev_score(past)}
        f = pd.concat(cols, axis=1).reset_index()
        f.columns = ["house", "item", *cols]
        rows.append(f[f["house"].isin(score_houses)].assign(t=t))
    if not rows:
        return pd.DataFrame()
    j = out.merge(pd.concat(rows, ignore_index=True), on=["house", "item", "t"]).dropna(subset=["s", "y"])
    return j.merge(usual_table(seen), on=["house", "item", "t"], how="left")


def _rank_corr(a: np.ndarray, b: np.ndarray) -> float:
    ra, rb = pd.Series(a).rank().to_numpy(), pd.Series(b).rank().to_numpy()
    if ra.std() == 0 or rb.std() == 0:
        return float("nan")
    return float(np.corrcoef(ra, rb)[0, 1])


def _resid_corr(g: pd.DataFrame) -> float:
    """Correlation of the outcome with the part of the score that the two known effects do not explain (ranks)."""
    d = g.dropna(subset=["gap", "rev"])
    if len(d) < MIN_GROUP:
        return float("nan")
    r = d[["s", "gap", "rev", "y"]].rank().to_numpy()
    x = np.column_stack([np.ones(len(r)), r[:, 1], r[:, 2]])
    resid = r[:, 0] - x @ np.linalg.lstsq(x, r[:, 0], rcond=None)[0]
    if resid.std() < 1e-9:
        return float("nan")
    return float(np.corrcoef(resid, r[:, 3])[0, 1])


def _binned_corr(g: pd.DataFrame) -> float:
    """Correlation of score and outcome (ranks) inside fifths of each known effect: a known effect cannot pass by
    being bent, capped or cut to one side. A missing effect is its own bin.

    Measured on a synthetic market (tests/test_harness_planted.py, Dec 2, 2026): inside a fifth a strong known
    effect still ranks the moves a little. The known 6-hour move scored as a model kept +0.018 beyond known on
    average over six seeds (0.000 to +0.044, t up to 3); the gap, bent or not, +0.007. Read a beyond-known
    reading of a few hundredths as nothing, whatever its t."""
    r = g[["s", "y"]].rank().to_numpy()
    cols = [np.ones(len(g))]
    for k in KNOWN_EFFECTS:
        if k not in g:
            continue
        v = g[k]
        b = np.full(len(g), 5)
        ok = v.notna().to_numpy()
        if ok.sum() >= 10:
            b[ok] = np.minimum((v[ok].rank(pct=True).to_numpy() * 5).astype(int), 4)
        for q in range(1, 6):
            if (b == q).any():
                cols.append((b == q).astype(float))
    x = np.column_stack(cols)
    res = r - x @ np.linalg.lstsq(x, r, rcond=None)[0]
    if res[:, 0].std() < 1e-9 or res[:, 1].std() < 1e-9:
        return float("nan")
    return float(np.corrcoef(res[:, 0], res[:, 1])[0, 1])


def _hac_t(s: pd.Series, lags: int) -> float | None:
    """The t of a series' mean with a Newey-West (Bartlett) variance: neighbouring hours share most of their
    outcome window, and an item's score often stays put from hour to hour, so the plain t counts each hour as new."""
    x = s.dropna().to_numpy(dtype=float)
    n = len(x)
    if n < 3:
        return None
    d = x - x.mean()
    v = float(d @ d) / n
    for lag in range(1, min(lags, n - 1) + 1):
        v += 2 * (1 - lag / (lags + 1)) * float(d[lag:] @ d[:-lag]) / n
    return round(float(x.mean() / math.sqrt(v / n)), 2) if v > 0 else None


def _day_of(t) -> pd.Series:
    """The market day (it starts 10:00 UTC) of a harness hour, as YYYY-MM-DD."""
    return ((pd.Series(t) - 10) // 24).map(lambda d: (EPOCH + pd.Timedelta(days=int(d))).strftime("%Y-%m-%d"))


def _mean_ic(s: np.ndarray, y: np.ndarray, key: np.ndarray, t: np.ndarray) -> float:
    """The board's ic computed in one pass: Spearman per (house, hour) with MIN_GROUP rows or more, averaged over
    the houses of each hour, then over the hours."""
    f = pd.DataFrame({"s": s, "y": y, "k": key, "t": t}).dropna()
    f = f[f.groupby("k")["s"].transform("size") >= MIN_GROUP]
    if f.empty:
        return float("nan")
    g = f.groupby("k")
    rs, ry = g["s"].rank(), g["y"].rank()
    rs, ry = rs - rs.groupby(f["k"]).transform("mean"), ry - ry.groupby(f["k"]).transform("mean")
    num = (rs * ry).groupby(f["k"]).sum()
    den = np.sqrt((rs * rs).groupby(f["k"]).sum() * (ry * ry).groupby(f["k"]).sum())
    c = (num / den.where(den > 0)).dropna()
    hour = f.groupby("k")["t"].first().reindex(c.index)
    return float(c.groupby(hour).mean().mean())


def _mean_binned(d: pd.DataFrame, s: np.ndarray) -> float:
    """The board's ic_binned with the scores `s` in place of d["s"]."""
    g = d.assign(s=s).dropna(subset=["s"])
    v = [(t, _binned_corr(x)) for (_, t), x in g.groupby(["house", "t"]) if len(x) >= MIN_GROUP]
    v = pd.DataFrame(v, columns=["t", "v"]).dropna()
    return float(v.groupby("t")["v"].mean().mean()) if len(v) else float("nan")


def _perm(j: pd.DataFrame, perms: int = 200, seed: int = 0, beyond: bool = False) -> dict | None:
    """The chance of a reading this high from a score that knows nothing, with the score's own shape kept: on each
    house the scores are handed to other items, the same swap at every hour. An item's score usually stays put
    from hour to hour and the part of the moves that can be predicted (a gap closing over a day) stays put too, so
    a score that knows nothing still lines up with it for hours at a time, and the hours are not independent
    draws. Swapping items keeps that, and asks only: does the score belong to these items? The ic by default;
    with `beyond`, ic_binned (slow: a few hundredths of a second per (house, hour) and swap)."""
    d = j.dropna(subset=["s", "y"])
    if d.empty:
        return None
    P = d.pivot_table(index=["house", "item"], columns="t", values="s", aggfunc="first")
    rowpos = P.index.get_indexer(pd.MultiIndex.from_frame(d[["house", "item"]]))
    colpos = P.columns.get_indexer(d["t"])
    house_of = P.index.get_level_values(0).to_numpy()
    key = (d["house"].astype(np.int64) * 100_000 + d["t"].astype(np.int64)).to_numpy()
    y, t, S = d["y"].to_numpy(float), d["t"].to_numpy(), P.to_numpy()
    stat = (lambda x: _mean_binned(d, x)) if beyond else (lambda x: _mean_ic(x, y, key, t))   # noqa: E731
    obs = stat(d["s"].to_numpy(float))
    rng = np.random.default_rng(seed)
    null = []
    for _ in range(perms):
        order = np.arange(len(P))
        for h in np.unique(house_of):
            idx = np.flatnonzero(house_of == h)
            order[idx] = rng.permutation(idx)
        null.append(stat(S[order[rowpos], colpos]))
    null = np.array([v for v in null if np.isfinite(v)])
    if len(null) < 2 or not np.isfinite(obs) or null.std(ddof=1) == 0:
        return None
    return {"value": round(obs, 4), "p_upper": round(float((1 + (null >= obs).sum()) / (1 + len(null))), 4),
            "null_sd": round(float(null.std(ddof=1)), 4), "z": round(float((obs - null.mean()) / null.std(ddof=1)), 2),
            "perms": int(len(null))}


def _ranges(ic: pd.DataFrame, binned: list, j: pd.DataFrame, lags: int, perms: int = 200, perms_beyond: int = 40) -> dict:
    """The --ranges report (research/AGENDA.md, rule 7): the same means read with the hours' overlap counted, the
    ic and the beyond-known reading against item swaps (`_perm`), and one ic per market day. Added keys only: no
    number above changes."""
    per_t = ic.groupby("t")["ic"].mean()
    per_b = pd.DataFrame(binned, columns=["t", "v"]).dropna().groupby("t")["v"].mean()
    days = per_t.groupby(_day_of(per_t.index).to_numpy()).agg(["mean", "size"])
    return {"ic_t_hac": _hac_t(per_t, lags), "ic_binned_t_hac": _hac_t(per_b, lags), "hac_lags": lags,
            "ic_item_swap": _perm(j, perms=perms),
            "ic_binned_item_swap": _perm(j, perms=perms_beyond, beyond=True) if perms_beyond else None,
            "ic_days": {d: {"ic": round(float(r["mean"]), 4), "hours": int(r["size"])} for d, r in days.iterrows()}}


def metrics(j: pd.DataFrame, ranges: bool = False, lags: int = 6, perms_beyond: int = 40) -> dict:
    """The board's numbers for one horizon. With `ranges` (the harness's --ranges), a few keys are added that
    count the overlap of neighbouring hours (`lags`: the horizon is the natural choice); nothing else changes."""
    if j.empty:
        return {"rows": 0}
    ics, res, binned, base = [], [], [], {"gap": [], "rev": [], "usual": []}
    for (house, t), g in j.groupby(["house", "t"]):
        if len(g) < MIN_GROUP:
            continue
        ics.append((house, t, _rank_corr(g["s"].to_numpy(), g["y"].to_numpy())))
        res.append((t, _resid_corr(g)))
        binned.append((t, _binned_corr(g)))
        for b in base:
            d = g.dropna(subset=[b]) if b in g else g.iloc[:0]
            if len(d) >= MIN_GROUP:
                base[b].append((t, _rank_corr(d[b].to_numpy(), d["y"].to_numpy())))
    if not ics:
        return {"rows": int(len(j)), "note": "no (house, hour) with enough items"}
    ic = pd.DataFrame(ics, columns=["house", "t", "ic"]).dropna()

    def summary(pairs) -> tuple[float | None, float | None]:
        s = pd.DataFrame(pairs, columns=["t", "v"]).dropna().groupby("t")["v"].mean()
        if len(s) < 3 or s.std(ddof=1) == 0:
            return (round(float(s.mean()), 4) if len(s) else None), None
        return round(float(s.mean()), 4), round(float(s.mean() / (s.std(ddof=1) / math.sqrt(len(s)))), 2)

    m_ic, t_ic = summary(ic[["t", "ic"]].to_numpy().tolist())
    m_res, t_res = summary(res)
    m_bin, t_bin = summary(binned)
    pct = j.groupby(["house", "t"])["s"].rank(pct=True)
    top, bottom = j[pct >= 0.9], j[pct <= 0.1]
    keep = lambda d: 1 - np.where(d["house"].isin(NEUTRAL), NEUTRAL_CUT, CUT)       # noqa: E731
    net = lambda d: np.exp(d["raw"].astype(float)) * keep(d) - 1                   # noqa: E731

    def hard(d: pd.DataFrame) -> dict:
        d = d[d["fill"] & d["late"].notna()] if "late" in d else d.iloc[:0]
        if not len(d):
            return {"rows": 0}
        v = np.exp(d["late"].astype(float)) * keep(d) - 1
        return {"median": round(float(v.median()), 4), "won": round(float((v > 0).mean()), 3), "rows": int(len(d))}

    def fell(d: pd.DataFrame) -> dict:
        d = d[d["low"].notna()] if "low" in d else d.iloc[:0]
        return {"share": round(float((d["low"] <= math.log(0.95)).mean()), 3), "rows": int(len(d))} if len(d) else {"rows": 0}

    out = {"rows": int(len(j)), "items": int(j["item"].nunique()), "hours": int(ic["t"].nunique()),
           "ic": m_ic, "ic_t": t_ic, "ic_resid": m_res, "ic_resid_t": t_res, "ic_binned": m_bin, "ic_binned_t": t_bin,
           "top_hard": hard(top), "any_hard": hard(j), "bottom_fell": fell(bottom), "any_fell": fell(j),
           "known": {b: summary(v)[0] for b, v in base.items()},
           "top_minus_bottom": round(float(top["y"].mean() - bottom["y"].mean()), 4),
           "top_net": {"median": round(float(net(top).median()), 4), "won": round(float((net(top) > 0).mean()), 3),
                       "rows": int(len(top))},
           "any_row_net": {"median": round(float(net(j).median()), 4), "won": round(float((net(j) > 0).mean()), 3)},
           "by_house": {int(h): round(float(v), 4) for h, v in ic.groupby("house")["ic"].mean().items()}}
    if ranges:
        out["ranges"] = _ranges(ic, binned, j, lags, perms_beyond=perms_beyond)
    return out


def evaluate(model, df: pd.DataFrame, static: dict, mode: str, dev: list[int], vault: list[int],
             ranges: bool = False) -> dict:
    horizons = [h for h in getattr(model, "HORIZONS", ALL_HORIZONS) if h in ALL_HORIZONS]
    res = {"name": getattr(model, "NAME", "unnamed"), "mode": mode, "horizons": {}}
    for h in horizons:
        if mode == "dev":
            parts = [run(model, df, static, [x for x in dev if x != out], [out], h) for out in dev]
            j = pd.concat([p for p in parts if not p.empty], ignore_index=True) if any(not p.empty for p in parts) else pd.DataFrame()
        else:
            j = run(model, df, static, dev, vault, h)
        res["horizons"][str(h)] = metrics(j, ranges=ranges, lags=h)
    return res


class _Known:
    """The two known effects as models, so the board has their own line."""

    def __init__(self, name, fn):
        self.NAME, self._fn = name, fn

    def score(self, past, static, state):
        return self._fn(past)


KNOWN = {"gap": _Known("known-gap", gap_score), "rev": _Known("known-rev", rev_score)}


def main() -> None:
    ap = argparse.ArgumentParser(description="Score one swarm model")
    ap.add_argument("mode", choices=["dev", "exam"])
    ap.add_argument("--model", required=True, help="path to a model file, or gap / rev for the known effects")
    ap.add_argument("--dev", required=True, help="directory of the archives a model may learn from")
    ap.add_argument("--vault", help="directory of the locked houses (exam only)")
    ap.add_argument("--data", default=os.environ.get("WOWGOLD_DATA", "/tmp/ds"))
    ap.add_argument("--out")
    ap.add_argument("--ranges", action="store_true", help="add the overlap-aware t's, the item-swap null for ic and beyond known "
                    "and one ic per market day (AGENDA rule 7); the board's numbers do not change")
    a = ap.parse_args()
    warnings.simplefilter("ignore")
    if a.mode == "exam" and not a.vault:
        raise SystemExit("exam needs --vault")
    df = load(a.dev, a.vault) if a.mode == "exam" else load(a.dev)
    dev = sorted(int(h) for h in load(a.dev)["house"].unique()) if a.mode == "exam" else sorted(int(h) for h in df["house"].unique())
    vault = sorted(set(int(h) for h in df["house"].unique()) - set(dev))
    model = KNOWN[a.model] if a.model in KNOWN else load_model(a.model)
    res = evaluate(model, df, load_static(a.data), a.mode, dev, vault, ranges=a.ranges)
    res["dev_houses"], res["vault_houses"] = dev, vault
    text = json.dumps(res, indent=1)
    if a.out:
        Path(a.out).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
