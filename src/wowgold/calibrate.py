"""Calibration of the wager odds: are the chances on the cards honest, and what makes them so.

Two parts:

* The FITTED MODEL PARAMETERS (config/model.yaml): the shape of the simulated price paths (fat tails, how fast a
  passing dip fades, how much of the forecast's spread passes rather than lasts, the cap on a day's noise, the
  forecast band's width, how much an item's own volatility is trusted) and a post-hoc CALIBRATION MAP per item class
  (monotone, shrunk toward "the model is right" where data is thin). `load()` reads them (defaults when the file or a
  key is missing), `calibrated_unit()` turns a card's raw simulated chances into calibrated ones and keeps the raw
  ones for transparency.

* The BACKTEST HARNESS that produced them: replays the card simulation on our history with strictly causal inputs
  (each day sees only data up to that day), for many (item, day, entry, target, horizon) cases, and grades every case
  with the tradable rule the paper trades use (the LOWEST listing must come down to the entry to fill, and later
  stand at or above the target). On Auctionator-scan days the lowest listing is the day's lowest minimum
  (`min_low`); days that look like partial scans are left out of the grading. Run: `python -m wowgold.calibrate fit
  --data <copy of the data branch>`.

The live odds check (wagers.odds_check) keeps grading real cards; `find_refit` proposes a refit when live grading
drifts (a research finding: the owner decides).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .config import REPO_ROOT, load_yaml

MODEL_PATH = REPO_ROOT / "config" / "model.yaml"

# the values the engine shipped with (Nov 28, quick calibration); config/model.yaml overrides them
DEFAULTS: dict[str, Any] = {
    "df": 4,                  # Student-t degrees of freedom for daily shocks
    "phi": 0.5,               # a passing deviation from the usual lowest listing keeps this share each day
    "transient": 0.75,        # passing noise, as a share of the forecast's non-growing spread
    "max_daily_noise": 0.25,  # cap on a day's passing noise (log)
    "band_scale": 1.35,       # forecast band widening
    "vol_shrink": 0.5,        # weight of an item's own volatility vs the market's typical one
    "maps": {},               # per class: {"p_hit": [[x, y], ...], "p_fill": ..., "p_profit": ...}
}
CLASSES = ("liquid", "thin", "consumable", "scarce", "gear")
GRADED_HORIZON = 5   # the longest horizon the backtest could grade (scans leave no fully seen window past 5 days)
_CACHE: dict[str, Any] = {}


# ---------------------------------------------------------------------------------------------- the parameters
def load(path: Path | str | None = None, refresh: bool = False) -> dict:
    """The fitted parameters (defaults for anything missing). Cached per path. WOWGOLD_MODEL points at another file
    (experiments: compare model files on the same data)."""
    import os

    p = Path(path) if path else Path(os.environ.get("WOWGOLD_MODEL") or MODEL_PATH)
    key = str(p)
    if key in _CACHE and not refresh:
        return _CACHE[key]
    raw = load_yaml(p, {}) or {}
    out = dict(DEFAULTS)
    for k in DEFAULTS:
        if k in raw and raw[k] is not None:
            out[k] = raw[k]
    out["graded_horizon_days"] = int(raw.get("graded_horizon_days") or GRADED_HORIZON)
    out["maps"] = {str(c): {str(m): [[float(x), float(y)] for x, y in pts] for m, pts in (v or {}).items()}
                   for c, v in (raw.get("maps") or {}).items()}
    _CACHE[key] = out
    return out


def item_class(meta_row: dict | None, view_row: dict | None = None) -> str:
    """liquid | thin | consumable | scarce | gear: the classes the calibration map is fitted per."""
    m = meta_row if meta_row is not None else {}
    v = view_row if view_row is not None else {}
    cid = m.get("class_id")
    try:
        cid = int(cid) if cid is not None else None
    except (TypeError, ValueError):
        cid = None
    if cid in (2, 4, 9):                         # weapons, armor, recipes
        return "gear"
    cap = v.get("cap")
    if cap is not None and not (isinstance(cap, float) and math.isnan(cap)) and float(cap) > 0:
        return "scarce"                            # a Black Market cap: Forever's scarce materials
    if cid == 0:
        return "consumable"
    q = v.get("qty_med") if v.get("qty_med") is not None else v.get("qty")
    try:
        q = float(q)
    except (TypeError, ValueError):
        q = float("nan")
    return "liquid" if not math.isnan(q) and q >= 300 else "thin"


def apply_map(p: float, pts: list | None) -> float:
    """A monotone piecewise-linear map (x ascending); identity outside it or when there is none."""
    if p is None or not pts:
        return p
    xs = [a for a, _ in pts]
    ys = [b for _, b in pts]
    return float(np.clip(np.interp(float(p), xs, ys), 0.0, 1.0))


def calibrated_unit(u: dict, card: dict, params: dict | None = None) -> dict:
    """A card's simulated per-unit results with calibrated chances. The expected profit follows: a unit makes the
    target's profit when it hits, its simulated average when it fills but misses (that part is the model's), and
    nothing when it never fills. Keeps the raw chances in card["model"]["raw"]. Past the graded horizon the maps
    don't apply: they were measured on 1-5 day cases, where e.g. the raw chance of doubling never passed ~10%, and a
    60-day card's 46% would map to 78% (docs/MODEL.md); those cards keep the model's own chances, flagged untested."""
    params = params or load()
    maps = (params.get("maps") or {}).get(card.get("class") or "", {}) or (params.get("maps") or {}).get("all", {})
    if card.get("clock") == "hourly":
        return u            # the maps were fitted on the daily clock's chances (settings wagers.sim_clock)
    if not maps or int(card.get("horizon") or 0) > int(params.get("graded_horizon_days") or GRADED_HORIZON):
        return u
    out = dict(u)
    raw = {k: u.get(k) for k in ("p_hit", "p_fill", "p_profit", "p_double", "p_half", "mean")}
    p_fill = apply_map(u.get("p_fill", 1.0), maps.get("p_fill"))
    p_hit = min(apply_map(u.get("p_hit"), maps.get("p_hit")), p_fill)
    out["p_fill"], out["p_hit"] = p_fill, p_hit
    if u.get("p_profit") is not None:
        out["p_profit"] = min(apply_map(u["p_profit"], maps.get("p_profit")), p_fill)
    if u.get("p_double") is not None:
        out["p_double"] = min(apply_map(u["p_double"], maps.get("p_double")), p_fill)
    hp = float(card["target"]) * 0.95 - float(card["entry"])
    rf, rh = float(u.get("p_fill", 1.0)), float(u.get("p_hit", 0.0))
    if rf - rh > 1e-6:
        miss = (float(u["mean"]) - rh * hp) / (rf - rh)
        out["mean"] = p_hit * hp + max(p_fill - p_hit, 0.0) * miss
    if rh > 1e-6 and "p_hit_given_fill" in u:
        out["p_hit_given_fill"] = min(1.0, p_hit / max(p_fill, 1e-9))
    card.setdefault("model", {})["raw"] = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in raw.items()}
    return out


def mark_untested(card: dict, params: dict | None = None) -> dict:
    """Flag a card whose horizon is past what the backtest graded: its odds are the model's extrapolation, so the
    dashboard, the addon and Discord say "odds untested past N days" (docs/MODEL.md)."""
    graded = int((params or load()).get("graded_horizon_days") or GRADED_HORIZON)
    if int(card.get("horizon") or 0) > graded:
        card["untested"], card["graded_horizon"] = True, graded
    return card


def find_refit(odds: dict | None, now: datetime, min_votes: int = 50, min_weeks: int = 4) -> dict | None:
    """A research finding when the live odds check says the cards' chances drifted from what happened (|z| > 2 with
    enough independent votes): propose refitting config/model.yaml. The owner decides.

    The odds check counts only wagers at their date, made by the simulation in use now (wagers.odds_check). When it
    carries its day-by-day reading, the drift must show there too: the 90% range of the per-day gaps on z's side of
    zero. One day's wagers share that day's market, so z alone overstates (research/AGENDA.md, rule 7)."""
    if not odds or odds.get("graded", 0) < min_votes or odds.get("weeks", 0) < min_weeks:
        return None
    z = float(odds.get("z") or 0.0)
    if abs(z) <= 2:
        return None
    by_day = ""
    if "days" in odds:
        rng = odds.get("day_gap_range")
        if not rng or not (rng[1] < 0 if z < 0 else rng[0] > 0):
            return None
        by_day = (f"Day by day the gap averaged {100 * float(odds.get('day_gap_mean') or 0):+.0f} points over "
                  f"{odds['days']} days of wagers (90% range {100 * rng[0]:+.0f} to {100 * rng[1]:+.0f}). ")
    word = "too optimistic" if z < 0 else "too cautious"
    return {"type": "model_refit", "title": f"The wager chances have been {word}: refit the model",
            "summary": (f"Over {odds['graded']} independent results in {odds['weeks']} weeks the cards said "
                        f"{odds.get('said', 0):.0%} on average and {odds.get('happened', 0):.0%} happened (z {z:+.1f}). "
                        + by_day +
                        "Accepting reruns the calibration on the latest history (python -m wowgold.calibrate fit) "
                        "and replaces config/model.yaml with the new fit."),
            "evidence": {k: odds.get(k) for k in ("graded", "weeks", "said", "happened", "z", "brier", "brier_base")}
                        | {k: odds[k] for k in ("clock", "days", "day_gap_mean", "day_gap_range") if k in odds},
            "patch": [{"op": "note", "text": "run: python -m wowgold.calibrate fit --data <data copy> --write"}],
            "confidence": 0.6, "impact": "medium", "status": "pending"}


# ---------------------------------------------------------------------------------------------- the backtest
@dataclass
class History:
    """Per-item daily lowest-listing history from the Auctionator scans (and API days when present)."""
    days: list[str]
    low: pd.DataFrame          # item x day: min_low (the day's lowest listing seen)
    high: pd.DataFrame         # item x day: min_high
    qty: pd.DataFrame          # item x day: quantity listed
    mid: pd.DataFrame          # item x day: (min_low + min_high) / 2 (the scan's "typical" price)
    partial: pd.DataFrame      # item x day: True where the scan looks partial (judged with the WHOLE history:
                               # for grading only, never as an input)
    meta: dict = field(default_factory=dict)
    full: list[bool] = field(default_factory=list)   # per day: a full scan (most items seen), not a quick search

    def index_of(self, day: str) -> int | None:
        try:
            return self.days.index(day)
        except ValueError:
            return None

    def window(self, t: int, horizon: int) -> list[int] | None:
        """Day indices for the calendar days after day t, up to `horizon` days, when every one of them was a full
        scan (a missing or quick-search day can't show a price, so the window can't be graded fairly)."""
        d0 = datetime.fromisoformat(self.days[t]).date()
        out = []
        for k in range(1, horizon + 1):
            i = self.index_of((d0 + timedelta(days=k)).isoformat())
            if i is None or not self.full[i]:
                return None
            out.append(i)
        return out


def load_history(data_dir: Path | str) -> History:
    from .auctionator import load_backfill, scan_outliers
    from .store import Store

    st = Store(Path(data_dir), Path(data_dir) / ".calib_cache")
    bf = load_backfill(st)
    bf["item"] = bf["item"].astype(int)
    bf["day"] = bf["day"].astype(str)
    for c in ("min_low", "min_high", "qty"):
        bf[c] = pd.to_numeric(bf[c], errors="coerce")
    bf = bf[(bf["min_low"] > 0) & (bf["min_high"] > 0)]
    bf["mid"] = (bf["min_low"] + bf["min_high"]) / 2
    piv = {c: bf.pivot_table(index="item", columns="day", values=c, aggfunc="first") for c in ("min_low", "min_high", "qty", "mid")}
    days = sorted(piv["mid"].columns)
    # grading-only cleaning (uses the whole history: a scan that caught a sliver of the usual quantity, or a price
    # far above both neighbours, isn't what the market was)
    qmed = piv["qty"].median(axis=1)
    sliver = piv["qty"].lt(0.25 * qmed, axis=0) & qmed.ge(8).values[:, None]
    d = bf[["day", "item"]].copy()
    d["mkt_avg"] = bf["mid"]
    out = scan_outliers(d)
    o = d.assign(flag=out.reindex(d.index).fillna(False).astype(bool)).pivot_table(index="item", columns="day", values="flag", aggfunc="first")
    partial = (sliver | o.reindex_like(sliver).fillna(False).astype(bool))
    meta = st.load_items_meta()
    seen = piv["min_low"][days].notna().sum(axis=0)
    full = [bool(x >= 0.5 * seen.max()) for x in seen]
    return History(days, piv["min_low"][days], piv["min_high"][days], piv["qty"][days], piv["mid"][days], partial[days],
                   meta, full)


def _robust_vol(vals: np.ndarray) -> float:
    v = vals[~np.isnan(vals)]
    if len(v) < 4:
        return float("nan")
    r = np.diff(np.log(np.clip(v, 1, None)))
    return float(1.4826 * np.median(np.abs(r - np.median(r))))


def causal_view(h: History, t: int, universe=None, lookback: int = 7, min_days: int = 4) -> pd.DataFrame:
    """The market view the live system would have built at the end of day h.days[t], from data up to that day only.
    A day is dropped as a partial look when its quantity is under a quarter of the item's PREVIOUS median quantity."""
    rows = {}
    lo = h.low.iloc[:, : t + 1].to_numpy(float)
    q = h.qty.iloc[:, : t + 1].to_numpy(float)
    md = h.mid.iloc[:, : t + 1].to_numpy(float)
    items = h.low.index.to_numpy()
    for k, item in enumerate(items):
        if np.isnan(lo[k, t]):
            continue
        qs = q[k, :t]
        prev = np.nanmedian(qs) if np.isfinite(qs).sum() >= 3 else np.nan
        ok = np.isfinite(lo[k])
        if np.isfinite(prev) and prev >= 8:
            ok &= ~(q[k] < 0.25 * prev)
        if not ok[t] or ok.sum() < min_days:
            continue
        idx = np.where(ok)[0]
        last = idx[idx > t - lookback]
        lows, mids = lo[k, last], md[k, last]
        row = {"min": lo[k, t], "mkt": md[k, t], "qty": q[k, t], "qty_med": float(np.nanmedian(q[k, last])),
               "min_b15": float(np.quantile(lows, 0.15)), "min_b50": float(np.median(lows)),
               "min_b75": float(np.quantile(lows, 0.75)), "b15": float(np.quantile(mids, 0.15)),
               "b50": float(np.median(mids)), "b75": float(np.quantile(mids, 0.75)),
               "vol_daily": _robust_vol(md[k, idx[idx > t - 14]]), "hours": float(len(idx) * 24),
               "data_quality": "backfill", "d5": np.nan, "sold_day_lo": np.nan, "name": (h.meta.get(int(item)) or {}).get("name"),
               "named": bool((h.meta.get(int(item)) or {}).get("name"))}
        if universe is not None:
            row["tags"] = sorted(universe.tags_for(int(item), h.meta))
            row["cap"] = universe.cap_copper(int(item), h.meta)
        else:
            row["tags"], row["cap"] = [], None
        rows[int(item)] = row
    return pd.DataFrame.from_dict(rows, orient="index")


