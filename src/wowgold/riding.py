"""Riding as a critical path: when riding at 40 can be bought, as a date range rather than one straight line.

Two gates must both open: the gold (the riding fund reaches the goal; the War Chest money set aside is never counted,
`plan.riding_fund`) and the character's level (40). The days to riding are max(days to the gold, days to level 40),
drawn many times (a seeded Monte Carlo) so the answer is a range: P10 / P50 / P90 days and Phoenix dates, which gate
binds and how often, and how far the middle date moves for a few things he could change.

This only measures and shows; it changes no advice and no step order.

Gold: his daily net income is drawn from his own synced gold history (`state/gold_history.json`, one point per
market day). A gap of several days counts as several days at the average rate across the gap. One-off days (a big
sale, a big purchase) are clipped to the median +- 3 robust deviations so they are not repeated as if they came every
day. With few days the average is shrunk toward a stated prior (`capital.riding_forecast` in settings), and each
draw also moves the average itself by its standard error, so a short history gives a wide range.

Level: the addon syncs the character level (not the experience inside a level). Levels are recorded per market day
(`state/level_history.json`); the days a level takes are measured from that history once he has gained a level in
it, shrunk toward a stated prior (`days_per_level`) by one level's weight. How far he is into his current level is
unknown, so it is drawn (uniform), or taken from the days since his last level-up when the history saw it.
"""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np

from .money import fmt

# Stated assumptions, used until his own history replaces them (settings: capital.riding_forecast overrides each).
DEFAULTS = {
    "prior_income_gold_day": 0.4,    # gold a day saved when nothing is synced yet (about 10g in his first month)
    "prior_income_sd_gold": 0.6,     # day-to-day spread of that income (gold)
    "prior_weight_days": 7,          # the prior counts as this many synced days
    "days_per_level": 4.0,           # days a level takes at 37-40 with about ten minutes a day plus walks
    "level_spread": 0.4,             # log-normal spread of his pace of levelling (0.4: P10-P90 about x0.6-x1.7)
    "window_days": 28,               # gold history used: the last four weeks
    "draws": 4000,
    "horizon_days": 365,             # beyond this the date is "later than a year"
    "seed": 40,
}
ROBUST_K = 3.0          # clip daily income to the median +- this many robust deviations
MIN_SCALE = 2_000       # copper: the robust deviation is never taken as less than 20s a day


def config(overrides: dict | None = None) -> dict:
    """DEFAULTS with the settings' overrides (unknown keys are ignored)."""
    out = dict(DEFAULTS)
    for k, v in (overrides or {}).items():
        if k in out and isinstance(v, (int, float)) and not isinstance(v, bool):
            out[k] = v
    return out


def _day(s) -> date | None:
    try:
        return date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def _clean(points) -> list[tuple[date, float]]:
    """[[day, value], ...] -> sorted (date, value) pairs, one per day (the last wins), bad rows dropped."""
    out = {}
    for p in points or []:
        if not isinstance(p, (list, tuple)) or len(p) != 2:
            continue
        d = _day(p[0])
        try:
            v = float(p[1])
        except (TypeError, ValueError):
            continue
        if d is not None and math.isfinite(v):
            out[d] = v
    return sorted(out.items())


def daily_income(points, window_days: int = 28) -> tuple[np.ndarray, np.ndarray]:
    """(rates, weights): copper a day between consecutive synced days of the last `window_days`, each weighted by the
    days it spans (a three-day gap is three days at its average rate)."""
    pts = _clean(points)
    if pts:
        start = pts[-1][0] - timedelta(days=int(window_days))
        pts = [p for p in pts if p[0] >= start]
    rates, weights = [], []
    for (d0, g0), (d1, g1) in zip(pts, pts[1:]):
        gap = (d1 - d0).days
        if gap >= 1:
            rates.append((g1 - g0) / gap)
            weights.append(gap)
    return np.asarray(rates, dtype=float), np.asarray(weights, dtype=float)


