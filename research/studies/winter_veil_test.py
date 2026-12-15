#!/usr/bin/env python3
"""A prospective, pre-registered test of the Winter Veil priors (frozen Dec 14, 2026, before the holiday opens).

Write-up and the rules this script carries out: research/studies/2026-12-14-winter-veil-preregistration.md.
Nothing about Winter Veil on Forever had been observed when this was frozen: the event (config/calendar.yaml
`winter-veil-2026`) opens 2026-12-15T14:00Z and ends 2027-01-02T14:00Z.

Two modes:
  --freeze   reads the data branch copy (daily rows, market days up to the freeze), the repo's config (priors,
             calendar, universe; read, never changed) and writes research/studies/winter-veil-2026/frozen.yaml:
             every good's base value per house, its predicted log move and 80% band per read window from the live
             engine's priors, the same with the Winter Veil events taken out ("no_veil"), a no_change baseline, and
             the analyst's own call (a separate, labelled column). Derived numbers only.
  --score    (run on or after 2027-01-07 10:00 UTC, when the after window's last market day has closed) reads the
             same daily rows, checks the frozen base values against them, and writes
             research/studies/winter-veil-2026/scored.yaml (and prints it): log WIS against no_change, coverage of
             the 80% bands, sign of the move, and the verdict by the frozen rule.

The outcome (one per house, good and window). A good's price on a market day is its daily row's `min_med` (the
median of the day's hourly lowest buyouts) when it was listed in MIN_OBS+ snapshots and the house had DAY_SNAPS+
snapshots that day. Its window value is the median over the window's priced days (MIN_WINDOW_DAYS+ of them), its
base value the same over BASE_DAYS (MIN_BASE_DAYS+). y_raw = log(window / base). The house control (trade goods of
level 35+ with no tag of any event in play: event_study.control_good; 20+ units listed in the base, priced on every
base day) moves by the median y_raw of its goods priced in the window; a good's outcome is y = y_raw - that.

The forecasts (per house, good and window; all frozen):
  priors    the engine's event effect (forecast.item_effect: strongest tag per event, summed over the calendar's
            events and the Faire occurrences, as forecast_items with forecast.recurring_events on) averaged over the
            window's hours less its average over the base's hours, plus the tags' weekly drift
            (Priors.weekly_drift) over the days between, less the same for the house control (median over its goods).
            80% band: the legacy engine formula, band_scale * sqrt(rw^2 h + noise^2 + eff_sd^2) * 1.2816, rw and
            noise from the good's own day-to-day volatility against the control on the freeze's days (shrunk to the
            house median by VOL_SHRINK, as the engine), eff_sd = forecast.effect_change_sd from base to window.
  no_veil   the same with winter-veil-2026 and winter-veil-gifts-2026 removed: isolates the Winter Veil part.
  no_change 0, band band_scale * sqrt(rw^2 h + noise^2) * 1.2816 (the same band with no event term).
  analyst   ANALYST'S OWN CALL, not the repo's priors (see the write-up): a point and an 80% band per good/window.

Run:
  cp -r /tmp/datastore /tmp/ds_veil
  WOWGOLD_DATA=/tmp/ds_veil PYTHONPATH=src python research/studies/winter_veil_test.py --data /tmp/ds_veil --freeze
  WOWGOLD_DATA=/tmp/ds_veil PYTHONPATH=src python research/studies/winter_veil_test.py --data /tmp/ds_veil --score
"""
from __future__ import annotations

import argparse
import glob
import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "src"))
from wowgold import event_study as es  # noqa: E402
from wowgold.backtest import wis  # noqa: E402

OUT_DIR = HERE / "winter-veil-2026"
HOUSES = [111, 113, 114, 116, 117, 120, 124]       # the seven Normal houses; 114 is the owner's
VEIL_IDS = ("winter-veil-2026", "winter-veil-gifts-2026")
VEIL_START = datetime(2026, 12, 15, 14, tzinfo=timezone.utc)
FREEZE_NOW = datetime(2026, 12, 14, 10, tzinfo=timezone.utc)   # the base's end: the start of market day Dec 14


def _days(a: str, b: str) -> list[str]:
    d0, d1 = pd.Timestamp(a), pd.Timestamp(b)
    return [(d0 + pd.Timedelta(days=k)).date().isoformat() for k in range((d1 - d0).days + 1)]


