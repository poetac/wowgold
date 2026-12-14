"""How the coach's own calls have done: a track record, recomputed from the archive on every run (Dec 14, 2026).

The project keeps score of every forecast and bet (CLAUDE.md); the coach's calls are forecasts too. The red team of
Dec 14 (research/studies/2026-12-14-redteam-hold-sell.md, H3) found the sell-or-hold rule right inside a trend and
wrong at a turn, and asked that the live calls be scored forward so each call keeps its place on its record. This
module does that for the two big calls the coach makes, and nothing is stored: every run replays the record from the
daily and hourly rows (nothing is written to the data branch).

1. **Sell or hold** (hold_sell.py). For each decision day D (the market day after each valid market day of the
   primary house), `hold_sell.assess` is run on every good of hold_sell.GOODS (the rule's whole record, whatever he
   gathers now) as of D-1, on the rows of days before D only (`causal_daily` cuts the frames first, so no row of D
   or later can reach the call). The calls scored are the ones the page would show: a call in hold_sell.ORDER with hold_sell.PENNIES or more a unit a week at stake. The truth is the primary house's daily
   `min_med` on the market days D .. D+13 that are closed (before the page's as-of day) and seen FWD_HOURS hours or
   more (the good listed in FWD_OBS snapshots or more): f[k] for day D+k. p0 is the price the call saw.
     SELL DAILY   right when the price fell: the week's end (median of f[4..6]) under p0.
     HOLD         right when it rose: the week's end over p0. The auction house cut is paid whether he sells now or
                  after the week, so it cancels (red team of Dec 15, R12: judged against the cut, a hold whose trend
                  ran exactly as called, +3% a week, was scored wrong).
     SELL WEEKLY  right when selling within the week beat holding two: the mean of f[0..6] over the median of
                  f[11..13].
   Gold a unit after the cut, against a naive alternative: SELL DAILY and SELL WEEKLY sell through the week (the
   mean of f[0..6]) against selling on a random day of the next 14 (the mean of f[0..13]); HOLD holds the 7 days it
   is judged on (HOLD_DAYS) and sells at their end (the median of f[4..6], the price it is judged on) against
   selling on a random day of those 7 (the mean of f[0..6]). Until Dec 15 the hold's gold counted a 14-day hold
   while its call was judged on 7 days.
   A call is right/wrong once its 7 days are closed (SELL WEEKLY: 14); it has a gold figure once all 14 are (HOLD:
   its 7).
2. **The kit rule** of the buy-timing study (2026-12-14-buy-timing.md): "buy the raid kit outside 6-10 pm Phoenix".
   Each closed Phoenix day seen in KIT_MIN_EVE_HOURS evening hours and KIT_MIN_REST_HOURS others is one call: per
   kit good, the mean hourly `min` on the primary house (each clock hour weighing the same, as the Mac sleeps at
   night) from 6 to 10 pm (hours 18-21) and in the other hours; the kit (the coach's raid kit lines, quantities as
   listed) priced both ways over the goods seen both ways (KIT_MIN_GOODS or more). Right when the kit cost less
   outside the evening. Gold a kit: the mean over all the day's hours (a random hour, the naive alternative) less
   the outside price. The rule was learned on Nov 28 to
   Dec 5 and tested on Dec 6 to 14: days to Dec 14 are not a fresh test (KIT_STUDY_LAST).

Intervals: 90% ranges from a moving-block bootstrap over decision days (blocks of BLOCK_DAYS consecutive days, so the
calls of one day, which share one market, stay together, and overlapping weeks are not counted as separate
evidence); none under MIN_RANGE_DAYS days.

The flag (red team of Dec 15, R14: a majority vote on the last three weeks flagged a call with no edge in 39-51% of
windows and flipped on 6-15% of days, each flip a callout): over the last RECENT_DAYS days (calls whose scoring week
ended in them), with MIN_CALLS calls or more (the kit: MIN_KIT_DAYS days), the day-clustered 90% range of the hit
rate is read (`block_range`: 7-day blocks of the window, a t interval over their shares; the moving-block `hit_range`
is far too narrow on three weeks). A call type is flagged unreliable when the whole range lies below one half
(FLAG_ON), and it stays flagged until the range's lower end is above one half (FLAG_OFF): in between the flag keeps
its state, so it does not flip with each day's noise. With too few recent calls to read a range it is off (there is
no recent record to call unreliable). The state is replayed
day by day from the record (`flag_history`), so nothing is stored, and each day's reading uses only the calls closed
by that day. A flagged sell-or-hold type is not made: `demote` replaces its rows' call with "unreliable", so the
page's lines and Nixxle's "sell your ..." callouts drop it until the flag clears. The kit rule's call is made nowhere
(the page gives no evening advice; the rule lives in the study), so its flag only says the rule has been wrong lately.
"""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