def clip_one_offs(rates: np.ndarray) -> np.ndarray:
    """Rates clipped to the median +- ROBUST_K robust deviations (1.4826 x MAD, at least MIN_SCALE): a big sale or
    a big purchase counts once at the edge of the usual, not as if it came every day."""
    if len(rates) < 3:
        return rates.astype(float)
    med = float(np.median(rates))
    scale = max(1.4826 * float(np.median(np.abs(rates - med))), MIN_SCALE)
    return np.clip(rates, med - ROBUST_K * scale, med + ROBUST_K * scale)


def income_model(points, cfg: dict | None = None) -> dict:
    """The income the gold draws come from: {mu, se, n_days, resid, weights, sd_prior} (copper a day). `mu` is the
    synced average shrunk toward the prior by `prior_weight_days`; `se` is how uncertain that average is."""
    c = config(cfg)
    rates, w = daily_income(points, c["window_days"])
    rates = clip_one_offs(rates)
    prior_mu = float(c["prior_income_gold_day"]) * 10_000
    sd_prior = max(1.0, float(c["prior_income_sd_gold"]) * 10_000)
    k = max(0.0, float(c["prior_weight_days"]))
    n = float(w.sum()) if len(w) else 0.0
    mean_obs = float(np.average(rates, weights=w)) if n else 0.0
    mu = (n * mean_obs + k * prior_mu) / (n + k) if (n + k) else prior_mu
    resid = rates - mean_obs if n else np.zeros(0)
    if n >= 2:
        sd_obs = math.sqrt(float(np.average(resid ** 2, weights=w)) * n / (n - 1))
        sd = math.sqrt((n * sd_obs ** 2 + k * sd_prior ** 2) / (n + k)) if (n + k) else sd_obs
    else:
        sd = sd_prior
    se = sd / math.sqrt(max(1.0, n + k))
    return {"mu": mu, "se": se, "n_days": int(n), "k": k, "resid": resid, "weights": w, "sd_prior": sd_prior,
            "observed": None if not n else mean_obs}


def gold_days(need: float, model: dict, rng: np.random.Generator, draws: int, horizon: int,
              income_bump: float = 0.0) -> np.ndarray:
    """Days until the cumulative income covers `need` copper, one per draw (inf when not within `horizon`). Each
    day's income is the path's average (mu moved by its standard error) plus a residual: one of his own days (by
    weight) with probability n/(n+k), otherwise a draw from the prior's spread."""
    if need <= 0:
        return np.zeros(draws)
    n, k = model["n_days"], model["k"]
    mu_path = model["mu"] + income_bump + rng.normal(0.0, model["se"], size=(draws, 1))
    noise = rng.normal(0.0, model["sd_prior"], size=(draws, horizon))
    if len(model["resid"]):
        own = rng.random((draws, horizon)) < n / (n + k) if (n + k) else np.ones((draws, horizon), bool)
        p = model["weights"] / model["weights"].sum()
        picks = model["resid"][rng.choice(len(model["resid"]), size=(draws, horizon), p=p)]
        noise = np.where(own, picks, noise)
    cum = np.cumsum(mu_path + noise, axis=1)
    hit = cum >= need
    first = np.argmax(hit, axis=1).astype(float) + 1
    first[~hit.any(axis=1)] = np.inf
    return first


def level_pace(level_points, cfg: dict | None = None) -> dict:
    """{days_per_level, gained, span, since}: days a level takes, from the synced levels (one level of prior
    weight), and the days since the last level-up when the history saw it (None otherwise)."""
    c = config(cfg)
    prior = float(c["days_per_level"])
    pts = [(d, int(v)) for d, v in _clean(level_points)]
    if len(pts) < 2:
        return {"days_per_level": prior, "gained": 0, "span": 0, "since": None, "basis": "assumed"}
    gained = max(0, pts[-1][1] - pts[0][1])
    span = (pts[-1][0] - pts[0][0]).days
    dpl = (prior + span) / (1 + gained)
    since = None
    cur = pts[-1][1]
    for i in range(len(pts) - 1, 0, -1):
        if pts[i - 1][1] < cur <= pts[i][1]:
            since = (pts[-1][0] - pts[i][0]).days
            break
    return {"days_per_level": max(0.5, dpl), "gained": gained, "span": span, "since": since,
            "basis": "history" if gained else "assumed"}