BASE_DAYS = _days("2026-12-10", "2026-12-13")      # closed market days after the Dec 9 unlock night, before the veil
ALT_BASE_DAYS = _days("2026-12-03", "2026-12-06")  # sensitivity: after the Dec 1 hotfix, before the Faire and raid week
VOL_DAYS = _days("2026-12-01", "2026-12-13")       # the good's day-to-day volatility (bands) and the houses' rho
WINDOWS = {
    "R1": _days("2026-12-16", "2026-12-19"),        # days +0.8 to +4.8: the prior's peak (day +3)
    "R2": _days("2026-12-22", "2026-12-26"),        # +6.8 to +11.8: decaying, gifts from Dec 25
    "R3": _days("2026-12-30", "2027-01-01"),        # +14.8 to +17.8: the holiday's last days
    "after": _days("2027-01-03", "2027-01-06"),     # +18.8 to +22.8: after the end (Jan 2 14:00); Faire from Jan 4
}
HEADLINE = ("R1", "R2")                             # the windows where the prior puts +0.15 or more on its tag
DAY_SNAPS = 12          # a house-day counts when it had this many snapshots (the Mac sleeps: nothing is collected)
MIN_OBS = 6             # a good is priced on a day when listed in this many of its snapshots
MIN_BASE_DAYS = 2
MIN_WINDOW_DAYS = 2
MEMBER_MIN_QTY = 20     # stackable goods: units listed in the base (gear: 1+)
Z80 = 1.2816
MIN_HOUSES = 4          # a verdict needs this many houses scored
SIGN_MIN_PRED = 0.05    # the sign is read for forecasts that move by this much or more
GROUPS = ("winter_veil", "raid_consumable", "control")

# ANALYST'S OWN CALL (frozen Dec 14, 2026; not the repo's priors, never fed into config). Log move against the house
# control from the base (Dec 10-13): (point, 80% lo, 80% hi). Reasons in the write-up, "The analyst's own call".
ANALYST = {
    "Small Egg": {"R1": (0.30, -0.25, 0.90), "R2": (0.10, -0.50, 0.70), "R3": (-0.30, -1.00, 0.30),
                  "after": (-0.50, -1.20, 0.10)},
    "Ice Cold Milk": {"R1": (0.0, -0.45, 0.45), "R2": (0.0, -0.45, 0.45), "R3": (-0.10, -0.55, 0.35),
                      "after": (-0.10, -0.55, 0.35)},
    "Holiday Spices": {"R1": (0.0, -0.5, 0.5), "R2": (0.0, -0.5, 0.5), "R3": (0.0, -0.5, 0.5),
                       "after": (0.0, -0.5, 0.5)},
}
# The gifts (Dec 25 on) have no prior; the analyst's call: new supply on every character, so by the after window
# each one sits at least 30% under its first two listed days (log move <= ANALYST_GIFTS). Descriptive, no verdict.
GIFT_NAMES = {"Green Helper Box", "Red Helper Box", "Jingling Bell", "Snowman Kit", "Schematic: Snowmaster 9000",
              "Pattern: Gloves of the Greatfather", "Pattern: Green Holiday Shirt",
              "Formula: Enchant Weapon - Winter's Might", "Recipe: Elixir of Frost Power", "Plans: Edge of Winter"}
ANALYST_GIFTS = math.log(0.7)
ANALYST_CONTROL = {"R1": (0.02, -0.06, 0.10), "R2": (0.04, -0.06, 0.14), "R3": (0.03, -0.08, 0.14),
                   "after": (0.0, -0.10, 0.10)}  # the house control's own raw move (holiday play time)
ANALYST_RAID = {"R1": (-0.04, -0.15, 0.07), "R2": (-0.07, -0.20, 0.06), "R3": (-0.08, -0.22, 0.06),
                "after": (-0.08, -0.24, 0.08)}  # the raid consumable basket (median good) against the control


# ------------------------------------------------------------------ data
def load_daily(data: Path, house: int) -> pd.DataFrame:
    parts = []
    for f in sorted(glob.glob(str(Path(data) / "daily" / str(house) / "*.csv*"))):
        parts.append(pd.read_csv(f, usecols=["day", "item", "obs", "min_med", "qty_avg"],
                                 dtype={"item": "int64"}))
    if not parts:
        return pd.DataFrame(columns=["day", "item", "obs", "min_med", "qty_avg"])
    d = pd.concat(parts, ignore_index=True)
    d["day"] = d["day"].astype(str)
    return d.drop_duplicates(["day", "item"], keep="last")


