#!/usr/bin/env python3
"""What does Forever's own first six weeks say about the long run? Per-tag lifecycle curves (Dec 14, 2026).

Write-up: research/studies/2026-12-14-lifecycle-curves.md. Derived numbers only; nothing here is a price source.

Data (a copy of the data branch, never the branch itself):
- house 114, Nov 6-27: the Auctionator backfill (`backfill/auctionator/`), full scans only (3,000+ goods seen), read
  as `auctionator.as_daily` does (the midpoint of the day's lowest and highest minimum), scan outliers dropped
  (`auctionator.scan_outliers`);
- all seven Normal houses (111, 113, 114, 116, 117, 120, 124), Nov 28 onward: the API's daily rows, days with 12 or
  more hours seen (`predictions.valid_house_days`), column `min_med`.

Index: each good's log price against its own reference (the median of API market days Nov 28-30 on that house);
a basket's index on a day is the median over its goods present that day (at least half of them, or one for a
single good). The control is every commodity with 20 or more units listed in the reference window (the control set
of server_lifecycle.py and the cards); the basket is read against it ("rel": basket minus control) and absolutely.

Candidate shapes, fitted to a basket's rel index r(t), t = weeks since launch (Nov 4, 22:00 UTC) at the midpoint of
each market day:
  none     no change from the median of the last three fitted days;
  linear   r = a + b t over every fitted day (a constant weekly drift since launch);
  recent   r = a + b t over the last 14 days fitted (the coach baselines' "14-day slope");
  expfloor r = f + A exp(-t / tau), tau on a grid of 0.25 to 30 weeks (decay, or rise, to a floor f);
  power    r = a + b ln t (price proportional to t^b).
Out of sample: fold 1 fits on weeks 1-4 (market days to Dec 2) and predicts weeks 5-6 (Dec 3 to the last day);
fold 2 fits on weeks 1-3 (to Nov 25) and predicts Nov 26 onward. Each shape is scored against `none` by the mean
absolute error over the test days, on 114 (its own fit) and on the six other houses (114's fitted shape, shifted
to that house's own level over its fitted API days, against that house's own no change).

Extrapolation: each shape is refitted on every day to the last one and carried to the cards' target windows. The
predictive band is a mixture over the shapes (weights 1 / out-of-sample mean squared error, both folds and all
houses), each shape a normal with sd^2 = (weekly noise)^2 x weeks ahead + the shape's own fit error^2 + the good's
own scatter around its basket; the weekly noise is the median over the seven houses of the sd of 7-day changes of
the basket's rel index. The absolute forecast adds the control's own mixture forecast. The cards
(research/predictions/P*.yaml; the 15 of Dec 14 when this was written) are read only: their q10/q50/q90 are compared
with the band. Only absolute log_change cards on house 114 alone are compared (all 15 of Dec 14 are).

Run:
  PYTHONPATH=src python research/studies/lifecycle_curves.py --data /tmp/ds_life [--json out.json]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "src"))

HOUSES = [114, 111, 113, 116, 117, 120, 124]
PRIMARY = 114
LAUNCH = datetime(2026, 11, 4, 22, 0, tzinfo=timezone.utc)   # pipeline.LAUNCH
REF_DAYS = ["2026-11-28", "2026-11-29", "2026-11-30"]
API_FROM = "2026-11-28"          # Nov 27 had two hours on every house
MIN_HOURS = 12.0
FULL_SCAN = 3000                 # a backfill day counts when the scan saw this many goods or more
CONTROL_MIN_LISTED = 20
FOLDS = {"fold1": "2026-12-02", "fold2": "2026-11-25"}   # last fitted market day
MODELS = ["none", "linear", "recent", "damped", "expfloor", "power"]
MIX = ["none", "damped", "expfloor", "power"]   # the shapes the long-run band mixes (bounded over a year)
TAUS = np.exp(np.linspace(np.log(0.25), np.log(8.0), 50))   # a slower "decay" is a drift (the linear shapes)
PHI = 0.7                       # the damped trend keeps 70% of its slope each week (fixed, not tuned)
# The raid unlock's run-up and spike (research/studies/2026-12-14-raid-unlock-event.md: from about day -7, peak on
# Dec 9, over in three days, then the Dec 11 hotfix): left out of fits and tests with --exevent, so the curve reads
# the lifecycle and not the event.
EVENT_DAYS = [f"2026-12-{d:02d}" for d in range(2, 12)]
RNG_SEED = 20261214
DRAWS = 20000

# Baskets. Names are in-game names; `tag:` entries take every good carrying that tag (universe + auto tags).
BASKETS = {
    "raid_consumable": "tag:raid_consumable",
    "flask_herbs": ["Dreamfoil", "Icecap", "Mountain Silversage", "Gromsblood", "Plaguebloom", "Golden Sansam"],
    "ench_endgame": ["Large Brilliant Shard", "Greater Eternal Essence", "Illusion Dust", "Nexus Crystal"],
    "ench_leveling": ["Strange Dust", "Soul Dust", "Vision Dust", "Dream Dust", "Lesser Mystic Essence",
                      "Greater Mystic Essence", "Lesser Nether Essence", "Greater Nether Essence",
                      "Small Glimmering Shard", "Large Glimmering Shard", "Small Glowing Shard", "Large Glowing Shard",
                      "Small Radiant Shard", "Large Radiant Shard"],
    "runecloth": ["Runecloth", "Bolt of Runecloth"],
    "mooncloth": ["Mooncloth"],
    "felcloth": ["Felcloth"],
    "leather": ["Heavy Leather", "Thick Leather", "Rugged Leather", "Devilsaur Leather", "Cured Rugged Hide"],
    "pre_raid_bis": "tag:pre_raid_bis",
    "black_lotus": ["Black Lotus"],
    "lowlevel_mat": "tag:lowlevel_mat",
    # the other tags config/priors.yaml gives a drift (read only), for the test of those drifts
    "cooldown_product": "tag:cooldown_product",
    "scarce_material": "tag:scarce_material",
    "collectible": "tag:collectible",
    "endgame_crafting": "tag:endgame_crafting",
    # for the analog checks
    "level60_raw": ["Thorium Ore", "Thorium Bar", "Arcane Crystal", "Dense Stone", "Runecloth", "Rugged Leather"],
    "midlevel": ["Mageweave Cloth", "Silk Cloth", "Iron Ore", "Mithril Ore", "Goldthorn", "Heavy Leather",
                 "Iron Bar", "Mithril Bar"],
}
# Baskets whose own tag has an entry in config/priors.yaml lifecycle_drift_per_week: that drift is scored as a shape.
PRIOR_TAGS = ["raid_consumable", "pre_raid_bis", "lowlevel_mat", "cooldown_product", "scarce_material", "collectible"]
# Pending proposals on the same entries (research/updates/, not yet decided), scored the same way: evidence for the
# owner's decision, not a new proposal.
PENDING = {
    "raid_consumable": ("R20261214-0320-13", {"early": -0.04, "late": -0.005, "switch_weeks_after_launch": 8}),
    "endgame_crafting": ("R20261214-0320-15", {"early": -0.03, "late": -0.005, "switch_weeks_after_launch": 12}),
    "collectible": ("R20261213-1946-10", -0.06),
}
# The goods of each frozen card, fitted as baskets of their own.
CARD_DIR = REPO / "research" / "predictions"


def pct(x: float) -> float:
    return round(float(np.expm1(x)) * 100, 1)


def tweeks(day: str) -> float:
    mid = datetime.fromisoformat(day).replace(tzinfo=timezone.utc) + timedelta(hours=22)   # 10:00 start + 12 h
    return (mid - LAUNCH).total_seconds() / (7 * 86400)


def day_list(a: str, b: str) -> list[str]:
    d0, d1 = datetime.fromisoformat(str(a)), datetime.fromisoformat(str(b))
    return [(d0 + timedelta(days=i)).date().isoformat() for i in range((d1 - d0).days + 1)]


# ------------------------------------------------------------------ data
def load(data: Path):
    os.environ["WOWGOLD_DATA"] = str(data)
    os.environ.setdefault("WOWGOLD_CACHE", tempfile.mkdtemp(prefix="lifecycle_cache_"))
    from wowgold import predictions as P
    from wowgold.auctionator import as_daily, load_backfill, scan_outliers
    from wowgold.config import Paths
    from wowgold.store import Store
    from wowgold.universe import Universe

    p = Paths()
    store = Store(p.data, p.cache)
    meta = store.load_items_meta()
    uni = Universe.load(p.config / "universe.yaml")
    uni.resolve(meta)
    frames = {}
    for h in HOUSES:
        d = P.valid_house_days(store.load_daily(h, months=6), MIN_HOURS)
        d = d[d["day"] >= API_FROM][["day", "item", "min_med", "qty_avg"]].copy()
        d["src"] = "api"
        frames[h] = d
    bf = as_daily(load_backfill(store))
    bf = bf[bf["min_med"] > 0]
    n = bf.groupby("day")["item"].nunique()      # goods the day's scan saw, before outliers are taken out
    bf = bf[~scan_outliers(bf).to_numpy()]
    bf = bf[bf["day"].isin(n[n >= FULL_SCAN].index) & (bf["day"] < API_FROM)][["day", "item", "min_med", "qty_avg"]]
    bf = bf.assign(src="scan")
    frames[PRIMARY] = pd.concat([bf, frames[PRIMARY]], ignore_index=True)
    return P, meta, uni, frames


def resolve(P, meta, uni, spec) -> list[int]:
    if isinstance(spec, str) and spec.startswith("tag:"):
        tag = spec[4:]
        return sorted(i for i in meta if tag in uni.tags_for(int(i), meta))
    return sorted(set(P.resolve_goods(list(spec), meta).values()))


def panel(frames: dict, drop_days=()) -> dict:
    """Per house: log(p / ref) per item and day, the control index per day, and the reference quantities."""
    out = {}
    drop = set(drop_days)
    for h, d in frames.items():
        ref_rows = d[d["day"].isin(REF_DAYS) & (d["src"] == "api")]
        g = ref_rows.groupby("item")
        ref = g["min_med"].median()[g["min_med"].count() >= 2]
        qty = g["qty_avg"].median()
        d = d[d["item"].isin(ref.index)].copy()
        d["lr"] = np.log(d["min_med"].astype(float)) - np.log(d["item"].map(ref).astype(float))
        wide = d.pivot_table(index="day", columns="item", values="lr", aggfunc="median").sort_index()
        wide = wide[~wide.index.isin(drop)]
        ctrl_items = qty[qty >= CONTROL_MIN_LISTED].index.intersection(wide.columns)
        ctrl = wide[ctrl_items].median(axis=1)
        src = d.groupby("day")["src"].first()
        out[h] = {"wide": wide, "ctrl": ctrl, "src": src}
    return out


def basket_index(pan: dict, h: int, items: list[int]) -> pd.DataFrame:
    w = pan[h]["wide"]
    cols = [i for i in items if i in w.columns]
    if not cols:
        return pd.DataFrame(columns=["t", "abs", "rel", "n"], index=pd.Index([], dtype=object))
    sub = w[cols]
    n = sub.notna().sum(axis=1)
    need = 1 if len(cols) == 1 else math.ceil(len(cols) / 2)
    a = sub.median(axis=1)[n >= need]
    df = pd.DataFrame({"abs": a, "rel": a - pan[h]["ctrl"].reindex(a.index), "n": n[n >= need]})
    df["t"] = [tweeks(x) for x in df.index]
    return df.dropna(subset=["rel"])


# ------------------------------------------------------------------ shapes
def fit(model: str, t: np.ndarray, y: np.ndarray) -> dict:
    if model == "none":
        k = np.argsort(t)[-3:]
        return {"c": float(np.median(y[k])), "resid": float(np.std(y - np.median(y[k])))}
    if model == "damped":
        k = np.argsort(t)[-3:]
        r = fit("recent", t, y)
        return {"c": float(np.median(y[k])), "b": r["b"], "t0": float(t.max()), "resid": r["resid"],
                "se_b": r["se_b"]}
    if model in ("linear", "recent"):
        if model == "recent":
            keep = t >= t.max() - 2.0
            t, y = t[keep], y[keep]
        if len(t) < 3:
            return {"a": float(np.median(y)), "b": 0.0, "resid": 0.0, "se_b": 0.0}
        b, a = np.polyfit(t, y, 1)
        r = y - (a + b * t)
        s2 = float(np.sum(r ** 2) / max(len(t) - 2, 1))
        se_b = math.sqrt(s2 / max(np.sum((t - t.mean()) ** 2), 1e-9))
        return {"a": float(a), "b": float(b), "resid": math.sqrt(s2), "se_b": se_b, "t0": float(t.max())}
    if model == "power":
        x = np.log(t)
        b, a = np.polyfit(x, y, 1)
        r = y - (a + b * x)
        return {"a": float(a), "b": float(b), "resid": float(np.sqrt(np.sum(r ** 2) / max(len(t) - 2, 1)))}
    if model == "expfloor":
        best = None
        for tau in TAUS:
            X = np.column_stack([np.ones_like(t), np.exp(-t / tau)])
            coef, *_ = np.linalg.lstsq(X, y, rcond=None)
            sse = float(np.sum((y - X @ coef) ** 2))
            if best is None or sse < best[0]:
                best = (sse, tau, coef)
        sse, tau, coef = best
        return {"f": float(coef[0]), "A": float(coef[1]), "tau": float(tau),
                "resid": math.sqrt(sse / max(len(t) - 3, 1))}
    raise ValueError(model)


def predict(model: str, p: dict, t) -> np.ndarray:
    t = np.asarray(t, dtype=float)
    if model == "none":
        return np.full_like(t, p["c"])
    if model == "damped":
        h = np.clip(t - p["t0"], 0, None)
        return p["c"] + p["b"] * PHI * (1 - PHI ** h) / (1 - PHI)
    if model in ("linear", "recent"):
        return p["a"] + p["b"] * t
    if model == "power":
        return p["a"] + p["b"] * np.log(t)
    if model == "expfloor":
        return p["f"] + p["A"] * np.exp(-t / p["tau"])
    raise ValueError(model)


def prior_path(entry, t0: float, t) -> np.ndarray:
    """The log change a lifecycle_drift_per_week entry gives from week t0 to week t (early/late with a switch)."""
    t = np.asarray(t, dtype=float)
    if not isinstance(entry, dict):
        return float(entry) * (t - t0)
    sw, e, la = float(entry.get("switch_weeks_after_launch", 12)), float(entry.get("early", 0)), float(entry.get("late", 0))
    early = np.clip(np.minimum(t, sw) - t0, 0, None) if t0 < sw else np.zeros_like(t)
    late = np.clip(t - max(t0, sw), 0, None)
    return e * early + la * late


def prior_test(pan: dict, items: list[int], entry) -> dict:
    """The prior's drift as a shape, out of sample like the others: no change plus the drift, on 114 and the
    other houses, against no change (fold errors on the rel index)."""
    s114 = basket_index(pan, PRIMARY, items)
    out = {}
    for fold, last in FOLDS.items():
        tr, te = s114[s114.index <= last], s114[s114.index > last]
        if len(tr) < 5 or len(te) < 3:
            continue
        t0 = float(tr["t"].max())
        c = float(np.median(tr["rel"].to_numpy()[np.argsort(tr["t"].to_numpy())[-3:]]))
        e_p = c + prior_path(entry, t0, te["t"].to_numpy()) - te["rel"].to_numpy()
        e_n = c - te["rel"].to_numpy()
        r = {"mae_114_prior": float(np.mean(np.abs(e_p))), "mae_114_none": float(np.mean(np.abs(e_n)))}
        po, no = [], []
        for h in HOUSES[1:]:
            sh = basket_index(pan, h, items)
            trh, teh = sh[sh.index <= last], sh[sh.index > last]
            if len(trh) < 2 or len(teh) < 3:
                continue
            ch = float(np.median(trh["rel"].to_numpy()[np.argsort(trh["t"].to_numpy())[-3:]]))
            t0h = float(trh["t"].max())
            po.append(float(np.mean(np.abs(ch + prior_path(entry, t0h, teh["t"].to_numpy()) - teh["rel"].to_numpy()))))
            no.append(float(np.mean(np.abs(ch - teh["rel"].to_numpy()))))
        r["houses_prior_better"] = f"{sum(a < b for a, b in zip(po, no))} of {len(po)}"
        out[fold] = r
    return out


def weekly_slope(model: str, p: dict, t: float) -> float:
    """The shape's drift per week at week t (log)."""
    return float(predict(model, p, [t + 0.5])[0] - predict(model, p, [t - 0.5])[0])


