"""Do the lifecycle drifts in config/priors.yaml match what the houses do? (research/AGENDA.md, test D1, Dec 5, 2026)

`lifecycle_drift_per_week` gives every tag a weekly trend that the forecast adds on top of today's level (and on top
of half the market's own trend). The numbers came from Classic history and from two weeks of Auctionator scans on one
house (research/history/patterns.md): `lowlevel_mat` +3% a week until week 12, `raid_consumable` -4% until week 8,
`cooldown_product` -3%, `pre_raid_bis` -5%, `scarce_material` -2% then +1%, `collectible` +1%. Nothing scored them on
the API's days until this file.

The reading, one row per (house, good, market day):

    y = [log p(d) - log p(d-1)]  -  the market index's move that day on that house (analytics.market_index)
        -  the prior's own expected change for that good that day (its tags' drift / 7 + its event effect's change)

p is the daily row's `min_med` (the median of the day's hourly lowest listings) on API days with 12 hours or more,
consecutive days only. y x 7 is a weekly residual: what the good did beyond the market and beyond what the priors
said it would do. Per tag, the mean of y over its goods and days, daily moves capped at +-30% so one reset or one
empty hour cannot carry a tag. Ranges by `research_stats.day_cluster_ci` (rule 7: goods and days resampled together,
and a t-interval on the per-day readings). Beside it, the same without the prior subtracted (the measured drift
against the market) and the prior's own number.

The bar (stated Dec 5, before any reading counted; the first look of Dec 5 is printed as such and is not a reading):
a tag's drift is **off** when, on 10 or more market days pooled with 20 or more goods, the two-way range of the weekly
residual excludes zero, the residual is 2% a week or more either way, and it has the same sign on at least 6 of the
7 houses. Then `find_tag_drift` (the
research update) proposes the measured weekly drift against the market for that tag's current phase, halved and inside
the forecast's bounds (-6% to +3%): the owner accepts or ignores it (rule 5). A tag that also has an event effect in
the window is reported, never proposed: its residual cannot tell a wrong drift from a wrong event prior.
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from .research_stats import day_cluster_ci, mean_stat

HOUSES = [114, 111, 113, 116, 117, 120, 124]
API_FROM = "2026-11-28"        # Nov 27 was the API's partial first day; before it, Auctionator scans (another source)
MIN_HOURS = 12
MIN_LISTED = 20
CAP = math.log(1.3)            # a day's move counted at most +-30%
MIN_DAYS, MIN_GOODS, MIN_HOUSES_SAME_SIGN = 10, 20, 6
DRIFT_MIN, DRIFT_MAX = -0.06, 0.03
MIN_EFFECT = 0.02             # a residual under 2% a week is not worth a change, however sure
EVENT_QUIET = 0.005            # a tag counts as event-driven in the window when its prior effect moved more than this


def _mid(day: str) -> datetime:
    """The middle of a market day (10:00 UTC + 12 h): where its median of hourly lows sits."""
    return datetime.fromisoformat(day).replace(tzinfo=timezone.utc) + timedelta(hours=22)


def market_moves(daily: pd.DataFrame, commodities: set[int] | None) -> dict[str, float]:
    """day -> the market index's log move from the day before (analytics.market_index: the turnover-weighted median
    move of the 150 busiest commodities, the same index the forecast's market drift is half of)."""
    from .analytics import market_index

    ix = market_index(daily[daily["day"].astype(str) >= API_FROM], min_obs=MIN_HOURS, eligible=commodities)
    if ix.empty:
        return {}
    ix = ix.assign(day=ix["day"].astype(str)).sort_values("day")
    out = {}
    for (a, va), (b, vb) in zip(ix[["day", "index"]].itertuples(index=False), ix[["day", "index"]].iloc[1:].itertuples(index=False)):
        if (datetime.fromisoformat(b) - datetime.fromisoformat(a)).days == 1 and va > 0 and vb > 0:
            out[b] = float(np.log(vb / va))
    return out


