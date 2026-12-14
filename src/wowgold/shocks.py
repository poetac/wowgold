"""Unannounced market shocks: a good, or a group of goods, moving sharply and at the same hour on most Normal houses.

Stealth hotfixes, drop-rate changes, ban waves, a new recipe or quest that uses a good, a vendor change: they hit
every house at once. Noise is house-specific (one cheap listing, one seller leaving) and the house-wide drift moves
every good of a house together. So the detector reads each good's move on every house, takes out the house's drift,
and asks that most houses moved the same way in the same hours by much more than the good usually moves.

Method (research/studies/2026-12-14-market-shocks.md; every function below is pure: arrays and frames in and out):

- **Grid** (`grids`): per house a table hour x item of log(lowest listing) and of log(1 + units listed), one row per
  UTC hour from the first snapshot to the last; hours without a snapshot (the collector's machine asleep) are empty.
- **Step** (`steps`): at alarm hour a, the median over the last `post_h` hours (a - post_h, a] less the median over
  the `pre_h` hours before them. A median of several hours, so one hour's cheap listing does not move it. It uses no
  hour after a: the alarm is what could have been seen at a.
- **Drift** (`drift_out`): each house's median step over all its goods at that hour is taken off its goods' steps.
- **Across houses** (`cross`): the median of the houses' steps (`S`, at least `min_houses` houses priced), and the
  number of houses that agree: moved the same way by at least half of `min_step`.
- **Volatility** (`scale`): the q90 of |S| of the good over the previous `vol_h` hours (ending before the post
  window, so a shock does not inflate its own yardstick), over the q90 of |N(0, 1)| so it reads as a sigma, floored at
  `scale_floor`. A high quantile, not the median: a thin good's lowest listing sits still most hours and jumps on the
  rest. z = S / scale.
- **Alarm** (one good): |z| >= `z_min` (6), |S| >= `min_step` (20%), `agree` >= `min_agree` houses (6 of 7: with 5,
  three times as many alarms came from chance, research/studies/2026-12-14-market-shocks.md).
- **Episodes** (`episodes`): an item's consecutive alarms of one sign (gaps up to `gap_h` hours) are one episode; its
  first alarm is when it could have been seen, its break hour is the hour, in the window that first alarm reads,
  with the largest cross-house median one-hour change in the episode's direction; `gap_before` counts the hours
  without a snapshot just before it (the break lies somewhere in them); `held` is the level of the next 24 hours
  against the pre window (a hotfix stays, a cheap listing does not).
- **Supply or price** (`classify`): the same step on log(1 + units listed) at the episode's peak. Listings halved or
  worse is a supply cut (`supply_gone`), doubled or more a flood (`supply_flood`); otherwise `price_only`.
- **Groups.** Three ways: (1) each tag with `min_tag_items` or more goods is also read as one good (the median of its
  goods' steps on each house: `tag_steps`); (2) a **burst** (`bursts`): an hour in which `burst_share` of the goods
  read (at least `burst_min`) are weak movers of one sign (|z| >= 3, 10%, 5 of 7 houses), which finds a hotfix whose
  goods each moved too little to alarm alone; its goods' over-represented tags are listed (`enriched`); (3) the
  other episodes are joined when they break within `group_h` hours of each other and share a narrow tag (one held by
  at most `max_tag_share` of the goods read) or a recipe link (a product and its reagents; a reagent of more than
  `MAX_REAGENT_USES` recipes links nothing).

`find` runs all of it. `find_market_shocks` is the research run's finding `market_shock`: a strong shock of several
goods (`proposable`: it held the next day) that no calendar event is within `KNOWN_H` hours of (`known_event`), and
that no earlier update asked about (`asked`), becomes a proposed calendar entry (`proposal`: calendar_add, type
market_rule, estimated); nothing is applied. `recent` is the coach's view of the last day.
"""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

PRE_H = 24            # hours before the post window
POST_H = 4            # hours the alarm reads after the break
MIN_PRE = 8           # snapshots needed in the pre window
MIN_POST = 2          # snapshots needed in the post window
VOL_H = 168           # hours of the good's own history behind its volatility
VOL_Q = 0.9           # the quantile of |S| behind the volatility
MIN_VOL = 48          # steps needed in that history before a z is read
SCALE_FLOOR = 0.05    # a near-constant good does not get an infinite z
Z_MIN = 6.0
MIN_STEP = math.log(1.2)     # 20% at the median house
MIN_AGREE = 6         # of 7 houses, for one good's alarm (5 let in three times the chance alarms)
WEAK_AGREE = 5        # of 7 houses, for a weak mover
MIN_HOUSES = 5        # houses priced
GAP_H = 6             # alarms this close are one episode
GROUP_H = 6           # episodes that break this close may be one shock
MIN_TAG_ITEMS = 4
MAX_TAG_SHARE = 0.08  # a tag held by more of the goods than this is too broad to link two goods
MIN_COVER = 0.5       # a good is read on a house when it was listed in this share of the hours
MIN_QTY = 5           # ... and a median of this many units listed (a thin good's lowest listing is one seller)
MAX_REAGENT_USES = 8  # a reagent of more recipes than this (vials, thread, dyes) links nothing
NOT_COMMODITY = {"Recipe", "Armor", "Weapon", "Quest", "Key"}
HELD_H = 24          # a shock "held" when the next day's level still carries half of it
SUPPLY_LOG = math.log(2)     # units listed halved or doubled
KNOWN_H = 12          # a shock within this many hours of a dated calendar event is that event
RECURRING_H = 3       # ... or of a recurring one's start (the weekly reset)
COACH_CHANGE = 0.25   # the coach calls only a 25%+ move, up or down
SINGLE_STEP = math.log(1.5)  # one good alone needs 50%+ to be proposed for the calendar
WEAK_Z = 3.0          # a weak mover: half the bar of an alarm, counted toward a burst
WEAK_STEP = math.log(1.1)
BURST_SHARE = 0.0125  # an hour is a burst when this share of the goods read are weak movers of one sign
BURST_MIN = 6
BURST_GAP = 2
VANISH_HOUSES = 5     # a good listed on this many houses (the median of its last snapshots) that leaves all at once
VANISH_BEFORE = 24    # snapshots a good must have been listed in (the median of them, on 5+ houses) ...
VANISH_AFTER = 12     # ... before it is gone from every house for at least this many snapshots
VANISH_JOIN = 2       # goods vanishing within this many snapshots of each other are one shock
ASKED_H = 6           # a shock proposed before, this close to it, is the same shock
MAX_FINDINGS = 5      # the research run proposes at most this many shocks a week, strongest first
LOOKBACK_DAYS = 7     # the research run looks at the last week's shocks
WARMUP_DAYS = 8       # ... with this much history before it (volatility needs VOL_H)


