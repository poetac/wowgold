"""Event studies on the seven Normal houses: one implementation for the hand-run studies and the weekly finder.

Used by research/studies/raid_unlock_event.py (the study of the Dec 9, 2026 raid unlock, Dec 14) and by
research.find_event_studies (every event of config/calendar.yaml once its window has closed, in each research
update). The method is the study's (research/studies/2026-12-14-raid-unlock-event.md, "Method"):

- **Event time.** Day x = (snapshot time - event start) / 24 h. Bin k holds the snapshots with k <= x < k + 1, so
  bin -1 is the last 24 hours before the event and bin 0 the first 24 hours after it (market days would split an
  evening event). A good is priced in a bin when it was listed in `MIN_SNAPS` or more of the bin's snapshots; its
  price is the median of its hourly lowest listing (`min`), its supply the median `qty`.
- **Base.** Three bins before the run-up (the earliest the data allow); a good needs a price in two of them. A
  good's path is log(price in bin k / base price).
- **Control** (`control_good`, `control_ids`): trade goods (item class 7) of level 35 or more that carry none of
  the event's tags nor a tag of any other event whose window overlaps the study's, that are not quest turn-ins
  (Waylaid Crates, Writs), with a median of 20 or more units listed in the base and a price in every bin before the
  start (the finder: in CONTROL_MIN_SHARE of them). Each choice uses only the item's metadata, its tags, its supply
  in the base and its listings before the event, never a price or a listing after the start, so the control cannot
  be picked for having stayed flat or for having stayed listed (red team of Dec 15, R10: presence was read on every
  bin of the window, the days after the start included, a selection on survival). The control's median path is taken off every
  good's path on the same house. Not the house level of every untagged good (server_lifecycle's and
  predictions.control_change's): around the Dec 9 unlock that level rose 15-25% (Faire turn-ins, the goods the
  reputation quests bought, cheap potions bought in place of dear ones) and hid about a fifth of the effect.
- **Tag path.** On a house, the median over the tag's goods (20+ units listed in the base for a stackable good,
  1+ for gear, priced on day -1 or day 0) of the good's path against the control.
- **Peak** (`describe`): the highest bin of the tag path from day -7 to the last full bin, its bin, the run-up start
  (the earliest bin from which the path stays at or above a quarter of the peak) and lead = peak bin - start + 1.
  A maximum, so it carries some noise upward; the fit's runup is the less biased size.
- **Fit** (`fit_profile`): config/priors.yaml's profile (forecast.profile_effect: a ramp of frac^1.5 over lead_days
  to the peak, then a straight line over decay_days to persist x runup), less its value over the base bins, by least
  squares on each house's binned path: a grid on lead, peak and decay, runup and runup x persist linear.
- **Intervals** (`across`): the houses as replicates, a t interval on n - 1 degrees of freedom widened by the design
  effect 1 + (n - 1) rho, where rho (`house_rho`) is the median pairwise correlation across houses of the tag's
  daily path changes before the event: common shocks (one patch schedule, one raid time, the same news) do not
  average out across houses. The finder's point for every parameter is the mean of the house fits, the statistic
  the interval is centred on (`measured_params`; red team of Dec 15, R9: timing points were the houses' median
  inside an interval around their mean). A bootstrap of the median over seven houses was the other choice: on fits
  that sit on a grid it is lumpy and often of zero width, which no design effect can widen.
- **When a tag is read** (`tag_window_close`, `study_event`): once its window has closed: the prior's peak + decay +
  CLOSE_MARGIN days, and, when the houses' fitted peak + decay runs later, that + CLOSE_MARGIN, at most MAX_WINDOW
  days and before the next event that moves the tag. One event is read once (research._studied_params), so the
  reading must be the full one: the finder used to read a tag from the prior peak + 2 days, and its first, thinnest
  window (the Dec 9 raids' decay on 3 days, with the Dec 11 hotfix inside) was then locked in (red team of Dec 15,
  R8). A decay that the fit puts past the window's end is censored and is not proposed.

Shrinkage (`shrink`, used by the finder): one event is one draw of its type, so the event's own parameter is
measured with the houses' standard error and sits around the type's typical value with a between-event spread
nothing here can measure. That spread is taken equal to the prior's own uncertainty (the tag's `sd` for the size,
`TIMING_SD` for the timing), so the weight on the data is sd^2 / (2 sd^2 + se^2): at most one half, less when the
houses disagree. A change is proposed only when the houses' interval excludes the prior.
"""

from __future__ import annotations

import glob
import math
import os
from pathlib import Path

import numpy as np
import pandas as pd

from .forecast import Profile, profile_effect
from .research_stats import t_ppf

DAY_S = 86400.0
MIN_SNAPS = 6
CONTROL_CLASS = 7            # Trade Goods
CONTROL_MIN_LEVEL = 35
CONTROL_MIN_QTY = 20
MEMBER_MIN_QTY = 20          # stackable goods; gear lists one at a time (1+)
QUEST_TURNIN_WORDS = ("Waylaid", "Writ")   # reputation turn-ins: bought for a quest, not for what they are
LEADS = (1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 14)
PEAKS = tuple(x / 2 for x in range(-12, 9))
DECAYS = (1, 2, 3, 4, 5, 7, 10, 14, 21, 28)
# The assumed spread of a timing parameter from one event of a type to the next (no event measures it), in the
# units it is shrunk in: lead and peak in days, decay in log days, persist as a share of the bump.
TIMING_SD = {"lead_days": 3.0, "peak_days": 1.5, "decay_days": 0.6, "persist": 0.3}


