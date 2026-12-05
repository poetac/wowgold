"""The other houses' price beside every item (research/AGENDA.md H7, Supported on Dec 5, 2026).

What H7 found on five full market days of the seven houses (`research/studies/reagents_and_products.py`, test X1):
a price out of line with the same item on the other houses comes back. 31% of the gap closed by the evening of the
same market day (90% range 29% to 33%) and 39% a day later (36% to 41%, four pairs of days); fitted on six houses,
the gap ranked the moves on the seventh on all seven houses (house 114: 0.29). It is not tradeable on its own:
buying what was 20% or more under the other houses and selling a day later won 50% of the time after the cut,
median -0.3% (-1.7% to +1.0%).

What this module does, the same way the study measures it: for every item liquid on this house (10 listings and
50 units at least), the median of its hourly market value over the last `hours` hours here and on each other
house where it is liquid; with three other houses at least, the gap is the log of this house's median over the
median of theirs, less this house's own level (the median gap over every item compared), so "cheap" means cheap
for this house right now, not a house that is dearer across the board.

It only shows a number (AGENDA rule 6): the market and item pages print it, and a sell line says it when the gap
is 20% or more either way. Waiting a day when the house is cheap, or selling now when it is dear, changes what the
plan advises: that is the owner's switch, `selling.cross_house` (off until he accepts the research finding).
"""
from __future__ import annotations

import math
from datetime import datetime

import numpy as np
import pandas as pd

LIQ_N, LIQ_QTY = 10, 50          # the study's "liquid": listings and units in the window's median hour
MIN_OTHERS = 3                   # other houses priced (the study: 4 houses with this one)
WINDOW_HOURS = 6                 # the study's state window (a market day's first 6 hours)
NOTE_GAP = 0.20                  # the gap a sell line mentions: the study's "20% line", 0.20 in logs (18% under, 22% over)
# H7's readings, Dec 5, 2026 (five same-day market days, four pairs a day later): the share of a gap that closed
CLOSED_SAME_DAY, CLOSED_NEXT_DAY = 0.31, 0.39

COLUMNS = ("peer_mkt", "peer_houses", "peer_gap")


def _window_medians(hourly: pd.DataFrame, end: pd.Timestamp, hours: int) -> pd.DataFrame:
    """Per item: the median hourly market value, listings and units over the `hours` hours up to `end`."""
    if hourly is None or hourly.empty or "mkt" not in hourly.columns:
        return pd.DataFrame(columns=["mkt", "n", "qty"])
    w = hourly[(hourly["ts"] > end - pd.Timedelta(hours=hours)) & (hourly["ts"] <= end)]
    w = w[pd.to_numeric(w["mkt"], errors="coerce") > 0]
    if w.empty:
        return pd.DataFrame(columns=["mkt", "n", "qty"])
    cols = [c for c in ("mkt", "n", "qty") if c in w.columns]
    return w.groupby("item")[cols].median()


def _liquid(m: pd.DataFrame) -> pd.DataFrame:
    if m.empty:
        return m
    ok = pd.Series(True, index=m.index)
    if "n" in m.columns:
        ok &= m["n"].fillna(0) >= LIQ_N
    if "qty" in m.columns:
        ok &= m["qty"].fillna(0) >= LIQ_QTY
    return m[ok]


def peer_view(own: pd.DataFrame, others: dict, now: datetime | pd.Timestamp | None = None,
              hours: int = WINDOW_HOURS) -> pd.DataFrame:
    """One row per item liquid here and on `MIN_OTHERS` other houses: `peer_mkt` (copper: the median of the other houses'
    prices, as they stand), `peer_houses` (how many), `peer_gap` (log of this house's price over theirs, this
    house's level taken out; under zero: cheap here). `own` and each of `others` ({house: hourly rows}) need ts,
    item, mkt, and n and qty for the liquidity test (rows without them count as liquid)."""
    empty = pd.DataFrame(columns=list(COLUMNS))
    if own is None or own.empty or not others:
        return empty
    end = pd.Timestamp(now) if now is not None else own["ts"].max()
    end = end.tz_localize("UTC") if end.tzinfo is None else end
    mine = _liquid(_window_medians(own, end, hours))
    if mine.empty:
        return empty
    theirs = {}
    for h, rows in others.items():
        m = _liquid(_window_medians(rows, end, hours))
        if not m.empty:
            theirs[h] = np.log(m["mkt"].astype(float))
    if len(theirs) < MIN_OTHERS:
        return empty
    wide = pd.DataFrame(theirs).reindex(mine.index)
    count = wide.notna().sum(axis=1)
    keep = count >= MIN_OTHERS
    if not keep.any():
        return empty
    ref = wide[keep].median(axis=1)
    raw = np.log(mine.loc[keep, "mkt"].astype(float)) - ref
    level = float(raw.median())                      # this house's own level against the others
    out = pd.DataFrame({"peer_mkt": np.exp(ref).round(), "peer_houses": count[keep].astype(int),
                        "peer_gap": (raw - level).round(4)})
    out.index.name = "item"
    return out


def attach(view: pd.DataFrame, peers: pd.DataFrame) -> pd.DataFrame:
    """The market view with the peer columns joined (NaN where an item has no comparison)."""
    if view is None or view.empty:
        return view
    v = view.drop(columns=[c for c in COLUMNS if c in view.columns])
    if peers is None or peers.empty:
        return v
    return v.join(peers[list(COLUMNS)], how="left")


def gap_words(gap, houses=None, min_gap: float = NOTE_GAP) -> str | None:
    """The sentence a sell line carries when its good is `min_gap` or more out of line with the other houses."""
    try:
        g = float(gap)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(g) or abs(g) < min_gap:
        return None
    pct = round(abs(math.expm1(g)) * 100)
    n = f" {int(houses)}" if houses is not None and not pd.isna(houses) else ""
    where = f"{pct}% {'under' if g < 0 else 'over'} the other{n} houses"
    way = "rose back" if g < 0 else "fell back"
    return (f"Here it is {where}: such gaps {way} about {round(CLOSED_SAME_DAY * 100)}% by evening and "
            f"{round(CLOSED_NEXT_DAY * 100)}% a day later.")


def sell_call(gap, enabled: bool, saving: bool, min_gap: float = NOTE_GAP) -> str | None:
    """What the owner's switch `selling.cross_house` does with a gap: "wait" (cheap here: hold a day, not while
    saving for riding, where a day's few percent are not worth the wait), "sell" (dear here: a low spot in its own
    week is no reason to wait), else None."""
    if not enabled:
        return None
    try:
        g = float(gap)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(g):
        return None
    if g <= -min_gap and not saving:
        return "wait"
    if g >= min_gap:
        return "sell"
    return None