@dataclass
class Params:
    pre_h: int = PRE_H
    post_h: int = POST_H
    min_pre: int = MIN_PRE
    min_post: int = MIN_POST
    vol_h: int = VOL_H
    vol_q: float = VOL_Q
    min_vol: int = MIN_VOL
    scale_floor: float = SCALE_FLOOR
    z_min: float = Z_MIN
    min_step: float = MIN_STEP
    min_agree: int = MIN_AGREE
    min_houses: int = MIN_HOUSES
    gap_h: int = GAP_H
    group_h: int = GROUP_H
    min_tag_items: int = MIN_TAG_ITEMS
    max_tag_share: float = MAX_TAG_SHARE
    min_cover: float = MIN_COVER
    min_qty: float = MIN_QTY
    weak_z: float = WEAK_Z
    weak_step: float = WEAK_STEP
    weak_agree: int = WEAK_AGREE
    burst_share: float = BURST_SHARE
    burst_min: int = BURST_MIN
    burst_gap: int = BURST_GAP


@dataclass
class Grid:
    """Hours x items, one 2-d array per house (log price, log 1 + qty), the same hours and items on every house."""
    hours: pd.DatetimeIndex
    items: np.ndarray
    houses: list[int]
    price: np.ndarray    # house, hour, item
    qty: np.ndarray
    names: list[str] = field(default_factory=list)   # the column labels (item ids as text, or "tag:x")


# ------------------------------------------------------------------------------------------------ the grid
def grids(panel: pd.DataFrame, houses: list[int] | None = None, min_cover: float = MIN_COVER,
          min_houses: int = MIN_HOUSES, allow: set[int] | None = None, min_qty: float = MIN_QTY) -> Grid:
    """panel: house, ts (UTC), item, min (copper), qty. Goods listed in `min_cover` of the hours on `min_houses`
    houses or more, with a median of `min_qty` units listed, are kept (and only those in `allow`, when given)."""
    p = panel[panel["min"] > 0]
    if allow is not None:
        p = p[p["item"].isin(allow)]
    p = p.copy()
    p["hr"] = pd.to_datetime(p["ts"], utc=True).dt.floor("h")
    houses = sorted(int(h) for h in (houses or p["house"].unique()))
    hours = pd.date_range(p["hr"].min(), p["hr"].max(), freq="h")
    seen = p.groupby("hr")["house"].nunique()
    n_obs = int(len(seen))
    cover = p.groupby(["house", "item"])["hr"].nunique() / max(n_obs, 1)
    ok = (cover >= min_cover).groupby(level="item").sum()
    deep = p.groupby("item")["qty"].median()
    ok = ok[(ok >= min_houses) & (deep.reindex(ok.index).fillna(0) >= min_qty)]
    items = np.array(sorted(int(i) for i in ok.index), dtype=np.int64)
    p = p[p["item"].isin(items)]
    g = p.groupby(["house", "hr", "item"]).agg(m=("min", "min"), q=("qty", "max"))
    price = np.full((len(houses), len(hours), len(items)), np.nan)
    qty = np.full_like(price, np.nan)
    hpos = {h: k for k, h in enumerate(houses)}
    tpos = pd.Series(np.arange(len(hours)), index=hours)
    ipos = pd.Series(np.arange(len(items)), index=items)
    idx = g.index
    hh = np.array([hpos.get(int(h), -1) for h in idx.get_level_values(0)])
    keep = hh >= 0
    tt = tpos.reindex(idx.get_level_values(1)).to_numpy()
    ii = ipos.reindex(idx.get_level_values(2)).to_numpy()
    price[hh[keep], tt[keep], ii[keep]] = np.log(g["m"].to_numpy(float)[keep])
    qty[hh[keep], tt[keep], ii[keep]] = np.log1p(np.nan_to_num(g["q"].to_numpy(float)[keep]))
    return Grid(hours, items, houses, price, qty, [str(i) for i in items])


# ------------------------------------------------------------------------------------------------ steps
def _roll_median(a: np.ndarray, window: int, min_n: int) -> np.ndarray:
    """Trailing median over `window` rows (axis 0, NaN skipped), NaN where fewer than min_n values."""
    return pd.DataFrame(a).rolling(window, min_periods=min_n).median().to_numpy()


def steps(x: np.ndarray, prm: Params) -> np.ndarray:
    """hour x item: median of (a - post_h, a] less the median of the pre_h hours before."""
    post = _roll_median(x, prm.post_h, prm.min_post)
    pre = _roll_median(x, prm.pre_h, prm.min_pre)
    pre = np.vstack([np.full((prm.post_h, x.shape[1]), np.nan), pre[:-prm.post_h]]) if len(x) > prm.post_h else \
        np.full_like(x, np.nan)
    return post - pre


def drift_out(st: np.ndarray) -> np.ndarray:
    """Each hour's median step over the house's goods taken off (the house-wide drift)."""
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            d = np.nanmedian(st, axis=1, keepdims=True)
    return st - np.nan_to_num(d)


def _nanmedian(a, axis):
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmedian(a, axis=axis)


def cross(st: np.ndarray, prm: Params) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """st: house x hour x item. (S, agree, n): the median over houses, the houses moving with it, houses priced."""
    n = np.isfinite(st).sum(axis=0)
    S = _nanmedian(st, 0)
    S = np.where(n >= prm.min_houses, S, np.nan)
    sign = np.sign(S)
    with np.errstate(invalid="ignore"):
        agree = ((np.sign(st) == sign[None]) & (np.abs(st) >= prm.min_step / 2)).sum(axis=0)
    return S, agree, n