# ------------------------------------------------------------------ the panel: house, ts, x, item, qty, min
def event_x(ts: pd.Series, start: pd.Timestamp) -> pd.Series:
    return ((ts - start).dt.total_seconds() / DAY_S).astype("float32")


def load_panel_files(data: Path, archives: list[Path], houses: list[int], start: pd.Timestamp, first_bin: int,
                     cache: Path | None = None) -> pd.DataFrame:
    """Every snapshot of the release archives (`h<house>_<market day>.csv.gz`, every item), then the data branch's
    hourly tree (tracked items) after the archives' last snapshot of each house."""
    if cache and cache.exists():
        return pd.read_pickle(cache)
    cols = ["ts", "item", "qty", "min"]
    parts, last = [], {}
    for h in houses:
        seen = {}
        for a in archives:
            for f in sorted(glob.glob(str(Path(a) / f"h{h}_*.csv.gz"))):
                seen.setdefault(os.path.basename(f), f)
        for f in sorted(seen.values()):
            d = pd.read_csv(f, usecols=cols, dtype={"item": "int32", "qty": "float32", "min": "float64"})
            d["house"] = h
            parts.append(d)
        last[h] = max(p["ts"].max() for p in parts if p["house"].iat[0] == h) if seen else ""
        for f in sorted(glob.glob(str(Path(data) / "hourly" / str(h) / "*" / "*.csv*"))):
            d = pd.read_csv(f, usecols=cols, dtype={"item": "int32", "qty": "float32", "min": "float64"})
            d = d[d["ts"] > last[h]]
            if len(d):
                d["house"] = h
                parts.append(d)
    p = _finish_panel(pd.concat(parts, ignore_index=True), start, first_bin, parse=True)
    if cache:
        p.to_pickle(cache)
    return p


def load_panel_store(store, houses: list[int], start: pd.Timestamp, first_bin: int, end: pd.Timestamp) -> pd.DataFrame:
    """The same panel from the data branch's hourly tree (Store.load_hourly), the columns the study reads."""
    days = int(math.ceil((end - (start + pd.Timedelta(days=first_bin))).total_seconds() / DAY_S)) + 1
    parts = []
    for h in houses:
        d = store.load_hourly(int(h), days=max(days, 1), end=end.to_pydatetime(), columns=["qty", "min"])
        if d is None or d.empty:
            continue
        d = d[["ts", "item", "qty", "min"]].copy()
        d["house"] = int(h)
        parts.append(d)
    if not parts:
        return pd.DataFrame(columns=["ts", "item", "qty", "min", "house", "x"])
    return _finish_panel(pd.concat(parts, ignore_index=True), start, first_bin, parse=False, end=end)


def _finish_panel(p: pd.DataFrame, start, first_bin, parse: bool, end=None) -> pd.DataFrame:
    p = p[p["min"] > 0].dropna(subset=["min"])
    if parse:
        p["ts"] = pd.to_datetime(p["ts"], utc=True)
    if end is not None:
        p = p[p["ts"] <= end]
    p = p.drop_duplicates(["house", "ts", "item"])
    p["x"] = event_x(p["ts"], start)
    return p[p["x"] >= first_bin].reset_index(drop=True)


def snaps_per_bin(panel: pd.DataFrame) -> pd.DataFrame:
    """Snapshots per house (rows) and bin (columns)."""
    return panel.assign(k=np.floor(panel["x"]).astype(int)).groupby(["house", "k"])["ts"].nunique().unstack("k")


def bin_prices(p: pd.DataFrame, min_snaps: int = MIN_SNAPS) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(price, qty) per (house, item) x bin: the median hourly min and qty over the bin's snapshots (min_snaps+)."""
    q = p.assign(k=np.floor(p["x"]).astype(int))
    g = q.groupby(["house", "item", "k"])
    b = g.agg(price=("min", "median"), qty=("qty", "median"), n=("min", "size"))
    b = b[b["n"] >= min_snaps]
    return b["price"].unstack("k"), b["qty"].unstack("k")


def item_paths(price: pd.DataFrame, base_bins: list[int]) -> tuple[pd.DataFrame, pd.Series]:
    """log(price / base price) per (house, item) x bin, for goods priced in two or more base bins; and the base."""
    base_cols = [c for c in base_bins if c in price.columns]
    ok = price[base_cols].notna().sum(axis=1) >= 2
    base = price.loc[ok, base_cols].median(axis=1)
    y = np.log(price.loc[ok].div(base, axis=0))
    return y, base


