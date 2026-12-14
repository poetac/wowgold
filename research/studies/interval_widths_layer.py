"""A calibration layer for the forecast bands, tested in research/studies/2026-12-14-interval-widths.md and NOT
shipped: it failed the study's pre-registered rule (its 80% band did not come closer to 80% in the held-out week).
Kept beside the study so the test can be re-run (for instance after Winter Veil) with the same code; nothing in src
imports it.

Study: research/studies/2026-12-14-interval-widths.md (script research/studies/interval_widths.py). The engine's
10-90 band (forecast.forecast_items) sets each good's width from its own history; this layer only rescales it, per
horizon and tag group, by how wide the band had to be on forecasts whose target has already passed.

The measure. For a resolved forecast with log median m, log p10 l, log p90 u and log actual y, the side ratio is
|y - m| / (m - l) when y < m, else |y - m| / (u - m): the engine's 80% band holds y exactly when the ratio is <= 1,
and the band the engine implies at level a (its p25 is built this way) holds y when the ratio is <= z_a / z_0.8. The
factor at level a is the a-quantile of the ratio over the resolved rows divided by z_a / z_0.8 (split conformal on a
scaled residual): 1 means the engine's band at that level was right, 1.3 that it needed 30% more width. The median
is never moved, and each side keeps the engine's own asymmetry.

The cells. A factor per horizon and tag group (`group_of`), partially pooled toward the horizon's factor over every
group: log f = (n log f_cell + k log f_all) / (n + k), with n the number of distinct (house, target market day)
clusters in the cell (rows of one day share its market move) and k = `k_clusters`. Targets near a major calendar
event (`event_window`) carry an extra multiplier, the event rows' factor over the calm rows', shrunk the same way;
1 until an event's targets have resolved. A horizon with no resolved rows takes the factor of the nearest shorter one
that has rows, else 1. Only rows whose target lies in the last `window_days` days before `now` are read.

Nothing here reads a row whose target is after `now` (fit), so the same code gives the rolling-origin test of the
study and the live step.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

Z80 = 1.2815516
Z = {0.5: 0.6744898, 0.8: Z80, 0.95: 1.9599640}
LEVELS = (0.5, 0.8, 0.95)

# the layer's options; mode "off" leaves every band as the engine made it.
DEFAULTS: dict = {
    "mode": "off",            # "off" | "conformal"
    "window_days": 14.0,      # resolved targets read: the last this many days before now
    "k_clusters": 20.0,       # partial pooling toward the horizon's all-group factor, in (house, day) clusters
    "event": True,            # the event-window multiplier
    "near_before_d": 3.0,     # a target is in an event window when a major event starts up to this many days after it
    "near_after_d": 4.0,      # ... or started up to this many days before it
    "major_types": ("raid_unlock", "content_patch", "holiday", "hardcore_launch", "profession_update", "launch"),
    "min_factor": 0.6,        # a factor is kept within these bounds (a cell of a few calm days must not collapse a
    "max_factor": 2.5,        # band, nor one odd day blow it up)
}

# tag groups, first match wins (the tags are config/universe.yaml's; a good with none of them is "other")
GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("event", ("event_driven", "resist_fire", "dungeon_drop", "farm_elemental", "hyjal_raid")),
    ("raid_consumable", ("raid_consumable", "flask", "elixir", "potion", "pvp_consumable")),
    ("gear", ("gear", "epic", "world_drop", "bag", "pre_raid_bis")),
    ("recipe", ("recipe",)),
    ("material", ("lowlevel_mat", "trade_goods", "enchanting_mat", "scarce_material", "crafted_tier_mat",
                  "endgame_crafting", "cooldown_product", "farm_ore", "farm_herb", "farm_leather", "farm_cloth",
                  "farm_fish")),
    ("consumable", ("consumable", "food", "bandage")),
)


def options(opts: dict | None) -> dict:
    o = dict(DEFAULTS)
    for k, v in (opts or {}).items():
        if k not in DEFAULTS:
            raise ValueError(f"forecast.widths: unknown key {k!r} (known: {', '.join(sorted(DEFAULTS))})")
        o[k] = v
    if o["mode"] in (None, False):
        o["mode"] = "off"
    if o["mode"] not in ("off", "conformal"):
        raise ValueError(f"forecast.widths.mode must be off or conformal, not {o['mode']!r}")
    return o


def group_of(tags) -> str:
    t = set(tags or ())
    for name, members in GROUPS:
        if t & set(members):
            return name
    return "other"


def event_window(targets, calendar, opts: dict | None = None) -> np.ndarray:
    """True for each target time (UTC) that lies near a major calendar event: one of `major_types` starts between
    `near_after_d` days before the target and `near_before_d` days after it. Only the calendar is read."""
    o = options(opts)
    ts = pd.to_datetime(pd.Series(list(targets)), utc=True)
    if ts.empty or calendar is None:
        return np.zeros(len(ts), dtype=bool)
    from wowgold.forecast import event_types_of
    major = set(o["major_types"])
    lo, hi = ts.min().to_pydatetime(), ts.max().to_pydatetime()
    evs = [e for e in calendar.occurrences(lo - timedelta(days=float(o["near_after_d"])),
                                           hi + timedelta(days=float(o["near_before_d"])), include_recurring=False)
           if any(t in major for t in event_types_of(e))]
    out = np.zeros(len(ts), dtype=bool)
    for e in evs:
        s = pd.Timestamp(e.start).tz_convert("UTC") if pd.Timestamp(e.start).tzinfo else pd.Timestamp(e.start, tz="UTC")
        out |= ((s >= ts - pd.Timedelta(days=float(o["near_after_d"])))
                & (s <= ts + pd.Timedelta(days=float(o["near_before_d"])))).to_numpy()
    return out


def side_ratio(lm, l10, l90, la) -> np.ndarray:
    """|y - m| over the engine's half-width on y's side (log scale): <= 1 inside the engine's 10-90 band."""
    lm, l10, l90, la = (np.asarray(x, dtype=float) for x in (lm, l10, l90, la))
    d = la - lm
    half = np.where(d < 0, lm - l10, l90 - lm)
    return np.abs(d) / np.maximum(half, 1e-3)


