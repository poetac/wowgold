"""Are the wager cards' chances calibrated on the hourly API data? A causal replay of the live card computation on the
hourly archives, graded against what the archive shows.

What a card's chance is (wagers.simulate / card_from_bet, docs/MODEL.md): from the live forecast's points (medians and
10-90 bands at +1d/+3d/...), 2,000 simulated DAILY prices of the item's lowest listing for days 1..H, H = ceil(days to
the card's date). The buy fills on the first simulated day the lowest listing is at or under the entry (at once when
today's lowest already is); `p_hit` = the buy fills AND a later day's lowest listing stands at or above the target by
the date; `p_profit` = the per-unit result after the 5% cut is > 0; `p_double` = filled and the best later price,
after the cut, reaches twice the entry. Calibration maps (config/model.yaml: fills, doubles) are applied to cards of
at most 5 days, as wagers.build does.

This replay, per development house (never 114/124):
* origins every --step-h hours from the first snapshot with --warmup-h hours of history (wowgold.backtest.origins);
* at each origin the view, the causal market drift and the live forecast (calendar, priors, settings switches) are
  built from rows up to that origin only, as wowgold.backtest does;
* cases like calibrate.make_cases: per item, an entry at today's lowest x1.02 ("at", 60%) or a limit at 80/90% of the
  usual lowest ("below", 40%), a target x1.05..x2.0 and a horizon H in --horizons that the data can still grade; the
  card is wagers.card_from_bet + calibrate.calibrated_unit, exactly as wagers.build calls them (snipes dropped);
* the live bet generator's own cards (betting.generate) at each origin: their full-horizon chance is recorded; since
  their dates lie past the archive, a SHORTENED copy (same entry and target, date = the longest gradable horizon) is
  simulated and graded, labelled as such.

Grading (over the snapshots after the origin up to origin + H days; a case is graded only when the item has a price
in at least 80% of those hours):
* touched (the live odds check's rule, betting.paper_evaluate): filled when the origin's lowest listing or a later
  one is at or under the entry; hit when, after the fill, the lowest listing stood at or above the target at the
  start and the end of an hour in which units sold (sold_lo >= 1);
* daily (the model's own clock, like calibrate.realize on the scans): one look a day at origin + k days (k = 1..H);
* profit: hit -> target after the cut vs the cost; else 97% of the lowest listing around the date after the cut;
* double: after the fill, some hour's lowest listing >= 2x the entry.

References: base rate (in-sample climatology per chance), a causal bucket frequency (the share of earlier, already
resolved cases on the dev houses with the same entry kind, target multiple and H), and a reflection-principle model
(P(max of a random walk passes the barrier) with the item's own robust hourly volatility from its history).

Also: the live forecast's +1d p10-p90 coverage on the same origins, and the band_scale that would give 80%.

    PYTHONPATH=src python -I research/forecast/wager_odds.py --archives /tmp/arch --data /tmp/datastore \
        --houses 111 113 116 117 120 --out /tmp/wager_odds

writes <out>.json and <out>.md (scores only; --cases <file.pkl> keeps the case table in a scratch place).
"""

from __future__ import annotations

import argparse
import inspect
import json
import math
import sys
import tempfile
import time
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

HOLDOUT = {114, 124}
TARGETS = (1.05, 1.10, 1.25, 1.5, 2.0)
CHANCES = ("hit", "fill", "profit", "double")


# ------------------------------------------------------------------------------------------------ grading
def _norm_sf(x: np.ndarray | float) -> np.ndarray:
    from math import erfc, sqrt
    return np.vectorize(lambda v: 0.5 * erfc(v / sqrt(2)))(x)


def reflect(barrier: float, sigma_h: float, hours: float) -> float:
    """P(a driftless random walk with hourly sd sigma_h passes a log barrier >= 0 within `hours`)."""
    if barrier <= 0:
        return 1.0
    s = max(sigma_h, 1e-4) * math.sqrt(max(hours, 1.0))
    return float(min(1.0, 2 * _norm_sf(barrier / s)))