# ------------------------------------------------------------------ the control
def control_good(m: dict | None, tags: set[str], name: str, excluded_tags: set[str],
                 min_level: int = CONTROL_MIN_LEVEL) -> bool:
    """A trade good of level `min_level`+ with none of `excluded_tags` and no quest turn-in in its name."""
    m = m or {}
    lvl = max(m.get("level") or 0, m.get("req_level") or 0)
    return (m.get("class_id") == CONTROL_CLASS and lvl >= min_level and not (tags & excluded_tags)
            and not any(w in name for w in QUEST_TURNIN_WORDS))


def control_ids(y_house: pd.DataFrame, bq_house: pd.Series, eligible, min_qty: float = CONTROL_MIN_QTY,
                bins: list[int] | None = None, min_share: float = 1.0) -> list[int]:
    """The control goods of one house: eligible, `min_qty`+ listed in the base and priced in every bin before the
    start (the study), or in `min_share` of the given bins (the finder: the hourly tree misses a good in a bin with
    few snapshots). Presence after the start is never read: that would pick the goods that stayed listed."""
    yy = y_house.reindex(columns=[c for c in y_house.columns if c < 0] if bins is None else bins)
    share = yy.notna().mean(axis=1)
    full = [i for i in yy.index if bq_house.get(i, 0) >= min_qty and share.loc[i] >= min_share - 1e-9]
    return [i for i in full if eligible(i)]


def relative(y: pd.DataFrame, control: dict[int, pd.Series], houses) -> pd.DataFrame:
    return pd.concat({h: y.loc[h] - control[h] for h in houses}, names=["house", "item"])


def tag_members(rel_house: pd.DataFrame, ids, bq_house: pd.Series, stack: dict[int, bool], liquid: bool = True,
                min_qty: float = MEMBER_MIN_QTY) -> pd.DataFrame:
    """The rows of `rel_house` for `ids`: liquid in the base (stackable 20+, gear 1+), priced on day -1 or 0."""
    ids = [i for i in rel_house.index if i in ids]
    if liquid:
        ids = [i for i in ids if (bq_house.get(i, 0) >= min_qty if stack.get(i, True) else bq_house.get(i, 0) >= 1)]
    r = rel_house.loc[ids]
    keep = r.reindex(columns=[-1, 0]).notna().any(axis=1)
    return r.loc[keep[keep].index]


# ------------------------------------------------------------------ the profile and its fit
def profile_curve(runup, lead, peak, persist, decay, xs):
    p = Profile(runup=runup, lead_days=lead, peak_days=peak, persist=persist, decay_days=decay, sd=0, confidence=0)
    return np.array([profile_effect(p, float(x)) for x in xs])


def _curves(L: np.ndarray, P: np.ndarray, D: np.ndarray, x: np.ndarray, persist: float) -> np.ndarray:
    """forecast.profile_effect with runup 1, vectorized: grid rows x points columns."""
    L, P, D = L[:, None], P[:, None], D[:, None]
    x = x[None, :]
    sr = P - L
    with np.errstate(divide="ignore", invalid="ignore"):
        ramp = np.where(L <= 0, 1.0, np.power(np.clip((x - sr) / np.where(L > 0, L, 1.0), 0.0, None), 1.5))
        frac = (x - P) / np.where(D > 0, D, 1.0)
        tail = np.where((D <= 0) | (x >= P + D), persist, persist + (1 - persist) * (1 - frac))
    return np.where(x < sr, 0.0, np.where(x <= P, ramp, tail))


_GRID_CACHE: dict = {}


def _grid(leads, peaks, decays):
    key = (tuple(leads), tuple(peaks), tuple(decays))
    if key not in _GRID_CACHE:
        g = np.array([(lead, peak, decay) for lead in leads for peak in peaks for decay in decays], dtype=float)
        _GRID_CACHE[key] = (g[:, 0], g[:, 1], g[:, 2])
    return _GRID_CACHE[key]


