"""The calibration search (slow; run by hand): `python -m wowgold.calibrate fit --data <copy of the data branch>`.

1. Builds the causal views and the gradable cases (calibrate.make_cases: fully scanned windows only).
2. Splits by time: suggestion days before SPLIT train, the rest test (their windows don't overlap).
3. Coordinate descent over the model's shape parameters on a training subsample, minimising the log loss of the
   chance of hitting, of any profit, and (for limits under the market) of filling. Gear counts half.
4. Fits the calibration maps on the training predictions (per class with enough cases, pooled otherwise).
5. Scores the test days: shipped parameters, fitted parameters, fitted parameters + maps. Writes config/model.yaml
   (with --write) and prints a report (markdown) for docs/MODEL.md.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import calibrate as C
from .config import REPO_ROOT

SPLIT = "2026-11-20"
GRID = {"transient": [0.35, 0.5, 0.75, 1.0], "max_daily_noise": [0.1, 0.15, 0.25, 0.4], "phi": [0.2, 0.35, 0.5, 0.7, 0.85],
        "df": [3, 4, 6, 30], "band_scale": [1.0, 1.2, 1.35, 1.6], "vol_shrink": [0.25, 0.5, 0.75, 1.0]}
SHAPE = ("df", "phi", "transient", "max_daily_noise", "band_scale", "vol_shrink")


def _views_for(views: dict, cases: list) -> dict:
    by: dict[int, set] = {}
    for c in cases:
        by.setdefault(c.t, set()).add(c.item)
    return {t: views[t].loc[sorted(by[t])] for t in by}


def score_cases(h: C.History, views: dict, cases: list, params: dict, drift: dict | None = None) -> pd.DataFrame:
    vs = _views_for(views, cases)
    fcs = C.forecasts(h, vs, params, drift=drift)
    pr = C.predict(cases, h, vs, fcs, params)
    rows = []
    for c, (_, pp) in zip(cases, pr.iterrows()):
        if pp.isna().all() or bool(pp.get("snipe")):
            continue
        r = C.realize(h, c)
        rows.append({"item": c.item, "cls": c.cls, "kind": c.kind, "h": c.h, "tm": round(c.target / c.entry, 3),
                     "day": h.days[c.t], **{f"p_{k}": float(pp[f"p_{k}"]) for k in ("hit", "fill", "profit", "double")},
                     **{f"y_{k}": r[k] for k in ("hit", "fill", "profit", "double")}})
    return pd.DataFrame(rows)


def objective(df: pd.DataFrame) -> float:
    w = np.where(df["cls"] == "gear", 0.5, 1.0)
    tot = 0.0
    for m in ("hit", "profit"):
        p = np.clip(df[f"p_{m}"].to_numpy(float), 1e-4, 1 - 1e-4)
        y = df[f"y_{m}"].to_numpy(float)
        tot += float(np.sum(w * -(y * np.log(p) + (1 - y) * np.log(1 - p))) / w.sum())
    b = df[df["kind"] == "below"]
    if len(b):
        p = np.clip(b["p_fill"].to_numpy(float), 1e-4, 1 - 1e-4)
        y = b["y_fill"].to_numpy(float)
        tot += float(np.mean(-(y * np.log(p) + (1 - y) * np.log(1 - p))))
    return tot


def search(h, views, train: list, start: dict, rounds: int = 2, log=print) -> tuple[dict, float, list]:
    best = {k: start[k] for k in SHAPE}
    cur = objective(score_cases(h, views, train, best))
    trail = [("start", dict(best), round(cur, 4))]
    for rnd in range(rounds):
        changed = False
        for k, vals in GRID.items():
            for v in vals:
                if v == best[k]:
                    continue
                p = dict(best)
                p[k] = v
                o = objective(score_cases(h, views, train, p))
                trail.append((f"round {rnd + 1}: {k}={v}", dict(p), round(o, 4)))
                if o < cur - 1e-4:
                    cur, best, changed = o, p, True
            log(f"  {k} -> {best[k]} ({cur:.4f})")
        if not changed:
            break
    return best, cur, trail


def report(name: str, df: pd.DataFrame, maps: dict | None = None) -> dict:
    ev = C.evaluate(df, maps)
    p = df["p_hit"].to_numpy(float)
    if maps:
        p = np.array([C.apply_map(x, (maps.get(c) or maps.get("all") or {}).get("p_hit")) for x, c in zip(p, df["cls"])])
    return {"name": name, "scores": ev, "reliability_hit": C.reliability(p, df["y_hit"].to_numpy(float)),
            "by_class": {c: C.score(p[(df["cls"] == c).to_numpy()], g["y_hit"].to_numpy(float)) for c, g in df.groupby("cls")}}


def load_universe(meta: dict):
    """The curated universe with its names resolved to ids, so causal views carry curated tags (early_premium, ...),
    not only the automatic ones."""
    from .universe import Universe

    uni = Universe.load(REPO_ROOT / "config" / "universe.yaml")
    uni.resolve(meta)
    return uni


def fit_all(data: Path, write: bool = False, max_items: int | None = None, train_n: int = 7000, seed: int = 11,
            out_json: Path | None = None, params: dict | None = None) -> int:
    """`params`: skip the search and evaluate these shape parameters (e.g. from an earlier search)."""
    t0 = time.time()
    h = C.load_history(data)
    uni = load_universe(h.meta)
    views = {t: C.causal_view(h, t, uni) for t in range(5, len(h.days) - 1)}
    drift = C.market_drifts(data, h)
    rng = np.random.default_rng(seed)
    cases = C.make_cases(h, views, rng, per_item_day=2)
    train = [c for c in cases if h.days[c.t] < SPLIT]
    test = [c for c in cases if h.days[c.t] >= SPLIT]
    sub = [train[i] for i in sorted(rng.choice(len(train), size=min(train_n, len(train)), replace=False))]
    print(f"history {len(h.days)} days, {len(cases)} gradable cases ({len(train)} train / {len(test)} test), {time.time() - t0:.0f}s")
    shipped = {k: C.DEFAULTS[k] for k in SHAPE}
    if params:
        best = {k: params[k] for k in SHAPE}
        obj, trail = objective(score_cases(h, views, sub, best)), [("given", dict(best), None)]
    else:
        best, obj, trail = search(h, views, sub, shipped)
    print("fitted", best, round(obj, 4))
    tr = score_cases(h, views, train, best, drift)
    te_shipped = score_cases(h, views, test, shipped, drift)
    te_best = score_cases(h, views, test, best, drift)
    tr_shipped = score_cases(h, views, train, shipped, drift)
    # maps only where they hold up across time (fit on one period, better on the other, both ways)
    maps, evidence = C.robust_maps(pd.concat([tr, te_best], ignore_index=True), SPLIT)
    res = {"data": str(data), "days": [h.days[0], h.days[-1]], "split": SPLIT, "n_cases": len(cases),
           "n_train": len(tr), "n_test": len(te_best), "fitted": best, "objective_train": obj, "trail": trail,
           "train_shipped": report("train, shipped", tr_shipped), "train_fitted": report("train, fitted", tr),
           "train_fitted_mapped": report("train, fitted + maps", tr, maps),
           "test_shipped": report("test, shipped", te_shipped), "test_fitted": report("test, fitted", te_best),
           "test_fitted_mapped": report("test, fitted + maps", te_best, maps), "maps": maps, "map_evidence": evidence,
           "reliability": {"test_shipped_fill": C.reliability(te_shipped[te_shipped.kind == "below"]["p_fill"], te_shipped[te_shipped.kind == "below"]["y_fill"]),
                           "test_mapped_fill": C.reliability(
                               np.array([C.apply_map(x, (maps.get("all") or {}).get("p_fill")) for x in te_best[te_best.kind == "below"]["p_fill"]]),
                               te_best[te_best.kind == "below"]["y_fill"]),
                           "test_shipped_double": C.reliability(te_shipped["p_double"], te_shipped["y_double"]),
                           "test_mapped_double": C.reliability(
                               np.array([C.apply_map(x, (maps.get("all") or {}).get("p_double")) for x in te_best["p_double"]]),
                               te_best["y_double"])}}
    if out_json:
        Path(out_json).write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: res[k]["scores"] for k in ("test_shipped", "test_fitted", "test_fitted_mapped")}, indent=1))
    if write:
        params = dict(best)
        params["maps"] = maps
        sc = res["test_fitted"]["scores"]["hit"]           # unmapped: the pooled maps saw the test days
        kinds = {e["metric"]: e["map"] for e in evidence if e.get("shipped")}
        held = "; ".join(f"{m} map fitted before, scored after: log loss {e['logloss_before']}->{e['logloss_after']}, "
                         f"Brier {e['brier_before']}->{e['brier_after']}" for e in evidence
                         if e.get("fit_on") == "A" and kinds.get(e["metric"]) == e["map"] for m in [e["metric"]])
        how = "shape kept as shipped (--shape shipped)" if best == shipped else f"coordinate descent on {len(sub)} training cases before {SPLIT}"
        prov = {"data": f"Auctionator scans {h.days[0]}..{h.days[-1]} (Horde Normal), {len(cases)} gradable cases",
                "fit": f"{how}; maps only where they lower log loss and Brier both ways across {SPLIT}, refitted on all days",
                "split": f"test = suggestions on/after {SPLIT}", "oos": f"chance of hitting (no map): Brier {sc['brier']}, "
                f"log loss {sc['logloss']} (base rate {sc['brier_base']})" + (f"; {held}" if held else "")}
        C.write_model(REPO_ROOT / "config" / "model.yaml", params, prov)
        print("wrote config/model.yaml")
    return 0