def grade(mins: np.ndarray, sold: np.ndarray, times: np.ndarray, i0: int, end: np.datetime64, entry: float,
          target: float, h_days: int, floor: float = 0.0, sure: np.ndarray | None = None) -> dict | None:
    """What the archive shows for one case (see the module docstring). `mins`/`sold` are the item's columns on the
    house's snapshot grid `times`, `i0` the origin's position."""
    win = np.where((times > times[i0]) & (times <= end))[0]
    if len(win) < 0.8 * 24 * h_days:
        return None
    seen = np.isfinite(mins[win])
    if seen.mean() < 0.8 or not np.isfinite(mins[i0]):
        return None
    m0 = mins[i0]
    # ---- hourly (the live odds check's "touched")
    if m0 <= entry:
        fpos = i0
    else:
        f = win[np.nan_to_num(mins[win], nan=np.inf) <= entry]
        fpos = int(f[0]) if len(f) else None
    out = {"fill": 0.0, "hit": 0.0, "hit_point": 0.0, "hit_held3": 0.0, "hit_sure": 0.0, "profit": 0.0, "double": 0.0,
           "fill_d": 0.0, "hit_d": 0.0}
    if sure is None or not np.isfinite(sure[win]).all():
        out["hit_sure"] = np.nan                       # certain sales are counted from Nov 29 only
    if fpos is not None:
        cost = min(float(mins[fpos]), entry)
        after = win[win > fpos]
        cur = mins[after]
        prev = mins[after - 1]
        s = np.nan_to_num(sold[after], nan=0.0)
        touched = bool(np.any((np.nan_to_num(prev, nan=-1) >= target) & (np.nan_to_num(cur, nan=-1) >= target) & (s >= 1)))
        point = bool(np.any(np.nan_to_num(cur, nan=-1) >= target))
        at = np.nan_to_num(cur, nan=-1) >= target
        run = np.convolve(at.astype(int), np.ones(3, int), "valid") if len(at) >= 3 else np.array([0])
        held3 = bool((run >= 3).any())                 # three hours in a row at or above the target
        if not (isinstance(out["hit_sure"], float) and np.isnan(out["hit_sure"])):
            ss = np.nan_to_num(sure[after], nan=0.0)
            out["hit_sure"] = float(bool(np.any((np.nan_to_num(prev, nan=-1) >= target) & at & (ss >= 1))))
        best = np.nanmax(cur) if np.isfinite(cur).any() else -np.inf
        if touched:
            prof = target * 0.95 - cost
        else:
            near = np.where((times >= end - np.timedelta64(3, "h")) & (times <= end + np.timedelta64(3, "h")))[0]
            ex = np.nanmedian(mins[near]) if len(near) and np.isfinite(mins[near]).any() else np.nanmedian(cur[-6:])
            prof = max(ex * 0.97 * 0.95, floor) - cost
        out.update({"fill": 1.0, "hit": float(touched), "hit_point": float(point), "hit_held3": float(held3),
                    "profit": float(prof > 0),
                    "double": float(best >= 2 * entry)})
    # ---- daily looks (the model's clock): origin + k days, nearest snapshot within +-1h
    looks = []
    for k in range(1, h_days + 1):
        t = times[i0] + np.timedelta64(k * 24 * 60, "m")
        j = int(np.argmin(np.abs(times - t)))
        ok = abs(times[j] - t) <= np.timedelta64(65, "m") and np.isfinite(mins[j])
        looks.append(float(mins[j]) if ok else np.nan)
    if np.isnan(looks).any():
        out["fill_d"] = out["hit_d"] = np.nan
    else:
        seq = [m0] + looks
        fd = next((k for k, v in enumerate(seq) if v <= entry), None)
        if fd is not None:
            out["fill_d"] = 1.0
            out["hit_d"] = float(any(v >= target for v in seq[fd + 1:]))
    return out


# ------------------------------------------------------------------------------------------------ the replay
def _fc_kwargs(env) -> dict:
    """forecast_items' live keyword arguments from the settings (only those its signature has)."""
    from wowgold import forecast as F

    want = {"band_scale": float(env.setting("forecast.band_scale", F.BAND_SCALE)),
            "recurring": bool(env.setting("forecast.recurring_events", False)),
            "drift_mode": str(env.setting("forecast.drift_mode", "legacy")),
            "best_target": str(env.setting("forecast.best_target", "legacy")),
            "best_max_days": float(env.setting("forecast.best_max_days", 14))}
    names = set(inspect.signature(F.forecast_items).parameters)
    return {k: v for k, v in want.items() if k in names}


def _robust_sd(x: np.ndarray) -> float:
    x = x[np.isfinite(x)]
    if len(x) < 6:
        return float("nan")
    return float(1.4826 * np.median(np.abs(x - np.median(x))))