@dataclass
class Case:
    item: int
    t: int
    entry: float
    target: float
    h: int
    kind: str          # "at" (at today's lowest) | "below" (a limit under the usual lowest)
    cls: str


def make_cases(h: History, views: dict[int, pd.DataFrame], rng: np.random.Generator, per_item_day: int = 2,
               targets=(1.05, 1.10, 1.25, 1.5, 2.0), horizons=(1, 2, 3, 4, 5), skip_gear: float = 0.75) -> list[Case]:
    """Cases whose whole window was fully scanned and seen for the item (fair grading). Gear is down-sampled
    (`skip_gear`): wagers are about trade goods and consumables, and gear's one-listing markets would swamp the fit."""
    from .betting import sell_anchor

    cases = []
    ok_h = {t: [x for x in horizons if h.window(t, x) is not None] for t in views}
    low = h.low
    part = h.partial
    for t, v in views.items():
        hs = ok_h.get(t) or []
        if not hs:
            continue
        for item, r in v.iterrows():
            cls = item_class(h.meta.get(int(item)), r)
            if cls == "gear" and rng.random() < skip_gear:
                continue
            a = sell_anchor(r) or r["min"]
            k = low.index.get_loc(item)
            for _ in range(per_item_day):
                hz = int(rng.choice(hs))
                win = h.window(t, hz)
                lows = low.iloc[k, win].to_numpy(float)
                if not np.isfinite(lows).all() or part.iloc[k, win].to_numpy(bool).any():
                    continue                       # the item wasn't seen every day of the window
                if rng.random() < 0.6:
                    kind, entry = "at", float(r["min"]) * 1.02
                else:
                    kind, entry = "below", float(a) * float(rng.choice([0.8, 0.9]))
                tm = float(rng.choice(targets))
                cases.append(Case(int(item), t, entry, entry * tm, hz, kind, cls))
    return cases