# ------------------------------------------------------------------ out of sample
def oos(pan: dict, items: list[int], col: str = "rel", noise_pan: dict | None = None) -> dict:
    """Mean absolute error over the test days, per shape, on 114 and on the other houses."""
    res = {}
    s114 = basket_index(pan, PRIMARY, items)
    for fold, last in FOLDS.items():
        tr = s114[s114.index <= last]
        te = s114[s114.index > last]
        if len(tr) < 5 or len(te) < 3:
            continue
        fits = {m: fit(m, tr["t"].to_numpy(), tr[col].to_numpy()) for m in MODELS}
        r = {"n_fit": len(tr), "n_test": len(te), "mae_114": {}, "end_err_114": {}, "mae_other": {}, "sq": {},
             "test_days": [te.index[0], te.index[-1]]}
        for m in MODELS:
            e = predict(m, fits[m], te["t"].to_numpy()) - te[col].to_numpy()
            r["mae_114"][m] = float(np.mean(np.abs(e)))
            r["end_err_114"][m] = float(np.mean(e[-3:]))          # signed, the last three test days
            r["sq"].setdefault(m, []).extend((e ** 2).tolist())
        # other houses: 114's fitted shape, shifted to the house's own level on its fitted API days
        other = {m: [] for m in MODELS}
        for h in HOUSES[1:]:
            sh = basket_index(pan, h, items)
            trh, teh = sh[sh.index <= last], sh[sh.index > last]
            if len(trh) < 2 or len(teh) < 3:
                continue
            for m in MODELS:
                if m == "none":
                    k = np.argsort(trh["t"].to_numpy())[-3:]
                    pr = np.full(len(teh), np.median(trh[col].to_numpy()[k]))
                else:
                    shift = float(np.median(trh[col].to_numpy() - predict(m, fits[m], trh["t"].to_numpy())))
                    pr = predict(m, fits[m], teh["t"].to_numpy()) + shift
                e = pr - teh[col].to_numpy()
                other[m].append(float(np.mean(np.abs(e))))
                r["sq"][m].extend((e ** 2).tolist())
        r["mae_other"] = {m: (float(np.median(v)) if v else None) for m, v in other.items()}
        # the band's coverage on 114's test days: equal weights over the mixed shapes, the noise of every API day
        # (a leak into the band's width, not its centre)
        noise = weekly_noise(noise_pan or pan, items, col)
        rng = np.random.default_rng(RNG_SEED)
        inside, below, above = 0, 0, 0
        for tt, yy in zip(te["t"].to_numpy(), te[col].to_numpy()):
            h = tt - float(tr["t"].max())
            dr = np.concatenate([rng.normal(float(predict(m, fits[m], [tt])[0]),
                                            math.sqrt(noise ** 2 * h + fits[m]["resid"] ** 2), 2000) for m in MIX])
            lo, hi = np.quantile(dr, [0.1, 0.9])
            inside += lo <= yy <= hi
            below += yy < lo
            above += yy > hi
        r["band_114"] = {"inside": int(inside), "below": int(below), "above": int(above)}
        r["houses_other"] = len(other["none"])
        r["fits"] = fits
        res[fold] = r
    return res


