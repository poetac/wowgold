"""Event-driven price forecasts.

Model (log prices):  observed(t) = baseline(t) + effect(t) + noise
  baseline(t) = baseline(now) + drift * (t - now)
  effect(t)   = sum over upcoming/recent events of the strongest matching tag profile (priors.yaml)
  baseline(now) is backed out of the current level: log(level_now) - effect(now)

Every forecast is logged (learn/forecasts/YYYY-MM.jsonl) and scored when its date passes (learn/scores/YYYY-MM.jsonl),
so the priors can be revised by research updates with evidence instead of opinion.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from . import calibrate as _cal
from .calendar import Calendar, Event
from .config import load_yaml

DAY = 86400.0
DEFAULT_HORIZONS = (1, 3, 7, 14, 30)


@dataclass
class Profile:
    runup: float
    lead_days: float
    peak_days: float
    persist: float
    decay_days: float
    sd: float
    confidence: float


class Priors:
    def __init__(self, raw: dict):
        self.raw = raw or {}
        self.types = self.raw.get("event_types", {}) or {}
        self.drift = self.raw.get("lifecycle_drift_per_week", {}) or {}

    @classmethod
    def load(cls, path: Path) -> "Priors":
        return cls(load_yaml(path, {}))

    def tag_profiles(self, event_type: str) -> dict[str, Profile]:
        spec = self.types.get(event_type) or {}
        scale = float(spec.get("scale", 1.0))
        tags = dict(spec.get("tags") or {})
        parent = spec.get("inherit")
        if parent:
            ptags = (self.types.get(parent) or {}).get("tags") or {}
            for k, v in ptags.items():
                tags.setdefault(k, v)
        out = {}
        for tag, p in tags.items():
            out[tag] = Profile(
                runup=float(p.get("runup", 0)) * scale,
                lead_days=float(p.get("lead_days", 7)),
                peak_days=float(p.get("peak_days", 0)),
                persist=float(p.get("persist", 0.5)),
                decay_days=float(p.get("decay_days", 14)),
                sd=float(p.get("sd", 0.2)),
                confidence=float(p.get("confidence", 0.3)),
            )
        return out

    def weekly_drift(self, tags: set[str], weeks_since_launch: float) -> float:
        total = 0.0
        for tag in tags:
            d = self.drift.get(tag)
            if d is None:
                continue
            if isinstance(d, dict):
                total += float(d.get("early", 0) if weeks_since_launch < float(d.get("switch_weeks_after_launch", 12)) else d.get("late", 0))
            else:
                total += float(d)
        return max(-0.06, min(0.03, total))


def profile_effect(p: Profile, x_days: float) -> float:
    """Effect (log) at x days relative to the event start."""
    start_ramp = p.peak_days - p.lead_days
    if x_days < start_ramp:
        return 0.0
    if x_days <= p.peak_days:
        if p.lead_days <= 0:
            return p.runup
        frac = (x_days - start_ramp) / p.lead_days
        return p.runup * frac ** 1.5
    if p.decay_days <= 0 or x_days >= p.peak_days + p.decay_days:
        return p.runup * p.persist
    frac = (x_days - p.peak_days) / p.decay_days
    return p.runup * (p.persist + (1 - p.persist) * (1 - frac))


def event_types_of(e: Event) -> list[str]:
    return [e.type] + list(e.also_types or [])


def item_effect(tags: set[str], events: list[Event], priors: Priors, t: datetime, conf_out: list | None = None) -> tuple[float, float, list[str]]:
    """Strongest matching tag per event, summed over events. Returns (effect, effect_sd, drivers).
    conf_out (optional) receives the prior confidence of each driver."""
    total, var, drivers = 0.0, 0.0, []
    for e in events:
        for et in event_types_of(e):
            profiles = priors.tag_profiles(et)
            best, best_tag, best_p = 0.0, None, None
            for tag in tags & set(profiles):
                p = profiles[tag]
                emph = float((e.emphasis or {}).get(tag, 1.0))
                val = profile_effect(p, (t - e.start).total_seconds() / DAY) * emph
                if abs(val) > abs(best):
                    best, best_tag, best_p = val, tag, p
            if best_tag is not None and abs(best) > 1e-4:
                total += best
                rel = abs(best / best_p.runup) if best_p.runup else 1.0
                var += (best_p.sd * rel) ** 2
                drivers.append(f"{e.id}:{best_tag}")
                if conf_out is not None:
                    conf_out.append(best_p.confidence)
    return total, math.sqrt(var), drivers


# The bands were measured too narrow: on real price history the 10%-90% band held 61-70% of outcomes, not 80%
# (quant review Q08, Nov 28), so every spread is widened by this factor. The forecast scorecard keeps measuring
# coverage; a research update proposes a new factor once enough forecasts are scored (forecast.band_scale).
BAND_SCALE = float(_cal.load()["band_scale"])   # fitted (config/model.yaml); shipped 1.35
VOL_SHRINK = float(_cal.load()["vol_shrink"])   # weight of an item's own volatility vs the market's typical one


def forecast_items(
    view: pd.DataFrame,
    hourly: pd.DataFrame,
    calendar: Calendar,
    priors: Priors,
    now: datetime,
    launch: datetime,
    market_drift_week: float = 0.0,
    horizons: tuple[int, ...] = DEFAULT_HORIZONS,
    band_scale: float = BAND_SCALE,
    catch_up: dict[int, tuple[float, float]] | None = None,
    recurring: bool = False,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Returns (summary per item, forecast points long table). Each point carries `eff_sd`, the part of its spread
    that is uncertainty about the event effect, so a model that treats the event separately can take it out."""
    if view is None or view.empty:
        return pd.DataFrame(), pd.DataFrame()
    # With `recurring` (settings: forecast.recurring_events, the owner's switch), a recurring calendar entry counts
    # when a prior exists for its type (the Darkmoon Faire's hand-ins). Recurring entries were left out wholesale
    # from the first commit, so the Faire's profile, accepted and then measured on the November Faire, never reached a
    # forecast (found Nov 30, 2026). The weekly reset has no prior and stays out either way, so it cannot crowd the
    # six events whose peaks get a forecast point of their own.
    events, ahead = [], set()
    for e in calendar.occurrences(now - timedelta(days=60), now + timedelta(days=max(horizons) + 30), include_recurring=recurring):
        if e.recurring:
            if not any(priors.tag_profiles(t) for t in event_types_of(e)):
                continue
            # one occurrence ahead: next month's Faire would otherwise be every hand-in's best point (the same lift
            # plus a month of drift), and its card would say January a week before December's Faire opens
            if (e.end or e.start) >= now:
                if e.type in ahead:
                    continue
                ahead.add(e.type)
        events.append(e)
    upcoming = [e for e in events if e.start >= now - timedelta(days=1)]
    # robust current level: median of the last 12 hours of market value
    recent = hourly[hourly["ts"] >= hourly["ts"].max() - pd.Timedelta(hours=12)] if not hourly.empty else hourly
    level = recent.groupby("item")["mkt"].median() if not recent.empty else pd.Series(dtype="float64")
    weeks_since_launch = max(0.0, (now - launch).total_seconds() / (7 * DAY))

    targets: list[tuple[str, datetime]] = [(f"+{h}d", now + timedelta(days=h)) for h in horizons]
    for e in upcoming[:6]:
        profiles = {}
        for et in event_types_of(e):
            profiles.update(priors.tag_profiles(et))
        peak_offsets = sorted({p.peak_days for p in profiles.values()})
        for off in peak_offsets[:2]:
            t = e.start + timedelta(days=off)
            if t > now:
                targets.append((f"{e.id}{off:+g}d", t))

    # each item's volatility estimate is noisy (a week or two of prices): shrink it halfway toward the market's typical
    # volatility (empirical Bayes). On the real price history this cut the error of the chances (Brier 0.218 -> 0.210).
    vols = pd.to_numeric(view["vol_daily"], errors="coerce") if "vol_daily" in view else pd.Series(dtype=float)
    vol_med = float(vols.clip(0.02, 0.8).median()) if vols.notna().any() else 0.08
    rows, summ = [], []
    for item, r in view.iterrows():
        tags = set(r.get("tags") or [])
        lv = float(level.get(item, r["mkt"]))
        if math.isnan(lv):      # sold out for the last 12 hours (rows, no price): its level is the view's price, as
            lv = float(r["mkt"])    # for an item with no recent rows; a NaN level stopped every forecast (round)
        if not lv or not lv > 0:
            continue
        eff_now, _, _ = item_effect(tags, events, priors, now)
        base_now = math.log(lv) - eff_now
        drift = priors.weekly_drift(tags, weeks_since_launch) + market_drift_week
        vol = r.get("vol_daily")
        vol = float(vol) if vol is not None and not pd.isna(vol) else vol_med
        vol = min(max(vol, 0.02), 0.8)
        # a volatility measured on Auctionator scans is mostly measurement noise (partial scans): trust it less
        own = VOL_SHRINK if float(r.get("hours") or 0) >= 72 else VOL_SHRINK / 2
        vol = math.sqrt(own * vol ** 2 + (1 - own) * vol_med ** 2)
        # Day-to-day jitter in a thin market is mostly noise around a level, not a random walk: only the first 8% a
        # day compounds with the horizon; the rest is a constant spread around whatever level the price reaches.
        rw = min(vol, 0.08)
        noise = math.sqrt(max(vol ** 2 - rw ** 2, 0.0))
        thin = r.get("data_quality") == "thin"
        cap = r.get("cap")
        best = (None, -1e9, None, 0.0, 0.0, [])
        for label, t in targets:
            h_days = max((t - now).total_seconds() / DAY, 0.0)
            eff, eff_sd, drivers = item_effect(tags, events, priors, t)
            mu = base_now + drift * h_days / 7.0 + eff
            # cost push (costpush.py, only when the owner accepted it: forecast.cost_push): an item whose reagents
            # got dearer while it lagged is expected to catch up by `total` (log) over `days`, linearly
            cu = (catch_up or {}).get(int(item))
            if cu:
                mu += cu[0] * min(h_days / max(cu[1], 1.0), 1.0)
            sd = band_scale * math.sqrt((rw ** 2) * max(h_days, 0.25) + noise ** 2 + eff_sd ** 2 + (0.15 ** 2 if thin else 0.0))
            med = math.exp(mu)
            p10 = math.exp(mu - 1.2816 * sd)
            p90 = math.exp(mu + 1.2816 * sd)
            if cap and not pd.isna(cap):
                med, p10, p90 = min(med, cap), min(p10, cap), min(p90, cap)
            rows.append({"item": int(item), "label": label, "target": t.isoformat(), "h_days": round(h_days, 2),
                         "median": round(med), "p10": round(p10), "p90": round(p90), "effect": round(eff, 4),
                         "eff_sd": round(band_scale * eff_sd, 4), "drivers": ",".join(drivers)})
            if h_days >= 0.5 and med > best[1]:
                best = (label, med, t, eff - eff_now, drift * h_days / 7.0, drivers)
        confs: list = []
        if best[2] is not None:
            item_effect(tags, events, priors, best[2], confs)
        eff_14, _, drivers_14 = item_effect(tags, events, priors, now + timedelta(days=14))
        summ.append({
            "item": int(item),
            "level": round(lv),
            "effect_now": round(eff_now, 4),
            "drift_week": round(drift, 4),
            "best_label": best[0],
            "best_median": round(best[1]) if best[0] else None,
            "best_target": best[2].isoformat() if best[2] else None,
            "exp_return_best": (best[1] / lv - 1) if best[0] else None,
            # what moves the price to the best target: events (log change from today's event effect) vs the trend
            "best_event_part": round(best[3], 4) if best[0] else None,
            "best_drift_part": round(best[4], 4) if best[0] else None,
            "best_drivers": ",".join(sorted(set(best[5]))) if best[0] else "",
            "drivers": ",".join(sorted(set(drivers_14))),
            "prior_conf": round(max(confs), 3) if confs else None,
        })
    return pd.DataFrame(summ).set_index("item") if summ else pd.DataFrame(), pd.DataFrame(rows)