import numpy as np
import pandas as pd
import yaml

from . import hold_sell as HS
from .predictions import coverage

FWD_DAYS = 7              # a call is scored on the next 7 market days
NAIVE_DAYS = 14           # the naive alternative: a random day of the next 14
END_DAYS = 3              # each end of a horizon is the median of its last 3 days
FWD_HOURS, FWD_OBS = 12, 6   # a forward day counts when the house was seen 12+ hours and the good in 6+ snapshots
MIN_FWD7, MIN_FWD14 = 4, 8   # forward days a 7-day (14-day) horizon needs
HOLD_DAYS = FWD_DAYS      # a hold is judged, and its gold counted, on a 7-day hold
AH_CUT = 0.05             # the auction house's cut of a sale
RECENT_DAYS = 21          # "the last 3 weeks"
MIN_CALLS = 12            # a sell-or-hold type's flag needs this many calls in the last 3 weeks
MIN_KIT_DAYS = 10         # the kit rule's flag needs this many days in the last 3 weeks
FLAG_ON, FLAG_OFF = 0.5, 0.5   # flagged when the recent hit range's upper end is under FLAG_ON; cleared only when its
                               # lower end is over FLAG_OFF (red team of Dec 15, P5)
BLOCK_DAYS = 7
MIN_RANGE_DAYS = 5
FLAG_MIN_BLOCKS = 2       # the flag's range needs two or more 7-day blocks with calls in the window
BOOT, SEED = 2000, 20261214
PHX = -7                  # America/Phoenix, no daylight saving
EVENING = range(18, 22)   # 6 to 10 pm Phoenix
KIT_MIN_GOODS = 3         # a day's kit needs this many goods priced both ways
KIT_MIN_EVE_HOURS, KIT_MIN_REST_HOURS = 2, 8   # ... and snapshots in this many evening and other hours
KIT_STUDY_LAST = "2026-12-14"   # the buy-timing study read days to this one
RULE_TUNED_LAST = "2026-12-13"  # the sell-or-hold rule (hold_sell.py) was written on data to this day: calls judged
                                # on days to it are in-sample (Dec 15 red team, R13)
HOURLY_DAYS = 45

KIT = "KIT OUTSIDE EVENING"
TYPES = [HS.SELL_DAILY, HS.HOLD, HS.SELL_WEEKLY, KIT]
NAMES = {HS.SELL_DAILY: "Sell-each-day calls", HS.HOLD: "Hold calls", HS.SELL_WEEKLY: "Sell-within-the-week calls",
         KIT: "The kit rule (buy outside 6-10 pm Phoenix)"}
GROUP_WORDS = {"herb": "herbs", "leather": "leather", "fish": "fish"}
UNRELIABLE = "unreliable"


# ------------------------------------------------------------------------------------------ causality
def causal_daily(daily: Mapping[int, pd.DataFrame], before: str, ids: Iterable[int] | None = None) -> dict:
    """Each house's rows of days before `before` (ISO day) only. With ids, only those goods' rows are kept, plus, per
    day, the rows that carry the day's largest `obs` and `hours_covered`: `predictions.coverage` (the house's hours
    seen) reads those maxima, so the valid days stay what they are on the full frame, at a fraction of the rows."""
    out = {}
    keep = None if ids is None else set(int(i) for i in ids)
    for h, d in daily.items():
        if d is None or d.empty:
            out[h] = d
            continue
        d = d[d["day"].astype(str) < before]
        if keep is not None and not d.empty:
            obs = pd.to_numeric(d["obs"], errors="coerce")
            hc = pd.to_numeric(d["hours_covered"], errors="coerce")
            top = set(obs.groupby(d["day"]).idxmax().dropna()) | set(hc.groupby(d["day"]).idxmax().dropna())
            d = d[d["item"].isin(keep) | d.index.isin(top)]
        out[h] = d
    return out