def weights_from(o: dict) -> dict:
    sq = {m: [] for m in MODELS}
    for r in o.values():
        for m in MODELS:
            sq[m] += r["sq"][m]
    mse = {m: (float(np.mean(v)) if v else np.nan) for m, v in sq.items()}
    inv = {m: (1.0 / max(mse[m], 1e-4) if np.isfinite(mse[m]) else 0.0) for m in MIX}
    tot = sum(inv.values()) or 1.0
    return {m: inv[m] / tot for m in MIX}, mse


# ------------------------------------------------------------------ extrapolation
def rw_noise(ser: pd.Series) -> float | None:
    """The random-walk part of a daily index, per week: var(7-day change) = 7 s^2 + 2 e^2 and var(1-day change) =
    s^2 + 2 e^2, so s^2 = (var7 - var1) / 6 (day-to-day noise e, which does not grow with the horizon, drops out)."""
    ser = pd.Series(ser.to_numpy(), index=pd.to_datetime(ser.index)).asfreq("D")
    c1, c7 = (ser.shift(-1) - ser).dropna(), (ser.shift(-7) - ser).dropna()
    if len(c1) < 5 or len(c7) < 3:
        return None
    s2 = max((float(c7.var()) - float(c1.var())) / 6.0, float(c1.var()) / 7.0 * 0.25)
    return math.sqrt(7.0 * s2)


