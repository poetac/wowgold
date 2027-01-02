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

import numpy as np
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

    def weekly_drift(self, tags: set[str], weeks_since_launch: float, clamp: bool = True) -> float:
        """Weekly drift (log) of a good with these tags: the sum of its tags' entries plus the `default` entry, which
        every good carries (the forecast-bias finding writes its correction there). Before Dec 14, 2026 `default`
        was read by no code, so accepting that finding changed no forecast (research/studies/2026-12-14-priors-retro.md)."""
        total = 0.0
        for tag in [*(t for t in tags if t != "default"), "default"]:
            d = self.drift.get(tag)
            if d is None:
                continue
            if isinstance(d, dict):
                total += float(d.get("early", 0) if weeks_since_launch < float(d.get("switch_weeks_after_launch", 12)) else d.get("late", 0))
            else:
                total += float(d)
        return clamp_drift(total) if clamp else total


DRIFT_MIN, DRIFT_MAX = -0.06, 0.03      # weekly drift bounds (log): tag drift, or with drift_mode "clamped" the total


def clamp_drift(d: float) -> float:
    return max(DRIFT_MIN, min(DRIFT_MAX, d))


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
            for tag in sorted(tags & set(profiles)):    # sorted: a tie names the same tag in every process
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


def effect_change_sd(tags: set[str], events: list[Event], priors: Priors, now: datetime, t: datetime) -> float:
    """Uncertainty (log sd) of the event effect's CHANGE from `now` to `t`, for forecast v2: per event, the driver
    tag's sd times the largest |effect(x) - effect(now)| for x on the way from `now` to `t`, over runup.
    item_effect's sd counts the whole effect at `t`, also the part already in today's price, which the price has
    shown; the audit of Dec 2, 2026 found that it double counts. The largest change on the path, not the change to
    `t`: after the peak the effect comes back toward today's and the endpoint change shrinks, while whether the bump
    came at all (and how big it was) is as uncertain as before (red team, Dec 2: +7d sd 0.22 but +30d 0.055).
    The driver is the tag item_effect picks at `t` (at `now` when the event has no effect left at `t`)."""
    var = 0.0
    for e in events:
        for et in event_types_of(e):
            profiles = priors.tag_profiles(et)
            picks = []
            for when in (t, now):
                best, best_p, best_emph = 0.0, None, 1.0
                for tag in sorted(tags & set(profiles)):    # sorted: a tie names the same tag in every process
                    p = profiles[tag]
                    emph = float((e.emphasis or {}).get(tag, 1.0))
                    val = profile_effect(p, (when - e.start).total_seconds() / DAY) * emph
                    if abs(val) > abs(best):
                        best, best_p, best_emph = val, p, emph
                picks.append((best, best_p, best_emph))
            p, emph = next(((bp, em) for v, bp, em in picks if bp is not None and abs(v) > 1e-4), (None, 1.0))
            if p is None or not p.runup:
                continue
            x0, x1 = (now - e.start).total_seconds() / DAY, (t - e.start).total_seconds() / DAY
            f0 = profile_effect(p, x0)
            # the profile is monotone between its ramp start, its peak and the end of its decay: the largest change
            # on the path is at `t` or at one of those breakpoints inside (now, t)
            xs = [x1] + [b for b in (p.peak_days - p.lead_days, p.peak_days, p.peak_days + p.decay_days)
                         if min(x0, x1) < b < max(x0, x1)]
            d = max(abs(profile_effect(p, x) - f0) for x in xs) * emph
            var += (p.sd * abs(d / p.runup)) ** 2
    return math.sqrt(var)


# The bands were measured too narrow: on real price history the 10%-90% band held 61-70% of outcomes, not 80%
# (quant review Q08, Nov 28), so every spread is widened by this factor. The forecast scorecard keeps measuring
# coverage; a research update proposes a new factor once enough forecasts are scored (forecast.band_scale).
BAND_SCALE = float(_cal.load()["band_scale"])   # fitted (config/model.yaml); shipped 1.35
VOL_SHRINK = float(_cal.load()["vol_shrink"])   # weight of an item's own volatility vs the market's typical one