def _day(s: str, k: int) -> str:
    return (date.fromisoformat(s) + timedelta(days=k)).isoformat()


def forward_prices(d: pd.DataFrame, as_of: date) -> dict[int, dict[str, float]]:
    """{item: {day: min_med}} on the primary house's closed days (before as_of) seen FWD_HOURS hours or more, the
    good listed in FWD_OBS snapshots or more."""
    if d is None or d.empty:
        return {}
    d = d.assign(day=d["day"].astype(str))
    d = d[d["day"] < as_of.isoformat()]
    if d.empty:
        return {}
    cov = coverage(d)
    ok = set(cov[cov >= FWD_HOURS].index)
    px = pd.to_numeric(d["min_med"], errors="coerce")
    d = d[d["day"].isin(ok) & (pd.to_numeric(d["obs"], errors="coerce") >= FWD_OBS) & (px > 0)]
    out: dict[int, dict[str, float]] = {}
    for i, day, p in zip(d["item"].astype(int), d["day"], pd.to_numeric(d["min_med"], errors="coerce")):
        out.setdefault(int(i), {})[day] = float(p)
    return out


# ------------------------------------------------------------------------------------------ scoring
def score_call(call: str, p0: float | None, f: list[float | None], closed7: bool, closed14: bool) -> dict:
    """One call against its forward days f[0..13] (None: not seen or not closed). Returns {right, saved, move}:
    right True/False (None: not scorable yet), saved copper a unit against a random day of the next 14 after the cut
    (None until the 14 days are closed), move the log change the call is judged on."""
    out: dict[str, Any] = {"right": None, "saved": None, "move": None}
    f = list(f) + [None] * (NAIVE_DAYS - len(f))
    w7 = [x for x in f[:FWD_DAYS] if x]
    end7 = [x for x in f[FWD_DAYS - END_DAYS:FWD_DAYS] if x]
    end14 = [x for x in f[NAIVE_DAYS - END_DAYS:NAIVE_DAYS] if x]
    w14 = [x for x in f[:NAIVE_DAYS] if x]
    e7 = float(np.median(end7)) if end7 and len(w7) >= MIN_FWD7 else None
    m7 = float(np.mean(w7)) if len(w7) >= MIN_FWD7 else None
    e14 = float(np.median(end14)) if end14 and len(w14) >= MIN_FWD14 else None
    naive = float(np.mean(w14)) if len(w14) >= MIN_FWD14 else None
    if call == HS.SELL_DAILY and closed7 and e7 and p0:
        out["move"] = math.log(e7 / p0)
        out["right"] = e7 < p0
    elif call == HS.HOLD and closed7 and e7 and p0:
        out["move"] = math.log(e7 / p0)
        out["right"] = e7 > p0                    # the cut is paid either way (R12)
    elif call == HS.SELL_WEEKLY and closed14 and m7 and e14:
        out["move"] = math.log(e14 / m7)
        out["right"] = m7 > e14
    if call == HS.HOLD:      # a 7-day hold sold at the end of the week it is judged on, against a day of that week
        if closed7 and e7 and m7:
            out["saved"] = (e7 - m7) * (1 - AH_CUT)
    elif closed14 and naive and m7:
        out["saved"] = (m7 - naive) * (1 - AH_CUT)
    return out