def log_forecasts(store, points: pd.DataFrame, made: datetime, items: set[int] | None = None) -> int:
    """Append forecast points for scoring (one set per market day per item)."""
    if points is None or points.empty:
        return 0
    stamp = store.read_json("state/forecast_log_day.json", {}) or {}
    day = made.strftime("%Y-%m-%d")
    if stamp.get("day") == day:
        return 0
    p = points if items is None else points[points["item"].isin(items)]
    p = p[p["label"].str.startswith("+")]
    rows = [dict(r, made=made.isoformat()) for r in p.to_dict("records")]
    n = store.append_jsonl(f"learn/forecasts/{made.strftime('%Y-%m')}.jsonl", rows)
    store.write_json("state/forecast_log_day.json", {"day": day})
    return n


def _utc_day(t) -> str:
    return pd.Timestamp(t).strftime("%Y-%m-%d")


def score_forecasts(store, hourly: pd.DataFrame, now: datetime, daily: pd.DataFrame | None = None,
                    market_day=None) -> pd.DataFrame:
    """Score logged forecasts whose target time has passed. Appends to learn/scores/YYYY-MM.jsonl.

    Actuals come from hourly snapshots around the target time; for items with no hourly data (Auctionator backfill
    only) from the target's MARKET day row (`market_day`: timestamp -> 'YYYY-MM-DD', days start 10:00 UTC), marked
    `actual_from: daily`. The naive forecast to beat ("the price stays put") is the price known when the forecast was
    made: hourly snapshots at or before `made`, else the last market day that had closed by then."""
    mday = market_day or _utc_day
    have_hourly = hourly is not None and not hourly.empty
    have_daily = daily is not None and not daily.empty
    if not have_hourly and not have_daily:
        return pd.DataFrame()
    dd = None
    if have_daily:
        dd = daily[["day", "item", "mkt_avg"]].copy()
        dd["day"] = dd["day"].astype(str)
        dd = dd.drop_duplicates(["item", "day"], keep="first").set_index(["item", "day"])["mkt_avg"]
    # each forecast has one target time; score targets that fell in (until, now - 3h] exactly once
    state = store.read_json("state/scored_until.json", {}) or {}
    hi = pd.Timestamp(now) - pd.Timedelta(hours=3)
    lo = pd.Timestamp(state["until"]) if state.get("until") else hi - pd.Timedelta(days=7)
    if hi <= lo:
        return pd.DataFrame()
    fdir = store.root / "learn" / "forecasts"
    files = sorted(fdir.glob("*.jsonl")) if fdir.exists() else []
    out = []
    for f in files[-3:]:
        for r in store.read_jsonl(str(f.relative_to(store.root))):
            try:    # a row without its target, item or range is no forecast; it stopped every run's scoring
                t = pd.Timestamp(r["target"])
                int(r["item"]), float(r["median"]), float(r["p10"]), float(r["p90"])
            except (KeyError, TypeError, ValueError):
                continue
            if not (lo < t <= hi):
                continue
            src, actual = "hourly", None
            if have_hourly:
                sub = hourly[(hourly["item"] == r["item"]) & (hourly["ts"].between(t - pd.Timedelta(hours=3), t + pd.Timedelta(hours=3)))]
                # an item sold out around its target has rows without a price: no actual (a NaN one stopped the
                # learn step at round(), every run, since the window it retries never moved on)
                if sub["mkt"].notna().any():
                    actual = float(sub["mkt"].median())
            if actual is None and dd is not None:
                v = dd.get((int(r["item"]), mday(t)))
                if v is not None and not pd.isna(v):
                    src, actual = "daily", float(v)
            if actual is None:
                continue
            err = math.log(max(actual, 1)) - math.log(max(r["median"], 1))
            # the naive forecast to beat: "the price stays where it was when the forecast was made"
            base = None
            made = pd.Timestamp(r["made"]) if r.get("made") else None
            if made is not None and have_hourly:
                sub = hourly[(hourly["item"] == r["item"]) & (hourly["ts"].between(made - pd.Timedelta(hours=3), made))]
                if sub["mkt"].notna().any():
                    base = float(sub["mkt"].median())
            if base is None and made is not None and dd is not None:
                v = dd.get((int(r["item"]), mday(made - pd.Timedelta(days=1))))   # the last market day already closed
                if v is not None and not pd.isna(v):
                    base = float(v)
            row = {**r, "actual": round(actual), "actual_from": src, "log_err": round(err, 4),
                   "covered": bool(r["p10"] <= actual <= r["p90"])}
            if base:
                row["naive_err"] = round(math.log(max(actual, 1)) - math.log(max(base, 1)), 4)
            out.append(row)
    if out:
        store.append_scores(out)
    store.write_json("state/scored_until.json", {"until": hi.isoformat()})
    return pd.DataFrame(out)


