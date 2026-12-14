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
     HOLD         right when it rose more than the auction house cut: the week's end over p0 by more than AH_CUT.
     SELL WEEKLY  right when selling within the week beat holding two: the mean of f[0..6] over the median of
                  f[11..13].
   Gold a unit, against the naive alternative (selling on a random day of the next 14, the mean of f[0..13]), after
   the cut: SELL DAILY and SELL WEEKLY sell through the week (the mean of f[0..6]); HOLD holds the fortnight and
   sells at its end (the median of f[11..13]).
   A call is right/wrong once its 7 days are closed (SELL WEEKLY: 14), and has a gold figure once all 14 are.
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

The flag: a call type wrong more often than right over the last RECENT_DAYS days (calls whose scoring week ended in
them), with MIN_CALLS calls or more on MIN_CALL_DAYS days or more, is unreliable: the page names it in a callout and
stops making it (`demote`: its rows say "unreliable" instead of the call, so the page's lines and Nixxle's "sell your
..." callouts drop it) until its record recovers.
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
AH_CUT = 0.05             # the auction house's cut of a sale
RECENT_DAYS = 21          # "the last 3 weeks"
MIN_CALLS, MIN_CALL_DAYS = 12, 5
MIN_KIT_DAYS = 10         # the kit rule's flag needs this many days in the last 3 weeks
BLOCK_DAYS = 7
MIN_RANGE_DAYS = 5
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
        out["right"] = e7 / p0 - 1 > AH_CUT
    elif call == HS.SELL_WEEKLY and closed14 and m7 and e14:
        out["move"] = math.log(e14 / m7)
        out["right"] = m7 > e14
    value = e14 if call == HS.HOLD else m7
    if closed14 and naive and value:
        out["saved"] = (value - naive) * (1 - AH_CUT)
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
    stats = []
    for _ in range(BOOT):
        pick = rng.integers(0, starts, size=k)
        xs = [x for s in pick for d in days[s:s + b] for x in vals[d]]
        stats.append(float(np.mean(xs)))
    lo, hi = np.percentile(stats, [5, 95])
    return float(lo), float(hi)


def summarize(calls: list[dict], kit: list[dict], as_of: date) -> dict:
    """Per call type: n (scored calls), right, days, by group {group: (right, n)}, saved (mean copper a unit, or a
    kit), saved_n, range (90%, of the mean saved), hit_range, recent_n, recent_right, recent_days, unreliable."""
    rng = np.random.default_rng(SEED)
    cutoff = (as_of - timedelta(days=RECENT_DAYS)).isoformat()
    out: dict[str, dict] = {}
    for t in TYPES:
        rows = kit if t == KIT else [c for c in calls if c["call"] == t]
        horizon = 1 if t == KIT else (NAIVE_DAYS if t == HS.SELL_WEEKLY else FWD_DAYS)
        sc = [c for c in rows if c.get("right") is not None]
        sv = [c for c in rows if c.get("saved") is not None]
        rec = [c for c in sc if _day(c["day"], horizon - 1) >= cutoff]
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
        rdays = {c["day"] for c in rec}
        rright = sum(bool(c["right"]) for c in rec)
        need_n, need_d = (MIN_KIT_DAYS, MIN_KIT_DAYS) if t == KIT else (MIN_CALLS, MIN_CALL_DAYS)
        out[t] = {"n": len(sc), "right": sum(bool(c["right"]) for c in sc), "days": len({c["day"] for c in sc}),
                  "by_group": {k: tuple(v) for k, v in by.items() if k},
                  "first": min((c["day"] for c in sc), default=None), "last": max((c["day"] for c in sc), default=None),
                  "made": len(rows), "saved": float(np.mean([c["saved"] for c in sv])) if sv else None,
                  "saved_n": len(sv), "range": _blocks(list(saved_by_day), saved_by_day, rng),
                  "hit_range": _blocks(list(hit_by_day), hit_by_day, rng),
                  "recent_n": len(rec), "recent_right": rright, "recent_days": len(rdays),
                  "unreliable": len(rec) >= need_n and len(rdays) >= need_d and rright * 2 < len(rec)}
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
        gold = (f"; {_saved(x['saved'])} a unit against selling on a random day of the next {NAIVE_DAYS}"
                f"{_rng(x['range'])}" if x["saved"] is not None else
                f"; gold against a random day of the next {NAIVE_DAYS}: once {NAIVE_DAYS} days have closed")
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


def callout(rec: dict | None) -> str | None:
    """One callout naming every call type wrong more often than right over the last 3 weeks (None when none is)."""
    if not rec or not rec.get("unreliable"):
        return None
    s = rec["summary"]
    parts = [f"{NAMES[t].lower() if t != KIT else 'the kit rule (buy outside 6-10 pm)'} were wrong "
             f"{s[t]['recent_n'] - s[t]['recent_right']} of {s[t]['recent_n']} times"
             for t in rec["unreliable"]]
    text = "; ".join(parts).replace("the kit rule (buy outside 6-10 pm) were", "the kit rule was")
    return (f"Unreliable over the last {RECENT_DAYS // 7} weeks: {text}. The page does not make "
            f"{'that call' if len(parts) == 1 else 'those calls'} until the record recovers; sell or buy as suits you.")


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