def replay(daily: Mapping[int, pd.DataFrame], meta: Mapping[int, dict], as_of: date, primary: int = HS.HOUSES[0],
           events: Iterable[Any] = (), raid_ids: Iterable[int] = (),
           goods: Mapping[str, list[str]] = HS.GOODS) -> list[dict]:
    """Every shown sell-or-hold call (module docstring) at every decision day whose first forward week is closed by
    as_of, scored. One dict per call: day (the decision day D), group, good, item, call, p0, stake, right, saved."""
    found, _ = HS.name_ids(meta, goods)
    ids = [i for _, _, i in found]
    P = daily.get(primary)
    if P is None or P.empty or not ids:
        return []
    P = P.assign(day=P["day"].astype(str))
    cov = coverage(P)
    valid = sorted(d for d in cov[cov >= HS.HOURS_MIN].index if d < as_of.isoformat())
    fwd = forward_prices(P[P["item"].isin(ids)], as_of)
    last = as_of.isoformat()
    events, raid_ids = list(events or []), set(raid_ids or [])
    out = []
    for k, prev in enumerate(valid):
        if k + 1 < HS.MIN_DAYS:
            continue
        D = _day(prev, 1)
        closed7, closed14 = _day(D, FWD_DAYS - 1) < last, _day(D, NAIVE_DAYS - 1) < last
        if not closed7:
            break
        a = HS.assess(causal_daily(daily, D, ids), meta, date.fromisoformat(prev), primary, events, raid_ids,
                      goods=goods)
        for r in a["rows"]:
            if r["call"] not in HS.ORDER or abs(HS.stake(r)) < HS.PENNIES:
                continue
            fp = fwd.get(r["item"], {})
            f = [fp.get(_day(D, j)) for j in range(NAIVE_DAYS)]
            s = score_call(r["call"], r["price"], f, closed7, closed14)
            out.append({"day": D, "group": r["group"], "good": r["good"], "item": r["item"], "call": r["call"],
                        "p0": r["price"], "stake": HS.stake(r), **s})
    return out


def kit_days(hourly: pd.DataFrame, kit: Mapping[int, int], now: datetime | None = None) -> list[dict]:
    """The kit rule, one call per closed Phoenix day (module docstring). hourly: the primary house's rows with ts,
    item, min; kit: {item: qty}; now: days ending after it are open (default: the last snapshot)."""
    if hourly is None or hourly.empty or not kit:
        return []
    h = hourly[hourly["item"].isin(list(kit))].copy()
    h["min"] = pd.to_numeric(h["min"], errors="coerce")
    h = h[h["min"] > 0]
    if h.empty:
        return []
    ts = pd.to_datetime(h["ts"], utc=True) + pd.Timedelta(hours=PHX)
    h["pday"], h["hour"] = ts.dt.date.astype(str), ts.dt.hour
    h["eve"] = h["hour"].isin(list(EVENING))
    end = pd.Timestamp(now) if now is not None else pd.to_datetime(hourly["ts"], utc=True).max()
    if end.tzinfo is None:
        end = end.tz_localize("UTC")
    out = []
    for day, s in h.groupby("pday"):
        close = pd.Timestamp(day, tz="UTC") + pd.Timedelta(days=1, hours=-PHX)
        if close > end:
            continue
        if s.loc[s["eve"], "hour"].nunique() < KIT_MIN_EVE_HOURS or \
                s.loc[~s["eve"], "hour"].nunique() < KIT_MIN_REST_HOURS:
            continue                       # a day the Mac slept through most of: not a day's test
        hm = s.groupby(["item", "hour"])["min"].mean().reset_index()   # each hour weighs the same
        ev = hm["hour"].isin(list(EVENING))
        eve = hm[ev].groupby("item")["min"].mean()
        rest = hm[~ev].groupby("item")["min"].mean()
        alld = hm.groupby("item")["min"].mean()
        both = [i for i in eve.index if i in rest.index]
        if len(both) < KIT_MIN_GOODS:
            continue
        q = {i: kit[i] for i in both}
        ke, kr, ka = (sum(q[i] * float(x[i]) for i in both) for x in (eve, rest, alld))
        out.append({"day": day, "right": kr < ke, "saved": ka - kr, "evening": ke, "outside": kr, "goods": len(both),
                    "fresh": day > KIT_STUDY_LAST})
    return out