def scorecard(scores: pd.DataFrame | list[dict] | None, min_n: int = 30, min_days: int = 7) -> dict:
    """How good the forecasts have been, per horizon: the typical miss (median absolute % error), the bias, how often
    the actual landed inside the 10%-90% range (should be about 80%), and the same miss for the naive forecast
    "the price stays put", measured on the same rows. `skill` > 0 means the forecast beat standing still.
    Forecasts made on one day share that day's market move, so the verdict waits for `min_days` forecast days."""
    df = pd.DataFrame(scores) if not isinstance(scores, pd.DataFrame) else scores
    if df is None or df.empty or "log_err" not in df:
        return {"rows": [], "verdict": "too early", "n": 0, "days": 0}
    rows = []
    for label, g in df.groupby("label"):
        e = pd.to_numeric(g["log_err"], errors="coerce")
        if e.dropna().empty:
            continue
        days = int(g["made"].astype(str).str[:10].nunique()) if "made" in g else 0
        r = {"label": str(label), "h_days": float(pd.to_numeric(g.get("h_days"), errors="coerce").median()) if "h_days" in g else None,
             "n": int(e.notna().sum()), "days": days, "miss": round(float(math.expm1(e.dropna().abs().median())), 4),
             "bias": round(float(math.expm1(e.dropna().median())), 4),
             "covered": round(float(g["covered"].astype(bool).mean()), 3) if "covered" in g else None}
        if "naive_err" in g:
            ne = pd.to_numeric(g["naive_err"], errors="coerce")
            both = e.notna() & ne.notna()                      # the same rows for both: a fair comparison
            if int(both.sum()) >= 5:
                r["paired"] = int(both.sum())
                r["naive_miss"] = round(float(math.expm1(ne[both].abs().median())), 4)
                r["skill"] = round(1 - float(e[both].abs().median()) / max(float(ne[both].abs().median()), 1e-9), 3)
        rows.append(r)
    rows.sort(key=lambda r: r["h_days"] if r["h_days"] is not None else 999)
    n = sum(r["n"] for r in rows)
    days = max((r["days"] for r in rows), default=0)
    judged = [r for r in rows if r.get("paired", 0) >= min_n and r["days"] >= min_days and r.get("skill") is not None]
    if not judged:
        verdict = "too early"
    elif all(r["skill"] > 0.05 for r in judged):
        verdict = "beats standing still"
    elif all(r["skill"] < -0.05 for r in judged):
        verdict = "worse than standing still"
    else:
        verdict = "mixed"
    return {"rows": rows, "verdict": verdict, "n": n, "days": days}
