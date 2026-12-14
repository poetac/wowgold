"""Sell or hold what he gathers: the hold-or-sell study of Dec 14, 2026, kept live for the coach page.

The study (research/studies/2026-12-14-hold-or-sell.md, script hold_or_sell.py) asked, for the herbs, leathers and
fish a level 45-60 Undead priest with Herbalism, Skinning and Fishing brings home: sell each day, or hold? The answer
is a drift: a good that loses value while it sits in his bags is sold each day; one that gains clearly more than the
risk is held. `assess()` re-reads it from the daily rows on any as-of day, so the monthly coach run measures it again
instead of quoting a frozen write-up.

Per good (GOODS, resolved by name through the item meta, the lowest id where two share a name, as the prediction
cards do), on each of the seven Normal houses:
  * valid days: the prediction cards' rule (predictions.valid_house_days / coverage): the house seen HOURS_MIN hours
    or more that market day, the good listed in ITEM_OBS_MIN snapshots or more. The window is the house's last
    WINDOW_DAYS valid days up to the as-of day, none older than LOOKBACK_DAYS before it.
  * drift: the least-squares slope of log `min_med` (the median of the day's hourly lowest listings) on the day,
    times 7: a weekly log change. A house needs MIN_DAYS valid days of the good to count.
  * on the primary house (114) also: the price on its last valid day, the listings' growth (the same slope of log
    `qty_avg`), and a check: the window drift (median of the last CHECK_DAYS valid days against the first CHECK_DAYS).

The rule (the study's, written before its numbers were read; `rule()` is shared with the study script):
  SELL DAILY  the primary house's drift is -3% a week or worse and 5 or more of the 7 houses fell;
  HOLD        it is +3% a week or better and 5 or more houses rose (and, in the study only, the launch drift from
              the November Auctionator scans is not negative: those scans fall out of every later window, so the
              live rule has no launch term);
  no edge     otherwise, including mixed evidence and goods with under 4 houses measured: sell when convenient.
The exception (`call()`): the study's rule called HOLD on every raid herb, because its window straddled the Dec 9
raid unlock and their drift was the run-up into it (patterns.md, pattern 4: front-run, peaking at or near the
unlock), already in today's price and not a return he can earn by holding. The study added the exception after its
first reading and says so; here it is an explicit condition: a HOLD on a good that answers to raids (the universe
tags RAID_TAGS, passed in as `raid_ids`) becomes SELL WEEKLY, confidence low, when a raid opening from
config/calendar.yaml (RAID_EVENT_TYPES, a set date, not a window_days guess) starts inside the primary house's
window. Once the window no longer spans an opening, the rule's HOLD stands.
Confidence: high when the 7-house median and the window drift both agree in sign with the call, medium when one
does, low otherwise or with under LOW_DAYS valid days on the primary house.

Caveats the coach line carries in words: `min_med` is where he must list to sell first, not his sale price; a few
weeks of days with an event inside are a short record; gold at stake per unit is small, the call matters by volume.
"""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta
from typing import Any, Iterable, Mapping

import numpy as np
import pandas as pd

from .predictions import coverage
from .universe import norm

# What a level 45-60 Undead priest with Herbalism, Skinning and Fishing brings home (Feralas, Tanaris, the
# Hinterlands, Un'Goro, Felwood, Azshara, the Plaguelands, Burning Steppes, Winterspring, Silithus): the 45-60 herbs,
# the leathers, scales and hides of those zones, and the fish of their waters (the 50+ ones and those he has caught).
GOODS: dict[str, list[str]] = {
    "herb": ["Sungrass", "Blindweed", "Purple Lotus", "Arthas' Tears", "Ghost Mushroom", "Gromsblood",
             "Golden Sansam", "Dreamfoil", "Mountain Silversage", "Plaguebloom", "Icecap", "Black Lotus"],
    "leather": ["Thick Leather", "Thick Hide", "Rugged Leather", "Rugged Hide", "Devilsaur Leather",
                "Heavy Scorpid Scale", "Turtle Scale", "Worn Dragonscale", "Warbear Leather"],
    "fish": ["Raw Spotted Yellowtail", "Oily Blackmouth", "Firefin Snapper", "Raw Rockscale Cod",
             "Raw Greater Sagefish", "Raw Mithril Head Trout", "Stonescale Eel", "Raw Redgill",
             "Raw Nightfin Snapper", "Raw Sunscale Salmon", "Raw Whitescale Salmon"],
}
GATHERED_BY = {"herb": "Herbalism", "leather": "Skinning", "fish": "Fishing"}   # the profession behind each group


