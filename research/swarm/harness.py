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
  ic_resid      the correlation left after the two known effects are taken out of the score: the item's gap to the
                same item on the other houses (`gap`) and its own change over the last 6 hours (`rev`)
  top_net       a buy of the top tenth at the market value, sold `horizon` hours later after the 5% cut: median,
                and how often it won, against the same for every scored row
  by_house      ic per house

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
    cur = df.loc[(df["n"] >= MIN_N) & (df["qty"] >= MIN_QTY), ["house", "item", "t", "mkt"]]
    nxt = df[["house", "item", "t", "mkt"]].rename(columns={"mkt": "fwd"})
    nxt = nxt.assign(t=nxt["t"] - h)
    o = cur.merge(nxt, on=["house", "item", "t"])
    o["raw"] = np.log(o["fwd"].astype(float) / o["mkt"].astype(float))
    o["y"] = o["raw"] - o.groupby(["house", "t"])["raw"].transform("median")
    return o[["house", "item", "t", "raw", "y"]]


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
    return out.merge(pd.concat(rows, ignore_index=True), on=["house", "item", "t"]).dropna(subset=["s", "y"])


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


def metrics(j: pd.DataFrame) -> dict:
    if j.empty:
        return {"rows": 0}
    ics, res, base = [], [], {"gap": [], "rev": []}
    for (house, t), g in j.groupby(["house", "t"]):
        if len(g) < MIN_GROUP:
            continue
        ics.append((house, t, _rank_corr(g["s"].to_numpy(), g["y"].to_numpy())))
        res.append((t, _resid_corr(g)))
        for b in base:
            d = g.dropna(subset=[b])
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
    pct = j.groupby(["house", "t"])["s"].rank(pct=True)
    top, bottom = j[pct >= 0.9], j[pct <= 0.1]
    net = lambda d: np.exp(d["raw"].astype(float)) * (1 - CUT) - 1          # noqa: E731
    out = {"rows": int(len(j)), "items": int(j["item"].nunique()), "hours": int(ic["t"].nunique()),
           "ic": m_ic, "ic_t": t_ic, "ic_resid": m_res, "ic_resid_t": t_res,
           "known": {b: summary(v)[0] for b, v in base.items()},
           "top_minus_bottom": round(float(top["y"].mean() - bottom["y"].mean()), 4),
           "top_net": {"median": round(float(net(top).median()), 4), "won": round(float((net(top) > 0).mean()), 3),
                       "rows": int(len(top))},
           "any_row_net": {"median": round(float(net(j).median()), 4), "won": round(float((net(j) > 0).mean()), 3)},
           "by_house": {int(h): round(float(v), 4) for h, v in ic.groupby("house")["ic"].mean().items()}}
    return out


def evaluate(model, df: pd.DataFrame, static: dict, mode: str, dev: list[int], vault: list[int]) -> dict:
    horizons = [h for h in getattr(model, "HORIZONS", ALL_HORIZONS) if h in ALL_HORIZONS]
    res = {"name": getattr(model, "NAME", "unnamed"), "mode": mode, "horizons": {}}
    for h in horizons:
        if mode == "dev":
            parts = [run(model, df, static, [x for x in dev if x != out], [out], h) for out in dev]
            j = pd.concat([p for p in parts if not p.empty], ignore_index=True) if any(not p.empty for p in parts) else pd.DataFrame()
        else:
            j = run(model, df, static, dev, vault, h)
        res["horizons"][str(h)] = metrics(j)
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
    a = ap.parse_args()
    warnings.simplefilter("ignore")
    if a.mode == "exam" and not a.vault:
        raise SystemExit("exam needs --vault")
    df = load(a.dev, a.vault) if a.mode == "exam" else load(a.dev)
    dev = sorted(int(h) for h in load(a.dev)["house"].unique()) if a.mode == "exam" else sorted(int(h) for h in df["house"].unique())
    vault = sorted(set(int(h) for h in df["house"].unique()) - set(dev))
    model = KNOWN[a.model] if a.model in KNOWN else load_model(a.model)
    res = evaluate(model, df, load_static(a.data), a.mode, dev, vault)
    res["dev_houses"], res["vault_houses"] = dev, vault
    text = json.dumps(res, indent=1)
    if a.out:
        Path(a.out).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