# ------------------------------------------------------------------------------------------ aggregating
def _blocks(days: list[str], vals: dict[str, list[float]], rng: np.random.Generator) -> tuple[float, float] | None:
    """90% range of the mean of vals over a moving-block bootstrap of the days (None under MIN_RANGE_DAYS days)."""
    days = sorted(d for d in days if vals.get(d))
    n = len(days)
    if n < MIN_RANGE_DAYS:
        return None
    b = min(BLOCK_DAYS, n)
    starts = n - b + 1
    k = math.ceil(n / b)
    pick = np.array([rng.integers(0, starts, size=k) for _ in range(BOOT)])   # the draws of one block at a time
    s_day = np.array([float(np.sum(vals[d])) for d in days])
    n_day = np.array([float(len(vals[d])) for d in days])
    cs, cn = np.concatenate([[0.0], np.cumsum(s_day)]), np.concatenate([[0.0], np.cumsum(n_day)])
    s_blk, n_blk = cs[b:b + starts] - cs[:starts], cn[b:b + starts] - cn[:starts]   # each block's sum and count
    stats = s_blk[pick].sum(axis=1) / n_blk[pick].sum(axis=1)
    lo, hi = np.percentile(stats, [5, 95])
    return float(lo), float(hi)


def _horizon(t: str) -> int:
    return 1 if t == KIT else (NAIVE_DAYS if t == HS.SELL_WEEKLY else FWD_DAYS)


def _recent(sc: list[dict], horizon: int, on: date) -> list[dict]:
    """The scored calls whose scoring window ended in the RECENT_DAYS days before `on` (closed by then)."""
    lo, hi = (on - timedelta(days=RECENT_DAYS)).isoformat(), on.isoformat()
    return [c for c in sc if lo <= _day(c["day"], horizon - 1) < hi]


def block_range(rec: list[dict], horizon: int, on: date) -> tuple[float, float] | None:
    """The flag's day-clustered 90% range of the hit rate: the window's RECENT_DAYS days cut into BLOCK_DAYS-day
    blocks counted back from `on` (by the day each call's scoring window ended; a block with no call is left out),
    each block's share of right calls, and a t interval over the block shares (batch means; None under
    FLAG_MIN_BLOCKS blocks). Not `_blocks`: on a window of two or three weeks its moving blocks overlap so much that
    its range is far too narrow (a coin's upper end fell under one half in 16-28% of windows, not 5%; Dec 15)."""
    from .research_stats import t_ppf
    blk: dict[int, list[int]] = {}
    for c in rec:
        j = ((on - date.fromisoformat(_day(c["day"], horizon - 1))).days - 1) // BLOCK_DAYS   # 0, 1, 2
        b = blk.setdefault(j, [0, 0])
        b[0] += bool(c["right"])
        b[1] += 1
    shares = np.array([r / n for r, n in blk.values() if n])
    if len(shares) < FLAG_MIN_BLOCKS:
        return None
    m, se = float(shares.mean()), float(shares.std(ddof=1)) / math.sqrt(len(shares))
    half = t_ppf(0.95, len(shares) - 1) * se
    return m - half, m + half


def flag_reading(sc: list[dict], t: str, on: date) -> dict:
    """The flag's reading on day `on`: the recent calls' count, right, days and their day-clustered 90% hit range
    (`block_range`; None when they are under MIN_CALLS calls, or MIN_KIT_DAYS kit days)."""
    rec = _recent(sc, _horizon(t), on)
    days = {c["day"] for c in rec}
    need = MIN_KIT_DAYS if t == KIT else MIN_CALLS
    ok = len(rec) >= need and (t != KIT or len(days) >= MIN_KIT_DAYS)
    return {"n": len(rec), "right": sum(bool(c["right"]) for c in rec), "days": len(days),
            "range": block_range(rec, _horizon(t), on) if ok else None}


def flag_step(state: bool, rng: tuple[float, float] | None) -> bool:
    """One day of the flag: on when the range lies below FLAG_ON, off when it lies above FLAG_OFF, else as it was.
    With too few recent calls to read a range (None) it is off: nothing lately to call unreliable."""
    if rng is None:
        return False
    if not state and rng[1] < FLAG_ON:
        return True
    if state and rng[0] > FLAG_OFF:
        return False
    return state