def level_days(level: int | None, goal_level: int | None, pace: dict, rng: np.random.Generator, draws: int,
               cfg: dict | None = None) -> np.ndarray | None:
    """Days until `goal_level`, one per draw (None when the level is unknown). His pace is drawn log-normal around
    the measured days per level; how far he is into the current level is drawn uniform, or from the days since his
    last level-up when known."""
    if level is None or not goal_level:
        return None
    if level >= goal_level:
        return np.zeros(draws)
    c = config(cfg)
    dpl = pace["days_per_level"] * np.exp(rng.normal(0.0, float(c["level_spread"]), size=draws))
    if pace.get("since") is not None:
        into = np.clip(pace["since"] / dpl, 0.0, 0.95)
    else:
        into = rng.random(draws)
    return np.ceil(np.maximum(0.0, goal_level - level - into) * dpl)


def _q(a: np.ndarray, q: float) -> int | None:
    v = float(np.quantile(a, q, method="inverted_cdf"))
    return None if not math.isfinite(v) else int(math.ceil(v))


def _run(have, goal, level, goal_level, model, pace, cfg, extra_gold=0.0, income_bump=0.0, level_scale=1.0):
    """Gold days, level days (or None) and riding days for one setting of the knobs, with the same seed."""
    c = config(cfg)
    rng_gold, rng_level = (np.random.default_rng(s) for s in np.random.SeedSequence(int(c["seed"])).spawn(2))
    draws, horizon = int(c["draws"]), int(c["horizon_days"])
    gd = gold_days(goal - have - extra_gold, model, rng_gold, draws, horizon, income_bump)
    lv = level_days(level, goal_level, pace, rng_level, draws, c)
    if lv is not None and level_scale != 1.0:
        lv = np.ceil(lv * level_scale)
    return gd, lv, (gd if lv is None else np.maximum(gd, lv))


def _phx(today: date, days: int | None) -> str | None:
    return None if days is None else (today + timedelta(days=int(days))).isoformat()


def outlook(have: int | None, goal: int, level: int | None, goal_level: int | None, gold_points, level_points,
            now: datetime, cfg: dict | None = None, sell_gold: int | None = None, tz: str = "America/Phoenix",
            spend_day: int | None = None) -> dict | None:
    """The riding outlook: {p10, p50, p90 (days, None beyond the horizon), dates {p10, p50, p90} (Phoenix),
    gold {p50, date}, level {now, goal, p50, date, basis}, gate ("gold" / "level" / "none"), p_gate (share of draws
    where that gate is the later one), income {day, observed, days}, sens [{what, days}]}. None without his gold."""
    if have is None or not goal:
        return None
    c = config(cfg)
    today = now.astimezone(ZoneInfo(tz)).date()
    model = income_model(gold_points, c)
    pace = level_pace(level_points, c)
    gd, lv, rd = _run(have, goal, level, goal_level, model, pace, c)
    p10, p50, p90 = _q(rd, 0.1), _q(rd, 0.5), _q(rd, 0.9)
    if lv is None:
        gate, p_gate = ("gold" if have < goal else "none"), None
    else:
        p_gold = float(np.mean(gd > lv))
        p_level = float(np.mean(lv > gd))
        if p_gold == 0 and p_level == 0:
            gate, p_gate = "none", None
        elif p_gold >= p_level:
            gate, p_gate = "gold", round(p_gold, 2)
        else:
            gate, p_gate = "level", round(p_level, 2)
    out = {"p10": p10, "p50": p50, "p90": p90,
           "dates": {"p10": _phx(today, p10), "p50": _phx(today, p50), "p90": _phx(today, p90)},
           "gold": {"p50": _q(gd, 0.5), "date": _phx(today, _q(gd, 0.5))},
           "level": None if lv is None else {"now": int(level), "goal": int(goal_level), "p50": _q(lv, 0.5),
                                             "date": _phx(today, _q(lv, 0.5)), "basis": pace["basis"],
                                             "days_per_level": round(pace["days_per_level"], 1)},
           "gate": gate, "p_gate": p_gate,
           "income": {"day": int(round(model["mu"])), "observed": None if model["observed"] is None else int(round(model["observed"])),
                      "days": model["n_days"], "prior": int(round(float(c["prior_income_gold_day"]) * 10_000)),
                      "prior_days": int(model["k"])},
           "today": today.isoformat()}
    out["sens"] = sensitivity(have, goal, level, goal_level, model, pace, c, p50, sell_gold, spend_day)
    return out