def daily_moves(daily: pd.DataFrame, house: int, commodities: set[int] | None = None) -> pd.DataFrame:
    """Day-to-day log moves of each liquid good on one house, with the market index's move that day taken out."""
    cols = ["house", "item", "day", "move", "rel"]
    d = daily.copy()
    d = d[(pd.to_numeric(d["min_med"], errors="coerce") > 0) & (d["day"].astype(str) >= API_FROM)]
    hc = pd.to_numeric(d["hours_covered"], errors="coerce").fillna(0)
    d = d[hc >= MIN_HOURS]
    if d.empty:
        return pd.DataFrame(columns=cols)
    market = market_moves(d, commodities)
    d = d[pd.to_numeric(d["qty_avg"], errors="coerce").fillna(0) >= MIN_LISTED]
    d = d.assign(day=d["day"].astype(str), lp=np.log(pd.to_numeric(d["min_med"])))
    piv = d.pivot_table(index="item", columns="day", values="lp")
    rows = []
    for b, m in sorted(market.items()):
        a = (datetime.fromisoformat(b) - timedelta(days=1)).date().isoformat()
        if a not in piv.columns or b not in piv.columns:
            continue
        mv = (piv[b] - piv[a]).dropna().clip(-CAP, CAP)
        if mv.empty:
            continue
        rows.append(pd.DataFrame({"house": house, "item": mv.index.astype(int), "day": b, "move": mv.values,
                                  "rel": mv.values - m}))
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame(columns=cols)


def prior_moves(items, tags_of, priors, events, launch: datetime, days) -> dict[tuple[int, str], tuple[float, float]]:
    """(item, day) -> (the prior's drift part, its event part) of the expected log move from the day before."""
    from .forecast import item_effect

    out = {}
    for i in items:
        tags = tags_of(int(i))
        for day in days:
            t1 = _mid(day)
            t0 = t1 - timedelta(days=1)
            weeks = max(0.0, (t1 - launch).total_seconds() / (7 * 86400))
            drift = priors.weekly_drift(tags, weeks) / 7.0
            ev = item_effect(tags, events, priors, t1)[0] - item_effect(tags, events, priors, t0)[0]
            out[(int(i), day)] = (drift, ev)
    return out


def measure(daily_by_house: dict[int, pd.DataFrame], tags_of, priors, events, launch: datetime,
            tags: list[str] | None = None, commodities: set[int] | None = None) -> dict:
    """Per tag of `lifecycle_drift_per_week`: the measured weekly drift against the market, the prior's, and the
    residual with its ranges, per house and per day. `tags_of(item) -> set[str]`."""
    moves = pd.concat([daily_moves(d, h, commodities) for h, d in daily_by_house.items() if d is not None and not d.empty],
                      ignore_index=True) if daily_by_house else pd.DataFrame()
    tags = tags or [t for t in priors.drift if t != "default"]
    out = {"days": sorted(moves["day"].unique().tolist()) if not moves.empty else [], "tags": {}}
    if moves.empty:
        return out
    pm = prior_moves(moves["item"].unique(), tags_of, priors, events, launch, out["days"])
    pr = np.array([pm[(int(i), d)] for i, d in zip(moves["item"], moves["day"])])
    moves = moves.assign(drift_prior=pr[:, 0], event_prior=pr[:, 1])
    moves["resid"] = moves["rel"] - moves["drift_prior"] - moves["event_prior"]
    tag_sets = {int(i): tags_of(int(i)) for i in moves["item"].unique()}
    for tag in tags:
        m = moves[moves["item"].map(lambda i, t=tag: t in tag_sets[int(i)])]
        goods = int(m["item"].nunique())
        if goods == 0:
            out["tags"][tag] = {"goods": 0}
            continue
        key = m["house"].astype(str) + ":" + m["item"].astype(str)
        with np.errstate(invalid="ignore", divide="ignore"):         # a two-way draw can weigh every row 0
            res = day_cluster_ci(key.to_numpy(), m["day"].to_numpy(), mean_stat(m["resid"].to_numpy() * 7))
        rel = float(m["rel"].mean() * 7)
        per_house = {int(h): round(float(g["resid"].mean() * 7), 4) for h, g in m.groupby("house")}
        sign = np.sign(res["estimate"])
        same = sum(1 for v in per_house.values() if np.sign(v) == sign and v != 0)
        event_driven = bool((m["event_prior"].abs() > EVENT_QUIET / 7).mean() > 0.25)
        two = res["two_way_range"]
        off = (len(out["days"]) >= MIN_DAYS and goods >= MIN_GOODS and two is not None and (two[0] > 0 or two[1] < 0)
               and same >= MIN_HOUSES_SAME_SIGN and abs(res["estimate"]) >= MIN_EFFECT)
        out["tags"][tag] = {
            "goods": goods, "rows": int(len(m)), "days": res["days"],
            "measured_week": round(rel, 4),
            "prior_week": round(float(m["drift_prior"].mean() * 7), 4),
            "event_week": round(float(m["event_prior"].mean() * 7), 4),
            "residual_week": round(res["estimate"], 4),
            "item_range": [round(x, 4) for x in res["item_range"]] if res["item_range"] else None,
            "two_way_range": [round(x, 4) for x in two] if two else None,
            "t_range": [round(x, 4) for x in res["t_range"]] if res["t_range"] else None,
            "per_day": {k: round(v * 1, 4) for k, v in res["per_day"].items()},
            "per_house": per_house, "houses_same_sign": same, "event_driven": event_driven,
            "verdict": ("off" if off else "too early" if len(out["days"]) < MIN_DAYS else "holds or unclear"),
        }
    return out