def run_house(house: int, archives: str, data: str, horizons=(1, 2, 3), step_h: float = 6.0, warmup_h: float = 24.0,
              per_item: int = 2, seed: int = 7, universe: str = "tracked", max_items: int | None = None,
              band_scale: float | None = None) -> dict:
    from wowgold import backtest as bt
    from wowgold import betting, wagers
    from wowgold import calibrate as C
    from wowgold.config import Settings
    from wowgold.forecast import forecast_items
    from wowgold.metadata import trusted_vendor

    if int(house) in HOLDOUT:
        raise SystemExit(f"house {house} is a holdout house")
    t0 = time.time()
    hourly = bt.load_house(house, archives, data)
    a_end = bt.archive_end(archives, house)
    only = None
    if universe == "tracked":
        only = {int(i) for i in json.loads((Path(data) / "state" / "tracked.json").read_text(encoding="utf-8")).get("items", [])}
    items = bt.select_items(hourly[hourly["ts"] <= a_end], warmup_h, 0.8, max_items, seed, 0.0, only)
    full = hourly[hourly["item"].isin(set(items))].reset_index(drop=True)
    del hourly
    env = bt.live_env(house, data, cache=tempfile.mkdtemp(prefix="wo_"))
    settings = Settings(env.settings)
    kw = _fc_kwargs(env)
    if band_scale is not None:
        kw["band_scale"] = float(band_scale)          # what-if: the forecast's bands (and so the cards' spread) wider
    trusted = trusted_vendor(env.meta)
    pos = full[full["min"] > 0]
    mins_w = pos.pivot_table(index="ts", columns="item", values="min", aggfunc="last").sort_index()
    times_idx = mins_w.index
    sold_w = full.pivot_table(index="ts", columns="item", values="sold_lo", aggfunc="last").reindex(times_idx)
    sold_w = sold_w.reindex(columns=mins_w.columns)
    if "sold_sure" in full:
        sure_w = full.pivot_table(index="ts", columns="item", values="sold_sure", aggfunc="last", dropna=False)
        sure_w = sure_w.reindex(index=times_idx, columns=mins_w.columns)
    else:
        sure_w = pd.DataFrame(np.nan, index=times_idx, columns=mins_w.columns)
    times = times_idx.tz_convert(None).to_numpy()
    tmat = bt.target_matrix(full, "mkt")
    last_ts = times_idx.max()
    orgs = bt.origins(full[full["ts"] <= a_end], warmup_h, step_h)
    rng = np.random.default_rng(seed * 1000 + int(house))
    cases, gen, cov = [], [], []
    col = {int(c): k for k, c in enumerate(mins_w.columns)}
    M, S, SS = mins_w.to_numpy(float), sold_w.to_numpy(float), sure_w.to_numpy(float)
    for now in orgs:
        hist = full[full["ts"] <= now]
        view = env.build_view(hist)
        drift = env.market_drift(now)
        now_dt = pd.Timestamp(now).to_pydatetime()
        summ, pts = forecast_items(view, hist, env.calendar, env.priors, now_dt, env.launch, drift, **kw)
        if pts is None or pts.empty:
            continue
        levels = {int(i): float(v) for i, v in summ["level"].dropna().items() if float(v) > 0} if "level" in summ else {}
        pconf = {int(i): float(v) for i, v in summ["prior_conf"].dropna().items()} if "prior_conf" in summ else {}
        i0 = int(times_idx.get_indexer([now])[0])
        if i0 < 0:
            continue
        hz = [int(H) for H in horizons if now + pd.Timedelta(days=H) <= last_ts + pd.Timedelta(minutes=30)]
        # ---- the forecast's +1d band coverage (for band_scale)
        p1 = pts[pts["label"] == "+1d"]
        if len(p1) and now + pd.Timedelta(days=1) <= last_ts + pd.Timedelta(hours=1):
            act = bt.actuals(tmat, [now + pd.Timedelta(days=1)], 1.0)
            a = act.reindex(pd.MultiIndex.from_arrays([[now + pd.Timedelta(days=1)] * len(p1), p1["item"].astype(int).to_numpy()])).to_numpy(float)
            vol = view["vol_daily"].reindex(p1["item"].astype(int)).to_numpy(float) if "vol_daily" in view else np.full(len(p1), np.nan)
            cov.append(pd.DataFrame({"item": p1["item"].astype(int).to_numpy(), "median": p1["median"].astype(float).to_numpy(),
                                     "p10": p1["p10"].astype(float).to_numpy(), "p90": p1["p90"].astype(float).to_numpy(),
                                     "actual": a, "vol_nan": ~np.isfinite(vol), "origin": now}))
        if not hz:
            continue
        # per-item robust hourly vol of the lowest listing, from the last 48 h of history only
        lo = max(0, i0 - 48)
        with np.errstate(all="ignore"):
            dl = np.diff(np.log(M[lo:i0 + 1]), axis=0)
        common = [int(i) for i in view.index if int(i) in col]
        sig = {i: _robust_sd(dl[:, col[i]]) for i in common}
        end_of = {H: np.datetime64((now + pd.Timedelta(days=H)).tz_convert(None)) for H in hz}

        def one(bet: dict, item: int, H: int, extra: dict) -> None:
            card = wagers.card_from_bet(bet, view, pts, env.meta, now_dt, trusted, pconf, None, levels, holder=False)
            if not card or card["snipe"]:
                return
            raw = dict(card["_unit"])
            u = C.calibrated_unit(card["_unit"], card)
            g = grade(M[:, col[item]], S[:, col[item]], times, i0, end_of[H], float(card["entry"]), float(card["target"]), H,
                      float(card.get("floor") or 0), SS[:, col[item]])
            if g is None:
                return
            r = view.loc[item]
            m0 = float(M[i0, col[item]])
            rec = {"house": int(house), "origin": now, "end": now + pd.Timedelta(days=H), "item": item, "H": H,
                   "cls": card["class"], "entry": card["entry"], "target": card["target"], "min0": m0,
                   "anchor": card["anchor"], "sigma_h": sig.get(item, np.nan), "hours_hist": float(r.get("hours") or 0),
                   **{f"p_{k}": float(u.get(f"p_{k}", 1.0 if k == "fill" else np.nan)) for k in CHANCES},
                   **{f"raw_{k}": float(raw.get(f"p_{k}", 1.0 if k == "fill" else np.nan)) for k in CHANCES},
                   **{f"y_{k}": v for k, v in g.items()}, **extra}
            cases.append(rec)

        for item in common:
            r = view.loc[item]
            cls = C.item_class(env.meta.get(int(item)), r.to_dict())
            if cls == "gear" and rng.random() < 0.75:
                continue
            a = betting.sell_anchor(r) or float(r["min"])
            for k in range(per_item):
                H = int(rng.choice(hz))
                if rng.random() < 0.6:
                    kind, entry = "at", float(r["min"]) * 1.02
                else:
                    kind, entry = "below", float(a) * float(rng.choice([0.8, 0.9]))
                tm = float(rng.choice(TARGETS))
                bet = {"id": f"wo:{house}:{item}:{now:%m%d%H}:{k}", "kind": "swing", "item": int(item), "entry_max": entry,
                       "target": entry * tm, "target_date": (now + pd.Timedelta(days=H)).isoformat(), "qty": 10}
                one(bet, int(item), H, {"src": "synthetic", "kind": kind, "tm": tm})
        # ---- the live bet generator's cards at this origin
        try:
            best, wild = betting.generate(view, summ, pts, settings, now_dt)
        except Exception as exc:  # noqa: BLE001  the generator is a bonus here
            print(f"house {house} {now}: generate failed: {type(exc).__name__}: {exc}", file=sys.stderr)
            best, wild = [], []
        Hg = max(hz)
        for b in best + wild:
            item = int(b["item"])
            if item not in col:
                continue
            full_card = wagers.card_from_bet(b, view, pts, env.meta, now_dt, trusted, pconf, None, levels, holder=False)
            if not full_card or full_card["snipe"]:
                continue
            uf = C.calibrated_unit(full_card["_unit"], full_card)
            gen.append({"house": int(house), "origin": now, "kind": b["kind"], "item": item, "horizon": full_card["horizon"],
                        "p_hit_full": float(uf["p_hit"]), "p_fill_full": float(uf.get("p_fill", 1.0)),
                        "tm": float(b["target"]) / max(float(full_card["entry"]), 1)})
            short = dict(b, id=f"{b['id']}:short{Hg}", target_date=(now + pd.Timedelta(days=Hg)).isoformat())
            one(short, item, Hg, {"src": f"generator-{b['kind']}", "kind": "gen", "tm": round(float(b["target"]) / max(float(b.get("entry_max") or b.get("entry") or 1), 1), 2),
                                  "full_horizon": full_card["horizon"], "p_hit_full": float(uf["p_hit"])})
    return {"cases": pd.DataFrame(cases), "gen": pd.DataFrame(gen), "cov": pd.concat(cov, ignore_index=True) if cov else pd.DataFrame(),
            "info": {"house": int(house), "items": len(items), "origins": len(orgs), "seconds": round(time.time() - t0, 1),
                     "band_scale": kw.get("band_scale"), "fc_kwargs": kw}}