def fit_profile(xs: np.ndarray, ys: np.ndarray, base_bins: list[int], decay_fixed: float | None = None,
                leads=LEADS, peaks=PEAKS, decays=DECAYS, kept_at: float = 4.5, min_points: int = 8) -> dict | None:
    """Least squares of the prior's profile (less its base-bin value) on one path: grid on lead, peak, decay;
    runup and runup x persist linear. xs are bin centres; the base bins are in xs with ys = their own values.
    Ties go to the first grid point (lead, then peak, then decay ascending)."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    ok = np.isfinite(ys)
    xs, ys = xs[ok], ys[ok]
    if len(xs) < min_points:
        return None
    base_x = np.array([b + 0.5 for b in base_bins], dtype=float)
    L, P, D = _grid(leads, peaks, [decay_fixed] if decay_fixed else decays)
    g1 = _curves(L, P, D, xs, 0.0)
    g1 = g1 - _curves(L, P, D, base_x, 0.0).mean(axis=1, keepdims=True)
    ga = _curves(L, P, D, xs, 1.0)
    ga = ga - _curves(L, P, D, base_x, 1.0).mean(axis=1, keepdims=True)
    g2 = ga - g1
    # the 2 x 2 normal equations of every grid point at once (np.linalg.lstsq's answer where they are regular)
    s11, s12, s22 = (g1 * g1).sum(1), (g1 * g2).sum(1), (g2 * g2).sum(1)
    t1, t2 = (g1 * ys).sum(1), (g2 * ys).sum(1)
    det = s11 * s22 - s12 * s12
    reg = np.abs(det) > 1e-12 * np.maximum(s11 * s22, 1e-300)
    with np.errstate(divide="ignore", invalid="ignore"):
        a = np.where(reg, (s22 * t1 - s12 * t2) / det, np.where(s11 > 0, t1 / np.where(s11 > 0, s11, 1), 0.0))
        b = np.where(reg, (s11 * t2 - s12 * t1) / det, 0.0)
    resid = ys[None, :] - (a[:, None] * g1 + b[:, None] * g2)
    sse = (resid * resid).sum(1)
    # Several grid points can fit equally (decay and persist trade off when few days follow the peak): the
    # near-ties are solved again one by one with np.linalg.lstsq on the scalar profile, in grid order, and the
    # first strictly best is kept, so the answer does not hang on the last bits of the vectorized sums.
    near = np.flatnonzero(sse <= sse.min() * (1 + 1e-6) + 1e-12)
    best = None
    for j in near:
        lead_, peak_, decay_ = _num(L[j]), float(P[j]), _num(D[j])
        c1 = profile_curve(1.0, lead_, peak_, 0.0, decay_, xs) - profile_curve(1.0, lead_, peak_, 0.0, decay_, base_x).mean()
        ca = profile_curve(1.0, lead_, peak_, 1.0, decay_, xs) - profile_curve(1.0, lead_, peak_, 1.0, decay_, base_x).mean()
        A = np.vstack([c1, ca - c1]).T
        coef, *_ = np.linalg.lstsq(A, ys, rcond=None)
        s = float(((A @ coef - ys) ** 2).sum())
        if best is None or s < best[0]:
            best = (s, lead_, peak_, decay_, coef)
    s_best, lead, peak, decay, (a_, b_) = best
    runup = float(a_)
    persist = float(b_ / a_) if abs(a_) > 1e-6 else float("nan")
    kept = (float(profile_curve(runup, lead, peak, persist, decay, [kept_at])[0]) if math.isfinite(persist)
            else float("nan"))
    return {"runup": runup, "lead_days": lead, "peak_days": peak, "decay_days": decay, "persist": persist,
            "at_day_4_5": kept, "rmse": math.sqrt(s_best / len(xs))}


def _num(v: float):
    v = float(v)
    return int(v) if v.is_integer() else v


# ------------------------------------------------------------------ description and replication
def describe(path: pd.Series, first_bin: int, last_full: int, from_bin: int = -7) -> dict:
    """Peak, its bin, the run-up start and the share left on days 2-4 of one tag-house path (index: bins)."""
    after = path[(path.index >= from_bin) & (path.index <= last_full)].dropna()
    if after.empty:
        return {}
    kp = int(after.idxmax())
    pk = float(after.max())
    start = kp
    for k in range(kp - 1, first_bin - 1, -1):
        v = path.get(k, np.nan)
        if not np.isfinite(v) or v < 0.25 * pk:
            break
        start = k
    out = {"peak": pk, "peak_bin": kp, "start_bin": start, "lead": kp - start + 1}
    for k in (2, 3, 4):
        v = path.get(k, np.nan)
        out[f"d{k}"] = float(v) if np.isfinite(v) else float("nan")
        out[f"kept{k}"] = float(v / pk) if np.isfinite(v) and pk > 0.02 else float("nan")
    out["pre"] = {int(k): float(path.get(k, np.nan)) for k in (-7, -5, -3, -2)}
    return out


def house_rho(paths: dict[int, pd.Series], first_bin: int, to_bin: int = -3) -> float:
    """Median pairwise correlation across houses of the daily changes of a tag's path, bins first_bin to to_bin."""
    ch = pd.DataFrame({h: s.reindex(range(first_bin, to_bin + 1)).diff() for h, s in paths.items()}).dropna()
    if len(ch) < 5 or ch.shape[1] < 3:
        return float("nan")
    c = ch.corr().values
    iu = np.triu_indices_from(c, 1)
    return float(np.nanmedian(c[iu]))


def across(vals: list[float], rho: float) -> dict:
    """Houses as replicates: mean, median, a 90% t interval, and the same widened by the design effect."""
    v = np.array([x for x in vals if np.isfinite(x)])
    if len(v) < 3:
        return {"n": int(len(v))}
    n, mean, sd = len(v), float(v.mean()), float(v.std(ddof=1))
    t = t_ppf(0.95, n - 1)
    deff = 1 + (n - 1) * max(rho, 0.0) if np.isfinite(rho) else 1.0
    half, half_d = t * sd / math.sqrt(n), t * sd / math.sqrt(n / deff)
    return {"n": n, "mean": mean, "median": float(np.median(v)), "sd": sd, "lo": mean - half, "hi": mean + half,
            "lo_deff": mean - half_d, "hi_deff": mean + half_d, "n_eff": n / deff, "min": float(v.min()),
            "max": float(v.max())}