def weekly_noise(pan: dict, items: list[int], col: str) -> float:
    """Median over houses of the random-walk sd per week of the basket's index on API days. The floor (a quarter
    of the 1-day variance, per day) keeps a basket whose 7-day changes happen to be calmer than its daily ones
    from reading as noise-free."""
    sds = []
    for h in HOUSES:
        s = basket_index(pan, h, items)
        s = s[s.index >= API_FROM][col]
        if len(s) < 9:
            continue
        v = rw_noise(s)
        if v is not None:
            sds.append(v)
    return float(np.median(sds)) if sds else 0.15


def good_scatter(pan: dict, items: list[int]) -> float:
    """Per week, how far a single good wanders from its basket (pooled over houses, API days)."""
    if len(items) < 2:
        return 0.0
    vals = []
    for h in HOUSES:
        w = pan[h]["wide"]
        cols = [i for i in items if i in w.columns]
        if len(cols) < 2:
            continue
        sub = w.loc[w.index >= API_FROM, cols]
        dev = sub.sub(sub.median(axis=1), axis=0)
        a, b = dev.iloc[:3].median(), dev.iloc[-3:].median()
        weeks = (tweeks(dev.index[-1]) - tweeks(dev.index[0])) or 1
        vals += list(((b - a) / math.sqrt(weeks)).dropna())
    return float(np.std(vals)) if len(vals) >= 3 else 0.1