def price_table(d: pd.DataFrame, days: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(price, qty): item x day for `days`, NaN where the good was not priced or the house-day not covered."""
    d = d[d["day"].isin(days)]
    snaps = d.groupby("day")["obs"].max()
    ok = set(snaps[snaps >= DAY_SNAPS].index)
    d = d[d["day"].isin(ok) & (pd.to_numeric(d["obs"], errors="coerce") >= MIN_OBS)
          & (pd.to_numeric(d["min_med"], errors="coerce") > 0)]
    px = d.pivot_table(index="item", columns="day", values="min_med", aggfunc="first")
    qt = d.pivot_table(index="item", columns="day", values="qty_avg", aggfunc="first")
    cols = [c for c in days]
    return px.reindex(columns=cols).astype(float), qt.reindex(columns=cols).astype(float)


def window_value(px: pd.DataFrame, days: list[str], min_days: int) -> pd.Series:
    """Median over the window's priced days, for goods with `min_days`+ of them."""
    w = px.reindex(columns=days)
    n = w.notna().sum(axis=1)
    return w.median(axis=1).where(n >= min_days).dropna()


# ------------------------------------------------------------------ engine predictions
def engine_events(calendar, priors, drop: tuple[str, ...] = ()) -> list:
    """The calendar's events from 60 days before the base to the after window, recurring ones with a prior."""
    from wowgold.forecast import event_types_of
    t0 = datetime(2026, 10, 1, tzinfo=timezone.utc)
    t1 = datetime(2027, 1, 31, tzinfo=timezone.utc)
    out = []
    for e in calendar.occurrences(t0, t1, include_recurring=True):
        if e.id in drop:
            continue
        if e.recurring and not any(priors.tag_profiles(t) for t in event_types_of(e)):
            continue
        out.append(e)
    return out


def market_hours(days: list[str]) -> list[datetime]:
    """Every hour (on the half hour) of the market days (10:00 UTC to 10:00 UTC the next day)."""
    out = []
    for d in days:
        t = datetime.fromisoformat(d).replace(hour=10, minute=30, tzinfo=timezone.utc)
        out.extend(t + timedelta(hours=k) for k in range(24))
    return out


def mid(days: list[str]) -> datetime:
    return datetime.fromisoformat(days[0]).replace(hour=10, tzinfo=timezone.utc) + timedelta(days=len(days) / 2)


LAUNCH = datetime(2026, 11, 4, 22, tzinfo=timezone.utc)


def drift_between(priors, tags: set[str], a: datetime, b: datetime) -> float:
    """Sum of the daily drift (weekly / 7) over the whole days from a to b (signed)."""
    sgn, (a, b) = (1.0, (a, b)) if b >= a else (-1.0, (b, a))
    total, t = 0.0, a
    while t < b:
        step = min(timedelta(days=1), b - t)
        weeks = (t - LAUNCH).total_seconds() / 86400 / 7
        total += priors.weekly_drift(tags, weeks) * step.total_seconds() / 86400 / 7
        t += step
    return sgn * total


def engine_move(priors, events, tags: set[str], base_days: list[str], win_days: list[str]) -> tuple[float, float]:
    """(predicted raw log move from the base to the window, eff_sd): mean effect over the window's hours less the
    base's, plus drift between the midpoints; eff_sd = effect_change_sd from base mid to window mid."""
    from wowgold.forecast import effect_change_sd, item_effect
    def avg(days):
        return float(np.mean([item_effect(tags, events, priors, t)[0] for t in market_hours(days)]))
    m = avg(win_days) - avg(base_days) + drift_between(priors, tags, mid(base_days), mid(win_days))
    return m, effect_change_sd(tags, events, priors, mid(base_days), mid(win_days))


def band_sd(vol: float, vol_med: float, h_days: float, eff_sd: float, band_scale: float, vol_shrink: float) -> float:
    """The legacy engine's log sd (forecast_items, model legacy): shrunk volatility, 8%/day random walk, the rest
    a constant spread, the event's sd in quadrature, times band_scale."""
    v = vol if vol is not None and np.isfinite(vol) else vol_med
    v = min(max(v, 0.02), 0.8)
    v = math.sqrt(vol_shrink * v ** 2 + (1 - vol_shrink) * vol_med ** 2)
    rw = min(v, 0.08)
    noise = math.sqrt(max(v ** 2 - rw ** 2, 0.0))
    return band_scale * math.sqrt(rw ** 2 * max(h_days, 0.25) + noise ** 2 + eff_sd ** 2)


# ------------------------------------------------------------------ scoring (pure: tests/test_winter_veil_test.py)
def score_rows(rows: list[dict]) -> pd.DataFrame:
    """rows: house, group, good, window, y (outcome), and per forecast f in (priors, no_veil, no_change, analyst)
    f_med, f_lo, f_hi (80%). Adds f_wis (backtest.wis on the log scale), f_cov (lo <= y <= hi)."""
    df = pd.DataFrame(rows)
    for f in ("priors", "no_veil", "no_change", "analyst"):
        if f"{f}_med" not in df:
            continue
        med, lo, hi = (pd.to_numeric(df[f"{f}_{k}"], errors="coerce") for k in ("med", "lo", "hi"))
        has = med.notna() & df["y"].notna()
        df[f"{f}_wis"] = np.where(has, wis(lo, med, hi, df["y"]), np.nan)
        df[f"{f}_cov"] = np.where(has, ((df["y"] >= lo) & (df["y"] <= hi)).astype(float), np.nan)
    return df


def house_rho_days(paths: dict[int, pd.Series]) -> float:
    """Median pairwise correlation across houses of a group's daily changes on the freeze's days (common shocks)."""
    ch = pd.DataFrame({h: s.diff() for h, s in paths.items()}).dropna()
    if len(ch) < 5 or ch.shape[1] < 3:
        return float("nan")
    c = ch.corr().values
    iu = np.triu_indices_from(c, 1)
    return float(np.nanmedian(c[iu]))


def summarize(df: pd.DataFrame, rho: dict | None = None, model: str = "priors", ref: str = "no_change") -> list[dict]:
    """Per group and window: the pooled WIS ratio model/ref, the houses' log ratios as replicates (a 90% t interval
    widened by the design effect with the group's rho), pooled 80% coverage of `model`, the sign record, the
    verdict by the frozen rule."""
    out = []
    for (g, w), d in df.groupby(["group", "window"], sort=False):
        d = d[d[f"{model}_wis"].notna() & d[f"{ref}_wis"].notna()]
        r = {"group": g, "window": w, "model": model, "ref": ref, "n": int(len(d)),
             "houses": int(d["house"].nunique()) if len(d) else 0}
        if not len(d):
            r["verdict"] = "NO DATA"
            out.append(r)
            continue
        r["pred_mean"] = round(float(d[f"{model}_med"].mean()), 4)
        r["y_mean"] = round(float(d["y"].mean()), 4)
        r["y_median"] = round(float(d["y"].median()), 4)
        r["wis_model"] = round(float(d[f"{model}_wis"].mean()), 4)
        r["wis_ref"] = round(float(d[f"{ref}_wis"].mean()), 4)
        r["ratio"] = round(r["wis_model"] / r["wis_ref"], 4) if r["wis_ref"] > 0 else None
        r["coverage"] = round(float(d[f"{model}_cov"].mean()), 3)
        r["coverage_ref"] = round(float(d[f"{ref}_cov"].mean()), 3)
        hl = d.groupby("house").apply(lambda x: math.log(max(x[f"{model}_wis"].mean(), 1e-9)
                                                        / max(x[f"{ref}_wis"].mean(), 1e-9)), include_groups=False)
        a = es.across(list(hl.values), (rho or {}).get(g, float("nan")))
        r["log_ratio"] = {k: round(float(v), 4) for k, v in a.items() if isinstance(v, (int, float))}
        s = d[d[f"{model}_med"].abs() >= SIGN_MIN_PRED]
        if len(s):
            by_h = s.groupby("house").apply(lambda x: float((np.sign(x["y"]) == np.sign(x[f"{model}_med"])).mean()),
                                            include_groups=False)
            r["sign_right_houses"] = int((by_h > 0.5).sum())
            r["sign_wrong_houses"] = int((by_h < 0.5).sum())
            r["sign_houses"] = int(len(by_h))
        r["verdict"] = verdict(r)
        out.append(r)
    return out


def verdict(r: dict) -> str:
    """The frozen rule for one group x window (write-up, "What counts as right or wrong"):
    NO TEST   the model predicts no move (|mean prediction| < 0.02: it is the reference), or under MIN_HOUSES houses;
    WRONG     the houses' log WIS ratio interval (design effect) lies above 0, or pooled 80% coverage < 0.50;
    RIGHT     that interval lies below 0, pooled coverage >= 0.65, and the sign is right on more houses than wrong;
    UNDECIDED otherwise."""
    if r.get("houses", 0) < MIN_HOUSES:
        return "NO TEST (houses)"
    if abs(r.get("pred_mean", 0.0)) < 0.02:
        return "NO TEST (no move predicted)"
    lr = r.get("log_ratio") or {}
    lo, hi = lr.get("lo_deff"), lr.get("hi_deff")
    cov = r.get("coverage", float("nan"))
    if (lo is not None and lo > 0) or cov < 0.50:
        return "WRONG"
    sign_ok = r.get("sign_right_houses", 0) > r.get("sign_wrong_houses", 0) if "sign_houses" in r else True
    if hi is not None and hi < 0 and cov >= 0.65 and sign_ok:
        return "RIGHT"
    return "UNDECIDED"


def headline(summary: list[dict]) -> str:
    """Against no_change: the Winter Veil priors are RIGHT when the winter_veil group is RIGHT in both headline windows, WRONG when it
    is WRONG in either, otherwise UNDECIDED (NO DATA when neither window could be scored)."""
    v = [r["verdict"] for r in summary if r["group"] == "winter_veil" and r["window"] in HEADLINE
         and r.get("model") == "priors" and r.get("ref", "no_change") == "no_change"]
    if not v or all(x.startswith("NO") for x in v):
        return "NO DATA"
    if any(x == "WRONG" for x in v):
        return "WRONG"
    if len(v) == len(HEADLINE) and all(x == "RIGHT" for x in v):
        return "RIGHT"
    return "UNDECIDED"


def basket_rows(member_y: dict, frozen_baskets: dict) -> list[dict]:
    """One row per basket, house and window: y = the median outcome of the members priced in the window (a third of
    them and 3 or more, else no outcome); the forecasts are the frozen basket's.
    member_y: {(basket, house, window): [outcomes of the priced members]}."""
    out = []
    for g, per_house in frozen_baskets.items():
        for h, b in per_house.items():
            n_all = len(b["members"])
            for w, fc in b["windows"].items():
                ys = [y for y in member_y.get((g, int(h), w), []) if y is not None and np.isfinite(y)]
                y = float(np.median(ys)) if len(ys) >= max(3, n_all // 3) else float("nan")
                out.append({"house": int(h), "group": f"{g} basket", "good": f"{g} basket", "window": w,
                            "y": y, "n_members": len(ys), **fc})
    return out


# ------------------------------------------------------------------ freeze / score
def setup(data: Path):
    from wowgold.calendar import Calendar
    from wowgold.forecast import Priors
    from wowgold.store import Store
    from wowgold.universe import Universe
    store = Store(data, data / ".cache")
    meta = store.load_items_meta()
    uni = Universe.load(REPO / "config" / "universe.yaml")
    uni.resolve(meta)
    priors = Priors.load(REPO / "config" / "priors.yaml")
    cal = Calendar.load(REPO / "config" / "calendar.yaml")
    return meta, uni, priors, cal


def group_of(tags: set[str]) -> str | None:
    if tags & {"holiday_winter_veil", "winter_veil_cooking"}:
        return "winter_veil"
    if "raid_consumable" in tags:
        return "raid_consumable"
    return None


def excluded(priors, events) -> set[str]:
    """Every tag with a profile in an event in play (base to after window): none of them may be in the control."""
    from wowgold.forecast import event_types_of
    out = set()
    for e in events:
        for t in event_types_of(e):
            out |= set(priors.tag_profiles(t))
    return out | {"event_driven"}


def freeze(data: Path) -> dict:
    from wowgold.forecast import BAND_SCALE, VOL_SHRINK
    meta, uni, priors, cal = setup(data)
    ev_all = engine_events(cal, priors)
    ev_noveil = engine_events(cal, priors, drop=VEIL_IDS)
    excl = excluded(priors, ev_all)
    name = {int(i): (m.get("name") or "") for i, m in meta.items()}
    stack = {int(i): bool(m.get("stackable")) for i, m in meta.items()}
    tag_cache: dict[int, set] = {}

    def tg(i):
        if i not in tag_cache:
            tag_cache[i] = uni.tags_for(int(i), meta)
        return tag_cache[i]

    pred_cache: dict = {}

    def pred(i, base_days, w):
        k = (frozenset(tg(i)), tuple(base_days), w)
        if k not in pred_cache:
            p = engine_move(priors, ev_all, tg(i), base_days, WINDOWS[w])
            q = engine_move(priors, ev_noveil, tg(i), base_days, WINDOWS[w])
            pred_cache[k] = (p, q)
        return pred_cache[k]

    houses, baskets, rho_paths = {}, {"raid_consumable": {}}, {g: {} for g in GROUPS}
    for h in HOUSES:
        d = load_daily(data, h)
        px, qt = price_table(d, sorted(set(VOL_DAYS) | set(BASE_DAYS) | set(ALT_BASE_DAYS)))
        base = window_value(px, BASE_DAYS, MIN_BASE_DAYS)
        alt = window_value(px, ALT_BASE_DAYS, MIN_BASE_DAYS)
        bq = qt.reindex(columns=BASE_DAYS).median(axis=1)
        full = px.reindex(columns=BASE_DAYS).notna().all(axis=1)
        ctrl = [int(i) for i in base.index if full.get(i, False) and bq.get(i, 0) >= es.CONTROL_MIN_QTY
                and es.control_good(meta.get(int(i)), tg(int(i)), name.get(int(i), ""), excl)]
        # daily paths against the base, the control's median, the goods' volatility against the control
        lp = np.log(px.reindex(columns=VOL_DAYS))
        ctrl_path = (lp.loc[ctrl].sub(np.log(base.loc[ctrl]), axis=0)).median(axis=0)
        rel = lp.sub(ctrl_path, axis=1)
        vols = rel.diff(axis=1).std(axis=1, ddof=1).where(rel.diff(axis=1).notna().sum(axis=1) >= 6)
        goods = {}
        for i in base.index:
            i = int(i)
            g = group_of(tg(i))
            if g is None:
                continue
            liquid = bq.get(i, 0) >= MEMBER_MIN_QTY if stack.get(i, True) else bq.get(i, 0) >= 1
            if not liquid and g != "winter_veil":
                continue
            goods[i] = g
        vol_med = float(np.nanmedian(vols.reindex(list(goods) + ctrl).values)) if goods or ctrl else 0.15
        # the control's own predicted move (median over its goods): taken off every good's prediction
        ctrl_pred = {}
        for bname, bdays in (("base", BASE_DAYS), ("alt_base", ALT_BASE_DAYS)):
            for w in WINDOWS:
                ctrl_pred[(bname, w)] = (
                    float(np.median([pred(c, bdays, w)[0][0] for c in ctrl])) if ctrl else 0.0,
                    float(np.median([pred(c, bdays, w)[1][0] for c in ctrl])) if ctrl else 0.0)
        rows = {}
        for i, g in sorted(goods.items()):
            if g != "winter_veil":      # the raid consumables are scored as one basket (below): base values only
                continue
            rec = {"name": name.get(i, str(i)), "group": g, "base": round(float(base[i]), 1),
                   "alt_base": round(float(alt[i]), 1) if i in alt.index else None,
                   "base_qty": round(float(bq.get(i, 0) or 0), 1),
                   "vol": round(float(vols.get(i)), 4) if pd.notna(vols.get(i)) else None, "windows": {}}
            for w, wd in WINDOWS.items():
                h_days = (mid(wd) - FREEZE_NOW).total_seconds() / 86400
                fc = {}
                for bname, bdays in (("base", BASE_DAYS), ("alt_base", ALT_BASE_DAYS)):
                    (pm, psd), (qm, qsd) = pred(i, bdays, w)
                    cp, cq = ctrl_pred[(bname, w)]
                    sd_p = band_sd(vols.get(i), vol_med, h_days, psd, BAND_SCALE, VOL_SHRINK)
                    sd_q = band_sd(vols.get(i), vol_med, h_days, qsd, BAND_SCALE, VOL_SHRINK)
                    sd_n = band_sd(vols.get(i), vol_med, h_days, 0.0, BAND_SCALE, VOL_SHRINK)
                    pre = "" if bname == "base" else "alt_"
                    fc.update({f"{pre}priors_med": round(pm - cp, 4), f"{pre}priors_lo": round(pm - cp - Z80 * sd_p, 4),
                               f"{pre}priors_hi": round(pm - cp + Z80 * sd_p, 4),
                               f"{pre}no_veil_med": round(qm - cq, 4), f"{pre}no_veil_lo": round(qm - cq - Z80 * sd_q, 4),
                               f"{pre}no_veil_hi": round(qm - cq + Z80 * sd_q, 4),
                               f"{pre}no_change_med": 0.0, f"{pre}no_change_lo": round(-Z80 * sd_n, 4),
                               f"{pre}no_change_hi": round(Z80 * sd_n, 4)})
                an = ANALYST.get(name.get(i, ""), {}).get(w)
                if an:
                    fc.update({"analyst_med": an[0], "analyst_lo": an[1], "analyst_hi": an[2]})
                rec["windows"][w] = fc
            rows[i] = rec
        # the raid consumable basket: the median member; the event part fully shared, the noise diversified
        mem = [i for i, g in goods.items() if g == "raid_consumable"]
        if mem:
            bpath = rel.loc[mem].sub(rel.loc[mem].mean(axis=1), axis=0).median(axis=0)
            bvol = float(bpath.diff().std(ddof=1))
            bw = {}
            for w, wd in WINDOWS.items():
                h_days = (mid(wd) - FREEZE_NOW).total_seconds() / 86400
                ps = [pred(i, BASE_DAYS, w) for i in mem]
                pm = float(np.median([p[0][0] for p in ps]))
                psd = float(np.median([p[0][1] for p in ps]))
                qm = float(np.median([p[1][0] for p in ps]))
                qsd = float(np.median([p[1][1] for p in ps]))
                cp, cq = ctrl_pred[("base", w)]
                # the basket's own noise: the legacy formula on the day-to-day sd of its median path against the
                # control on the freeze's days (common moves of its goods do not diversify away)
                sp = band_sd(bvol, bvol, h_days, psd, BAND_SCALE, 1.0)
                sq = band_sd(bvol, bvol, h_days, qsd, BAND_SCALE, 1.0)
                sn = band_sd(bvol, bvol, h_days, 0.0, BAND_SCALE, 1.0)
                an = ANALYST_RAID[w]
                bw[w] = {"priors_med": round(pm - cp, 4), "priors_lo": round(pm - cp - Z80 * sp, 4),
                         "priors_hi": round(pm - cp + Z80 * sp, 4), "no_veil_med": round(qm - cq, 4),
                         "no_veil_lo": round(qm - cq - Z80 * sq, 4), "no_veil_hi": round(qm - cq + Z80 * sq, 4),
                         "no_change_med": 0.0, "no_change_lo": round(-Z80 * sn, 4), "no_change_hi": round(Z80 * sn, 4),
                         "analyst_med": an[0], "analyst_lo": an[1], "analyst_hi": an[2]}
            baskets["raid_consumable"][h] = {"members": {int(i): round(float(base[i]), 1) for i in sorted(mem)},
                                             "vol_daily": round(bvol, 4), "windows": bw}
        # the control's own raw move: priors say its drift; no_change 0; the analyst's call
        cw = {}
        cvol = ctrl_path.diff().std(ddof=1) if ctrl else 0.03
        for w, wd in WINDOWS.items():
            h_days = (mid(wd) - FREEZE_NOW).total_seconds() / 86400
            s = BAND_SCALE * math.sqrt(min(cvol, 0.08) ** 2 * h_days + 0.02 ** 2)
            cp, _ = ctrl_pred[("base", w)]
            an = ANALYST_CONTROL[w]
            cw[w] = {"priors_med": round(cp, 4), "priors_lo": round(cp - Z80 * s, 4), "priors_hi": round(cp + Z80 * s, 4),
                     "no_veil_med": round(ctrl_pred[("base", w)][1], 4),
                     "no_veil_lo": round(ctrl_pred[("base", w)][1] - Z80 * s, 4),
                     "no_veil_hi": round(ctrl_pred[("base", w)][1] + Z80 * s, 4),
                     "no_change_med": 0.0, "no_change_lo": round(-Z80 * s, 4), "no_change_hi": round(Z80 * s, 4),
                     "analyst_med": an[0], "analyst_lo": an[1], "analyst_hi": an[2]}
        houses[h] = {"control": {"members": sorted(ctrl), "base": {int(c): round(float(base[c]), 1) for c in ctrl},
                                 "vol_daily": round(float(cvol), 4), "windows": cw},
                     "vol_med": round(vol_med, 4), "goods": rows,
                     "base_days_covered": [c for c in BASE_DAYS if px[c].notna().any()] if len(px) else []}
        for g in ("winter_veil", "raid_consumable"):
            ids = [i for i, gg in goods.items() if gg == g]
            if ids:
                rho_paths[g][h] = rel.loc[ids].sub(rel.loc[ids].mean(axis=1), axis=0).median(axis=0)
        if ctrl:
            rho_paths["control"][h] = ctrl_path
        print(f"house {h}: control {len(ctrl)}, winter_veil {sum(g == 'winter_veil' for g in goods.values())}, "
              f"raid_consumable {len(mem)}", flush=True)
    rho = {g: round(house_rho_days(p), 4) for g, p in rho_paths.items()}
    rho = {g: (v if np.isfinite(v) else None) for g, v in rho.items()}
    return {
        "study": "Winter Veil 2026 pre-registration (research/studies/2026-12-14-winter-veil-preregistration.md)",
        "frozen_at": "2026-12-14 (the git commit time is the timestamp)",
        "event": {"id": "winter-veil-2026", "start": VEIL_START.isoformat(), "end": "2027-01-02T14:00:00+00:00"},
        "houses": HOUSES, "base_days": BASE_DAYS, "alt_base_days": ALT_BASE_DAYS, "vol_days": VOL_DAYS,
        "windows": WINDOWS, "headline_windows": list(HEADLINE),
        "rules": {"day_snaps": DAY_SNAPS, "min_obs": MIN_OBS, "min_base_days": MIN_BASE_DAYS,
                  "min_window_days": MIN_WINDOW_DAYS, "member_min_qty": MEMBER_MIN_QTY, "z80": Z80,
                  "band_scale": BAND_SCALE, "vol_shrink": VOL_SHRINK, "min_houses": MIN_HOUSES,
                  "sign_min_pred": SIGN_MIN_PRED},
        "events_in_play": [e.id for e in ev_all], "control_excluded_tags": sorted(excl),
        "rho": rho, "by_house": houses, "baskets": baskets,
    }


def score(data: Path, frozen: dict, alt: bool = False, gifts: bool = True) -> dict:
    pre = "alt_" if alt else ""
    bdays = frozen["alt_base_days" if alt else "base_days"]
    rows, checks, member_y = [], {}, {}
    for h in frozen["houses"]:
        fh = frozen["by_house"].get(h) or frozen["by_house"].get(str(h))
        if not fh:
            continue
        d = load_daily(data, int(h))
        all_days = sorted(set(bdays) | {x for w in frozen["windows"].values() for x in w})
        px, _ = price_table(d, all_days)
        base = window_value(px, bdays, frozen["rules"]["min_base_days"])
        # the frozen base must be the data's (the daily rows do not change once a day is closed)
        fb = {int(k): v[f"{pre}base" if alt else "base"] for k, v in fh["goods"].items()}
        both = [i for i, v in fb.items() if v and i in base.index]
        checks[h] = {"goods": len(fb), "base_matched": int(sum(abs(base[i] - fb[i]) <= 0.51 for i in both)),
                     "base_compared": len(both)}
        if alt:
            fb = {i: v for i, v in fb.items() if v}
        ctrl = [int(c) for c in fh["control"]["members"]]
        cbase = base.reindex(ctrl).dropna() if alt else pd.Series({int(k): v for k, v in fh["control"]["base"].items()})
        for w, wd in frozen["windows"].items():
            val = window_value(px, wd, frozen["rules"]["min_window_days"])
            cy = np.log(val.reindex(cbase.index) / cbase).dropna()
            cmove = float(cy.median()) if len(cy) >= 5 else float("nan")
            if not alt:
                for bname, per_house in frozen["baskets"].items():
                    b = per_house.get(h) or per_house.get(str(h))
                    if b:
                        member_y[(bname, int(h), w)] = [float(math.log(val[int(i)] / v) - cmove)
                                                        for i, v in b["members"].items() if int(i) in val.index and v]
                rows.append({"house": int(h), "group": "control", "good": "control", "window": w, "y": cmove,
                             "n_members": int(len(cy)), **fh["control"]["windows"][w]})
            for i, rec in fh["goods"].items():
                i = int(i)
                if not fb.get(i) or i not in val.index:
                    y = float("nan")
                else:
                    y = float(math.log(val[i] / fb[i]) - cmove)
                fc = rec["windows"][w]
                r = {"house": int(h), "group": rec["group"], "good": i, "name": rec["name"], "window": w, "y": y}
                for f in ("priors", "no_veil", "no_change"):
                    for k in ("med", "lo", "hi"):
                        r[f"{f}_{k}"] = fc.get(f"{pre}{f}_{k}")
                if not alt and "analyst_med" in fc:
                    r.update({k: fc[k] for k in ("analyst_med", "analyst_lo", "analyst_hi")})
                rows.append(r)
    df = score_rows(rows)
    if not alt:
        df = pd.concat([df, score_rows(basket_rows(member_y, frozen["baskets"]))], ignore_index=True)
    rho = dict(frozen.get("rho") or {})
    rho["raid_consumable basket"] = rho.get("raid_consumable")
    summ = summarize(df, rho, "priors", "no_change")
    summ += summarize(df, rho, "priors", "no_veil")
    if "analyst_wis" in df:
        summ += summarize(df[df["analyst_wis"].notna()], rho, "analyst", "no_change")
    per_good = []
    for (n, w), d in df[df["group"] == "winter_veil"].groupby(["name", "window"]):
        d = d[d["y"].notna()]
        if len(d):
            per_good.append({"good": n, "window": w, "houses": int(len(d)), "y_median": round(float(d["y"].median()), 4),
                             "priors_pred": round(float(d["priors_med"].median()), 4),
                             "priors_cov": round(float(d["priors_cov"].mean()), 3),
                             "wis_ratio": round(float(d["priors_wis"].mean() / d["no_change_wis"].mean()), 4)
                             if d["no_change_wis"].mean() > 0 else None})
    out = {"base": "alt_base" if alt else "base", "checks": checks, "summary": summ,
           "headline": headline(summ), "winter_veil_goods": per_good}
    if not alt and gifts:
        out["gifts"] = gifts_reading(data, frozen)
    return out


def gifts_reading(data: Path, frozen: dict) -> list[dict]:
    """Descriptive only (no prior exists, so no verdict): each winter_veil_gifts good per house, the median of its
    first two priced market days from Dec 25 and of the after window, and the analyst's call (ANALYST_GIFTS)."""
    meta, uni, _, _ = setup(data)
    ids = {int(i): (m.get("name") or "") for i, m in meta.items() if (m.get("name") or "") in GIFT_NAMES}
    days = _days("2026-12-25", "2027-01-06")
    out = []
    for h in frozen["houses"]:
        px, _ = price_table(load_daily(data, int(h)), days)
        for i, n in sorted(ids.items()):
            if i not in px.index:
                continue
            row = px.loc[i].dropna()
            first = float(row.iloc[:2].median()) if len(row) else float("nan")
            aft = window_value(px.loc[[i]], frozen["windows"]["after"], MIN_WINDOW_DAYS)
            a = float(aft.iloc[0]) if len(aft) else float("nan")
            out.append({"house": int(h), "good": n, "first_days": first, "after": a,
                        "log_move": round(math.log(a / first), 4) if first > 0 and a > 0 else None,
                        "analyst_call_holds": (math.log(a / first) <= ANALYST_GIFTS) if first > 0 and a > 0 else None})
    return out


def _plain(x):
    if isinstance(x, dict):
        return {(int(k) if isinstance(k, (np.integer,)) else k): _plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_plain(v) for v in x]
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating,)):
        return None if not np.isfinite(x) else float(x)
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, type=Path)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--freeze", action="store_true")
    g.add_argument("--score", action="store_true")
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR)
    ap.add_argument("--force-early", action="store_true", help="score before Jan 7 10:00 UTC (a dry run, not the test)")
    a = ap.parse_args()
    a.out_dir.mkdir(parents=True, exist_ok=True)
    if a.freeze:
        target = a.out_dir / "frozen.yaml"
        if target.exists():
            sys.exit(f"{target} exists: the freeze is done once (a new idea is a new file)")
        fz = _plain(freeze(a.data))
        target.write_text(yaml.safe_dump(fz, sort_keys=False, allow_unicode=True, width=120), encoding="utf-8")
        print(f"wrote {target}")
        return
    if datetime.now(timezone.utc) < datetime(2027, 1, 7, 10, tzinfo=timezone.utc) and not a.force_early:
        sys.exit("the after window closes 2027-01-07 10:00 UTC: score then (or --force-early for a dry run)")
    frozen = yaml.safe_load((a.out_dir / "frozen.yaml").read_text(encoding="utf-8"))
    res = {"primary": score(a.data, frozen), "sensitivity_alt_base": score(a.data, frozen, alt=True),
           "scored_at": datetime.now(timezone.utc).isoformat(timespec="minutes")}
    res = _plain(res)
    name = "scored.yaml" if not a.force_early else "dry_run.yaml"
    (a.out_dir / name).write_text(yaml.safe_dump(res, sort_keys=False, width=120), encoding="utf-8")
    print(yaml.safe_dump({"headline": res["primary"]["headline"], "summary": res["primary"]["summary"]},
                         sort_keys=False, width=120))
    print(f"wrote {a.out_dir / name}")


if __name__ == "__main__":
    main()