def scale(S: np.ndarray, prm: Params) -> np.ndarray:
    """The good's own volatility: a quantile q of |S| over the vol_h hours before the post window, over that
    quantile of |N(0, 1)| (so it reads as a sigma), floored."""
    q = prm.vol_q
    m = pd.DataFrame(np.abs(S)).rolling(prm.vol_h, min_periods=prm.min_vol).quantile(q).to_numpy() / _abs_normal_q(q)
    lag = prm.post_h
    m = np.vstack([np.full((lag, S.shape[1]), np.nan), m[:-lag]]) if len(S) > lag else np.full_like(S, np.nan)
    return np.maximum(m, prm.scale_floor)


def _abs_normal_q(q: float) -> float:
    from statistics import NormalDist
    return NormalDist().inv_cdf(0.5 + q / 2)


def tag_steps(st: np.ndarray, members: dict[str, list[int]]) -> tuple[np.ndarray, list[str]]:
    """house x hour x tag: the median over the tag's goods (column positions) of their steps."""
    names = sorted(members)
    out = np.full(st.shape[:2] + (len(names),), np.nan)
    for k, t in enumerate(names):
        out[:, :, k] = _nanmedian(st[:, :, members[t]], 2)
    return out, names


# ------------------------------------------------------------------------------------------------ episodes
def alarms(S, z, agree, prm: Params) -> np.ndarray:
    with np.errstate(invalid="ignore"):
        return (np.abs(z) >= prm.z_min) & (np.abs(S) >= prm.min_step) & (agree >= prm.min_agree)


def episodes(flag: np.ndarray, S: np.ndarray, z: np.ndarray, agree: np.ndarray, gap_h: int = GAP_H) -> list[dict]:
    """One row per run of same-sign alarms of a column: first and last alarm row, the peak row (largest |z|)."""
    out = []
    rows, cols = np.nonzero(flag)
    by = defaultdict(list)
    for r, c in zip(rows, cols):
        by[int(c)].append(int(r))
    for c, rs in by.items():
        rs.sort()
        cur = [rs[0]]
        for r in rs[1:]:
            if r - cur[-1] <= gap_h and np.sign(S[r, c]) == np.sign(S[cur[-1], c]):
                cur.append(r)
            else:
                out.append(_episode(c, cur, S, z, agree))
                cur = [r]
        out.append(_episode(c, cur, S, z, agree))
    return sorted(out, key=lambda e: (e["first"], e["col"]))


def _episode(c, rs, S, z, agree) -> dict:
    pk = max(rs, key=lambda r: abs(z[r, c]))
    return {"col": c, "first": rs[0], "last": rs[-1], "peak": pk, "sign": int(np.sign(S[pk, c])),
            "step": float(S[pk, c]), "z": float(z[pk, c]), "agree": int(agree[pk, c])}


def break_hour(x: np.ndarray, col: int, first: int, sign: int, prm: Params) -> int:
    """The row, in the window the first alarm reads (its post window and an hour before), with the largest
    cross-house median one-hour change of the column in the episode's direction. x: house x hour x item."""
    lo = max(1, first - prm.post_h)
    seg = x[:, max(0, lo - prm.pre_h):first + 1, col]
    ff = pd.DataFrame(seg.T).ffill().to_numpy().T     # carry each house's last price over empty hours
    d = np.diff(ff, axis=1)
    med = _nanmedian(d, 0)
    off = max(0, lo - prm.pre_h) + 1
    best, bval = first, -np.inf
    for r in range(lo, first + 1):
        v = med[r - off] if 0 <= r - off < len(med) else np.nan
        if np.isfinite(v) and sign * v > bval:
            best, bval = r, sign * v
    return best


def held(x: np.ndarray, cols, first: int, prm: Params, after_h: int = HELD_H) -> float:
    """The level of the `after_h` hours from the break against the pre window, at the median house, the house's
    drift (its median good) taken off; NaN until those hours have passed. cols: one column or a list (a tag: the
    median of its goods)."""
    a0 = first - prm.post_h + 1           # the first hour the alarm reads
    if a0 + after_h > x.shape[1] or a0 - prm.pre_h < 0:
        return float("nan")
    pre = _nanmedian(x[:, a0 - prm.pre_h:a0, :], 1)
    post = _nanmedian(x[:, a0:a0 + after_h, :], 1)
    d = post - pre                        # house x item
    d = d - np.nan_to_num(_nanmedian(d, 1))[:, None]
    cols = [cols] if np.isscalar(cols) else list(cols)
    v = _nanmedian(d[:, cols], 1) if len(cols) > 1 else d[:, cols[0]]
    v = v[np.isfinite(v)]
    return float(np.median(v)) if len(v) >= prm.min_houses else float("nan")


def classify(qstep: float | None, sign: int) -> str:
    if qstep is None or not np.isfinite(qstep):
        return "price_only"
    if qstep <= -SUPPLY_LOG:
        return "supply_gone"
    if qstep >= SUPPLY_LOG:
        return "supply_flood"
    return "price_only"


def reading(kind: str, sign: int) -> str:
    """What a move of this kind usually is (a reading, not a measurement)."""
    if kind == "supply_gone":
        return ("listings vanished and the price rose: a supply cut (a drop or vendor removed, bind on pickup, a ban "
                "wave of gatherers)") if sign > 0 else "listings vanished and the price fell: sellers pulled cheap stock"
    if kind == "supply_flood":
        return ("listings doubled and the price fell: new supply (a drop added, a crate or vendor source)"
                if sign < 0 else "listings doubled and the price rose: sellers posted into new demand")
    return ("the price rose with the listings steady: new demand (a recipe or quest uses it)" if sign > 0 else
            "the price fell with the listings steady: less demand or a cheaper way to make it (a recipe change)")