def goods_for(profs: Iterable[str] | None, goods: Mapping[str, list[str]] = GOODS) -> tuple[dict, list[str]]:
    """The groups he still gathers: those whose profession (GATHERED_BY) one of his characters has. None (no synced
    professions) keeps every group. Returns (goods, the groups left out)."""
    if profs is None:
        return dict(goods), []
    have = {str(p).lower() for p in profs}
    keep = {g: v for g, v in goods.items() if GATHERED_BY.get(g, "").lower() in have or g not in GATHERED_BY}
    return keep, [g for g in goods if g not in keep]


HOUSES = [114, 111, 113, 116, 117, 120, 124]   # the seven Normal houses, the primary first
HOURS_MIN, ITEM_OBS_MIN = 18, 12               # the prediction cards' valid day
WINDOW_DAYS = 14                               # the last valid days a drift is measured over
LOOKBACK_DAYS = 28                             # none older than this before the as-of day
MIN_DAYS = 7                                   # a house's slope needs this many valid days of the good
MIN_T = 2.0                                    # a call needs the primary house's slope this many standard errors from 0
                                               # (Dec 14 red team H2: six calls had |t| <= 1.4; daily rows are serially
                                               # correlated, so this is a floor, not a test)
LOW_DAYS = 8                                   # under this on the primary house: confidence low
CHECK_DAYS = 3                                 # each end of the window drift (the check)
CUT = 0.03                                     # +-3% a week
MIN_AGREE = 5                                  # houses that must fall (rise) with the primary house
MIN_HOUSES = 4                                 # fewer houses measured: too thin, no call
FALL_ALARM = 0.10                              # the coach's callout: falling this much a week ...
FALL_ALARM_HOUSES = 5                          # ... on this many houses
RAID_TAGS = {"raid_consumable", "farm_herb"}   # goods that answer to raid openings (the study's tags)
RAID_EVENT_TYPES = {"raid_unlock"}             # calendar types that open a raid tier

SELL_DAILY, SELL_WEEKLY, HOLD, NO_EDGE, THIN = "SELL DAILY", "SELL WEEKLY", "HOLD", "NO EDGE", "too thin"
ORDER = [SELL_DAILY, SELL_WEEKLY, HOLD]


# ------------------------------------------------------------------------------------------ the shared rule
def rule(drift: float, n_houses: int, n_down: int, launch: float | None = None) -> str:
    """The study's verdict: SELL DAILY / HOLD / NO EDGE (THIN when the drift is unknown or under MIN_HOUSES houses).
    drift: the primary house's weekly log change; n_down: houses (of n_houses) whose drift is negative; launch: the
    study's launch drift (None: no launch term)."""
    if drift is None or not math.isfinite(drift) or n_houses < MIN_HOUSES:
        return THIN
    up = n_houses - n_down
    if drift <= math.log(1 - CUT) and n_down >= MIN_AGREE:
        return SELL_DAILY
    if drift >= math.log(1 + CUT) and up >= MIN_AGREE and not (launch is not None and math.isfinite(launch)
                                                              and launch < 0):
        return HOLD
    return NO_EDGE


def confidence(verdict: str, checks: list[bool], n_days: int) -> str:
    """high when every check agrees in sign with the call, medium when all but one do, low otherwise or with under
    LOW_DAYS days; "-" for a call with no direction."""
    if verdict not in (SELL_DAILY, HOLD):
        return "-"
    if n_days < LOW_DAYS:
        return "low"
    miss = len(checks) - sum(bool(c) for c in checks)
    return {0: "high", 1: "medium"}.get(miss, "low")


def call(verdict: str, conf: str, raid_good: bool, openings: list) -> tuple[str, str]:
    """The study's exception: a HOLD on a good that answers to raids, measured over days that span a raid opening,
    is the run-up already in the price: SELL WEEKLY, confidence low. Anything else: the rule's verdict."""
    if verdict == HOLD and raid_good and openings:
        return SELL_WEEKLY, "low"
    return verdict, conf