def flag_history(sc: list[dict], t: str, as_of: date) -> list[tuple[str, bool]]:
    """The flag on every day from the first day a scored call of type t closed to as_of, replayed with hysteresis
    (module docstring): [(day, flagged)]."""
    if not sc:
        return []
    first = date.fromisoformat(min(_day(c["day"], _horizon(t)) for c in sc))
    out, state = [], False
    for k in range((as_of - first).days + 1):
        on = first + timedelta(days=k)
        state = flag_step(state, flag_reading(sc, t, on)["range"])
        out.append((on.isoformat(), state))
    return out


def summarize(calls: list[dict], kit: list[dict], as_of: date) -> dict:
    """Per call type: n (scored calls), right, days, by group {group: (right, n)}, saved (mean copper a unit, or a
    kit), saved_n, range (90%, of the mean saved), hit_range, recent_n, recent_right, recent_days, recent_range (the
    flag's reading today), unreliable (the flag with its hysteresis), flips (days the flag changed)."""
    rng = np.random.default_rng(SEED)
    out: dict[str, dict] = {}
    for t in TYPES:
        rows = kit if t == KIT else [c for c in calls if c["call"] == t]
        sc = [c for c in rows if c.get("right") is not None]
        sv = [c for c in rows if c.get("saved") is not None]
        by: dict[str, list[int]] = {}
        for c in sc:
            g = by.setdefault(c.get("group") or "", [0, 0])
            g[0] += bool(c["right"])
            g[1] += 1
        saved_by_day: dict[str, list[float]] = {}
        for c in sv:
            saved_by_day.setdefault(c["day"], []).append(c["saved"])
        hit_by_day: dict[str, list[float]] = {}
        for c in sc:
            hit_by_day.setdefault(c["day"], []).append(float(bool(c["right"])))
        now = flag_reading(sc, t, as_of)
        hist = flag_history(sc, t, as_of)
        out[t] = {"n": len(sc), "right": sum(bool(c["right"]) for c in sc), "days": len({c["day"] for c in sc}),
                  "by_group": {k: tuple(v) for k, v in by.items() if k},
                  "first": min((c["day"] for c in sc), default=None), "last": max((c["day"] for c in sc), default=None),
                  "made": len(rows), "saved": float(np.mean([c["saved"] for c in sv])) if sv else None,
                  "saved_n": len(sv), "range": _blocks(list(saved_by_day), saved_by_day, rng),
                  "hit_range": _blocks(list(hit_by_day), hit_by_day, rng),
                  "recent_n": now["n"], "recent_right": now["right"], "recent_days": now["days"],
                  "recent_range": now["range"], "unreliable": bool(hist and hist[-1][1]),
                  "flips": sum(1 for a, b in zip(hist, hist[1:]) if a[1] != b[1])}
        if t == KIT:
            out[t]["fresh_n"] = sum(1 for c in sc if c.get("fresh"))
            out[t]["fresh_right"] = sum(bool(c["right"]) for c in sc if c.get("fresh"))
    return out


# ------------------------------------------------------------------------------------------ the coach's inputs
def raid_ids(meta: Mapping[int, dict], config_dir: Path) -> set[int]:
    """The goods that answer to raid openings (hold_sell.RAID_TAGS on the universe), as coach.sell_or_hold reads them."""
    from .universe import Universe
    try:
        uni = Universe.load(Path(config_dir) / "universe.yaml")
        uni.resolve(meta)
        found, _ = HS.name_ids(meta)
        return {i for _, _, i in found if HS.RAID_TAGS & uni.tags_for(i, meta)}
    except (OSError, KeyError, ValueError, TypeError, yaml.YAMLError):
        return set()