def _worker(kw):
    return run_house(**kw)


# ------------------------------------------------------------------------------------------------ references
def add_references(df: pd.DataFrame) -> pd.DataFrame:
    """Reflection model and the causal bucket frequency (resolved cases only, any dev house)."""
    df = df.copy()
    sig = df["sigma_h"].fillna(df["sigma_h"].median()).clip(lower=0.005)
    hrs = df["H"].astype(float) * 24
    lm0, le, lt = np.log(df["min0"]), np.log(df["entry"]), np.log(df["target"])
    pf = np.array([reflect(b, s, h) for b, s, h in zip(lm0 - le, sig, hrs)])
    hit_at = np.array([reflect(b, s, h) for b, s, h in zip(lt - np.minimum(lm0, le), sig, hrs)])
    hit_bl = np.array([reflect(b, s, h / 2) for b, s, h in zip(lt - le, sig, hrs)])
    filled_now = (df["min0"] <= df["entry"]).to_numpy()
    df["ref_fill"] = pf
    df["ref_hit"] = np.where(filled_now, hit_at, pf * hit_bl)
    df["ref_double"] = np.where(filled_now, 1, pf) * np.array(
        [reflect(b, s, h) for b, s, h in zip(np.log(2) + le - np.minimum(lm0, le), sig, hrs)])
    df["ref_profit"] = df["ref_hit"]
    # causal bucket frequency
    emp = [(m, f"y_{m}") for m in CHANCES] + [("hit_d", "y_hit_d"), ("fill_d", "y_fill_d")]
    for m, _ in emp:
        df[f"emp_{m}"] = np.nan
    key = df["kind"].astype(str) + "|" + df["tm"].round(2).astype(str) + "|" + df["H"].astype(str)
    df["_key"] = key
    for k, g in df.groupby("_key"):
        for o in g["origin"].unique():
            prior = g[g["end"] <= o]                     # windows closed by this origin
            if len(prior) < 30:
                continue
            idx = g.index[g["origin"] == o]
            for m, yc in emp:
                y = prior[yc].dropna()
                if len(y) >= 30:
                    df.loc[idx, f"emp_{m}"] = (y.sum() + 0.5) / (len(y) + 1)
    return df.drop(columns="_key")