def raid_openings(events: Iterable[Any], first: str, last: str) -> list[Any]:
    """Calendar events of RAID_EVENT_TYPES (or listing one in also_types) with a set date (no window_days) that start
    on a market day from `first` to `last` (a market day starts 10:00 UTC, so an opening is in the market day of its
    start less 10 hours)."""
    out = []
    for e in events or []:
        types = {getattr(e, "type", None)} | set(getattr(e, "also_types", None) or [])
        start = getattr(e, "start", None)
        if not (types & RAID_EVENT_TYPES) or getattr(e, "window_days", 0) or not isinstance(start, datetime):
            continue
        mday = (start - timedelta(hours=10)).date().isoformat()
        if first <= mday <= last:
            out.append(e)
    return out


# ------------------------------------------------------------------------------------------ measuring
def name_ids(meta: Mapping[int, dict], goods: Mapping[str, list[str]] = GOODS) -> tuple[list[tuple[str, str, int]],
                                                                                         list[str]]:
    """[(group, name, id)] for the goods in the meta (the lowest id where two share a name), and the names missing."""
    ids: dict[str, int] = {}
    for i, m in sorted((meta or {}).items()):
        if (m or {}).get("name") and not m.get("missing"):
            ids.setdefault(norm(m["name"]), int(i))
    found = [(grp, n, ids[norm(n)]) for grp, names in goods.items() for n in names if norm(n) in ids]
    missing = [n for names in goods.values() for n in names if norm(n) not in ids]
    return found, missing


def window(d: pd.DataFrame, as_of: date) -> pd.DataFrame:
    """One house's rows on its last WINDOW_DAYS valid days up to as_of (none older than LOOKBACK_DAYS), each good
    listed in ITEM_OBS_MIN snapshots or more and priced."""
    if d is None or d.empty:
        return pd.DataFrame(columns=["day", "item", "min_med", "qty_avg", "obs"])
    d = d.assign(day=d["day"].astype(str))
    lo = (as_of - timedelta(days=LOOKBACK_DAYS)).isoformat()
    d = d[(d["day"] <= as_of.isoformat()) & (d["day"] > lo)]
    if d.empty:
        return d
    cov = coverage(d)
    days = sorted(cov[cov >= HOURS_MIN].index)[-WINDOW_DAYS:]
    px = pd.to_numeric(d["min_med"], errors="coerce")
    return d[d["day"].isin(days) & (pd.to_numeric(d["obs"], errors="coerce") >= ITEM_OBS_MIN) & (px > 0)]


def slope(s: pd.DataFrame, col: str = "min_med") -> float:
    """Weekly log change: the least-squares slope of log `col` on the day (NaN under MIN_DAYS positive points)."""
    v = pd.to_numeric(s[col], errors="coerce")
    s = s[v > 0]
    if len(s) < MIN_DAYS:
        return float("nan")
    x = (pd.to_datetime(s["day"]) - pd.Timestamp("2026-01-01")).dt.days.to_numpy(float)
    y = np.log(pd.to_numeric(s[col], errors="coerce").to_numpy(float))
    return float(np.polyfit(x, y, 1)[0] * 7)


def slope_t(s: pd.DataFrame, col: str = "min_med") -> float:
    """The t-statistic of `slope` (NaN under MIN_DAYS positive points or a perfect fit's zero residual)."""
    v = pd.to_numeric(s[col], errors="coerce")
    s = s[v > 0]
    if len(s) < MIN_DAYS:
        return float("nan")
    x = (pd.to_datetime(s["day"]) - pd.Timestamp("2026-01-01")).dt.days.to_numpy(float)
    y = np.log(pd.to_numeric(s[col], errors="coerce").to_numpy(float))
    b, a = np.polyfit(x, y, 1)
    res = y - (a + b * x)
    sxx = float(((x - x.mean()) ** 2).sum())
    if sxx <= 0:
        return float("nan")
    se = math.sqrt(float((res ** 2).sum()) / (len(x) - 2) / sxx)
    return float(b / se) if se > 0 else float("inf") * np.sign(b)