class Forecaster:
    def __init__(self, pan: dict, items: list[int], weights: dict, col: str = "rel", noise_pan: dict | None = None):
        s = basket_index(pan, PRIMARY, items)
        self.s, self.col = s, col
        self.t_last = float(s["t"].max())
        self.fits = {m: fit(m, s["t"].to_numpy(), s[col].to_numpy()) for m in MODELS}
        self.noise = weekly_noise(noise_pan or pan, items, col)   # every API day: the noise is read with the event
        self.w = weights

    def draws(self, t: float, rng, scatter: float = 0.0) -> np.ndarray:
        h = max(t - self.t_last, 0.0)
        ms = rng.choice(MIX, size=DRAWS, p=[self.w[m] for m in MIX])
        out = np.empty(DRAWS)
        for m in MIX:
            k = ms == m
            mu = float(predict(m, self.fits[m], [t])[0])
            extra = 0.0
            if m == "damped":
                extra = (self.fits[m]["se_b"] * PHI / (1 - PHI)) ** 2
            sd = math.sqrt(self.noise ** 2 * h + self.fits[m]["resid"] ** 2 + extra + scatter ** 2 * h)
            out[k] = rng.normal(mu, sd, k.sum())
        return out

    def point(self, t: float) -> dict:
        return {m: float(predict(m, self.fits[m], [t])[0]) for m in MODELS}


def window_obs(s: pd.DataFrame, days: list[str], col: str) -> float | None:
    v = s.loc[s.index.isin(days), col]
    return float(v.median()) if len(v) else None


# ------------------------------------------------------------------ cards
def load_cards() -> list[dict]:
    out = []
    for f in sorted(CARD_DIR.glob("P*.yaml")):
        c = yaml.safe_load(f.read_text(encoding="utf-8"))
        if c.get("kind") == "play_call" or "target" not in c or "forecast" not in c:
            continue
        t = c["target"]
        if t.get("houses") != [PRIMARY] or t.get("measure") != "log_change" or t.get("against") != "absolute":
            print(f"{c['id']}: not an absolute log_change card on {PRIMARY} alone; left out")
            continue
        out.append({"id": c["id"], "goods": t["goods"], "houses": t["houses"], "against": t["against"],
                    "base": day_list(*t["base_window"]), "target": day_list(*t["target_window"]),
                    "q": [c["forecast"]["q10"], c["forecast"]["q50"], c["forecast"]["q90"]],
                    "measure": t["measure"]})
    return out


def card_tag(card_id: str) -> str:
    for k, v in {"mooncloth": "mooncloth", "felcloth": "felcloth", "runecloth": "runecloth",
                 "black-lotus": "black_lotus", "enchanting-endgame": "ench_endgame", "disenchant": "ench_leveling",
                 "high-herbs": "flask_herbs", "flask": "raid_consumable", "fire-protection": "raid_consumable",
                 "raid-kit": "raid_consumable", "raid-runup": "raid_consumable", "leather": "leather"}.items():
        if k in card_id:
            return v
    return ""