def scores(p: np.ndarray, y: np.ndarray) -> dict:
    p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4)
    y = np.asarray(y, float)
    if not len(y):
        return {"n": 0}
    base = float(y.mean())
    bb = float(np.mean((base - y) ** 2))
    br = float(np.mean((p - y) ** 2))
    return {"n": int(len(y)), "said": round(float(p.mean()), 4), "happened": round(base, 4), "brier": round(br, 4),
            "brier_base": round(bb, 4), "bss": round(1 - br / bb, 3) if bb > 0 else None,
            "logloss": round(float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))), 4),
            "logloss_base": round(float(-np.mean(y * np.log(np.clip(base, 1e-4, 1 - 1e-4)) + (1 - y) * np.log(np.clip(1 - base, 1e-4, 1)))), 4)}


def deciles(p: np.ndarray, y: np.ndarray) -> list[dict]:
    p, y = np.asarray(p, float), np.asarray(y, float)
    edges = np.unique(np.quantile(p, np.linspace(0, 1, 11)))
    out = []
    for i, (lo, hi) in enumerate(zip(edges[:-1], edges[1:])):
        m = (p >= lo) & ((p < hi) if i < len(edges) - 2 else (p <= hi))
        if m.sum():
            out.append({"from": round(float(lo), 4), "to": round(float(hi), 4), "n": int(m.sum()),
                        "said": round(float(p[m].mean()), 3), "happened": round(float(y[m].mean()), 3)})
    return out