def assess(daily: Mapping[int, pd.DataFrame], meta: Mapping[int, dict], as_of: date, primary: int = HOUSES[0],
           events: Iterable[Any] = (), raid_ids: Iterable[int] = (),
           goods: Mapping[str, list[str]] = GOODS) -> dict:
    """The sell-or-hold reading on as_of. daily: {house: Store.load_daily rows}; raid_ids: the goods that answer to
    raid openings (RAID_TAGS); events: calendar events (calendar.Event or alike). Returns {"rows": [...], "first",
    "last", "n_days", "houses", "openings", "missing"}; each row has the numbers and the call (module docstring)."""
    found, missing = name_ids(meta, goods)
    raid_ids = set(raid_ids)
    wins = {h: window(d, as_of) for h, d in daily.items()}
    P = wins.get(primary, pd.DataFrame())
    pdays = sorted(P["day"].unique()) if not P.empty else []
    first, last = (pdays[0], pdays[-1]) if pdays else (None, None)
    openings = raid_openings(events, first, last) if pdays else []
    by_house = {h: dict(tuple(w.groupby("item"))) if not w.empty else {} for h, w in wins.items()}
    rows = []
    for grp, name, i in found:
        s = by_house.get(primary, {}).get(i)
        s = s.sort_values("day") if s is not None else None
        r: dict[str, Any] = {"group": grp, "good": name, "item": i, "price": None, "price_day": None,
                             "n_days": 0 if s is None else len(s), "drift": float("nan"), "check": float("nan"),
                             "supply": float("nan"), "t": float("nan")}
        if s is not None and len(s):
            r["price"], r["price_day"] = float(s["min_med"].iloc[-1]), str(s["day"].iloc[-1])
            r["drift"], r["supply"], r["t"] = slope(s), slope(s, "qty_avg"), slope_t(s)
            if len(s) >= 2 * CHECK_DAYS:
                a, b = s["min_med"].head(CHECK_DAYS).median(), s["min_med"].tail(CHECK_DAYS).median()
                r["check"] = float(np.log(b / a)) if a > 0 and b > 0 else float("nan")
        drifts = {}
        for h, items in by_house.items():
            hs = items.get(i)
            v = slope(hs) if hs is not None else float("nan")
            if math.isfinite(v):
                drifts[h] = v
        r["houses"] = len(drifts)
        r["h_down"] = sum(v < 0 for v in drifts.values())
        r["h_fall10"] = sum(v <= math.log(1 - FALL_ALARM) for v in drifts.values())
        r["h_med"] = float(np.median(list(drifts.values()))) if drifts else float("nan")
        r["verdict"] = rule(r["drift"], r["houses"], r["h_down"])
        if r["verdict"] in (SELL_DAILY, HOLD) and not abs(r["t"]) >= MIN_T:
            r["verdict"] = NO_EDGE         # the slope is inside its own noise on the primary house
        sign = {SELL_DAILY: -1, HOLD: 1}.get(r["verdict"], 0)
        checks = [math.isfinite(r["h_med"]) and np.sign(r["h_med"]) == sign,
                  math.isfinite(r["check"]) and np.sign(r["check"]) == sign]
        r["conf"] = confidence(r["verdict"], checks, r["n_days"])
        r["raid_good"] = i in raid_ids
        r["call"], r["call_conf"] = call(r["verdict"], r["conf"], r["raid_good"], openings)
        rows.append(r)
    return {"rows": rows, "dropped": [], "first": first, "last": last, "n_days": len(pdays), "house": primary,
            "houses": sorted(h for h, w in wins.items() if not w.empty), "openings": openings, "missing": missing}


# ------------------------------------------------------------------------------------------ words
MAX_LINES = 10
PENNIES = 25                                   # under 25c a unit a week at stake: not worth timing (was 1s until the
                                               # Dec 14 red team, H1: it hid Thick Leather, the leather he sells most)
WORDS = {SELL_DAILY: "Sell each day you log in", SELL_WEEKLY: "Sell within the week", HOLD: "Hold"}


def money(c: float | None) -> str:
    if c is None or not math.isfinite(c):
        return "unknown"
    c = int(round(c))
    gg, s, cc = c // 10000, (c // 100) % 100, c % 100
    if gg:
        return f"{gg}g{s:02d}"
    if s:
        return f"{s}s{cc:02d}" if s < 10 else f"{s}s"
    return f"{cc}c"