SUMMARY_KEYS = (("peak", "desc", "peak"), ("peak_bin", "desc", "peak_bin"), ("lead", "desc", "lead"),
                ("start_bin", "desc", "start_bin"), ("d3", "desc", "d3"), ("kept3", "desc", "kept3"),
                ("d4", "desc", "d4"), ("runup", "fit", "runup"), ("fit_peak", "fit", "peak_days"),
                ("fit_lead", "fit", "lead_days"), ("fit_decay", "fit", "decay_days"),
                ("fit_persist", "fit", "persist"), ("at_4_5", "fit", "at_day_4_5"),
                ("persist_prior_decay", "fit_d", "persist"), ("runup_prior_decay", "fit_d", "runup"))


def group_study(members: dict[int, pd.DataFrame], fit_bins: list[int], base_bins: list[int], first_bin: int,
                last_full: int, prior_decay: float | None = None, rho_to: int = -3, min_goods: int = 3,
                min_houses: int = 3, **grid) -> dict | None:
    """One group of goods on every house: each house's tag path (the median of its goods), its description and
    profile fit (and the fit with decay held at `prior_decay`), the houses' correlation and the summaries across
    houses. `members`: house -> rows of the goods' paths against the control (bins as columns)."""
    xs = np.array([b + 0.5 for b in fit_bins])
    paths, desc, fits, fits_d, ns = {}, {}, {}, {}, {}
    for h, m in members.items():
        if len(m) < min_goods:
            continue
        path = m.median()
        paths[h], ns[h] = path, len(m)
        desc[h] = describe(path, first_bin, last_full)
        yy = path.reindex(fit_bins).values.astype(float)
        fits[h] = fit_profile(xs, yy, base_bins, **grid)
        if prior_decay:
            fits_d[h] = fit_profile(xs, yy, base_bins, decay_fixed=prior_decay, **grid)
    if len(paths) < min_houses:
        return None
    rho = house_rho(paths, first_bin, rho_to)
    pooled = pd.DataFrame(paths).median(axis=1)
    res = {"n_items": ns, "rho": rho, "pooled_path": {int(k): round(float(v), 4) for k, v in pooled.items()},
           "pooled_desc": describe(pooled, first_bin, last_full),
           "pooled_fit": fit_profile(xs, pooled.reindex(fit_bins).values.astype(float), base_bins, **grid),
           "houses": {h: {"desc": desc[h], "fit": fits[h], "fit_prior_decay": fits_d.get(h)} for h in paths}}
    src = {"desc": desc, "fit": fits, "fit_d": fits_d}
    summ = {}
    for key, table, field in SUMMARY_KEYS:
        vals = []
        for h in paths:
            v = (src[table].get(h) or {}).get(field)
            vals.append(float(v) if v is not None else np.nan)
        summ[key] = across(vals, rho)
    res["across"] = summ
    return res


def pct(x: float | None) -> str:
    return "n/a" if x is None or not np.isfinite(x) else f"{math.expm1(x) * 100:+.0f}%"


# ------------------------------------------------------------------ shrinkage toward the prior
def shrink(prior: float, measured: float, se: float, sd_prior: float) -> tuple[float, float]:
    """(posterior, weight on the data) for one event's measurement of a type's parameter: the event sits around
    the type's value with spread sd_prior (one event cannot measure it), and is measured with standard error se."""
    v0 = sd_prior * sd_prior
    w = v0 / (2 * v0 + se * se) if v0 > 0 else 0.0
    return prior + w * (measured - prior), w


# ------------------------------------------------------------------ one calendar event, every tag (the finder)
PARAMS = ("runup", "lead_days", "peak_days", "decay_days", "persist")
# the smallest half-width an interval may have: a fit on a grid cannot tell values closer than its step
MIN_HALF = {"runup": 0.02, "lead_days": 1.0, "peak_days": 0.5, "decay_days": 0.2, "persist": 0.1}
MIN_CONTROL = 8              # control goods a house needs to be read
CONTROL_MIN_SHARE = 0.85     # the finder's control goods: priced in this share of the window's bins or more
MIN_RUNUP = 0.05             # a bump smaller than this (or an interval that holds 0) has no timing to measure
NEXT_EVENT_SHARE = 0.25      # a later event that moves a tag by this share of the bump ends that tag's window
HOURLY_KEEP_DAYS = 30        # the data branch keeps hourly rows this long (settings tracking.hourly_keep_days)
RUN_SLACK_DAYS = 7           # a research update runs about weekly: a window may close up to a week before it is read
MAX_WINDOW = HOURLY_KEEP_DAYS - 2 - RUN_SLACK_DAYS   # days after the start a tag is fitted on, at most (21): read a
                             # week after it closes, the hourly rows of bins -2 to 0 must still be on the tree (the
                             # daily rows fill only bins up to FILL_LAST_BIN). Was 35, which the tree never held.
CLOSE_MARGIN = 3             # days after the decay's end a window needs before it is closed
START_BINS = (-1, 0)         # the bins around the start whose hourly snapshots a reading needs on three houses