def build(store, config_dir: Path, primary: int, as_of: date, events: Iterable[Any] = (),
          kit_lines: Iterable[dict] = (), px=None) -> dict:
    """The record on as_of: {"calls", "kit", "summary", "unreliable" (call types), "as_of"}. kit_lines: the coach's
    raid kit lines ({name, qty}); px: coach.Prices (resolves a kit good's id on the primary house)."""
    meta = store.load_items_meta()
    houses = [primary] + [h for h in HS.HOUSES if h != primary]
    daily = {h: store.load_daily(h, months=3) for h in houses}
    calls = replay(daily, meta, as_of, primary, events, raid_ids(meta, config_dir))
    kit: dict[int, int] = {}
    for ln in kit_lines or []:
        i = px.item(primary, ln["name"]) if px is not None else None
        if i is not None and ln.get("qty"):
            kit[int(i)] = kit.get(int(i), 0) + int(ln["qty"])
    kd: list[dict] = []
    if kit:
        end = datetime(as_of.year, as_of.month, as_of.day, tzinfo=timezone.utc)
        try:
            hr = store.load_hourly(primary, days=HOURLY_DAYS, items=list(kit), end=end, columns=["min"])
        except (OSError, KeyError, ValueError):
            hr = pd.DataFrame()
        if not hr.empty:
            hr = hr[pd.to_datetime(hr["ts"], utc=True) < pd.Timestamp(end)]
        kd = kit_days(hr, kit, end)
    summ = summarize(calls, kd, as_of)
    return {"as_of": as_of, "house": primary, "calls": calls, "kit": kd, "summary": summ,
            "unreliable": [t for t in TYPES if summ[t]["unreliable"]]}


# ------------------------------------------------------------------------------------------ words
def _short(day: str | None) -> str:
    if not day:
        return "unknown"
    d = date.fromisoformat(day)
    return f"{d:%b} {d.day}"


def _rng(r: tuple[float, float] | None) -> str:
    if not r:
        return ""
    lo, hi = r
    sign = lambda c: ("-" if c < 0 else "") + HS.money(abs(c))  # noqa: E731
    return f", 90% range {sign(lo)} to {sign(hi)}"


def _saved(x: float) -> str:
    return f"{'saved' if x >= 0 else 'cost'} about {HS.money(abs(x))}"


def lines(rec: dict | None) -> list[str]:
    """The "How these calls have done" block: a heading and at most four lines, big calls only."""
    if not rec:
        return []
    s = rec["summary"]
    days = [c["day"] for c in rec["calls"] if c.get("right") is not None]
    span = f"calls of {_short(min(days))} to {_short(max(days))}" if days else "no call old enough yet"
    if days and min(days) <= RULE_TUNED_LAST:        # the rule was written on these days: not a fresh test
        span += f", in-sample to {_short(RULE_TUNED_LAST)}"
    out = [f"## How these calls have done (house {rec['house']}; sell or hold: {span}, each judged on the next "
           f"{FWD_DAYS} market days)"]
    none = []
    for t in (HS.SELL_DAILY, HS.HOLD, HS.SELL_WEEKLY):
        x = s[t]
        if not x["n"]:
            none.append(NAMES[t].split(" calls")[0].lower())
            continue
        grp = ", ".join(f"{GROUP_WORDS.get(g, g)} {a} of {b}" for g, (a, b) in
                        sorted(x["by_group"].items(), key=lambda kv: -kv[1][1])) if len(x["by_group"]) > 1 else \
            (GROUP_WORDS.get(next(iter(x["by_group"])), "") if x["by_group"] else "")
        on = f" on {grp}" if grp and len(x["by_group"]) == 1 else ""
        more = f" ({grp})" if len(x["by_group"]) > 1 else ""
        span_d = HOLD_DAYS if t == HS.HOLD else NAIVE_DAYS
        gold = (f"; {_saved(x['saved'])} a unit against selling on a random day of the next {span_d}"
                f"{_rng(x['range'])}" if x["saved"] is not None else
                f"; gold against a random day of the next {span_d}: once {span_d} days have closed")
        flag = " **Unreliable now.**" if x["unreliable"] else ""
        out.append(f"- {NAMES[t]}{on}: right {x['right']} of {x['n']} over {x['days']} "
                   f"day{'s' if x['days'] != 1 else ''}{more}{gold}.{flag}")
    if none:
        out.append(f"- No {' or '.join(none)} call is old enough to judge yet (a week; sell within the week: two).")
    k = s[KIT]
    if k["n"]:
        fresh = (f" Days after the study ({_short(KIT_STUDY_LAST)}): {k['fresh_right']} of {k['fresh_n']}."
                 if k["fresh_n"] else " All of them are days the study learned or tested the rule on.")
        eve = float(np.mean([c["evening"] - c["outside"] for c in rec["kit"] if c.get("right") is not None]))
        out.append(f"- {NAMES[KIT]}: the kit cost less outside the evening on {k['right']} of {k['n']} days "
                   f"(by about {HS.money(eve) if eve >= 0 else '-' + HS.money(-eve)} a kit), "
                   f"{_saved(k['saved'])} a kit against a random hour{_rng(k['range'])}."
                   f"{fresh}{' **Unreliable now.**' if k['unreliable'] else ''}")
    else:
        out.append(f"- {NAMES[KIT]}: no day with the kit priced in and out of the evening yet.")
    return out[:5]