def realize(h: History, c: Case, floor: float = 0.0) -> dict:
    """What the paper trades would have recorded: fills when the day's lowest listing is at or under the entry (the
    suggestion day itself counts: it was on offer when the card was made), hits when a LATER day's lowest listing
    stands at or above the target; otherwise sold at 97% of the last day's lowest, after the cut. Only fully scanned
    windows (make_cases), so every day of the window has a price."""
    k = h.low.index.get_loc(c.item)
    lo = h.low.iloc[k].to_numpy(float)
    hi = h.high.iloc[k].to_numpy(float)
    win = [c.t] + (h.window(c.t, c.h) or [])
    fill = None
    for j, d in enumerate(win):
        if np.isfinite(lo[d]) and lo[d] <= c.entry:
            fill = j
            break
    if fill is None:
        return {"fill": 0.0, "hit": 0.0, "profit": 0.0, "double": 0.0}
    hit, best = False, -np.inf
    for d in win[fill + 1:]:
        best = max(best, hi[d])
        if lo[d] >= c.target:
            hit = True
            break
    if hit:
        prof = c.target * 0.95 - c.entry
    else:
        prof = max(lo[win[-1]] * 0.97 * 0.95, floor) - c.entry
    return {"fill": 1.0, "hit": float(hit), "profit": float(prof > 0), "double": float(best >= 2 * c.entry)}