def _span(profiles: dict) -> tuple[float, float]:
    """The days around an event's start that its tags' profiles touch: (earliest ramp start, latest decay end)."""
    if not profiles:
        return 0.0, 0.0
    lo = min(p.peak_days - p.lead_days for p in profiles.values())
    hi = max(p.peak_days + p.decay_days for p in profiles.values())
    return lo, hi


def _event_profiles(priors, e) -> dict:
    from .forecast import event_types_of
    out = {}
    for et in event_types_of(e):
        for tag, p in priors.tag_profiles(et).items():
            out.setdefault(tag, p)
    return out


def excluded_tags(event, calendar, priors, w0: pd.Timestamp, w1: pd.Timestamp) -> set[str]:
    """The event's own tags and those of every other event (recurring ones included) whose profiles touch the
    window [w0, w1]: the control holds none of them."""
    tags = set(_event_profiles(priors, event))
    for e in calendar.occurrences((w0 - pd.Timedelta(days=60)).to_pydatetime(),
                                  (w1 + pd.Timedelta(days=60)).to_pydatetime(), include_recurring=True):
        prof = _event_profiles(priors, e)
        if not prof:
            continue
        lo, hi = _span(prof)
        s = pd.Timestamp(e.start)
        if s + pd.Timedelta(days=lo) <= w1 and s + pd.Timedelta(days=hi) >= w0:
            tags |= set(prof)
    return tags


def next_event_end(event, tag: str, p, calendar, priors) -> int:
    """The last bin before the ramp of the next event that moves the same tag by NEXT_EVENT_SHARE of this bump or
    more, at most MAX_WINDOW."""
    return tag_window_end(event, tag, p, calendar, priors, MAX_WINDOW, decay_end=MAX_WINDOW)


def tag_window_close(event, tag: str, p, calendar, priors, fitted_end: float | None = None) -> int:
    """The bin by which a tag's window has closed: the prior's peak + decay + CLOSE_MARGIN (or the fitted peak +
    decay + CLOSE_MARGIN when that is later), at most MAX_WINDOW and before the next event's ramp."""
    end = p.peak_days + p.decay_days
    if fitted_end is not None and math.isfinite(fitted_end):
        end = max(end, fitted_end)
    return min(int(math.ceil(end)) + CLOSE_MARGIN, next_event_end(event, tag, p, calendar, priors))


def tag_window_end(event, tag: str, p, calendar, priors, last_full: int, decay_end: int | None = None) -> int:
    """The last bin a tag is fitted on: the data's last full bin, at most peak + decay + CLOSE_MARGIN days (or
    `decay_end`) and MAX_WINDOW, and before the ramp of the next event that moves the same tag by NEXT_EVENT_SHARE
    of this bump or more."""
    start = pd.Timestamp(event.start)
    end = min(last_full, int(math.ceil(p.peak_days + p.decay_days)) + CLOSE_MARGIN if decay_end is None else decay_end,
              MAX_WINDOW)
    for e in calendar.occurrences(event.start, (start + pd.Timedelta(days=MAX_WINDOW + 30)).to_pydatetime(),
                                  include_recurring=True):
        if e.id == event.id:
            continue
        q = _event_profiles(priors, e).get(tag)
        if q is None or abs(q.runup) < max(MIN_RUNUP, NEXT_EVENT_SHARE * abs(p.runup)):
            continue
        ramp = (pd.Timestamp(e.start) - start).total_seconds() / DAY_S + q.peak_days - q.lead_days
        if ramp > 0:
            end = min(end, int(math.floor(ramp)) - 1)
    return end


FILL_LAST_BIN = -3           # the last bin a daily row may fill: a market day starts 10:00 UTC, not at the event's
                             # hour, so the day holding bin -1 or -2's middle would carry hours of the start itself


def fill_from_daily(price: pd.DataFrame, qty: pd.DataFrame, daily: dict[int, pd.DataFrame], start: pd.Timestamp,
                    bins: list[int], day_hour: int = 10, hours_min: float = 12) -> tuple[pd.DataFrame, pd.DataFrame, int]:
    """Where the hourly rows hold no price for a good in a bin (the 30-day retention; houses kept hourly only for
    the tracked goods, and five of the seven only from Dec 2, 2026), its price comes from the API's daily rows
    (`min_med`, the median of the day's hourly lowest listings; `qty_avg`) of the market day that holds the bin's
    middle. Only API days count (`hours_covered` of `hours_min` or more: Auctionator scan days never do), and only
    bins up to FILL_LAST_BIN. Returns (price, qty, cells filled)."""
    from .predictions import valid_house_days
    fp, fq = [], []
    for h, d in (daily or {}).items():
        if d is None or d.empty:
            continue
        v = valid_house_days(d, hours_min, "min_med")
        days = {k: (start + pd.Timedelta(hours=24 * k + 12 - day_hour)).strftime("%Y-%m-%d")
                for k in bins if k <= FILL_LAST_BIN}
        v = v[v["day"].astype(str).isin(set(days.values()))]
        if v.empty:
            continue
        pp = v.pivot_table(index="item", columns="day", values="min_med", aggfunc="first")
        qq = v.pivot_table(index="item", columns="day", values="qty_avg", aggfunc="first")
        P = pd.DataFrame({k: pp[day] for k, day in days.items() if day in pp.columns})
        Q = pd.DataFrame({k: qq[day] for k, day in days.items() if day in qq.columns})
        idx = pd.MultiIndex.from_arrays([[int(h)] * len(P), P.index.astype(int)], names=["house", "item"])
        P.index, Q.index = idx, idx
        fp.append(P)
        fq.append(Q.reindex(idx))
    if not fp:
        return price, qty, 0
    P, Q = pd.concat(fp), pd.concat(fq)
    before = int(price.notna().sum().sum())
    cols = sorted(set(price.columns) | set(P.columns))
    price2 = price.reindex(columns=cols).combine_first(P.reindex(columns=cols))
    qty2 = qty.reindex(index=price2.index, columns=cols)
    qty2 = qty2.where(price.reindex(index=price2.index, columns=cols).notna(), Q.reindex(index=price2.index, columns=cols))
    price2.index.names = qty2.index.names = ["house", "item"]
    return price2, qty2, int(price2.notna().sum().sum()) - before