# ------------------------------------------------------------------------------------------------ the detector
def _observed(g: Grid) -> np.ndarray:
    """Rows (hours) with a snapshot on any house."""
    return np.isfinite(g.price).any(axis=(0, 2))


def _gap_before(obs: np.ndarray, r: int) -> int:
    """Hours without a snapshot just before row r: the break lies somewhere in them (or in r)."""
    k = 0
    while r - k - 1 >= 0 and not obs[r - k - 1]:
        k += 1
    return k


def bursts(Sw: np.ndarray, flag: np.ndarray, prm: Params, threshold: int, obs: np.ndarray | None = None) -> list[dict]:
    """Runs of hours in which `threshold` or more goods are weak movers of one sign; a run goes on across up to
    burst_gap hours with a snapshot below the bar (hours without one do not break it)."""
    obs = np.ones(len(Sw), bool) if obs is None else obs
    seen_before = np.concatenate([[0], np.cumsum(obs)])     # snapshots in rows [0, r)
    out = []
    for sign in (1, -1):
        with np.errstate(invalid="ignore"):
            cnt = (flag & (np.sign(Sw) == sign)).sum(axis=1)
        rows = [int(r) for r in np.nonzero(cnt >= threshold)[0]]
        if not rows:
            continue
        cur = [rows[0]]
        for r in rows[1:] + [None]:
            if r is not None and seen_before[r] - seen_before[cur[-1] + 1] <= prm.burst_gap:
                cur.append(r)
                continue
            pk = max(cur, key=lambda x: cnt[x])
            out.append({"sign": sign, "first": cur[0], "last": cur[-1], "peak": pk, "peak_n": int(cnt[pk]),
                        "threshold": int(threshold)})
            if r is not None:
                cur = [r]
    return sorted(out, key=lambda b: b["first"])


def burst_threshold(n_items: int, prm: Params) -> int:
    return max(prm.burst_min, int(math.ceil(prm.burst_share * n_items)))


def enriched(goods: list[int], tags: dict[int, set], universe: list[int], min_n: int = 3, ratio: float = 2.0,
             top: int = 5) -> list[tuple[str, int, float]]:
    """The tags over-represented among `goods` against the goods read: (tag, count, ratio), strongest first."""
    if not goods or not tags:
        return []
    base = defaultdict(int)
    for i in universe:
        for t in tags.get(int(i), ()):
            base[t] += 1
    have = defaultdict(int)
    for i in goods:
        for t in tags.get(int(i), ()):
            have[t] += 1
    out = []
    for t, k in have.items():
        if t == "curated" or k < min_n:
            continue
        r = (k / len(goods)) / (base[t] / len(universe))
        if r >= ratio:
            out.append((t, int(k), round(float(r), 1)))
    return sorted(out, key=lambda x: -x[1] * x[2])[:top]


def detect(g: Grid, prm: Params | None = None, tags: dict[int, set] | None = None,
           recipes: list[dict] | None = None, burst_n: int | None = None) -> dict:
    """Every alarm of the grid, as episodes (a good, a tag), bursts (many goods at once) and shocks (the two joined).

    tags: item id -> its tags (universe.tags_for); recipes: rows with `crafted_item` and `reagents` [[id, n], ...];
    burst_n: the weak movers an hour needs to be a burst (default: burst_share of the goods read, burst_min at least).
    Returns {"episodes", "bursts", "shocks", "items", "tags", "hours", "burst_n", "params"}."""
    prm = prm or Params()
    tags = tags or {}
    nh_ = len(g.houses)
    st = np.stack([drift_out(steps(g.price[h], prm)) for h in range(nh_)])
    qs = np.stack([drift_out(steps(g.qty[h], prm)) for h in range(nh_)])
    S, agree, nh = cross(st, prm)
    z = S / scale(S, prm)
    QS = _nanmedian(qs, 0)
    obs = _observed(g)

    def finish(e, x, cols, Q):
        e["break"] = break_hour(x, cols if np.isscalar(cols) else 0, e["first"], e["sign"], prm)
        q = Q[e["peak"], e["col"]]
        e["qty_step"] = float(q) if np.isfinite(q) else None
        e["kind"] = classify(e["qty_step"], e["sign"])
        e["held"] = held(g.price, cols, e["first"], prm)
        e["gap_before"] = _gap_before(obs, e["break"])
        return e

    eps = []
    seen = obs[:, None]       # an alarm is raised at an hour with a snapshot: the hours asleep are read at waking
    for e in episodes(alarms(S, z, agree, prm) & seen, S, z, agree, prm.gap_h):
        e.update(what="item", item=int(g.items[e["col"]]), houses_priced=int(nh[e["peak"], e["col"]]))
        eps.append(finish(e, g.price, e["col"], QS))
    # tags read as one good
    pos = {int(i): k for k, i in enumerate(g.items)}
    by_tag = defaultdict(list)
    for i, ts in tags.items():
        if int(i) in pos:
            for t in ts:
                if t != "curated":
                    by_tag[t].append(pos[int(i)])
    members = {t: sorted(v) for t, v in by_tag.items() if len(v) >= prm.min_tag_items}
    narrow = {t for t, v in by_tag.items() if len(v) <= max(prm.max_tag_share * len(g.items), 2)}
    if members:
        tst, tnames = tag_steps(st, members)
        TS, tag_agree, tnh = cross(tst, prm)
        tz = TS / scale(TS, prm)
        TQ = _nanmedian(tag_steps(qs, members)[0], 0)
        for e in episodes(alarms(TS, tz, tag_agree, prm) & seen, TS, tz, tag_agree, prm.gap_h):
            t = tnames[e["col"]]
            tp = np.stack([_nanmedian(g.price[h][:, members[t]], 1) for h in range(nh_)])[:, :, None]
            e.update(what="tag", tag=t, n_goods=len(members[t]), houses_priced=int(tnh[e["peak"], e["col"]]))
            e = finish(e, tp, 0, TQ)
            e["held"] = held(g.price, members[t], e["first"], prm)
            col = S[e["peak"], members[t]]
            order = np.argsort(-e["sign"] * np.where(np.isfinite(col), col, -np.inf * e["sign"]))
            e["top"] = [(int(g.items[members[t][k]]), float(col[k])) for k in order[:5] if np.isfinite(col[k])]
            eps.append(e)
    # bursts: many weak movers of one sign in the same hours
    with np.errstate(invalid="ignore"):
        weak = (np.abs(z) >= prm.weak_z) & (np.abs(S) >= prm.weak_step) & (agree >= prm.weak_agree) & seen
    bn = burst_n if burst_n is not None else burst_threshold(len(g.items), prm)
    bl = bursts(S, weak, prm, bn, obs)
    for b in bl:
        lo, hi = b["first"], min(b["first"] + prm.post_h, b["last"])
        cols = sorted({int(c) for r in range(lo, hi + 1) for c in np.nonzero(weak[r] & (np.sign(S[r]) == b["sign"]))[0]})
        first_row = {c: next(r for r in range(lo, hi + 1) if weak[r, c] and np.sign(S[r, c]) == b["sign"]) for c in cols}
        mv = sorted(((int(g.items[c]), float(S[first_row[c], c]), c) for c in cols), key=lambda x: -abs(x[1]))
        b["goods"] = [(i, v) for i, v, _ in mv]
        brk = [break_hour(g.price, c, first_row[c], b["sign"], prm) for _, _, c in mv[:40]]
        b["break"] = int(np.median(brk)) if brk else b["first"]
        hv = [held(g.price, c, first_row[c], prm) for _, _, c in mv[:40]]
        hv = [v for v in hv if np.isfinite(v)]
        b["held"] = float(np.median(hv)) if hv else float("nan")
        qv = [QS[first_row[c], c] for _, _, c in mv if np.isfinite(QS[first_row[c], c])]
        b["qty_step"] = float(np.median(qv)) if qv else None
        b["kind"] = classify(b["qty_step"], b["sign"])
        b["step"] = float(np.median([v for _, v in b["goods"]])) if b["goods"] else 0.0
        b["tags"] = enriched([i for i, _ in b["goods"]], tags, [int(i) for i in g.items])
        b["gap_before"] = _gap_before(obs, b["break"])
    for e in eps + bl:
        for k in ("first", "last", "peak", "break"):
            e[k + "_at"] = g.hours[e[k]]
    shocks_ = group(eps, bl, tags, narrow, recipes or [], prm.group_h)
    return {"episodes": eps, "bursts": bl, "shocks": shocks_, "items": int(len(g.items)), "tags": len(members),
            "hours": int(len(g.hours)), "burst_n": int(bn), "params": prm}