def predict(cases: list[Case], h: History, views: dict[int, pd.DataFrame], fcs: dict[int, pd.DataFrame],
            params: dict, trusted: dict[int, int] | None = None) -> pd.DataFrame:
    """The live card's raw chances for every case (wagers.card_from_bet with these parameters)."""
    from . import wagers

    old = {k: getattr(wagers, k) for k in ("DF", "PHI", "TRANSIENT", "MAX_DAILY_NOISE")}
    wagers.DF, wagers.PHI = int(params["df"]), float(params["phi"])
    wagers.TRANSIENT, wagers.MAX_DAILY_NOISE = float(params["transient"]), float(params["max_daily_noise"])
    out = []
    try:
        for i, c in enumerate(cases):
            now = _day_end(h.days[c.t])
            bet = {"id": f"cal:{c.item}:{c.t}:{i}", "kind": "swing", "item": c.item, "entry_max": c.entry,
                   "target": c.target, "target_date": (now + timedelta(days=c.h)).isoformat(), "qty": 10}
            card = wagers.card_from_bet(bet, views[c.t], fcs.get(c.t), h.meta, now, trusted or {}, {}, None, holder=False)
            if not card:
                out.append(None)
                continue
            u = card["_unit"]
            out.append({"p_hit": u["p_hit"], "p_fill": u.get("p_fill", 1.0), "p_profit": u["p_profit"],
                        "p_double": u["p_double"], "snipe": card.get("snipe", False)})
    finally:
        for k, v in old.items():
            setattr(wagers, k, v)
    return pd.DataFrame([x if x else {} for x in out])