def study_event(panel: pd.DataFrame, event, calendar, priors, tags_of, meta: dict, stack: dict[int, bool],
                end: pd.Timestamp, daily: dict[int, pd.DataFrame] | None = None, after_peak: int = 2,
                tags: list[str] | None = None) -> dict:
    """Every tag of one event on every house: the control, each tag's measured profile across houses.

    panel: house, ts, x (days from event.start), item, qty, min (load_panel_store). tags_of(item) -> set of tags.
    A tag is measured once its window has closed (`tag_window_close`: the prior's peak + decay + CLOSE_MARGIN, or
    the houses' fitted peak + decay + CLOSE_MARGIN when that runs later; at most MAX_WINDOW, before the next event;
    never before the prior peak + `after_peak`), and only while the hours around the start are still on the hourly
    tree. Returns a dict with the window, the control per house and `tags`: tag -> {prior, emphasis, window, group}
    (group_study's result); `skipped`: tag -> why it was not read yet."""
    start = pd.Timestamp(event.start)
    profiles = _event_profiles(priors, event)
    out = {"event": event.id, "tags": {}, "skipped": {}}
    if panel is None or panel.empty or not profiles:
        out["why"] = "no hourly data" if panel is None or panel.empty else "no tag profiles"
        return out
    x_end = (min(end, panel["ts"].max()) - start).total_seconds() / DAY_S
    last_full = int(math.floor(x_end)) - 1
    desired = min(-12, int(math.floor(min(p.peak_days - p.lead_days for p in profiles.values()))) - 3)
    price, qty = bin_prices(panel)
    bins_all = list(range(desired, max(last_full, -1) + 1))
    price, qty = price.reindex(columns=bins_all), qty.reindex(columns=bins_all)
    price, qty, filled = fill_from_daily(price, qty, daily or {}, start, bins_all)
    out["filled_from_daily"] = filled
    # the first base bin: the earliest from which three or more houses price at least half their usual count
    cover = price.notna().groupby(level="house").sum()
    usual = cover.median(axis=1)
    ok_bins = [k for k in bins_all if k < 0 and int((cover[k] >= 0.5 * usual).sum()) >= 3]
    b0 = max(desired, min(ok_bins)) if ok_bins else 0
    if b0 + 2 > -3 or last_full < 0:
        out["why"] = f"the data do not reach before the run-up (first bin {b0}) or after the start (last {last_full})"
        return out
    base_bins = [b0, b0 + 1, b0 + 2]
    bins = list(range(b0, last_full + 1))
    price = price.reindex(columns=bins)
    qty = qty.reindex(columns=bins)
    y, base = item_paths(price, base_bins)
    bq = qty.reindex(y.index)[base_bins].median(axis=1)
    w0, w1 = start + pd.Timedelta(days=b0), start + pd.Timedelta(days=last_full + 1)
    excl = excluded_tags(event, calendar, priors, w0, w1)
    names = {int(i): (m.get("name") or "") for i, m in (meta or {}).items()}
    houses = sorted(set(y.index.get_level_values("house")))
    ctrl, ctrl_n = {}, {}
    for h in houses:
        yh = y.loc[h]
        ids = control_ids(yh, bq.loc[h], lambda i: control_good(meta.get(i), tags_of(i), names.get(i, ""), excl),
                          bins=[k for k in bins if k < 0], min_share=CONTROL_MIN_SHARE)
        if len(ids) >= MIN_CONTROL:
            ctrl[h], ctrl_n[h] = yh.loc[ids].median(), len(ids)
            out.setdefault("control_ids", {})[h] = [int(i) for i in ids]
    out.update({"start": start.isoformat(), "base_bins": base_bins, "last_full": last_full, "control_n": ctrl_n,
                "control_path": {h: {int(k): round(float(v), 4) for k, v in c.items()} for h, c in ctrl.items()},
                "excluded_tags": sorted(excl)})
    if len(ctrl) < 3:
        out["why"] = f"a control on {len(ctrl)} houses only"
        return out
    # the hours around the start must still be on the hourly tree (30 days kept; daily rows fill only the base)
    nsnap = snaps_per_bin(panel)
    seen = sum(1 for h in ctrl if all(nsnap.get(k, pd.Series(dtype=float)).get(h, 0) >= MIN_SNAPS
                                     for k in START_BINS))
    if seen < 3:
        out["why"] = (f"the hours around the start (bins {START_BINS[0]} to {START_BINS[-1]}) are on {seen} houses only: "
                      f"read too late, after the hourly tree's {HOURLY_KEEP_DAYS} days")
        return out
    rel = relative(y, ctrl, list(ctrl))
    for tag, p in profiles.items():
        if tags is not None and tag not in tags:
            continue
        need = int(math.ceil(p.peak_days)) + after_peak
        close = max(need, tag_window_close(event, tag, p, calendar, priors))
        cap = next_event_end(event, tag, p, calendar, priors)
        if cap < need:
            out["skipped"][tag] = (f"the window ends by day {cap} (MAX_WINDOW or the next event's ramp), before the "
                                   f"prior peak + {after_peak} (day {need}): not read")
            continue
        if last_full < close:
            out["skipped"][tag] = (f"window open: needs full bins to day {close} (the prior's peak + decay + "
                                   f"{CLOSE_MARGIN}, at most day {cap}), has {last_full}")
            continue
        res = None
        for _ in range(2):           # the prior's window, then once more if the fitted decay runs past it
            t_end = close
            fit_bins = list(range(b0, t_end + 1))
            r = rel.reindex(columns=fit_bins)
            members = {h: tag_members(r.loc[h], {i for i in r.loc[h].index if tag in tags_of(i)}, bq.loc[h], stack)
                       for h in ctrl}
            grid = {"leads": tuple(sorted(set(LEADS) | {int(min(p.lead_days, fit_bins[-1] - b0))} - {0})),
                    "peaks": tuple(x / 2 for x in range(-12, max(9, 2 * t_end + 3))),
                    "kept_at": float(t_end) + 0.5}
            res = group_study(members, fit_bins, base_bins, b0, t_end, **grid)
            if res is None:
                break
            m = measured_params(res)
            fitted = (m["peak_days"]["point"] + math.exp(m["decay_days"]["point"])
                      if "peak_days" in m and "decay_days" in m else None)
            later = tag_window_close(event, tag, p, calendar, priors, fitted)
            if later <= close:
                break
            if last_full < later:
                res = None
                out["skipped"][tag] = (f"window open: the fitted decay runs to day {fitted:.0f}; needs full bins to "
                                       f"day {later}, has {last_full}")
                break
            close = later
        if res is None:
            out["skipped"].setdefault(tag, "fewer than 3 houses with 3 or more liquid goods")
            continue
        emph = float((event.emphasis or {}).get(tag, 1.0))
        out["tags"][tag] = {"prior": p, "emphasis": emph, "window": [b0, t_end], "group": res}
    return out