def _hits(x: dict) -> str:
    r = x.get("recent_range")
    rng = f", 90% range {r[0]:.0%} to {r[1]:.0%}" if r else ""
    return f"right {x['recent_right']} of {x['recent_n']}{rng}"


def callout(rec: dict | None) -> str | None:
    """One callout naming every flagged call type (None when none is), and saying what that changes: a sell-or-hold
    call is no longer made; the kit rule was never made on the page, so only the advice to rely on it changes."""
    if not rec or not rec.get("unreliable"):
        return None
    s = rec["summary"]
    flagged = list(rec["unreliable"])
    calls = [t for t in flagged if t != KIT]
    out = []
    if calls:
        parts = "; ".join(f"{NAMES[t].lower()} {_hits(s[t])}" for t in calls)
        out.append(f"Unreliable over the last {RECENT_DAYS // 7} weeks (wrong more often than right, beyond the noise "
                   f"of a few market days): {parts}. The page no longer makes {'that call' if len(calls) == 1 else 'those calls'}: "
                   f"{'its' if len(calls) == 1 else 'their'} goods read \"not called\" until the range's lower end is back "
                   f"above {FLAG_OFF:.0%}. Sell as suits you.")
    if KIT in flagged:
        out.append(f"The buy-timing study's evening rule (buy the raid kit outside 6-10 pm Phoenix) has been wrong "
                   f"lately: {_hits(s[KIT])} days over the last {RECENT_DAYS // 7} weeks. The page never gave that "
                   f"advice, so nothing on it changes; do not time kit purchases by the evening.")
    return " ".join(out)


def demote(hs: dict, rec: dict | None) -> dict:
    """The sell-or-hold reading with the calls of an unreliable type replaced by UNRELIABLE (the original kept in
    `unreliable`), so neither the page nor Nixxle makes them."""
    bad = set((rec or {}).get("unreliable") or []) - {KIT}
    if not bad or not hs:
        return hs
    rows = [{**r, "call": UNRELIABLE, "unreliable": r["call"]} if r.get("call") in bad else r
            for r in hs.get("rows") or []]
    return {**hs, "rows": rows}


def sell_lines(hs: dict, rec: dict | None) -> list[str]:
    """hold_sell.lines without the demoted rows, and one line naming them."""
    rows = (hs or {}).get("rows") or []
    bad = [r for r in rows if r.get("call") == UNRELIABLE]
    if not bad:
        return HS.lines(hs or {})
    keep = [r for r in rows if r.get("call") != UNRELIABLE]
    out = HS.lines({**hs, "rows": keep}) if keep else []
    kinds = sorted({r["unreliable"] for r in bad}, key=HS.ORDER.index)
    out.append(f"- Not called (the {' and '.join(HS.WORDS[k].lower() for k in kinds)} call has been unreliable "
               f"lately, see the calls): {', '.join(r['good'] for r in bad)}.")
    return out


def falling(r: dict) -> list[dict]:
    """hold_sell.falling, or nothing while sell-each-day calls are unreliable (its callout says "sell each day")."""
    if HS.SELL_DAILY in ((r.get("call_record") or {}).get("unreliable") or []):
        return []
    return HS.falling(r.get("hold_sell") or {})