def market_drifts(data_dir: Path | str, h: History) -> dict[int, float]:
    """The live forecast's market drift (half the market index's trend, capped) as it was known at the end of each
    backtest day: the index rebuilt from the scans up to that day only."""
    from .analytics import commodity_ids, index_drift_per_week, market_index
    from .auctionator import as_daily, load_backfill
    from .store import Store

    bf = load_backfill(Store(Path(data_dir), Path(data_dir) / ".calib_cache"))
    bf["day"] = bf["day"].astype(str)
    elig = commodity_ids(h.meta)
    out = {}
    for t, day in enumerate(h.days):
        daily = as_daily(bf[bf["day"] <= day])
        ix = market_index(daily, include_backfill=True, eligible=elig) if not daily.empty else None
        out[t] = float(index_drift_per_week(ix) or 0.0)
    return out


def forecasts(h: History, views: dict[int, pd.DataFrame], params: dict, priors=None, calendar=None,
              drift: dict[int, float] | None = None) -> dict[int, pd.DataFrame]:
    """The live forecast's points per backtest day (no events unless priors/calendar are given; the market drift
    known that day when `drift` is given)."""
    from . import forecast as F
    from .calendar import Calendar
    from .pipeline import LAUNCH

    old = F.VOL_SHRINK
    F.VOL_SHRINK = float(params["vol_shrink"])
    try:
        out = {}
        empty_h = pd.DataFrame(columns=["ts", "item", "mkt"])
        for t, v in views.items():
            if v.empty:
                continue
            _, pts = F.forecast_items(v, empty_h, calendar or Calendar([], []), priors or F.Priors({}), _day_end(h.days[t]),
                                      LAUNCH, float((drift or {}).get(t, 0.0)), band_scale=float(params["band_scale"]))
            out[t] = pts
        return out
    finally:
        F.VOL_SHRINK = old