def proposal(tag: str, row: dict, priors, launch: datetime, now: datetime) -> dict | None:
    """The patch for a tag the bar calls off: half the measured drift against the market, inside the bounds, set on
    the phase the tag is in now (a dict prior's early or late value; a plain number otherwise)."""
    if row.get("verdict") != "off" or row.get("event_driven"):
        return None
    new = round(min(DRIFT_MAX, max(DRIFT_MIN, row["measured_week"] / 2)), 3)
    cur = priors.drift.get(tag)
    weeks = (now - launch).total_seconds() / (7 * 86400)
    if isinstance(cur, dict):
        phase = "early" if weeks < float(cur.get("switch_weeks_after_launch", 12)) else "late"
        path, old = f"lifecycle_drift_per_week.{tag}.{phase}", cur.get(phase)
    else:
        path, old = f"lifecycle_drift_per_week.{tag}", cur
    if old is not None and abs(float(old) - new) < 0.01:
        return None
    return {"op": "set", "file": "config/priors.yaml", "path": path, "value": new, "old": old}


def load_houses(store, houses=HOUSES) -> dict[int, pd.DataFrame]:
    out = {}
    for h in houses:
        try:
            out[h] = store.load_daily(h, months=3)
        except Exception:  # noqa: BLE001 (a house with no rows yet is simply left out)
            continue
    return out


def find_tag_drift(ctx: dict) -> list[dict]:
    """Research findings (rule 5): one per tag whose drift the bar calls off. A tag with an event effect in the window
    is put to the owner as information only (no patch): the event study, not this one, says which prior is wrong."""
    from .analytics import commodity_ids
    from .research import _finding

    store, priors, calendar, uni, meta = (ctx.get(k) for k in ("store", "priors", "calendar", "universe", "meta"))
    if store is None or priors is None or calendar is None or uni is None:
        return []
    launch = ctx.get("launch") or datetime(2026, 11, 4, 22, 0, tzinfo=timezone.utc)
    meta = meta or {}
    res = measure(load_houses(store), lambda i: uni.tags_for(i, meta), priors, calendar.events, launch,
                  commodities=commodity_ids(meta))
    out = []
    for tag, r in res["tags"].items():
        if r.get("verdict") != "off":
            continue
        lo, hi = r["two_way_range"]
        words = (f"Over {r['days']} market days on the seven houses, {r['goods']} goods tagged {tag} moved "
                 f"{r['measured_week']:+.1%} a week against the market index, where the priors expected "
                 f"{r['prior_week'] + r['event_week']:+.1%} (drift {r['prior_week']:+.1%}, events {r['event_week']:+.1%}): "
                 f"{r['residual_week']:+.1%} a week off (90% range over goods and days {lo:+.1%} to {hi:+.1%}; the same "
                 f"sign on {r['houses_same_sign']} of 7 houses).")
        patch = proposal(tag, r, priors, launch, ctx["now"])
        if r.get("event_driven") or patch is None:
            out.append(_finding("tag_drift", f"{tag}: prices ran {r['residual_week']:+.0%} a week off the priors",
                                words + " An event prior moved these goods in the window, so this names no single number "
                                "to change; the event study after the event does.", r, [], 0.4, "low"))
            continue
        out.append(_finding("tag_drift", f"{tag}: drift {patch['old']} a week is off; measured says {patch['value']:+.1%}",
                            words + f" Accepting sets {patch['path']} to {patch['value']:+.1%} (half the measured drift, "
                            "inside the forecast's -6% to +3%).", r, [patch], 0.6, "medium"))
    return out