def sensitivity(have, goal, level, goal_level, model, pace, cfg, p50, sell_gold=None, spend_day=None) -> list[dict]:
    """How many days the middle date moves (negative: sooner) for: 50s more a day; selling the goods he holds now
    (the plan's sell total, once); levelling 25% faster; pausing the auction house buys that are neither flips nor
    wagers (`spend_day`, copper a day over the last 21 days: the riding study of Dec 5 found them the biggest lever).
    Same seed, so only the knob differs. None for a move that lands beyond the horizon."""
    base = p50
    knobs = [("50s more a day", {"income_bump": 5_000.0})]
    if spend_day and spend_day >= 500:      # 5s a day or more: under that the knob is noise
        knobs.append((f"pause auction house buys for use ({fmt(spend_day)} a day lately)", {"income_bump": float(spend_day)}))
    if sell_gold and sell_gold > 0:
        knobs.append((f"sell what you hold now ({fmt(sell_gold)})", {"extra_gold": float(sell_gold)}))
    if level is not None and goal_level and level < goal_level:
        knobs.append(("level 25% faster", {"level_scale": 0.75}))
    out = []
    for what, kw in knobs:
        _, _, rd = _run(have, goal, level, goal_level, model, pace, cfg, **kw)
        m = _q(rd, 0.5)
        out.append({"what": what, "days": None if (m is None or base is None) else int(m - base), "p50": m})
    return out


def describe_day(iso: str | None) -> str:
    """"2026-12-10" -> "Dec 10" ("?" when missing)."""
    d = _day(iso) if iso else None
    return f"{d:%b} {d.day}" if d else "?"


def describe(o: dict | None) -> str | None:
    """One line: "Riding: about Jan 9 (Dec 30 to Jan 24); gold is the gate (80%), level 40 by about Dec 10."."""
    if not o:
        return None
    if o["p50"] == 0:
        return None
    if o["p50"] is None:
        head = "Riding: not within a year at this pace"
    else:
        hi = describe_day(o["dates"]["p90"]) if o["p90"] is not None else "later than a year"
        head = f"Riding: about {describe_day(o['dates']['p50'])} ({describe_day(o['dates']['p10'])} to {hi})"
    lv, gold = o.get("level"), o.get("gold") or {}
    if o["gate"] == "gold":
        tail = "gold is the gate" + (f" ({round(100 * o['p_gate'])}%)" if o.get("p_gate") is not None else "")
        if lv and lv["p50"]:
            tail += f", level {lv['goal']} by about {describe_day(lv['date'])}"
        elif lv:
            tail += f", you're level {lv['goal']}"
    elif o["gate"] == "level":
        tail = f"level {lv['goal']} is the gate ({round(100 * o['p_gate'])}%)"
        tail += (f", the gold by about {describe_day(gold.get('date'))}" if gold.get("p50") else ", the gold is there")
    else:
        tail = ""
    line = head + (f"; {tail}." if tail else ".")
    inc = o.get("income") or {}
    if o["gate"] == "gold" and inc.get("prior_days") and int(inc.get("days") or 0) < int(inc["prior_days"]):
        days = int(inc.get("days") or 0)
        line += (f" With {days} day{'s' if days != 1 else ''} of your gold synced, the range leans on a guess of "
                 f"{fmt(inc.get('prior'))} a day.")
    return line