def _conformal_q(r: np.ndarray, a: float) -> float:
    n = len(r)
    k = min(n, math.ceil((n + 1) * a))
    return float(np.partition(r, k - 1)[k - 1])


@dataclass
class Widths:
    """Fitted factors: {(h, group, level): f}, {(h, level): f_all}, {(h, level): event multiplier}."""
    cell: dict = field(default_factory=dict)
    base: dict = field(default_factory=dict)
    event: dict = field(default_factory=dict)
    horizons: tuple = ()
    opts: dict = field(default_factory=lambda: dict(DEFAULTS))
    n: int = 0

    def _h(self, h: float):
        hs = [x for x in self.horizons if x <= h + 1e-9]
        return max(hs) if hs else (min(self.horizons) if self.horizons else None)

    def factor(self, h: float, group: str, level: float = 0.8, event: bool = False) -> float:
        hh = self._h(float(h))
        if hh is None:
            return 1.0
        f = self.cell.get((hh, group, level), self.base.get((hh, level), 1.0))
        if event and self.opts.get("event", True):
            f *= self.event.get((hh, level), 1.0)
        return float(min(max(f, float(self.opts["min_factor"])), float(self.opts["max_factor"])))

    def factors(self, h, group, level: float = 0.8, event=None) -> np.ndarray:
        h, group = np.asarray(h, dtype=float), np.asarray(group, dtype=object)
        ev = np.zeros(len(h), dtype=bool) if event is None else np.asarray(event, dtype=bool)
        memo: dict = {}
        out = np.empty(len(h))
        for i in range(len(h)):
            k = (h[i], group[i], bool(ev[i]))
            if k not in memo:
                memo[k] = self.factor(h[i], group[i], level, bool(ev[i]))
            out[i] = memo[k]
        return out


def fit(res: pd.DataFrame, now, opts: dict | None = None) -> Widths:
    """Factors from resolved forecasts. `res`: columns h, group, event (bool), lm, l10, l90, la (log median, p10, p90,
    actual), target (UTC time), cluster (any label: rows of one house and target market day share one). Rows whose
    target is after `now`, or before `now - window_days`, are not read."""
    o = options(opts)
    w = Widths(opts=o)
    if res is None or res.empty:
        return w
    now = pd.Timestamp(now)
    now = now.tz_localize("UTC") if now.tzinfo is None else now.tz_convert("UTC")
    t = pd.to_datetime(res["target"], utc=True)
    m = (t <= now) & (t > now - pd.Timedelta(days=float(o["window_days"])))
    r = res[m.to_numpy()]
    if r.empty:
        return w
    ratio = side_ratio(r["lm"], r["l10"], r["l90"], r["la"])
    ok = np.isfinite(ratio)
    r, ratio = r[ok], ratio[ok]
    w.n = int(len(r))
    k = float(o["k_clusters"])
    hs = np.asarray(r["h"], dtype=float)
    ev = np.asarray(r["event"], dtype=bool) if "event" in r else np.zeros(len(r), dtype=bool)
    grp = np.asarray(r["group"], dtype=object)
    clu = np.asarray(r["cluster"], dtype=object)
    w.horizons = tuple(sorted(set(hs.tolist())))
    for h in w.horizons:
        mh = hs == h
        calm = mh & ~ev
        pool = calm if calm.any() else mh
        for a in LEVELS:
            b = Z[a] / Z80
            fa = _conformal_q(ratio[pool], a) / b
            w.base[(h, a)] = fa
            for g in set(grp[pool].tolist()):
                mg = pool & (grp == g)
                n = len(set(clu[mg].tolist()))
                fg = _conformal_q(ratio[mg], a) / b
                w.cell[(h, g, a)] = math.exp((n * math.log(max(fg, 1e-6)) + k * math.log(max(fa, 1e-6))) / (n + k))
            me = mh & ev
            if me.any() and calm.any():
                n = len(set(clu[me].tolist()))
                fe = _conformal_q(ratio[me], a) / b
                w.event[(h, a)] = math.exp(n / (n + k) * math.log(max(fe, 1e-6) / max(fa, 1e-6)))
    return w