# ------------------------------------------------------------------ main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, type=Path, help="a copy of the data branch")
    ap.add_argument("--json", type=Path, help="write every number to this file as well")
    ap.add_argument("--exevent", action="store_true", help="leave the raid unlock days (Dec 2-11) out of fits and tests")
    a = ap.parse_args()
    P, meta, uni, frames = load(a.data)
    pan = panel(frames, EVENT_DAYS if a.exevent else ())
    pan_full = pan if not a.exevent else panel(frames)   # the cards' base windows are read on every day
    rng = np.random.default_rng(RNG_SEED)
    out = {"days_114": {"scan": sorted(pan[PRIMARY]["src"][pan[PRIMARY]["src"] == "scan"].index.tolist()),
                        "api": sorted(pan[PRIMARY]["src"][pan[PRIMARY]["src"] == "api"].index.tolist())},
           "baskets": {}, "control": {}, "cards": [], "analogs": {}}
    last_day = out["days_114"]["api"][-1]
    print(f"house 114: {len(out['days_114']['scan'])} full scan days, {len(out['days_114']['api'])} API days "
          f"to {last_day}; t_last = {tweeks(last_day):.2f} weeks")

    # the control, absolute, on 114 and its shapes (no out-of-sample weights for it: equal over the shapes)
    c = pan[PRIMARY]["ctrl"].dropna()
    cs = pd.DataFrame({"t": [tweeks(x) for x in c.index], "rel": c.to_numpy()}, index=c.index)
    out["control"]["series_114"] = {d: round(float(v), 4) for d, v in c.items()}
    cfits = {m: fit(m, cs["t"].to_numpy(), cs["rel"].to_numpy()) for m in MODELS}
    out["control"]["by_house_dec11_13_vs_ref"] = {
        h: round(float(pan[h]["ctrl"].reindex(day_list("2026-12-11", last_day)).median()), 4) for h in HOUSES}

    class Ctrl(Forecaster):
        def __init__(self):
            self.s, self.col, self.t_last = cs, "rel", float(cs["t"].max())
            self.fits = cfits
            sds = [rw_noise(pan_full[h]["ctrl"][pan_full[h]["ctrl"].index >= API_FROM].dropna()) for h in HOUSES]
            self.noise = float(np.median([x for x in sds if x is not None]))
            self.w = {m: 1 / len(MIX) for m in MIX}
    ctrl_fc = Ctrl()
    out["control"]["noise_week"] = round(ctrl_fc.noise, 4)
    out["control"]["fits"] = cfits
    c_now = float(cs["rel"].iloc[-3:].median())
    out["control"]["horizon_from_now"] = {hw: [float(np.quantile(ctrl_fc.draws(ctrl_fc.t_last + hw, rng) - c_now, q))
                                               for q in (0.1, 0.5, 0.9)] for hw in (13, 26, 52)}

    ids = {b: resolve(P, meta, uni, spec) for b, spec in BASKETS.items()}
    cards = load_cards()
    for cd in cards:
        ids["card:" + cd["id"]] = sorted(set(P.resolve_goods(cd["goods"], meta).values()))

    drift_cfg = (yaml.safe_load((REPO / "config" / "priors.yaml").read_text(encoding="utf-8"))
                 .get("lifecycle_drift_per_week") or {})
    capped = {}   # card id -> log(cap / base) for a single capped good on 114 (Black Lotus: the 50g Black Market)
    for cd in cards:
        if len(cd["goods"]) == 1:
            i = ids["card:" + cd["id"]][0]
            cc = uni.cap_copper(i, meta)
            w = frames[PRIMARY]
            bv = w[(w["item"] == i) & w["day"].isin(cd["base"]) & (w["src"] == "api")]["min_med"].median()
            if cc and bv > 0:
                capped[cd["id"]] = float(np.log(cc / bv))
    out["caps"] = capped
    fcs = {}
    for b, items in ids.items():
        s = basket_index(pan, PRIMARY, items)
        if len(s) < 8:
            print(f"{b}: too few days ({len(s)})")
            continue
        o = oos(pan, items, noise_pan=pan_full)
        w, mse = weights_from(o)
        fc = Forecaster(pan, items, w, noise_pan=pan_full)
        fcs[b] = fc
        rec = {"goods": len(items), "goods_seen_114": int(sum(i in pan[PRIMARY]["wide"].columns for i in items)),
               "oos": {f: {k: v for k, v in r.items() if k not in ("sq", "fits")} for f, r in o.items()},
               "oos_fits_fold1": o.get("fold1", {}).get("fits"),
               "weights": w, "mse": mse, "fits": fc.fits, "noise_week": fc.noise,
               "scatter_week": good_scatter(pan_full, items),
               "series_114_rel": {d: round(float(v), 4) for d, v in s["rel"].items()},
               "series_114_abs": {d: round(float(v), 4) for d, v in s["abs"].items()},
               "slope_week_now": {m: weekly_slope(m, fc.fits[m], fc.t_last) for m in MODELS},
               "slope_week_26": {m: weekly_slope(m, fc.fits[m], 26.0) for m in MODELS},
               }
        # per-house API-day slope (rel), as the house spread
        sl = {}
        for h in HOUSES:
            sh = basket_index(pan, h, items)
            sh = sh[sh.index >= API_FROM]
            if len(sh) >= 8:
                sl[h] = float(np.polyfit(sh["t"], sh["rel"], 1)[0])
        rec["api_slope_by_house"] = sl
        # horizons: rel change from now (median of the last three days) at +4, +13, +26, +52 weeks
        now = float(s["rel"].iloc[-3:].median())
        hz = {}
        for hw in (4, 9, 13, 26, 39, 52):
            dr = fc.draws(fc.t_last + hw, rng) - now
            hz[hw] = [float(np.quantile(dr, q)) for q in (0.1, 0.5, 0.9)]
        rec["horizon_rel_from_now"] = hz
        tests = []
        if b in PRIOR_TAGS and b in drift_cfg:
            tests.append(("config", drift_cfg[b]))
        if b in PENDING:
            tests.append(PENDING[b])
        for name, entry in tests:
            pr = {}
            for hw in (4, 13, 26, 52):
                dr = fc.draws(fc.t_last + hw, rng) - now
                v = float(prior_path(entry, fc.t_last, fc.t_last + hw))
                pr[hw] = {"prior": v, "pit": float(np.mean(dr < v))}
            rec.setdefault("prior_tests", []).append({"name": name, "entry": entry,
                                                      "oos": prior_test(pan, items, entry), "vs_band": pr})
        out["baskets"][b] = rec

    # the cards
    for cd in cards:
        b = "card:" + cd["id"]
        if b not in fcs:
            continue
        fc = fcs[b]
        tT = float(np.mean([tweeks(d) for d in cd["target"]]))
        s = basket_index(pan_full, PRIMARY, ids[b])
        base_rel, base_abs = window_obs(s, cd["base"], "rel"), window_obs(s, cd["base"], "abs")
        ctrl_base = base_abs - base_rel
        scat = out["baskets"][b]["scatter_week"]
        cdr = ctrl_fc.draws(tT, rng) - ctrl_base
        cap = capped.get(cd["id"])

        def absolute(rel_draws, cdr=cdr, cap=cap):
            ab = rel_draws + cdr
            return np.minimum(ab, cap) if cap is not None else ab
        # the median good: the basket's own band (its centre is what a card's q50 is compared with)
        rel = fc.draws(tT, rng) - base_rel
        bk = absolute(rel)
        # one good: the band widened by a good's own wander around its basket (what a card's q10-q90 must hold)
        ab = absolute(fc.draws(tT, rng, scat) - base_rel)
        q10, q50, q90 = (float(np.quantile(bk, q)) for q in (0.1, 0.5, 0.9))
        g10, g90 = (float(np.quantile(ab, q)) for q in (0.1, 0.9))
        pit = float(np.mean(bk < cd["q"][1]))
        cov = float(np.mean((ab > cd["q"][0]) & (ab < cd["q"][2])))
        pts = {m: float(predict(m, fc.fits[m], [tT])[0] - base_rel + predict(m, ctrl_fc.fits[m], [tT])[0] - ctrl_base)
               for m in MODELS}
        gap = cd["q"][1] - q50
        verdict = "consistent"
        if pit < 1 / 3 and gap <= -0.25:
            verdict = "leans low"
        if pit > 2 / 3 and gap >= 0.25:
            verdict = "leans high"
        if pit < 0.1:
            verdict = "against (low)"
        if pit > 0.9:
            verdict = "against (high)"
        tag = card_tag(cd["id"])
        tag_fc = fcs.get(tag)
        tag_q50 = None
        if tag_fc is not None:
            tb = window_obs(basket_index(pan_full, PRIMARY, ids[tag]), cd["base"], "rel")
            tag_q50 = float(np.median(tag_fc.draws(tT, rng) - tb + cdr)) if tb is not None else None
        out["cards"].append({"id": cd["id"], "goods": cd["goods"], "target": [cd["target"][0], cd["target"][-1]],
                             "weeks_ahead": round(tT - fc.t_last, 1), "card_q": cd["q"],
                             "life_q": [q10, q50, q90], "life_good_band": [g10, g90],
                             "life_rel_q50": float(np.median(rel)),
                             "life_ctrl_q50": float(np.median(cdr)), "points_abs": pts,
                             "pit_of_card_q50": pit, "life_mass_in_card_band": cov, "verdict": verdict,
                             "gap_q50": gap, "tag": tag, "tag_curve_q50": tag_q50,
                             "weights": fc.w})

    # analog checks: rel change between windows on 114 (scans) and seven houses (API)
    def chg(items, h, w0, w1, col="rel"):
        s = basket_index(pan, h, items)
        a0, a1 = window_obs(s, w0, col), window_obs(s, w1, col)
        return None if a0 is None or a1 is None else a1 - a0
    wk1 = day_list("2026-11-08", "2026-11-13")
    wk3 = day_list("2026-11-22", "2026-11-25")
    ref = REF_DAYS
    end = day_list("2026-12-11", last_day)
    for b in BASKETS:
        if b not in ids:
            continue
        r = {"wk1_to_ref_114": chg(ids[b], PRIMARY, wk1, ref), "wk3_to_ref_114": chg(ids[b], PRIMARY, wk3, ref),
             "ref_to_end_114": chg(ids[b], PRIMARY, ref, end)}
        hs = [chg(ids[b], h, ref, end) for h in HOUSES]
        hs = [x for x in hs if x is not None]
        r["ref_to_end_7h_median"] = float(np.median(hs)) if hs else None
        r["ref_to_end_houses_down"] = f"{sum(x < 0 for x in hs)} of {len(hs)}"
        r["source_step_nov27_28"] = chg(ids[b], PRIMARY, ["2026-11-27"], ["2026-11-28"])
        out["analogs"][b] = r

    report(out)
    if a.json:
        a.json.write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