def links(recipes: list[dict], max_uses: int = MAX_REAGENT_USES) -> dict[int, set[int]]:
    """item -> the goods a recipe ties it to: a product and its reagents, both ways. A reagent of more than
    `max_uses` recipes (vials, thread, dyes) links nothing: it would chain half the market into one shock."""
    rows = []
    uses: dict[int, int] = defaultdict(int)
    for r in recipes or []:
        try:
            prod = int(r.get("crafted_item") or 0)
            regs = [int(x[0]) for x in r.get("reagents") or []]
        except (TypeError, ValueError, IndexError):
            continue
        rows.append((prod, regs))
        for x in set(regs):
            uses[x] += 1
    out: dict[int, set[int]] = defaultdict(set)
    for prod, regs in rows:
        for x in regs:
            if prod and uses[x] <= max_uses and x != prod:
                out[prod].add(x)
                out[x].add(prod)
    return out


def commodities(meta: dict) -> set[int]:
    """Stackable goods that are not recipes, gear or quest items: the goods a hotfix moves on every house."""
    return {int(i) for i, m in (meta or {}).items()
            if m.get("stackable") and (m.get("class") or "") not in NOT_COMMODITY}


def _linked(a: dict, b: dict, tags: dict[int, set], narrow: set[str], lk: dict[int, set[int]]) -> bool:
    if a["what"] == "item" and b["what"] == "item":
        return bool(tags.get(a["item"], set()) & tags.get(b["item"], set()) & narrow) or b["item"] in lk.get(a["item"], ())
    if a["what"] == "tag" and b["what"] == "tag":
        return a["tag"] == b["tag"]
    it, tg = (a, b) if a["what"] == "item" else (b, a)
    return tg["tag"] in tags.get(it["item"], set())