def apply(points: pd.DataFrame, widths: Widths, group: dict, calendar=None, now: datetime | None = None) -> pd.DataFrame:
    """The engine's points with their 10-90 band rescaled by the fitted factors (median unchanged; p10 at least one
    copper, p90 at least a copper above the median, as the engine keeps them). `group`: {item: group name}. Adds
    `width_factor`. Points without a +Nd horizon or a positive median are left as they are."""
    if points is None or points.empty or widths is None or not widths.horizons:
        return points
    p = points.copy()
    if "h_days" in p:
        h = pd.to_numeric(p["h_days"], errors="coerce").to_numpy(float)
    else:
        h = pd.to_numeric(p["h"], errors="coerce").to_numpy(float)
    g = p["item"].map(lambda i: group.get(int(i), "other")).to_numpy(object)
    ev = event_window(p["target"], calendar, widths.opts) if (calendar is not None and "target" in p) \
        else np.zeros(len(p), dtype=bool)
    f = widths.factors(h, g, 0.8, ev)
    med = pd.to_numeric(p["median"], errors="coerce").to_numpy(float)
    p10 = pd.to_numeric(p["p10"], errors="coerce").to_numpy(float)
    p90 = pd.to_numeric(p["p90"], errors="coerce").to_numpy(float)
    ok = np.isfinite(h) & (med > 0) & (p10 > 0) & (p90 > 0) & np.isfinite(f)
    lm = np.log(np.where(ok, med, 1.0))
    lo = np.exp(lm - f * (lm - np.log(np.where(ok, p10, 1.0))))
    hi = np.exp(lm + f * (np.log(np.where(ok, p90, 1.0)) - lm))
    p.loc[ok, "p10"] = np.maximum(np.minimum(np.round(lo), med - 1.0), 1.0)[ok]
    p.loc[ok, "p90"] = np.maximum(np.round(hi), med + 1.0)[ok]
    p["width_factor"] = np.where(ok, np.round(f, 3), 1.0)
    return p


def from_scores(scores: list[dict] | pd.DataFrame | None, group: dict, calendar, now, opts: dict | None = None,
                market_day=None) -> Widths:
    """Widths fitted on the live log's scored forecasts (learn/scores: one house). `group`: {item: group name}."""
    o = options(opts)
    df = pd.DataFrame(scores) if not isinstance(scores, pd.DataFrame) else scores.copy()
    need = {"item", "label", "median", "p10", "p90", "actual", "target"}
    if df.empty or not need <= set(df.columns):
        return Widths(opts=o)
    for c in ("median", "p10", "p90", "actual"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df[(df["median"] > 0) & (df["p10"] > 0) & (df["p90"] > 0) & (df["actual"] > 0)]
    df = df[df["label"].astype(str).str.match(r"^\+[0-9.]+d$")]
    if df.empty:
        return Widths(opts=o)
    h = df["label"].astype(str).str.slice(1, -1).astype(float)
    t = pd.to_datetime(df["target"], utc=True)
    mday = market_day or (lambda x: (pd.Timestamp(x) - pd.Timedelta(hours=10)).strftime("%Y-%m-%d"))
    res = pd.DataFrame({"h": h.to_numpy(), "group": df["item"].map(lambda i: group.get(int(i), "other")).to_numpy(),
                        "event": event_window(t, calendar, o), "lm": np.log(df["median"]).to_numpy(),
                        "l10": np.log(df["p10"]).to_numpy(), "l90": np.log(df["p90"]).to_numpy(),
                        "la": np.log(df["actual"]).to_numpy(), "target": t.to_numpy(),
                        "cluster": [mday(x) for x in t]})
    return fit(res, now, o)