def _day_end(day: str) -> datetime:
    return datetime.fromisoformat(day).replace(tzinfo=timezone.utc) + timedelta(days=1)


# ---------------------------------------------------------------------------------------------- scoring
def _wilson(k: float, n: int, z: float = 1.645) -> tuple[float, float]:
    if n <= 0:
        return 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(max(p * (1 - p) / n + z * z / (4 * n * n), 0.0)) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def score(p: np.ndarray, y: np.ndarray) -> dict:
    p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4)
    y = np.asarray(y, float)
    base = float(y.mean()) if len(y) else 0.0
    return {"n": int(len(y)), "said": round(float(p.mean()), 4), "happened": round(base, 4),
            "brier": round(float(np.mean((p - y) ** 2)), 4),
            "logloss": round(float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))), 4),
            "brier_base": round(float(np.mean((base - y) ** 2)), 4)}


def reliability(p: np.ndarray, y: np.ndarray, edges=(0, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1.0001)) -> list[dict]:
    p, y = np.asarray(p, float), np.asarray(y, float)
    out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (p >= lo) & (p < hi)
        n = int(m.sum())
        if n:
            a, b = _wilson(float(y[m].sum()), n)
            out.append({"from": lo, "to": min(hi, 1.0), "n": n, "said": round(float(p[m].mean()), 3),
                        "happened": round(float(y[m].mean()), 3), "low": round(a, 3), "high": round(b, 3)})
    return out