def group(eps: list[dict], bl: list[dict], tags: dict[int, set], narrow: set[str], recipes: list[dict],
          group_h: int = GROUP_H) -> list[dict]:
    """Shocks, sorted by break hour. A burst is one shock with the episodes of its sign that break inside it (or
    in the hours its first alarm reads); the other episodes are joined when they break within group_h hours of each other and
    share a narrow tag or a recipe link (an item and a tag when the item carries the tag)."""
    lk = links(recipes)
    out, used = [], set()
    for b in bl:
        lo, hi = b["first"] - POST_H - 2, b["last"]
        mem = [k for k, e in enumerate(eps) if k not in used and e["sign"] == b["sign"] and lo <= e["break"] <= hi]
        used |= set(mem)
        ms = [eps[k] for k in mem]
        items = sorted({e["item"] for e in ms if e["what"] == "item"} | {i for i, _ in b["goods"]})
        out.append(_shock(ms, b, items))
    rest = [k for k in range(len(eps)) if k not in used]
    parent = {k: k for k in rest}

    def root(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    order = sorted(rest, key=lambda k: eps[k]["break"])
    for x, a in enumerate(order):
        for b in order[x + 1:]:
            if eps[b]["break"] - eps[a]["break"] > group_h:
                break
            if eps[a]["sign"] == eps[b]["sign"] and _linked(eps[a], eps[b], tags, narrow, lk):
                parent[root(a)] = root(b)
    groups = defaultdict(list)
    for k in rest:
        groups[root(k)].append(eps[k])
    for ms in groups.values():
        out.append(_shock(ms, None, sorted({e["item"] for e in ms if e["what"] == "item"})))
    return sorted(out, key=lambda s: (s["break_at"], -abs(s["z"])))


def _shock(ms: list[dict], b: dict | None, items: list[int]) -> dict:
    ms = sorted(ms, key=lambda e: -abs(e["z"]))
    tg = sorted({e["tag"] for e in ms if e["what"] == "tag"})
    if b is not None:
        best = ms[0] if ms else None
        hv = b["held"]
        first = min([b["first_at"]] + [e["first_at"] for e in ms])
        return {"break_at": min(b["break_at"], first), "first_alarm_at": first,
                "sign": b["sign"], "step": b["step"], "z": best["z"] if best else float("nan"), "kind": b["kind"],
                "items": items, "tags": tg, "enriched": b["tags"], "episodes": ms, "burst": b, "n": len(items),
                "held": hv, "gap_before": b["gap_before"], "agree": max([e["agree"] for e in ms], default=MIN_AGREE)}
    best = ms[0]
    brs = sorted(e["break_at"] for e in ms)
    hv = [e["held"] for e in ms if np.isfinite(e["held"])]
    return {"break_at": brs[len(brs) // 2], "first_alarm_at": min(e["first_at"] for e in ms), "sign": best["sign"],
            "step": best["step"], "z": best["z"], "kind": best["kind"], "items": items, "tags": tg, "enriched": [],
            "episodes": ms, "burst": None, "n": len(items) + len(tg), "held": float(np.median(hv)) if hv else float("nan"),
            "gap_before": min(e["gap_before"] for e in ms), "agree": best["agree"]}


def find(panel: pd.DataFrame, houses: list[int] | None = None, prm: Params | None = None,
         tags: dict[int, set] | None = None, recipes: list[dict] | None = None, allow: set[int] | None = None,
         burst_n: int | None = None) -> dict:
    prm = prm or Params()
    g = grids(panel, houses, prm.min_cover, prm.min_houses, allow, prm.min_qty)
    if len(g.items) == 0 or len(g.hours) < prm.pre_h + prm.post_h:
        return {"episodes": [], "bursts": [], "shocks": [], "items": int(len(g.items)), "tags": 0,
                "hours": int(len(g.hours)), "burst_n": 0, "params": prm}
    return detect(g, prm, tags, recipes, burst_n)


# ------------------------------------------------------------------------------------------------ vanished goods
def vanished(panel: pd.DataFrame, houses: list[int] | None = None, min_houses: int = VANISH_HOUSES,
             before: int = VANISH_BEFORE, after: int = VANISH_AFTER, join: int = VANISH_JOIN) -> list[dict]:
    """Goods whose every listing left every house at once: listed on `min_houses`+ houses in the median of the last
    `before` snapshots, then on none for `after` snapshots or more (to the end of the data). A price cannot show it
    (there is no price left), so it is read from the listings themselves, any good, gear included: an item made bind
    on pickup, a removed vendor or drop, a ban wave clearing a bot's stock. Goods vanishing within `join` snapshots of
    each other are one shock. Returns [{"at", "last_seen", "items": [(item, houses before)], "after"}]."""
    p = panel[panel["min"] > 0]
    if houses is not None:
        p = p[p["house"].isin(houses)]
    if p.empty:
        return []
    hr = pd.to_datetime(p["ts"], utc=True).dt.floor("h")
    snaps = np.array(sorted(hr.unique()))
    n = (p.assign(hr=hr).groupby(["item", "hr"])["house"].nunique().unstack("hr")
         .reindex(columns=snaps).fillna(0).to_numpy())
    items = np.array(sorted(p["item"].unique()))
    out = []
    T = len(snaps)
    for k in range(before, T - after + 1):
        pre = np.median(n[:, k - before:k], axis=1)
        gone = (pre >= min_houses) & (n[:, k:].max(axis=1) == 0) & (n[:, k - 1] > 0)
        for i in np.nonzero(gone)[0]:
            out.append((k, int(items[i]), int(pre[i])))
    groups: list[dict] = []
    for k, i, h in sorted(out):
        if groups and k - groups[-1]["_k"] <= join:
            groups[-1]["items"].append((i, h))
            continue
        groups.append({"_k": k, "at": pd.Timestamp(snaps[k]), "last_seen": pd.Timestamp(snaps[k - 1]),
                       "items": [(i, h)], "after": T - k})
    for gr in groups:
        gr.pop("_k")
    return groups


def vanish_shock(v: dict) -> dict:
    """A vanished group in the shape of a shock (for proposals): supply gone, the break at the first snapshot with
    no listing (`gap_before`: the hours since the last snapshot that had them)."""
    gap = max(0, int((v["at"] - v["last_seen"]).total_seconds() // 3600) - 1)
    return {"break_at": v["at"], "first_alarm_at": v["at"], "sign": 1, "step": 0.0, "z": float("nan"),
            "kind": "supply_gone", "items": [i for i, _ in v["items"]], "tags": [], "enriched": [], "episodes": [],
            "burst": None, "n": len(v["items"]), "held": float("nan"), "gap_before": gap,
            "agree": min(h for _, h in v["items"]), "vanished": v}


# ------------------------------------------------------------------------------------------------ calendar, proposals
def known_event(at, events: list, known_h: int = KNOWN_H, recurring_h: int = RECURRING_H):
    """The calendar event this shock is (a dated event starting within known_h hours, or a recurring occurrence
    starting within recurring_h hours), else None. events: calendar.Event rows (occurrences)."""
    at = pd.Timestamp(at).to_pydatetime()
    best = None
    for e in events or []:
        tol = recurring_h if getattr(e, "recurring", False) else known_h
        d = abs((e.start - at).total_seconds()) / 3600
        if d <= tol and (best is None or d < best[0]):
            best = (d, e)
    return best[1] if best else None


def shock_id(at) -> str:
    return f"shock-{pd.Timestamp(at):%Y%m%d-%H}"


def strong(sh: dict, min_step: float = MIN_STEP) -> bool:
    """A shock worth a calendar entry: a burst, or two goods / a tag moving 20%+, that held the next day (half of
    the move or more, same sign), or one good moving 50%+ that held."""
    hv = sh.get("held")
    if hv is None or not np.isfinite(hv) or np.sign(hv) != sh["sign"] or abs(hv) < abs(sh["step"]) / 2:
        return False
    if sh.get("burst") is not None:
        return True
    if sh["n"] >= 2 or sh["tags"]:
        return abs(sh["step"]) >= min_step
    return abs(sh["step"]) >= SINGLE_STEP


def proposable(sh: dict) -> bool:
    """A calendar entry is proposed for a strong shock of several goods (a burst, two goods or a tag): one good alone
    is a candidate in the study, not a calendar event (under the null, one strong single good a week is chance)."""
    return strong(sh) and bool(sh.get("burst") or sh["n"] >= 2 or sh["tags"])


def score(sh: dict) -> float:
    if sh.get("vanished"):
        return math.sqrt(max(sh["n"], 1))      # every listing gone: as strong as a burst of a 100% move
    return abs(sh["step"]) * math.sqrt(max(sh["n"], 1)) * (2.0 if sh.get("burst") else 1.0)


def describe_goods(sh: dict, name_of, k: int = 6) -> str:
    ranked = [i for i, _ in sh["burst"]["goods"]] if sh.get("burst") else \
        [e["item"] for e in sh["episodes"] if e["what"] == "item"] or list(sh["items"])
    goods = [name_of(i) for i in ranked[:k]]
    what = ", ".join(goods) + (f" and {len(sh['items']) - k} more" if len(sh["items"]) > k else "")
    tg = list(sh["tags"]) + [t for t, *_ in sh.get("enriched") or [] if t not in sh["tags"]]
    if tg:
        what = (what + "; " if what else "") + "tags " + ", ".join(tg[:4])
    return what


def evidence_text(sh: dict, name_of, k: int = 6) -> str:
    """One paragraph: the goods, the move, the houses, the hours, whether it held, and what kind of move it reads as."""
    what = describe_goods(sh, name_of, k)
    if sh.get("vanished"):
        v = sh["vanished"]
        return (f"{what}: every listing left every house between {v['last_seen']:%b} {v['last_seen'].day} "
                f"{v['last_seen']:%H}:00 and {v['at']:%H}:00 UTC (listed on {sh['agree']}+ houses before, none in the "
                f"{v['after']} snapshots since). Usually the good was made bind on pickup or its source removed.")
    at = pd.Timestamp(sh["break_at"])
    direction = "up" if sh["sign"] > 0 else "down"
    gap = f" (no snapshots in the {sh['gap_before']} hours before: the break is in them)" if sh["gap_before"] else ""
    burst = f"; {sh['burst']['peak_n']} goods at once at the peak" if sh.get("burst") else ""
    held_ = "" if not np.isfinite(sh.get("held", float("nan"))) else f"; a day later {math.expm1(sh['held']):+.0%}"
    return (f"{what}: {direction} {abs(math.expm1(sh['step'])):.0%} at the median house ({sh['agree']}+ of 7 houses"
            f"{burst}), break about {at:%b} {at.day} {at:%H}:00 UTC{gap}, seen "
            f"{pd.Timestamp(sh['first_alarm_at']):%H}:00{held_}. {reading(sh['kind'], sh['sign']).capitalize()}.")


def proposal(sh: dict, name_of) -> dict:
    """A calendar entry (calendar_add, config/calendar.yaml's format) for one shock: type market_rule, the break
    hour, estimated; the goods and the evidence in its notes (500 characters at most, research.validate_op)."""
    at = pd.Timestamp(sh["break_at"])
    notes = "No post; found by shocks.py. " + evidence_text(sh, name_of, 4)
    if len(notes) > 500:
        notes = "No post; found by shocks.py. " + evidence_text(sh, name_of, 2)
    return {"id": shock_id(at), "name": f"Unannounced market shock: {describe_goods(sh, name_of, 3)}"[:160],
            "short": f"the {at:%b} {at.day} shock", "type": "market_rule",
            "start": at.strftime("%Y-%m-%dT%H:00:00Z"), "confidence": "estimated", "notes": notes[:500]}


def asked(updates_dir) -> list[datetime]:
    """The break hours of every shock a research update has already proposed (pending, accepted or ignored): a
    shock is asked about once, and a re-run that dates it an hour or two apart does not ask again."""
    out = []
    if updates_dir is None or not Path(updates_dir).exists():
        return out
    import yaml

    for f in sorted(Path(updates_dir).glob("*.yaml")):
        try:
            doc = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            continue
        for fd in doc.get("findings") or []:
            for op in (fd or {}).get("patch") or []:
                ev = (op or {}).get("event") or {}
                if op.get("op") == "calendar_add" and str(ev.get("id", "")).startswith("shock-"):
                    try:
                        out.append(datetime.strptime(str(ev["id"])[6:], "%Y%m%d-%H").replace(tzinfo=timezone.utc))
                    except ValueError:
                        continue
    return out


# ------------------------------------------------------------------------------------------------ research and coach
def load_store_panel(store, houses: list[int], end: datetime, days: int) -> pd.DataFrame:
    parts = []
    for h in houses:
        d = store.load_hourly(int(h), days=days, end=end, columns=["qty", "min"])
        if d is None or d.empty:
            continue
        d = d[["ts", "item", "qty", "min"]].copy()
        d["house"] = int(h)
        parts.append(d)
    if not parts:
        return pd.DataFrame(columns=["ts", "item", "qty", "min", "house"])
    p = pd.concat(parts, ignore_index=True)
    p["ts"] = pd.to_datetime(p["ts"], utc=True)
    return p[p["ts"] <= pd.Timestamp(end)]


def find_market_shocks(ctx: dict, lookback_days: int = LOOKBACK_DAYS, max_findings: int = MAX_FINDINGS) -> list[dict]:
    """Research findings `market_shock`: the strongest shocks of the last `lookback_days` days on the Normal houses
    that the calendar does not already hold, each proposing a dated market_rule entry (nothing is applied)."""
    store, cal = ctx.get("store"), ctx.get("calendar")
    if store is None:
        return []
    now = ctx["now"]
    st = ctx["settings"]
    houses = list(st.hourly_houses) if hasattr(st, "hourly_houses") else [int(h) for h in st.get("game.houses.hourly", [])]
    if len(houses) < MIN_AGREE:
        return []
    panel = load_store_panel(store, houses, now, lookback_days + WARMUP_DAYS)
    if panel.empty:
        return []
    meta = ctx.get("meta") or {}
    uni = ctx.get("universe")
    tags = {int(i): set(uni.tags_for(int(i), meta)) for i in panel["item"].unique()} if uni is not None else {}
    res = find(panel, houses, tags=tags, recipes=ctx.get("recipes") or [], allow=commodities(meta) or None)
    since = pd.Timestamp(now) - pd.Timedelta(days=lookback_days)
    occ = cal.occurrences(now - timedelta(days=lookback_days + 2), now + timedelta(days=1)) if cal is not None else []
    ids = {e.id for e in (cal.events if cal is not None else [])}
    name = {int(i): (m.get("name") or f"item {i}") for i, m in meta.items()}

    def name_of(i):
        return name.get(int(i), f"item {i}")

    paths = ctx.get("paths")
    before = asked(paths.research / "updates" if paths is not None else None)

    def new(sh) -> bool:
        at = pd.Timestamp(sh["break_at"]).to_pydatetime()
        return (known_event(at, occ) is None and shock_id(at) not in ids
                and not any(abs((at - b).total_seconds()) <= ASKED_H * 3600 for b in before))

    keep = [sh for sh in res["shocks"] if pd.Timestamp(sh["break_at"]) >= since and proposable(sh) and new(sh)]
    # goods whose every listing left every house: read only among the goods the collector still tracks, so a good
    # dropped from the tracked list (state/tracked.json) is not taken for a vanished one
    tracked = set(int(i) for i in ((store.read_json("state/tracked.json", {}) or {}).get("items") or []))
    if tracked:
        for v in vanished(panel[panel["item"].isin(tracked)], houses):
            sh = vanish_shock(v)
            if pd.Timestamp(sh["break_at"]) >= since and new(sh):
                keep.append(sh)
    out = []
    for sh in sorted(keep, key=score, reverse=True)[:max_findings]:
        ev = proposal(sh, name_of)
        if sh.get("vanished"):
            goods = [{"item": i, "name": name_of(i), "houses_before": h} for i, h in sh["vanished"]["items"][:12]]
        elif sh.get("burst"):
            goods = [{"item": i, "name": name_of(i), "change": round(math.expm1(v), 3)} for i, v in sh["burst"]["goods"][:12]]
        else:
            goods = [{"item": e.get("item"), "tag": e.get("tag"), "name": name_of(e["item"]) if e["what"] == "item" else
                      e["tag"], "change": round(math.expm1(e["step"]), 3), "z": round(e["z"], 1), "houses": e["agree"],
                      "kind": e["kind"]} for e in sh["episodes"][:12]]

        def r3(x):
            return round(math.expm1(x), 3) if x is not None and np.isfinite(x) else None
        out.append({
            "type": "market_shock",
            "title": f"Market shock {pd.Timestamp(sh['break_at']):%b %d %H}:00 UTC: {describe_goods(sh, name_of, 3)}"[:200],
            "summary": evidence_text(sh, name_of, 8) + " No calendar event is within "
                       f"{KNOWN_H} hours of it. Accepting puts it on the calendar as an estimated market_rule event, so "
                       "the event study measures it and the forecast stops reading it as noise; it changes no prior.",
            "evidence": {"break": pd.Timestamp(sh["break_at"]).isoformat(),
                         "first_alarm": pd.Timestamp(sh["first_alarm_at"]).isoformat(),
                         "change": None if sh.get("vanished") else r3(sh["step"]), "held": r3(sh["held"]),
                         "kind": sh["kind"], "goods_moved": sh["n"], "goods": goods,
                         "goods_read": res["items"], "houses": houses},
            "patch": [{"op": "calendar_add", "event": ev}],
            "confidence": round(min(0.8, 0.4 + 0.1 * math.log1p(sh["n"])), 2),
            "impact": "medium" if abs(sh["step"]) >= math.log(1.4) or sh.get("burst") or sh.get("vanished") else "low",
            "status": "pending"})
    return out


def recent(store, houses: list[int], now: datetime, watch: dict[int, str], hours: int = 24,
           min_change: float = COACH_CHANGE, allow: set[int] | None = None, events: list | None = None) -> list[dict]:
    """The goods in `watch` (item id -> why he cares) whose shock was first visible in the last `hours` hours, 25%+
    at the median house: a good's own alarm (6+ of the 7 houses) or a good of a burst (5+); one line a good,
    strongest first. A shock within KNOWN_H hours of a calendar event in `events` is that event, not a surprise."""
    if len(houses) < MIN_AGREE or not watch:
        return []
    panel = load_store_panel(store, houses, now, WARMUP_DAYS + 2)
    if panel.empty:
        return []
    res = find(panel, houses, allow=allow)   # the whole market: the house drift is its median good
    since = pd.Timestamp(now) - pd.Timedelta(hours=hours)
    best: dict[int, dict] = {}

    def add(i, step, agree, at, kind):
        ch = math.expm1(step)
        if i not in watch or abs(ch) < min_change or known_event(at, events or []) is not None:
            return
        if i not in best or abs(ch) > abs(best[i]["change"]):
            best[i] = {"item": i, "why": watch[i], "change": ch, "agree": agree,
                       "at": pd.Timestamp(at).to_pydatetime(), "kind": kind}

    for e in res["episodes"]:
        if e["what"] == "item" and pd.Timestamp(e["first_at"]) >= since:
            add(e["item"], e["step"], e["agree"], e["break_at"], e["kind"])
    for b in res["bursts"]:            # a hotfix's goods each moving with many others (5+ of 7 houses)
        if pd.Timestamp(b["first_at"]) >= since:
            for i, v in b["goods"]:
                add(i, v, WEAK_AGREE, b["break_at"], b["kind"])
    return sorted(best.values(), key=lambda x: -abs(x["change"]))