def cluster_ci(df: pd.DataFrame, pcol: str, qcol: str, ycol: str, reps: int = 300, seed: int = 0) -> list[float] | None:
    """95% interval of Brier(p) - Brier(q), resampling (house, item) clusters and origin days independently."""
    d = df[[pcol, qcol, ycol, "house", "item", "origin"]].dropna()
    if len(d) < 50:
        return None
    rng = np.random.default_rng(seed)
    cc, _ = pd.factorize(d["house"].astype(str) + ":" + d["item"].astype(str))
    dc, _ = pd.factorize(d["origin"].map(lambda t: (pd.Timestamp(t) - pd.Timedelta(hours=10)).strftime("%Y-%m-%d")))
    diff = (d[pcol] - d[ycol]) ** 2 - (d[qcol] - d[ycol]) ** 2
    diff = diff.to_numpy(float)
    nc, nd = cc.max() + 1, dc.max() + 1
    draws = []
    for _ in range(reps):
        w = rng.multinomial(nc, np.full(nc, 1 / nc))[cc] * rng.multinomial(nd, np.full(nd, 1 / nd))[dc]
        if w.sum():
            draws.append(float((diff * w).sum() / w.sum()))
    return [round(float(np.quantile(draws, 0.025)), 4), round(float(np.quantile(draws, 0.975)), 4)]


def evaluate(df: pd.DataFrame) -> dict:
    res = {}
    syn = df[df["src"] == "synthetic"]
    for m in CHANCES:
        g = syn[syn["kind"] == "below"] if m == "fill" else syn
        for rule, ycol in ((("touched", f"y_{m}"), ("daily", f"y_{m}_d")) if m in ("hit", "fill") else (("touched", f"y_{m}"),)):
            gg = g.dropna(subset=[ycol])
            y = gg[ycol].to_numpy(float)
            r = {"card": scores(gg[f"p_{m}"], y), "card_raw": scores(gg[f"raw_{m}"], y),
                 "reflection": scores(gg[f"ref_{m}"], y), "deciles": deciles(gg[f"p_{m}"].to_numpy(float), y)}
            ecol = f"emp_{m}" if rule == "touched" else f"emp_{m}_d"
            e = gg.dropna(subset=[ecol])
            if len(e):
                r["vs_empirical_same_rows"] = {"card": scores(e[f"p_{m}"], e[ycol]), "empirical": scores(e[ecol], e[ycol])}
                r["ci_brier_card_minus_empirical"] = cluster_ci(e, f"p_{m}", ecol, ycol)
            r["ci_brier_card_minus_reflection"] = cluster_ci(gg, f"p_{m}", f"ref_{m}", ycol)
            # a causal recalibration: Platt on the card's chance, fitted on the cases whose windows had closed by the
            # first test origin, scored on the origins from then on
            cut = gg.loc[gg["H"] == 1, "end"].min() if (gg["H"] == 1).any() else None
            tr, te = (gg[gg["end"] <= cut], gg[gg["origin"] >= cut]) if cut is not None else (gg.iloc[:0], gg.iloc[:0])
            if len(tr) >= 200 and len(te) >= 200:
                from wowgold.calibrate import platt_fit, _logit
                ab = platt_fit(tr[f"p_{m}"].to_numpy(float), tr[ycol].to_numpy(float), l2=1.0)
                q = 1 / (1 + np.exp(-(ab[0] + ab[1] * _logit(te[f"p_{m}"].to_numpy(float)))))
                ecol = f"emp_{m}" if rule == "touched" else f"emp_{m}_d"
                r["platt_causal"] = {"a": round(ab[0], 3), "b": round(ab[1], 3), "n_train": int(len(tr)),
                                     "card": scores(te[f"p_{m}"], te[ycol]), "mapped": scores(q, te[ycol]),
                                     "empirical": scores(te[ecol].fillna(float(tr[ycol].mean())), te[ycol])}
            r["by_H"] = {int(H): scores(x[f"p_{m}"], x[ycol]) for H, x in gg.groupby("H")}
            r["by_kind"] = {k: scores(x[f"p_{m}"], x[ycol]) for k, x in gg.groupby("kind")}
            r["by_tm"] = {str(k): scores(x[f"p_{m}"], x[ycol]) for k, x in gg.groupby("tm")}
            r["by_house"] = {int(k): scores(x[f"p_{m}"], x[ycol]) for k, x in gg.groupby("house")}
            r["by_day"] = {k: scores(x[f"p_{m}"], x[ycol]) for k, x in
                           gg.groupby(gg["origin"].map(lambda t: (pd.Timestamp(t) - pd.Timedelta(hours=10)).strftime("%Y-%m-%d")))}
            r["by_cls"] = {k: scores(x[f"p_{m}"], x[ycol]) for k, x in gg.groupby("cls")}
            res[f"{m}:{rule}"] = r
    # the point-touch variant of the hit (any hour at or above the target, no sale needed)
    for v in ("point", "held3", "sure"):
        g = syn.dropna(subset=[f"y_hit_{v}"])
        if len(g):
            res[f"hit:{v}"] = {"card": scores(g["p_hit"], g[f"y_hit_{v}"]),
                               "deciles": deciles(g["p_hit"].to_numpy(float), g[f"y_hit_{v}"].to_numpy(float))}
    gen = df[df["src"] != "synthetic"]
    if len(gen):
        res["generator_short"] = {k: {"card": scores(x["p_hit"], x["y_hit"]), "full_said": round(float(x["p_hit_full"].mean()), 3),
                                      "full_horizon_med": float(x["full_horizon"].median())} for k, x in gen.groupby("src")}
    return res