def isotonic(p: np.ndarray, y: np.ndarray, w: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Pool-adjacent-violators: the monotone (non-decreasing) fit of y on p. Returns (x knots, y values)."""
    order = np.argsort(p, kind="mergesort")
    xs, ys = np.asarray(p, float)[order], np.asarray(y, float)[order]
    ws = np.ones(len(xs)) if w is None else np.asarray(w, float)[order]
    blocks = []                                   # [sum_wy, sum_w, x_lo, x_hi]
    for x, yy, ww in zip(xs, ys, ws):
        blocks.append([yy * ww, ww, x, x])
        while len(blocks) > 1 and blocks[-2][0] / blocks[-2][1] > blocks[-1][0] / blocks[-1][1]:
            a = blocks.pop()
            b = blocks.pop()
            blocks.append([a[0] + b[0], a[1] + b[1], b[2], a[3]])
    kx = np.array([(b[2] + b[3]) / 2 for b in blocks])
    ky = np.array([b[0] / b[1] for b in blocks])
    return kx, ky


def fit_map(p: np.ndarray, y: np.ndarray, min_bin: int = 40, prior_n: float = 150.0, knots: int = 12) -> list[list[float]]:
    """A calibration map: isotonic fit, thinned to at most `knots` points with at least `min_bin` cases behind each,
    then each point shrunk toward the identity by prior_n / (prior_n + n behind it). Anchored at (0,0) and (1,1)
    shrinkage-wise (no extrapolation beyond the data: the ends stay on the identity side)."""
    p, y = np.asarray(p, float), np.asarray(y, float)
    if len(p) < min_bin * 2:
        return []
    qs = np.unique(np.quantile(p, np.linspace(0, 1, knots + 1)))
    pts = []
    order = np.argsort(p)
    ps, ys = p[order], y[order]
    kx, ky = isotonic(ps, ys)
    for lo, hi in zip(qs[:-1], qs[1:]):
        m = (ps >= lo) & (ps <= hi)
        n = int(m.sum())
        if n < min_bin:
            continue
        x = float(ps[m].mean())
        iso = float(np.interp(x, kx, ky))
        w = n / (n + prior_n)
        pts.append([round(x, 4), round(w * iso + (1 - w) * x, 4)])
    if not pts:
        return []
    # monotone after shrinkage (shrinkage toward the identity keeps order, but guard against rounding)
    for i in range(1, len(pts)):
        pts[i][1] = max(pts[i][1], pts[i - 1][1])
    return [[0.0, 0.0]] + pts + [[1.0, 1.0]] if pts[0][0] > 0 else pts


def _logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4)
    return np.log(p / (1 - p))


def logloss(p: np.ndarray, y: np.ndarray) -> float:
    p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4)
    y = np.asarray(y, float)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def platt_fit(p: np.ndarray, y: np.ndarray, l2: float = 10.0, slope_only: bool = False) -> tuple[float, float]:
    """logit(q) = a + b * logit(p), ridge-penalised toward the identity (a=0, b=1). Newton steps."""
    x, y = _logit(p), np.asarray(y, float)
    a, b = 0.0, 1.0
    for _ in range(200):
        q = 1 / (1 + np.exp(-np.clip(a + b * x, -30, 30)))
        w = q * (1 - q)
        gb = float(np.sum((q - y) * x) + l2 * (b - 1))
        hbb = float(np.sum(w * x * x) + l2)
        if slope_only:
            db, da = gb / hbb, 0.0
        else:
            ga = float(np.sum(q - y) + l2 * a)
            haa, hab = float(np.sum(w) + l2), float(np.sum(w * x))
            det = haa * hbb - hab * hab
            da, db = (hbb * ga - hab * gb) / det, (haa * gb - hab * ga) / det
        da, db = float(np.clip(da, -0.5, 0.5)), float(np.clip(db, -0.5, 0.5))   # damped: rare events can't blow it up
        a, b = float(np.clip(a - da, -6, 6)), float(np.clip(b - db, 0.05, 4))
        if abs(da) + abs(db) < 1e-9:
            break
    return float(a), float(b)


def platt_knots(a: float, b: float, keep_one: bool = True) -> list[list[float]]:
    """A Platt map as knots for apply_map (dense where chances are small). `keep_one`: a sure thing stays sure
    (a listing already on offer fills)."""
    xs = [0.0, 0.002, 0.005, 0.01, 0.02, 0.035, 0.05, 0.075, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8,
          0.9, 0.95, 0.98, 0.99]
    pts = []
    for x in xs:
        y = 0.0 if x == 0 else float(1 / (1 + np.exp(-np.clip(a + b * _logit(np.array([x]))[0], -30, 30))))
        pts.append([x, round(y, 4)])
    pts.append([1.0, 1.0 if keep_one else round(float(1 / (1 + np.exp(-(a + b * _logit(np.array([1.0]))[0])))), 4)])
    for i in range(1, len(pts)):
        pts[i][1] = max(pts[i][1], pts[i - 1][1])
    return pts


def cap_knots(pts: list, upto: float) -> list:
    """A map trusted only up to `upto`, the highest raw chance its fit saw: past it, no more lift than at `upto` (and
    the plain chance once that's higher). Keeps it monotone; stops a doubles map fitted on 0-5% chances turning a
    raw 26% into 64%."""
    if not pts or upto >= 1.0:
        return pts
    xs, ys = np.array([p[0] for p in pts], float), np.array([p[1] for p in pts], float)
    mu = round(float(np.interp(upto, xs, ys)), 4)
    out = [p for p in pts if p[0] < upto] + [[round(float(upto), 4), mu]]
    if upto < mu < 1.0:
        out.append([mu, mu])
    return out + [[1.0, 1.0]]


def robust_maps(df: pd.DataFrame, split: str, metrics=("hit", "fill", "profit", "double")) -> tuple[dict, list[dict]]:
    """Calibration maps that hold up across time: for each chance, fit Platt (and slope-only Platt) on the days
    before `split` and test it on the days after, and the other way round. A map ships only if it lowers both the
    log loss and the Brier score in BOTH directions (a map that helps one score and hurts the other going forward in
    time is a level guess, not a calibration); it's then refitted on all days. Returns (maps for "all", evidence)."""
    per = np.where(df["day"].astype(str) < split, "A", "B")
    maps, evidence = {}, []
    for m in metrics:
        sub = df if m != "fill" else df[df["kind"] == "below"]          # "at" entries fill by construction
        pa = per if m != "fill" else per[(df["kind"] == "below").to_numpy()]
        best = None
        for name, slope_only in (("platt", False), ("slope", True)):
            ok, rows = True, []
            for tr, te in (("A", "B"), ("B", "A")):
                A, B = sub[pa == tr], sub[pa == te]
                if len(A) < 200 or len(B) < 200:
                    ok = False
                    break
                ab = platt_fit(A[f"p_{m}"].to_numpy(float), A[f"y_{m}"].to_numpy(float), slope_only=slope_only)
                pb, yb = B[f"p_{m}"].to_numpy(float), B[f"y_{m}"].to_numpy(float)
                pm = 1 / (1 + np.exp(-np.clip(ab[0] + ab[1] * _logit(pb), -30, 30)))
                before, after = logloss(pb, yb), logloss(pm, yb)
                br0, br1 = float(np.mean((pb - yb) ** 2)), float(np.mean((pm - yb) ** 2))
                rows.append({"metric": m, "map": name, "fit_on": tr, "test_on": te, "a": round(ab[0], 3), "b": round(ab[1], 3),
                             "logloss_before": round(before, 4), "logloss_after": round(after, 4),
                             "brier_before": round(br0, 4), "brier_after": round(br1, 4)})
                ok &= after < before - 1e-4 and br1 < br0 - 1e-5
            evidence += rows
            if ok:
                gain = sum(r["logloss_before"] - r["logloss_after"] for r in rows)
                if best is None or gain > best[0]:
                    best = (gain, name, slope_only)
        if best:
            ab = platt_fit(sub[f"p_{m}"].to_numpy(float), sub[f"y_{m}"].to_numpy(float), slope_only=best[2])
            maps[f"p_{m}"] = cap_knots(platt_knots(*ab), float(np.quantile(sub[f"p_{m}"].to_numpy(float), 0.999)))
            evidence.append({"metric": m, "map": best[1], "fit_on": "all", "test_on": "-", "a": round(ab[0], 3),
                             "b": round(ab[1], 3), "logloss_before": None, "logloss_after": None, "shipped": True})
    return {"all": maps} if maps else {}, evidence


# ---------------------------------------------------------------------------------------------- fitting
def evaluate(df: pd.DataFrame, maps: dict | None = None) -> dict:
    """Scores per chance; the chance of filling only on limits under the market (at-market entries fill for sure)."""
    out = {}
    for m in ("hit", "fill", "profit", "double"):
        g = df[df["kind"] == "below"] if m == "fill" else df
        p = g[f"p_{m}"].to_numpy(float)
        if maps:
            p = np.array([apply_map(x, (maps.get(c) or maps.get("all") or {}).get(f"p_{m}")) for x, c in zip(p, g["cls"])])
        out[m] = score(p, g[f"y_{m}"].to_numpy(float))
    return out


def write_model(path: Path, params: dict, provenance: dict) -> None:
    lines = ["# Fitted wager-model parameters: read by wowgold.calibrate.load() (wagers.py and forecast.py).",
             "# Produced by `python -m wowgold.calibrate fit`; see docs/MODEL.md. Do not edit by hand: refit instead",
             "# (a research finding proposes it when the live odds check drifts).",
             f"# Data: {provenance.get('data')}",
             f"# Fit: {provenance.get('fit')}",
             f"# Out of sample (time split, {provenance.get('split')}): {provenance.get('oos')}",
             ""]
    body = {k: params[k] for k in ("df", "phi", "transient", "max_daily_noise", "band_scale", "vol_shrink")}
    body["graded_horizon_days"] = int(params.get("graded_horizon_days") or GRADED_HORIZON)
    for k, v in body.items():
        lines.append(f"{k}: {v}")
    lines.append("# calibration maps per item class (raw simulated chance -> what happened), shrunk toward the identity")
    lines.append("maps:")
    for c, mm in (params.get("maps") or {}).items():
        lines.append(f"  {c}:")
        for m, pts in mm.items():
            lines.append(f"    {m}: {json.dumps(pts)}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="wowgold.calibrate")
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fit")
    f.add_argument("--data", required=True)
    f.add_argument("--write", action="store_true")
    f.add_argument("--max-items", type=int, default=None)
    f.add_argument("--params", help="JSON of shape parameters: skip the search and evaluate these")
    f.add_argument("--shape", choices=["shipped"], help="keep the shipped shape (DEFAULTS) and fit only the maps: "
                   "how config/model.yaml is made while the scan-fitted shape is held (docs/MODEL.md)")
    f.add_argument("--report", help="write the full results (JSON) here")
    a = ap.parse_args(argv)
    if a.cmd == "fit":
        from .calibrate_fit import fit_all   # the search itself (kept apart: it's slow and only run by hand)

        return fit_all(Path(a.data), write=a.write, max_items=a.max_items,
                       params=(dict(DEFAULTS) if a.shape == "shipped" else json.loads(a.params) if a.params else None),
                       out_json=Path(a.report) if a.report else None)
    return 1


if __name__ == "__main__":
    sys.exit(main())