def _snap_hours(r) -> float:
    """Real hourly snapshots behind a view row: `snap_hours` when the view carries it, else `hours`."""
    for k in ("snap_hours", "hours"):
        v = r.get(k)
        if v is not None and not pd.isna(v):
            return float(v)
    return 0.0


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
    drift_mode: str = "legacy",
    best_target: str = "legacy",
    best_max_days: float = 14.0,
    model: str = "legacy",
    cross_house: str = "off",
    others: dict | None = None,
    v2_opts: dict | None = None,
    only: set[int] | None = None,
    fit: dict | None = None,
    v3_opts: dict | None = None,
    v3_calib=None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Returns (summary per item, forecast points long table). Each point carries `eff_sd`, the part of its spread
    that is uncertainty about the event effect, so a model that treats the event separately can take it out.

    Owner's switches (settings forecast.*, both "legacy" by default = the behaviour before Dec 2, 2026):
    `drift_mode` "legacy" clamps the tag drift to -6%..+3% a week and adds the market drift after the clamp (up to
    +5.7%/wk, so +30d was every rising item's best point); "clamped" clamps the total and, when picking the best
    target, counts a positive drift for at most 7 days, so drift alone never makes a later horizon the best.
    `best_target` "legacy" takes the highest median over every point; "risk_adjusted" takes the highest 25th
    percentile among the +Nd horizons up to `best_max_days` and the event-peak points.

    `model` (settings forecast.model) "legacy": the level is the 12-hour median, flat over every horizon, and the band
    comes from the item's daily volatility. "v2": the level model of levelmodel.py (fitted on `hourly` at every run:
    the last price relaxing toward the 48-hour and, from 2-3 days on, the 7-day median) and its empirical residual
    bands, widened by the uncertainty of the event effect's change (sd x |effect(t) - effect(now)|); items without
    hourly prices keep the legacy level and band. Events, drift and the cost push are added the same way in both; v2
    fits the level model on event-adjusted prices (log price minus each hour's effect) and adds the effect at the target
    back whole. v2's summary keeps legacy's meaning for its consumers: `level` is the 12-hour median and the best point
    is ranked and priced on events + drift + cost push alone, among +Nd points up to V2_BEST_MAX_DAYS and event peaks;
    the level model's own move to it is `best_reversion_part` (log), its median there `best_model_median`, and the last
    price `level_last` (v2 only columns).
    `cross_house` "offset" (v2 only; settings forecast.cross_house) adds the gap to the other houses minus its usual
    size; `others` = {house: rows ts, item, mkt} or {house: (rows, hours to carry a price forward)}.
    `v2_opts` (settings forecast.v2: liquidity, band_growth, short_shrink; levelmodel.DEFAULT_OPTS when left out) are
    v2's own switches, each default today's v2.

    `only`: forecast just these items. The market's typical volatility, the 12-hour levels and the level model still
    come from the whole `view` and `hourly`, so an item gets the numbers it would get in a call without it. `fit`: a
    dict the caller keeps for one run. The call that fits v2's level model leaves it there, and a later call given the
    same dict and the same hourly rows and switches uses it instead of fitting again (about 2 s on the live house).
    Together they make a second call for a few items and other horizons cheap: the shopping list's day-by-day path
    (pipeline.shopping_points). Pass `fit` back only with the same view, calendar, priors and `others`.

    `model` "v3" is a candidate, not a setting (forecast_v3.py; research/studies/2026-12-14-forecast-v3-race.md): v2
    runs as above and forecast_v3.apply replaces its bands (each good's realized volatility, calibrated on v3's own
    resolved forecasts: `v3_calib`, a forecast_v3.Calibration, None for the prior's) and, with `v3_opts` shrink < 1,
    keeps only part of the event and drift move in the median."""
    if model == "v3":
        from . import forecast_v3
        summ, pts = forecast_items(view, hourly, calendar, priors, now, launch, market_drift_week, horizons=horizons,
                                   band_scale=band_scale, catch_up=catch_up, recurring=recurring,
                                   drift_mode=drift_mode, best_target=best_target, best_max_days=best_max_days,
                                   model="v2", cross_house=cross_house, others=others, v2_opts=v2_opts, only=only,
                                   fit=fit)
        return forecast_v3.apply(view, hourly, calendar, priors, now, summ, pts, opts=v3_opts, calib=v3_calib,
                                 recurring=recurring)
    if model not in ("legacy", "v2"):
        raise ValueError(f"forecast.model must be legacy, v2 or v3, not {model!r}")
    if cross_house not in ("off", "offset"):
        raise ValueError(f"forecast.cross_house must be off or offset, not {cross_house!r}")
    if drift_mode not in ("legacy", "clamped"):
        raise ValueError(f"forecast.drift_mode must be legacy or clamped, not {drift_mode!r}")
    if best_target not in ("legacy", "risk_adjusted"):
        raise ValueError(f"forecast.best_target must be legacy or risk_adjusted, not {best_target!r}")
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
    # The legacy engine reads the volatility the way it did before the Dec 2, 2026 audit (UTC days, the open day
    # included: `vol_daily_legacy`, analytics.market_view) where the view has it: the audit's market-day volatility is
    # lower and narrowed bands that already held too few outcomes (docs/MODEL.md, "Forecast v2"). v2 reads `vol_daily`.
    vcol = "vol_daily_legacy" if model == "legacy" and "vol_daily_legacy" in view else "vol_daily"
    vols = pd.to_numeric(view["vol_daily"], errors="coerce") if "vol_daily" in view else pd.Series(dtype=float)
    if vcol != "vol_daily":
        vols = pd.to_numeric(view[vcol], errors="coerce").combine_first(vols)
    vol_med = float(vols.clip(0.02, 0.8).median()) if vols.notna().any() else 0.08
    lm, pre, pos = None, {}, {}
    if model == "v2":
        from . import levelmodel
        # what the fit depends on besides the view, calendar, priors and others (the caller's promise): a `fit` kept
        # from other rows or switches is fitted again
        key = (len(hourly), None if hourly.empty else str(hourly["ts"].max()), cross_house, sorted((v2_opts or {}).items()))
        if fit is not None and fit.get("key") == key:
            lm = fit.get("level_model")
        else:
            lm = levelmodel.fit(hourly, others if cross_house == "offset" else None,
                                effect=_effect_grid(view, events, priors), opts=v2_opts)
            if fit is not None:
                fit.update(key=key, level_model=lm)
        if lm is not None:
            okm = lm.ok()
            pos = {int(i): p for p, i in enumerate(lm.items) if okm[p]}
            for label, t in targets:
                k_h = max((pd.Timestamp(t) - lm.last_ts).total_seconds() / 3600.0, 0.0)
                pre[label] = (lm.median_log(k_h), lm.band(k_h))
    rows, summ = [], []
    for item, r in (view if only is None else view[view.index.isin({int(i) for i in only})]).iterrows():
        tags = set(r.get("tags") or [])
        p_lm = pos.get(int(item))
        # the summary's level is the 12-hour median in both models: what betting, plan and wagers take the moves from
        lv = float(level.get(item, r["mkt"]))
        if math.isnan(lv):      # sold out for the last 12 hours (rows, no price): its level is the view's price, as
            lv = float(r["mkt"])    # for an item with no recent rows; a NaN level stopped every forecast (round)
        if not lv or not lv > 0:
            continue
        eff_now, _, _ = item_effect(tags, events, priors, now)
        base_now = math.log(lv) - eff_now
        if drift_mode == "clamped":
            drift = clamp_drift(priors.weekly_drift(tags, weeks_since_launch, clamp=False) + market_drift_week)
        else:
            drift = priors.weekly_drift(tags, weeks_since_launch) + market_drift_week
        vol = vols.get(item) if vcol != "vol_daily" else r.get("vol_daily")
        vol = float(vol) if vol is not None and not pd.isna(vol) else vol_med
        vol = min(max(vol, 0.02), 0.8)
        # a volatility measured on Auctionator scans is mostly measurement noise (partial scans): trust it less until
        # 72 real hourly snapshots exist. `snap_hours` counts those snapshots; a scan row's `hours` is scan days x 24,
        # which ended the halving after three scan days (fixed Dec 2, 2026). Views without the field keep `hours`.
        snap = _snap_hours(r)
        own = VOL_SHRINK if snap >= 72 else VOL_SHRINK / 2
        vol = math.sqrt(own * vol ** 2 + (1 - own) * vol_med ** 2)
        # Day-to-day jitter in a thin market is mostly noise around a level, not a random walk: only the first 8% a
        # day compounds with the horizon; the rest is a constant spread around whatever level the price reaches.
        rw = min(vol, 0.08)
        noise = math.sqrt(max(vol ** 2 - rw ** 2, 0.0))
        # thin: under a day of hourly history. A scan-based row ("backfill") with under 24 real snapshots is no better
        # known, and it never got the thin spread before Dec 2, 2026.
        dq = r.get("data_quality")
        thin = dq == "thin" or (dq == "backfill" and snap < 24)
        cap = r.get("cap")
        best = (None, -1e9, None, 0.0, 0.0, [], 0.0, None)
        best_score = -1e9
        for label, t in targets:
            h_days = max((t - now).total_seconds() / DAY, 0.0)
            eff, eff_sd, drivers = item_effect(tags, events, priors, t)
            mu = base_now + drift * h_days / 7.0 + eff
            # cost push (costpush.py, only when the owner accepted it: forecast.cost_push): an item whose reagents
            # got dearer while it lagged is expected to catch up by `total` (log) over `days`, linearly
            cu = (catch_up or {}).get(int(item))
            cu_part = cu[0] * min(h_days / max(cu[1], 1.0), 1.0) if cu else 0.0
            if cu:
                mu += cu_part
            if model == "v2":
                eff_sd = effect_change_sd(tags, events, priors, now, t)
                band = pre[label][1] if p_lm is not None else None
            if model == "v2" and p_lm is not None:
                # the level model's median (on event-adjusted prices: the effect at t is added back whole) in place of
                # the level; drift and the cost push on top as in legacy
                mu += float(pre[label][0][p_lm]) - base_now - (0.0 if lm.adjusted else eff_now)
            if model == "v2" and band is not None:
                # the level model's empirical 10/90 residual quantiles, the event's sd added in quadrature
                ez = (1.2816 * band_scale * eff_sd) ** 2
                lo = -math.sqrt(float(band[0][p_lm]) ** 2 + ez)
                hi = math.sqrt(float(band[1][p_lm]) ** 2 + ez)
                med, p10, p90 = math.exp(mu), math.exp(mu + lo), math.exp(mu + hi)
                p25 = math.exp(mu + lo * 0.6745 / 1.2816)
            else:
                sd = band_scale * math.sqrt((rw ** 2) * max(h_days, 0.25) + noise ** 2 + eff_sd ** 2 + (0.15 ** 2 if thin else 0.0))
                med = math.exp(mu)
                p10 = math.exp(mu - 1.2816 * sd)
                p90 = math.exp(mu + 1.2816 * sd)
                p25 = math.exp(mu - 0.6745 * sd)
            if model == "v2":
                # a band is at least a copper wide on each side, and the 10th percentile at least one copper (a 1-2c
                # item's p10 rounded to 0)
                p90 = max(p90, med + 1.0)
                p10 = max(min(p10, med - 1.0), 1.0)
                p25 = max(min(p25, med), p10)
            if cap and not pd.isna(cap):
                med, p10, p90, p25 = cap_band(med, p10, p90, float(cap), p25)
            rows.append({"item": int(item), "label": label, "target": t.isoformat(), "h_days": round(h_days, 2),
                         "median": round(med), "p10": round(p10), "p90": round(p90), "effect": round(eff, 4),
                         "eff_sd": round(band_scale * eff_sd, 4), "drivers": ",".join(drivers)})
            if h_days >= 0.5:
                if model == "v2":
                    # v2's medians also hold the level model's own move (a spike fading, a dip staying): it is scored at
                    # up to 2 days, so a +Nd point counts up to V2_BEST_MAX_DAYS and event peaks wherever they fall,
                    # and the best point is ranked and reported on the moves legacy has (events, drift, cost push)
                    # from the 12-hour median; the level model's part goes to best_reversion_part. Otherwise an item
                    # whose last price sat below its median became a "+10% by +30d" opportunity with no event at all
                    # (red team, Dec 2, 2026: 184 such items on one house).
                    move = eff - eff_now + drift * h_days / 7.0 + cu_part
                    m_sum = lv * math.exp(move)
                    if cap and not pd.isna(cap):
                        m_sum = min(m_sum, float(cap))
                    ok = not label.startswith("+") or h_days <= min(V2_BEST_MAX_DAYS, best_max_days
                                                                     if best_target == "risk_adjusted" else 1e9)
                    score = m_sum * (p25 / med if best_target == "risk_adjusted" and med > 0 else 1.0)
                    extra = (mu - math.log(lv) - move, med)
                elif best_target == "risk_adjusted":
                    # a +Nd point counts up to best_max_days; event peaks count wherever they fall
                    ok = not label.startswith("+") or h_days <= best_max_days
                    score, m_sum, extra = p25, med, (0.0, None)
                else:
                    ok, score, m_sum, extra = True, med, med, (0.0, None)
                if drift_mode == "clamped" and drift > 0 and h_days > 7:
                    score *= math.exp(-drift * (h_days - 7) / 7.0)     # drift past a week earns no rank
                if ok and score > best_score:
                    best_score = score
                    best = (label, m_sum, t, eff - eff_now, drift * h_days / 7.0, drivers) + extra
        confs: list = []
        if best[2] is not None:
            item_effect(tags, events, priors, best[2], confs)
        eff_14, _, drivers_14 = item_effect(tags, events, priors, now + timedelta(days=14))
        if model == "v2":
            # the level model's part of the move to the best point (log, from the 12-hour median: the fitted level
            # and the last price's fade), the model's own median there, and the last price the model starts from
            v2x = {"best_reversion_part": round(best[6], 4) if best[0] else None,
                   "best_model_median": round(best[7]) if best[0] and best[7] is not None else None,
                   "level_last": round(math.exp(float(lm.last_raw[p_lm]))) if p_lm is not None else None}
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
            **(v2x if model == "v2" else {}),
        })
    out = pd.DataFrame(summ).set_index("item") if summ else pd.DataFrame()
    if lm is not None:
        out.attrs["levelmodel"] = dict(lm.info, items_v2=len(pos))
    return out, pd.DataFrame(rows)


EFFECT_STEP_H = 3         # v2's event-adjusted history: the effect is computed every this many hours
V2_BEST_MAX_DAYS = 2.0   # v2's best point: +Nd horizons up to this many days (the backtest scores up to 2) or a peak


def _effect_grid(view: pd.DataFrame, events: list, priors: Priors):
    """For levelmodel.fit: (hour grid, items) -> hour x item matrix of each item's event effect at each hour (log;
    0 for items without a matching prior or not in the view). Items sharing a tag set are computed once."""
    tags_of = {int(i): frozenset(t or []) for i, t in (view["tags"].items() if "tags" in view else [])}
    known = set()
    for e in events:
        for et in event_types_of(e):
            known |= set(priors.tag_profiles(et))

    def effect(grid: pd.DatetimeIndex, items: pd.Index):
        out = np.zeros((len(grid), len(items)))
        groups: dict = {}
        for j, i in enumerate(items):
            tg = tags_of.get(int(i), frozenset())
            if tg & known:
                groups.setdefault(tg, []).append(j)
        # every EFFECT_STEP_H hours and the last hour, linear in between (the profiles are smooth over days)
        at = np.unique(np.r_[np.arange(0, len(grid), EFFECT_STEP_H), len(grid) - 1]) if len(grid) else np.array([], int)
        times = [grid[k].to_pydatetime() for k in at]
        for tg, cols in groups.items():
            col = np.array([item_effect(set(tg), events, priors, t)[0] for t in times])
            out[:, cols] = np.interp(np.arange(len(grid)), at, col)[:, None]
        return out
    return effect


def cap_band(med: float, p10: float, p90: float, cap: float, p25: float | None = None):
    """Clip a forecast to the item's price cap without collapsing the band. A median above the cap goes to the cap
    and the lower percentiles keep their ratio to the median (so p10 stays below it); the p90 is clipped to the cap.
    Before Dec 2, 2026 all three were clipped to the cap: a zero-width band at the cap. Returns (med, p10, p90, p25)."""
    if p25 is None:
        p25 = med
    if med > cap:
        k = cap / med
        med, p10, p25 = cap, p10 * k, p25 * k
    return med, min(p10, cap), min(p90, cap), min(p25, cap)


def log_forecasts(store, points: pd.DataFrame, made: datetime, items: set[int] | None = None, market_day=None,
                  ns: str = "", model: str | None = None) -> int:
    """Append forecast points for scoring (one set per market day per item).

    `market_day` (timestamp -> 'YYYY-MM-DD', days start 10:00 UTC: Settings.market_day) names the day; without it the
    UTC date does, as before Dec 2, 2026. A stamp written by the UTC-date version (no "basis") counts as covering
    every market day up to its date, so the switch skips at most one market day's set and never logs one twice.

    `ns` names a separate log for a shadow model (forecast.shadow): "_v2" writes learn/forecasts_v2/ and keeps its own
    day stamp in state/forecast_log_day_v2.json (likewise "_v3", "_legacy"); the default "" is the live model's log.
    `model` (the engine that made the points: legacy, v2, v3) is written into each row as `model`, from Dec 14, 2026;
    rows logged before have none, and every reader takes both."""
    if points is None or points.empty:
        return 0
    stamp = store.read_json(f"state/forecast_log_day{ns}.json", {}) or {}
    if market_day is not None:
        day, basis = market_day(made), "market"
    else:
        day, basis = made.strftime("%Y-%m-%d"), "utc"
    last, last_basis = stamp.get("day"), stamp.get("basis", "utc")
    if last == day or (basis == "market" and last_basis == "utc" and last and str(last) >= day):
        return 0
    p = points if items is None else points[points["item"].isin(items)]
    p = p[p["label"].str.startswith("+")]
    tag = {"model": str(model)} if model else {}
    rows = [dict(r, made=made.isoformat(), **tag) for r in p.to_dict("records")]
    n = store.append_jsonl(f"learn/forecasts{ns}/{made.strftime('%Y-%m')}.jsonl", rows)
    store.write_json(f"state/forecast_log_day{ns}.json", {"day": day, "basis": basis})
    return n


def _utc_day(t) -> str:
    return pd.Timestamp(t).strftime("%Y-%m-%d")


# v3's own columns, kept in its scored rows (learn/scores_v3): forecast_v3.fit_calibration's inputs
V3_SCORE_FIELDS = ("median_v2", "move", "scale", "scale_n", "event", "slow")

SCORE_GRACE_HOURS = 48   # a forecast whose target found no actual stays eligible this long past its target


def _fc_key(r: dict) -> str:
    return f"{r.get('item')}|{r.get('label')}|{r.get('made')}|{r.get('target')}"


BRIDGE_HOURS = 12.0      # score_forecasts: the furthest snapshot on each side of a gap that may bridge it


def bridge_actual(rows: pd.DataFrame, t, hours: float = BRIDGE_HOURS) -> float | None:
    """The price at `t` across a gap in the snapshots: the last priced snapshot (`mkt` > 0) before `t` and the first
    after it, each within `hours`, interpolated in log by time. None without both. `rows`: one item's `ts`, `mkt`."""
    t = pd.Timestamp(t)
    p = rows[rows["mkt"].notna() & (rows["mkt"] > 0)]
    before = p[(p["ts"] < t) & (p["ts"] >= t - pd.Timedelta(hours=hours))]
    after = p[(p["ts"] > t) & (p["ts"] <= t + pd.Timedelta(hours=hours))]
    if before.empty or after.empty:
        return None
    b = before.loc[before["ts"].idxmax()]
    a = after.loc[after["ts"].idxmin()]
    w = (t - b["ts"]) / (a["ts"] - b["ts"])
    return float(math.exp((1 - w) * math.log(float(b["mkt"])) + w * math.log(float(a["mkt"]))))


def _seen(snaps: pd.DatetimeIndex, t, hours: float) -> bool:
    """Whether any snapshot of the house was taken within `hours` of `t` (snaps: sorted snapshot times)."""
    i = snaps.searchsorted(pd.Timestamp(t) - pd.Timedelta(hours=hours))
    return bool(i < len(snaps) and snaps[i] <= pd.Timestamp(t) + pd.Timedelta(hours=hours))


def score_forecasts(store, hourly: pd.DataFrame, now: datetime, daily: pd.DataFrame | None = None,
                    market_day=None, grace_hours: float = SCORE_GRACE_HOURS, ns: str = "",
                    bridge_hours: float = BRIDGE_HOURS) -> pd.DataFrame:
    """Score logged forecasts whose target time has passed. Appends to learn/scores/YYYY-MM.jsonl.

    Actuals come from hourly snapshots around the target time (`actual_from: hourly`). When no snapshot of any item
    fell within 3 hours of the target (a gap: no heartbeat ran) but the item has snapshots, the last priced one before the
    target and the first after it, each within `bridge_hours`, are interpolated in log (`hourly_bridge`). For items
    with no hourly data (Auctionator backfill only), or a gap too wide to bridge, the actual is the target's MARKET day
    row (`market_day`: timestamp -> 'YYYY-MM-DD', days start 10:00 UTC), marked `actual_from: daily`. Before Dec 14,
    2026 a gap went straight to the daily row: a market day starts at 10:00 UTC and the forecasts were made just after
    it, so a target in a morning gap was scored on the average of the 24 hours after it, another quantity (the two
    whole +3d sets of Dec 5 and 6, targets in the raid unlock: their bias read +0.10 and +0.15 log, +0.03 and +0.07
    bridged; research/studies/2026-12-14-forecast-calibration.md). The naive forecast to beat ("the price stays put") is the price known when the forecast was
    made: hourly snapshots at or before `made`, else the last market day that had closed by then.

    A forecast whose target found no actual yet (a gap in the snapshots, or a market day not closed yet) is kept in
    state/scored_until.json `pending` and tried again on later runs until `grace_hours` past its target; then it is
    counted under `unscored` (reason "no data", per horizon) and dropped. Before Dec 2, 2026 such forecasts were
    skipped for good, so the scorecard only ever saw the targets that had data (survivor bias).

    `ns` scores a shadow model's log the same way: "_v2" reads learn/forecasts_v2/, appends to learn/scores_v2/ and
    keeps its own state/scored_until_v2.json; the default "" is the live model's, unchanged. "_v3" also keeps v3's
    own columns (V3_SCORE_FIELDS) in its scores: what forecast_v3.fit_calibration reads back (v3_calibration)."""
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
    # each forecast has one target time; targets that fell in (until, now - 3h] are taken once, and the ones that
    # found no actual are retried from `pending` (never both: a pending target is at or before `until`)
    # the house's snapshot times: a gap is an hour no snapshot of any item was taken (the heartbeat slept), never an
    # item missing from snapshots that were taken (sold out or unlisted: REDTEAM 2026-12-14b, F1)
    snaps = pd.DatetimeIndex(sorted(hourly["ts"].unique())) if have_hourly else None
    state = store.read_json(f"state/scored_until{ns}.json", {}) or {}
    pending = set(state.get("pending") or [])
    unscored = dict(state.get("unscored") or {})
    hi = pd.Timestamp(now) - pd.Timedelta(hours=3)
    lo = pd.Timestamp(state["until"]) if state.get("until") else hi - pd.Timedelta(days=7)
    if hi <= lo and not pending:
        return pd.DataFrame()
    expire_before = pd.Timestamp(now) - pd.Timedelta(hours=grace_hours)
    # the last three months, plain or gzipped (a month is gzipped once it's over: Store.apply_retention)
    files = store.monthly_files(f"learn/forecasts{ns}", 3)
    out, still, seen = [], set(), set()
    expired: dict[str, int] = {}
    for f in files:
        for r in store.read_jsonl(f.relative_to(store.root).as_posix()):
            try:    # a row without its target, item or range is no forecast; it stopped every run's scoring
                t = pd.Timestamp(r["target"])
                int(r["item"]), float(r["median"]), float(r["p10"]), float(r["p90"])
                key = _fc_key(r)
            except (KeyError, TypeError, ValueError):
                continue
            if key in seen or not ((lo < t <= hi) or key in pending):
                continue
            seen.add(key)
            src, actual = "hourly", None
            if have_hourly:
                rows_i = hourly[hourly["item"] == r["item"]]
                sub = rows_i[rows_i["ts"].between(t - pd.Timedelta(hours=3), t + pd.Timedelta(hours=3))]
                # an item sold out around its target has rows without a price: no actual (a NaN one stopped the
                # learn step at round(), every run, since the window it retries never moved on)
                if sub["mkt"].notna().any():
                    actual = float(sub["mkt"].median())
                elif sub.empty and not rows_i.empty and not _seen(snaps, t, 3.0):
                    # no snapshot at all near the target (the heartbeat slept): bridge the gap from the snapshots on
                    # either side before falling back to the market day's average (forecast_calibration study)
                    v = bridge_actual(rows_i, t, bridge_hours)
                    if v is not None:
                        src, actual = "hourly_bridge", v
            if actual is None and dd is not None:
                v = dd.get((int(r["item"]), mday(t)))
                if v is not None and not pd.isna(v):
                    src, actual = "daily", float(v)
            if actual is None:
                if t < expire_before:
                    lab = str(r.get("label"))
                    expired[lab] = expired.get(lab, 0) + 1
                else:
                    still.add(key)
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
    # a pending forecast whose row is gone (its month file is no longer read) expires once past the grace period too
    for key in pending - seen:
        parts = key.split("|")
        try:
            t = pd.Timestamp(parts[3])
        except (IndexError, ValueError):
            t = expire_before - pd.Timedelta(hours=1)
        if t < expire_before:
            lab = parts[1] if len(parts) > 1 else "?"
            expired[lab] = expired.get(lab, 0) + 1
        else:
            still.add(key)
    if expired:
        by = dict(unscored.get("by_label") or {})
        for lab, n in expired.items():
            by[lab] = int(by.get(lab, 0)) + n
        unscored = {"reason": "no data", "total": int(unscored.get("total", 0)) + sum(expired.values()), "by_label": by}
    if out:
        from .store import SCORE_FIELDS
        if ns:
            keep = SCORE_FIELDS + (V3_SCORE_FIELDS if ns == "_v3" else ())
            store.append_monthly(f"learn/scores{ns}", [{k: r[k] for k in keep if k in r} for r in out], "target")
        else:   # a live v3 keeps its own columns too (its calibration reads them back); other engines have none
            keep = SCORE_FIELDS + V3_SCORE_FIELDS
            store.append_monthly("learn/scores", [{k: r[k] for k in keep if k in r} for r in out], "target")
    st = {"until": max(hi, lo).isoformat(), "pending": sorted(still)}
    if unscored:
        st["unscored"] = unscored
    store.write_json(f"state/scored_until{ns}.json", st)
    return pd.DataFrame(out)


def shadow_scorecard(live: list[dict] | None, shadow: list[dict] | None, market_day=None, model: str = "v2") -> dict:
    """The live model against its shadow (forecast.shadow), per horizon, on paired rows only: the same item, label and
    market day the forecast was made (`market_day`: timestamp -> 'YYYY-MM-DD'; UTC date without it), both scored.
    `miss` / `shadow_miss` are each model's median absolute % miss on those rows, `naive_miss` the stayed-put miss
    where both have one, `covered` / `shadow_covered` how often the actual fell inside each 10%-90% band, and
    `shadow_skill` > 0 means the shadow missed by less (1 - shadow median |log err| / live median |log err|)."""
    mday = market_day or _utc_day

    def keyed(rows):
        out = {}
        for r in rows or []:
            if r.get("log_err") is None or not r.get("made"):
                continue
            out.setdefault((int(r["item"]), str(r.get("label")), mday(pd.Timestamp(r["made"]).to_pydatetime())), r)
        return out

    a, b = keyed(live), keyed(shadow)
    pairs: dict[str, list] = {}
    for k in sorted(set(a) & set(b)):
        pairs.setdefault(k[1], []).append((a[k], b[k]))
    rows = []
    for label, ps in pairs.items():
        ea = np.array([abs(float(x["log_err"])) for x, _ in ps])
        eb = np.array([abs(float(y["log_err"])) for _, y in ps])
        nv = [abs(float(x["naive_err"])) for x, _ in ps if x.get("naive_err") is not None]
        hd = [float(x["h_days"]) for x, _ in ps if x.get("h_days") is not None]
        r = {"label": label, "h_days": float(np.median(hd)) if hd else None, "n": len(ps),
             "days": len({k[2] for k in set(a) & set(b) if k[1] == label}),
             "miss": round(float(math.expm1(np.median(ea))), 4), "shadow_miss": round(float(math.expm1(np.median(eb))), 4),
             "covered": round(float(np.mean([bool(x.get("covered")) for x, _ in ps])), 3),
             "shadow_covered": round(float(np.mean([bool(y.get("covered")) for _, y in ps])), 3),
             "shadow_skill": round(1 - float(np.median(eb)) / max(float(np.median(ea)), 1e-9), 3)}
        if nv:
            r["naive_miss"] = round(float(math.expm1(np.median(nv))), 4)
        rows.append(r)
    rows.sort(key=lambda r: r["h_days"] if r["h_days"] is not None else 999)
    return {"model": model, "rows": rows, "n": sum(r["n"] for r in rows), "days": max((r["days"] for r in rows), default=0)}


SHADOW_BLOCK_MIN = 3     # shadow_report: the shortest block of forecast days its bootstrap resamples (below)


def block_weights(D: int, L: int, reps: int, rng) -> np.ndarray:
    """A moving-block bootstrap over D days in order: `reps` x D counts of how often each day was drawn, from
    ceil(D / L) blocks of L consecutive days (cut to D). L = 1 is the plain bootstrap of days."""
    L = max(1, min(int(L), D))
    k = -(-D // L)
    starts = rng.integers(0, D - L + 1, size=(reps, k))
    idx = (starts[:, :, None] + np.arange(L)[None, None, :]).reshape(reps, -1)[:, :D]
    w = np.zeros((reps, D))
    np.add.at(w, (np.repeat(np.arange(reps), D), idx.ravel()), 1.0)
    return w


def shadow_block_days(h_days: float | None, days: int, block_min: int = SHADOW_BLOCK_MIN) -> int:
    """The block length (forecast days) of shadow_report's bootstrap for a horizon: at least `block_min`, and the
    horizon's length in days (a +7d forecast made on one day shares six days of its path with the next day's), but
    at most half the days there are (a block as long as the series resamples nothing)."""
    h = math.ceil(float(h_days)) if h_days is not None and np.isfinite(h_days) else 1
    return max(1, min(max(int(block_min), h), days // 2))


def shadow_report(live: list[dict] | None, shadow: list[dict] | None, market_day=None, model: str = "v3",
                  reps: int = 2000, level: float = 0.9, seed: int = 7, block_min: int = SHADOW_BLOCK_MIN) -> dict:
    """The live model against its shadow on paired scored rows (the same item, label and market day made, as in
    shadow_scorecard), per horizon and pooled: the weighted interval score of each (backtest.wis on log prices: the
    median and the 10-90 band in one number, lower is better) and their ratio shadow / live (sum over rows; < 1: the
    shadow is better), each model's coverage of its 10-90 band (target 80%), and the median |log error|. The ranges
    are day-clustered: whole forecast days (the market day made) are resampled `reps` times, since the forecasts of
    one day share its market move, in moving blocks of consecutive days (`block_days`: shadow_block_days), since
    neighbouring days do too: a +3d or +7d forecast shares most of its path with the next day's, and in v3's race
    (research/studies/2026-12-14-v3-shadow-readiness.md) even the +1d days' WIS ratios ran with a lag-1 correlation
    of about 0.7. Before Dec 14, 2026 the days were drawn one by one, which reads a range two to three times too
    narrow. `days_better`: forecast days on which the shadow's WIS sum was the lower."""
    from .backtest import wis

    mday = market_day or _utc_day

    def keyed(rows):
        out = {}
        for r in rows or []:
            try:
                if r.get("log_err") is None or not r.get("made"):
                    continue
                vals = [float(r[k]) for k in ("p10", "median", "p90", "actual")]
            except (KeyError, TypeError, ValueError):
                continue
            if min(vals) <= 0:
                continue
            out.setdefault((int(r["item"]), str(r.get("label")), mday(pd.Timestamp(r["made"]).to_pydatetime())),
                           (r, np.log(vals)))
        return out

    a, b = keyed(live), keyed(shadow)
    keys = sorted(set(a) & set(b))
    if not keys:
        return {"model": model, "rows": [], "n": 0, "days": 0}
    lab = np.array([k[1] for k in keys])
    day = np.array([k[2] for k in keys])
    la = np.array([a[k][1] for k in keys])
    lb = np.array([b[k][1] for k in keys])
    wa = wis(la[:, 0], la[:, 1], la[:, 2], la[:, 3])
    wb = wis(lb[:, 0], lb[:, 1], lb[:, 2], lb[:, 3])
    ca = ((la[:, 0] <= la[:, 3]) & (la[:, 3] <= la[:, 2])).astype(float)
    cb = ((lb[:, 0] <= lb[:, 3]) & (lb[:, 3] <= lb[:, 2])).astype(float)
    hd = {}
    for k in keys:
        h = a[k][0].get("h_days")
        if h is not None:
            hd.setdefault(k[1], float(h))
    rng = np.random.default_rng(seed)
    lo_q, hi_q = (1 - level) / 2 * 100, (1 + level) / 2 * 100

    def summarize(m, name, h_days):
        days, dc = np.unique(day[m], return_inverse=True)      # 'YYYY-MM-DD': in date order
        D = len(days)
        per = {v: np.bincount(dc, weights=x[m], minlength=D) for v, x in
               (("wa", wa), ("wb", wb), ("ca", ca), ("cb", cb), ("n", np.ones(len(wa))))}
        r = {"label": name, "h_days": hd.get(name), "n": int(m.sum()), "days": D,
             "wis": round(float(wa[m].mean()), 4), "shadow_wis": round(float(wb[m].mean()), 4),
             "wis_ratio": round(float(wb[m].sum() / max(wa[m].sum(), 1e-12)), 4),
             "covered": round(float(ca[m].mean()), 3), "shadow_covered": round(float(cb[m].mean()), 3),
             "miss": round(float(np.median(np.abs(la[m, 3] - la[m, 1]))), 4),
             "shadow_miss": round(float(np.median(np.abs(lb[m, 3] - lb[m, 1]))), 4),
             "days_better": int((per["wb"] < per["wa"]).sum())}
        if D >= 2:
            r["block_days"] = shadow_block_days(h_days, D, block_min)
            w = block_weights(D, r["block_days"], reps, rng)
            with np.errstate(divide="ignore", invalid="ignore"):
                ratio = (w @ per["wb"]) / (w @ per["wa"])
                cova, covb = (w @ per["ca"]) / (w @ per["n"]), (w @ per["cb"]) / (w @ per["n"])
            for key, v in (("wis_ratio_range", ratio), ("covered_range", cova), ("shadow_covered_range", covb)):
                v = v[np.isfinite(v)]
                r[key] = [round(float(x), 4) for x in np.percentile(v, [lo_q, hi_q])] if len(v) else None
        return r

    rows = [summarize(lab == x, x, hd.get(x)) for x in np.unique(lab)]
    rows.sort(key=lambda r: r["h_days"] if r["h_days"] is not None else 999)
    if len(rows) > 1:
        hmax = max((r["h_days"] for r in rows if r["h_days"] is not None), default=None)
        rows.append(summarize(np.ones(len(keys), dtype=bool), "all", hmax))
    return {"model": model, "rows": rows, "n": len(keys), "days": int(len(np.unique(day))), "level": level}


def shadow_report_text(rep: dict) -> str:
    """shadow_report as a plain table for the terminal (wowgold forecast shadow-report)."""
    if not rep.get("rows"):
        return f"shadow {rep.get('model')}: no paired scored forecasts yet"

    def rng(v, pct=False):
        if not v:
            return "-"
        return f"{v[0]:.0%}-{v[1]:.0%}" if pct else f"{v[0]:.3f}-{v[1]:.3f}"

    pc = f"{rep.get('level', 0.9):.0%}"
    out = [f"live vs shadow {rep['model']}: {rep['n']} paired forecasts over {rep['days']} forecast days "
           f"(ranges {pc}, forecast days resampled in blocks of consecutive days)",
           "horizon     n  days  WIS live  WIS shadow  ratio  (range)        inside live  (range)    "
           "inside shadow (range)    days better  block"]
    for r in rep["rows"]:
        out.append(f"{r['label']:<8}{r['n']:>6}{r['days']:>6}  {r['wis']:>8.4f}  {r['shadow_wis']:>10.4f}  "
                   f"{r['wis_ratio']:.3f}  ({rng(r.get('wis_ratio_range'))})  "
                   f"{r['covered']:>6.0%}  ({rng(r.get('covered_range'), True)})  "
                   f"{r['shadow_covered']:>6.0%}  ({rng(r.get('shadow_covered_range'), True)})  "
                   f"{r['days_better']}/{r['days']}  {r.get('block_days', '-')}")
    out.append("ratio < 1: the shadow scored better (weighted interval score on log prices, lower is better); "
               "inside: share of actuals in the 10-90 band, target 80%.")
    return "\n".join(out)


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
                # `miss` above is over every scored row; `miss_paired` is the forecast's miss on exactly the rows
                # `naive_miss` uses, the pair `skill` compares
                r["miss_paired"] = round(float(math.expm1(e[both].abs().median())), 4)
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


def scorecard_by_tag(scores: pd.DataFrame | list[dict] | None, tags_of, min_n: int = 40, min_days: int = 4,
                     market_day=None) -> dict:
    """Which kinds of goods the forecasts get right: per demand tag and horizon, on the scored rows that also have a
    stayed-put price, the typical miss of each, the bias, and `gain`, the mean of (|stayed-put error| - |forecast
    error|) in log points with its 90% ranges (research_stats.day_cluster_ci: items and forecast days resampled
    together, and a t-interval on the per-day means). Gain above zero: the forecast beat standing still on that tag.
    The tags carry the assumptions (event priors, drifts), so a tag whose gain is below zero with its range under
    zero is an assumption costing accuracy. `tags_of(item) -> set[str]`. Rows need at least `min_n` scores on
    `min_days` forecast days; `verdict` per row: "helps", "hurts" or "unclear" (the two-way range decides)."""
    from .research_stats import day_cluster_ci, mean_stat

    df = pd.DataFrame(scores) if not isinstance(scores, pd.DataFrame) else scores.copy()
    if df is None or df.empty or "log_err" not in df or "naive_err" not in df:
        return {"rows": []}
    df["log_err"] = pd.to_numeric(df["log_err"], errors="coerce")
    df["naive_err"] = pd.to_numeric(df["naive_err"], errors="coerce")
    df = df.dropna(subset=["log_err", "naive_err", "item", "made"])
    if df.empty:
        return {"rows": []}
    mday = market_day or _utc_day
    df["day"] = [mday(pd.Timestamp(t).to_pydatetime()) for t in df["made"]]
    df["gain"] = df["naive_err"].abs() - df["log_err"].abs()
    tags = {int(i): set(tags_of(int(i)) or ()) for i in df["item"].unique()}
    rows = []
    for tag in sorted({t for ts in tags.values() for t in ts}):
        g = df[df["item"].map(lambda i, t=tag: t in tags[int(i)])]
        for label, gg in g.groupby("label"):
            if len(gg) < min_n or gg["day"].nunique() < min_days:
                continue
            with np.errstate(invalid="ignore", divide="ignore"):     # a two-way draw can weigh every row 0
                res = day_cluster_ci(gg["item"].astype(int).to_numpy(), gg["day"].to_numpy(), mean_stat(gg["gain"].to_numpy()))
            two = res["two_way_range"]
            verdict = "unclear" if two is None else "helps" if two[0] > 0 else "hurts" if two[1] < 0 else "unclear"
            rows.append({"tag": tag, "label": str(label), "n": int(len(gg)), "items": int(gg["item"].nunique()),
                         "days": int(res["days"]),
                         "miss": round(float(math.expm1(gg["log_err"].abs().median())), 4),
                         "naive_miss": round(float(math.expm1(gg["naive_err"].abs().median())), 4),
                         "bias": round(float(math.expm1(gg["log_err"].median())), 4),
                         "gain": round(res["estimate"], 4),
                         "gain_range": [round(x, 4) for x in two] if two else None,
                         "verdict": verdict})
    rows.sort(key=lambda r: (r["gain"]))
    return {"rows": rows, "hurts": [f"{r['tag']} {r['label']}" for r in rows if r["verdict"] == "hurts"]}