def wk(x: float) -> str:
    return "unknown" if x is None or not math.isfinite(x) else f"{math.expm1(x) * 100:+.0f}%"


def _short(day: str | None) -> str:
    if not day:
        return "unknown"
    d = date.fromisoformat(day)
    return f"{d:%b} {d.day}"


def stake(r: dict) -> float:
    """Copper a unit gains or loses in a week at the measured drift (0 when unknown)."""
    p, x = r.get("price"), r.get("drift")
    return p * math.expm1(x) if p and x is not None and math.isfinite(x) else 0.0


def _ranked(rows: list[dict], c: str) -> list[dict]:
    """A call's goods, the most gold a unit a week at stake first."""
    return sorted((r for r in rows if r["call"] == c), key=lambda r: -abs(stake(r)))


def lines(a: dict) -> list[str]:
    """The coach's "Sell or hold" lines: one per good with a call other than no edge, grouped by call, at most
    MAX_LINES goods in all (the rest of a call named on one line; the most gold a unit a week at stake first), the
    exception's reason once, then one line for the goods with no edge."""
    rows = a.get("rows") or []
    if not a.get("n_days"):
        return ["- No valid market days to measure: unknown."]
    if not rows:
        return ["- None of the goods he gathers is in the item table: unknown."]
    # big calls only: a good with under PENNIES a unit a week at stake is named once at the end, whatever its call
    small = [r for r in rows if r["call"] in ORDER and abs(stake(r)) < PENNIES]
    rows = [r for r in rows if r not in small]
    calls = [c for c in ORDER if any(r["call"] == c for r in rows)]
    per = MAX_LINES // len(calls) if calls else 0
    out = []
    for c in calls:
        sel = _ranked(rows, c)
        for r in sel[:per]:
            n_dir = r["h_down"] if c == SELL_DAILY else r["houses"] - r["h_down"]
            verb = "falling" if c == SELL_DAILY else "rising"
            st = stake(r)
            at = "" if c == SELL_WEEKLY else f" ({'loses' if st < 0 else 'gains'} about {money(abs(st))} a unit)"
            out.append(f"- **{WORDS[c]}**: {r['good']} {money(r['price'])}, {wk(r['drift'])} a week here{at}, "
                       f"{verb} on {n_dir} of {r['houses']} houses, listings {wk(r['supply'])} a week.")
        if len(sel) > per:
            out.append(f"- {WORDS[c]} too: {', '.join(r['good'] for r in sel[per:])}.")
        if c == SELL_WEEKLY:
            names = " and ".join(_ev_name(e) for e in a.get("openings") or [])
            out.append(f"  (The rule alone says hold: these rose on most houses. But the days measured span {names}, "
                       "so the rise is the run-up, already in the price, not a gain you earn by holding. "
                       "Low confidence; it is re-read once the window has passed the opening.)")
    if small:
        out.append(f"- Pennies either way (under {money(PENNIES)} a unit a week): {', '.join(r['good'] for r in small)}.")
    for g in a.get("dropped") or []:
        out.append(f"- Not read: {g}s (no character has {GATHERED_BY.get(g, g)} any more).")
    rest = [r for r in rows if r["call"] not in ORDER]
    if rest:
        out.append(f"- No edge on {len(rest)} more goods (mixed or flat): sell them when it suits you.")
    return out


def _ev_name(e: Any) -> str:
    return getattr(e, "short", "") or getattr(e, "name", "") or "a raid opening"


def heading(a: dict) -> str:
    return (f"## Sell or hold (house {a.get('house')}, {a.get('n_days', 0)} valid days, "
            f"{_short(a.get('first'))} to {_short(a.get('last'))})")


def falling(a: dict) -> list[dict]:
    """Goods falling FALL_ALARM or more a week on FALL_ALARM_HOUSES or more houses, with PENNIES or more a unit a week
    at stake, the most gold a unit lost first."""
    sel = [r for r in a.get("rows") or [] if r["h_fall10"] >= FALL_ALARM_HOUSES and abs(stake(r)) >= PENNIES]
    return sorted(sel, key=stake)