def band_wanted(cov: pd.DataFrame, current: float) -> dict:
    c = cov.dropna(subset=["actual"])
    c = c[(c["actual"] > 0) & (c["median"] > 0) & (c["p90"] > c["p10"])]
    hw = (np.log(c["p90"]) - np.log(c["p10"])) / 2
    ratio = np.abs(np.log(c["actual"] / c["median"])) / hw
    inside = ((c["actual"] >= c["p10"]) & (c["actual"] <= c["p90"])).mean()

    def want(r):
        return round(float(current * np.quantile(r, 0.8)), 3) if len(r) else None

    nanv = c["vol_nan"].astype(bool).to_numpy()
    return {"n": int(len(c)), "coverage_now": round(float(inside), 3), "band_scale_now": current,
            "band_scale_for_80": want(ratio), "for_80_when_vol_nan": want(ratio[nanv]), "n_vol_nan": int(nanv.sum()),
            "for_80_when_vol_known": want(ratio[~nanv]), "n_vol_known": int((~nanv).sum()),
            "coverage_by_day": {k: round(float(((x["actual"] >= x["p10"]) & (x["actual"] <= x["p90"])).mean()), 3)
                                for k, x in c.groupby(c["origin"].map(lambda t: (pd.Timestamp(t) - pd.Timedelta(hours=10)).strftime("%Y-%m-%d")))}}


# ------------------------------------------------------------------------------------------------ report
def _row(name, s):
    return (f"| {name} | {s.get('n', 0)} | {s.get('said', '')} | {s.get('happened', '')} | {s.get('brier', '')} | "
            f"{s.get('brier_base', '')} | {s.get('bss', '')} | {s.get('logloss', '')} | {s.get('logloss_base', '')} |")