def measured_params(res: dict) -> dict:
    """Per parameter: the point (the mean of the house fits), the 90% interval around it with the design effect
    (decay in log days; persist: the interval of the kept level runup x persist, its mean as `kept`, and the point
    that mean over the mean runup), its standard error, and the houses behind it. The point and the interval's
    centre are one statistic (red team of Dec 15, R9: timing points were the median inside an interval around the
    mean); the houses' median is kept beside it as `median`."""
    s = res["across"]
    out = {}
    for name, key in (("runup", "runup"), ("lead_days", "fit_lead"), ("peak_days", "fit_peak"),
                      ("decay_days", "fit_decay"), ("persist", "fit_persist")):
        a = s.get(key) or {}
        if name == "decay_days":
            vals = [math.log(max(float((hv.get("fit") or {}).get("decay_days") or np.nan), 0.5))
                    for hv in res["houses"].values() if (hv.get("fit") or {}).get("decay_days")]
            a = across(vals, res["rho"])
        if name == "persist":
            # the level kept after the decay (runup x persist, the fit's second coefficient): persist itself is a
            # ratio, which runs wild where the runup is small and flips sign with it
            fits = [hv.get("fit") or {} for hv in res["houses"].values()]
            a = across([f["runup"] * f["persist"] for f in fits if f and np.isfinite(f.get("persist", np.nan))],
                       res["rho"])
            if a.get("n", 0) >= 3:
                a["median"] = (s.get("fit_persist") or {}).get("median", float("nan"))
        if a.get("n", 0) < 3:
            continue
        t = t_ppf(0.95, a["n"] - 1)
        half = max((a["hi_deff"] - a["lo_deff"]) / 2, MIN_HALF[name])
        centre = a["mean"]
        point = centre
        if name == "persist":   # its interval is the kept level's (runup x persist); the point the share it is
            ru = (s.get("runup") or {}).get("mean", float("nan"))
            point = centre / ru if np.isfinite(ru) and abs(ru) > 1e-6 else float("nan")
        out[name] = {"point": point, "lo": centre - half, "hi": centre + half, "se": half / t,
                     "n": a["n"], "n_eff": a["n_eff"], "median": a.get("median", float("nan"))}
        if name == "persist":
            out[name]["kept"] = centre
    return out