def report(out: dict) -> None:
    print("\n## Out of sample: mean absolute error (log) over the test days, rel index; 114 fit / other houses")
    print("| basket | fold | " + " | ".join(MODELS) + " | best |")
    for b, r in out["baskets"].items():
        if b.startswith("card:"):
            continue
        for f, o in r["oos"].items():
            m114 = o["mae_114"]
            mo = o["mae_other"]
            best = min(MODELS, key=lambda m: m114[m])
            cells = [f"{m114[m]:.3f}/{mo[m]:.3f}" if mo[m] is not None else f"{m114[m]:.3f}/-" for m in MODELS]
            bd = o["band_114"]
            print(f"| {b} | {f} {o['test_days'][0][5:]}..{o['test_days'][1][5:]} | " + " | ".join(cells)
                  + f" | {best} | band in/below/above {bd['inside']}/{bd['below']}/{bd['above']} |")
    tally = {m: [0, 0, 0, 0] for m in MODELS if m != "none"}   # beats none on 114, tests; on other houses, tests
    band = [0, 0, 0]
    for b, r in out["baskets"].items():
        if b.startswith("card:"):
            continue
        for o in r["oos"].values():
            for m in tally:
                tally[m][0] += o["mae_114"][m] < o["mae_114"]["none"]
                tally[m][1] += 1
                if o["mae_other"].get(m) is not None:
                    tally[m][2] += o["mae_other"][m] < o["mae_other"]["none"]
                    tally[m][3] += 1
            band = [band[0] + o["band_114"]["inside"], band[1] + o["band_114"]["below"], band[2] + o["band_114"]["above"]]
    print("beats no change (114 tests; other-house tests):",
          {m: f"{v[0]}/{v[1]}; {v[2]}/{v[3]}" for m, v in tally.items()})
    print(f"mixture band on 114's test days: inside {band[0]}, below {band[1]}, above {band[2]} "
          f"({band[0] / max(sum(band), 1):.0%} inside, 80% expected)")
    out["oos_tally"], out["oos_band"] = tally, band
    print("\n## Shape weights (1/MSE, both folds, all houses) and the weekly drift now and at week 26 (log)")
    for b, r in out["baskets"].items():
        if b.startswith("card:"):
            continue
        w = " ".join(f"{m}={r['weights'][m]:.2f}" for m in MIX)
        sn = " ".join(f"{m}={r['slope_week_now'][m]:+.3f}" for m in MODELS)
        s26 = " ".join(f"{m}={r['slope_week_26'][m]:+.3f}" for m in MODELS)
        print(f"{b}: n={r['goods_seen_114']} noise={r['noise_week']:.3f} scatter={r['scatter_week']:.3f}\n"
              f"   w: {w}\n   now: {sn}\n   wk26: {s26}")
        hz = r["horizon_rel_from_now"]
        print("   rel from now, q10/q50/q90: " + "; ".join(
            f"+{k}w {v[0]:+.2f}/{v[1]:+.2f}/{v[2]:+.2f}" for k, v in hz.items()))
    print("\n## The drifts of config/priors.yaml as shapes (rel; out of sample, and where they fall in the band)")
    for b, r in out["baskets"].items():
        for pt in r.get("prior_tests", []):
            print(b, pt["name"], pt["entry"], {f: {k: (round(v, 3) if isinstance(v, float) else v) for k, v in o.items()}
                                               for f, o in pt["oos"].items()})
            print("   path from now and its percentile in the band:",
                  "; ".join(f"+{k}w {v['prior']:+.2f} (p{v['pit'] * 100:.0f})" for k, v in pt["vs_band"].items()))
    print("\n## Control on 114 (absolute house level against Nov 28-30)")
    c = out["control"]["series_114"]
    print(" ".join(f"{d[5:]}:{v:+.3f}" for d, v in c.items()))
    print("control from now, q10/q50/q90:", {k: [round(x, 2) for x in v] for k, v in out["control"]["horizon_from_now"].items()})
    print("by house Dec 11-end:", out["control"]["by_house_dec11_13_vs_ref"], "noise", out["control"]["noise_week"])
    print("\n## Analog checks (rel, log)")
    for b, r in out["analogs"].items():
        print(b, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
    print("\n## Cards (absolute log change on 114): card q10/q50/q90 | lifecycle q10/q50/q90 | PIT of card q50 | verdict")
    for c in out["cards"]:
        cq, lq = c["card_q"], c["life_q"]
        print(f"| {c['id']} | {c['target'][0]} | +{c['weeks_ahead']}w | {cq[0]:+.2f}/{cq[1]:+.2f}/{cq[2]:+.2f} | "
              f"{lq[0]:+.2f}/{lq[1]:+.2f}/{lq[2]:+.2f} | good {c['life_good_band'][0]:+.2f}..{c['life_good_band'][1]:+.2f} | rel {c['life_rel_q50']:+.2f} ctrl {c['life_ctrl_q50']:+.2f} | "
              f"{c['pit_of_card_q50']:.2f} | in-band {c['life_mass_in_card_band']:.2f} | gap {c['gap_q50']:+.2f} | "
              f"{c['verdict']} | tag {c['tag']} {c['tag_curve_q50'] if c['tag_curve_q50'] is None else round(c['tag_curve_q50'], 2)}")
        print("    points: " + " ".join(f"{m}={v:+.2f}" for m, v in c["points_abs"].items())
              + " | w " + " ".join(f"{m}={c['weights'][m]:.2f}" for m in MIX))


if __name__ == "__main__":
    main()