def markdown(res: dict) -> str:
    ev = res["eval"]
    L = ["# Wager odds on the hourly archives (dev houses)", "",
         f"Houses {res['config']['houses']}; cases {res['n_cases']}; horizons graded {res['horizons_graded']}.", "",
         "| chance:rule | n | said | happened | Brier | Brier base | BSS | log loss | log loss base |",
         "|---|---|---|---|---|---|---|---|---|"]
    for k, r in ev.items():
        if k.startswith("generator"):
            continue
        L.append(_row(f"{k} card", r["card"]))
        if "card_raw" in r:
            L.append(_row(f"{k} raw", r["card_raw"]))
            L.append(_row(f"{k} reflection", r["reflection"]))
        if "vs_empirical_same_rows" in r:
            L.append(_row(f"{k} card (emp rows)", r["vs_empirical_same_rows"]["card"]))
            L.append(_row(f"{k} empirical", r["vs_empirical_same_rows"]["empirical"]))
    L += ["", "Causal Platt recalibration of the card's chance (fit on windows closed by the first test origin):", "",
          "| chance:rule | a | b | n train | card Brier | mapped Brier | empirical Brier | card ll | mapped ll | emp ll | n test |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, r in ev.items():
        pc = r.get("platt_causal") if isinstance(r, dict) else None
        if pc:
            L.append(f"| {k} | {pc['a']} | {pc['b']} | {pc['n_train']} | {pc['card']['brier']} | {pc['mapped']['brier']} | "
                     f"{pc['empirical']['brier']} | {pc['card']['logloss']} | {pc['mapped']['logloss']} | "
                     f"{pc['empirical']['logloss']} | {pc['card']['n']} |")
    L += ["", "Brier differences, 95% CI (house-item x origin-day bootstrap):", ""]
    for k, r in ev.items():
        if "ci_brier_card_minus_reflection" in r:
            L.append(f"- {k}: card - reflection {r['ci_brier_card_minus_reflection']}; card - empirical "
                     f"{r.get('ci_brier_card_minus_empirical')}")
    for k in ("hit:touched", "hit:daily", "fill:touched", "fill:daily", "double:touched", "profit:touched", "hit:point",
              "hit:held3", "hit:sure"):
        if k in ev:
            L += ["", f"Reliability by decile, {k}:", "", "| p from | to | n | said | happened |", "|---|---|---|---|---|"]
            L += [f"| {d['from']} | {d['to']} | {d['n']} | {d['said']} | {d['happened']} |" for d in ev[k]["deciles"]]
    for k in ("hit:touched", "fill:touched", "double:touched"):
        for part in ("by_H", "by_kind", "by_tm", "by_cls", "by_house", "by_day"):
            L += ["", f"{k} {part}:", "", "| group | n | said | happened | Brier | Brier base | BSS | log loss | ll base |",
                  "|---|---|---|---|---|---|---|---|---|"]
            L += [_row(g, s) for g, s in ev[k][part].items()]
    if "generator_short" in ev:
        L += ["", "Live generator cards, shortened to the graded horizon (hit: touched):", "",
              "| source | n | said (short) | happened | Brier | full-horizon said | full horizon (median days) |", "|---|---|---|---|---|---|---|"]
        for k, r in ev["generator_short"].items():
            L.append(f"| {k} | {r['card']['n']} | {r['card'].get('said')} | {r['card'].get('happened')} | "
                     f"{r['card'].get('brier')} | {r['full_said']} | {r['full_horizon_med']} |")
    if res.get("gen_counts"):
        L += ["", f"Generator cards seen (all origins): {res['gen_counts']}"]
    L += ["", f"+1d forecast band: {json.dumps(res['band'])}", ""]
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--archives", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--houses", type=int, nargs="+", default=[111, 113, 116, 117, 120])
    ap.add_argument("--horizons", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--step-h", type=float, default=6.0)
    ap.add_argument("--warmup-h", type=float, default=24.0)
    ap.add_argument("--per-item", type=int, default=2)
    ap.add_argument("--universe", choices=["tracked", "liquid"], default="tracked")
    ap.add_argument("--max-items", type=int, default=None)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--processes", type=int, default=4)
    ap.add_argument("--band-scale", type=float, default=None, help="what-if: override forecast.band_scale")
    ap.add_argument("--out", required=True)
    ap.add_argument("--cases", default=None, help="keep the case table here (a pickle in a scratch place)")
    a = ap.parse_args(argv)
    bad = HOLDOUT & set(a.houses)
    if bad:
        ap.error(f"holdout houses {sorted(bad)}: develop on 111 113 116 117 120 only")
    jobs = [dict(house=h, archives=a.archives, data=a.data, horizons=tuple(a.horizons), step_h=a.step_h,
                 warmup_h=a.warmup_h, per_item=a.per_item, seed=a.seed, universe=a.universe, max_items=a.max_items,
                 band_scale=a.band_scale)
            for h in a.houses]
    if a.processes > 1 and len(jobs) > 1:
        import multiprocessing as mp
        method = "fork" if "fork" in mp.get_all_start_methods() else "spawn"   # spawn: Windows
        with mp.get_context(method).Pool(min(a.processes, len(jobs))) as pool:
            out = pool.map(_worker, jobs)
    else:
        out = [_worker(j) for j in jobs]
    df = pd.concat([o["cases"] for o in out if not o["cases"].empty], ignore_index=True)
    gen = pd.concat([o["gen"] for o in out if not o["gen"].empty], ignore_index=True) if any(not o["gen"].empty for o in out) else pd.DataFrame()
    cov = pd.concat([o["cov"] for o in out if not o["cov"].empty], ignore_index=True)
    df = add_references(df)
    if a.cases:
        df.to_pickle(a.cases)
    cur = next((o["info"]["band_scale"] for o in out if o["info"].get("band_scale")), 1.35)
    res = {"config": vars(a), "houses": [o["info"] for o in out], "n_cases": int(len(df)),
           "horizons_graded": sorted(int(h) for h in df["H"].unique()), "eval": evaluate(df),
           "gen_counts": ({k: {"n": int(len(x)), "horizon_med": float(x["horizon"].median()),
                               "p_hit_full_mean": round(float(x["p_hit_full"].mean()), 3)} for k, x in gen.groupby("kind")}
                          if len(gen) else {}),
           "band": band_wanted(cov, float(cur))}
    Path(a.out + ".json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    Path(a.out + ".md").write_text(markdown(res), encoding="utf-8")
    print(markdown(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
