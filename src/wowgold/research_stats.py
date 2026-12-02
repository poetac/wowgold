"""Ranges and verdicts for the market studies when the days are few (research/AGENDA.md, rule 7).

The studies in research/studies/ put 90% ranges on their numbers by resampling whole items. With two to five market
days that leaves out the thing that repeats least: the day. Every item on a day shares that day's weather (a raid
reset, a farm, a holiday), so a number can sit far from zero on items and still move by its own size from one day to
the next. These helpers measure that, and say how many days a reading needs. They only measure: nothing here changes
a forecast, a plan line or an assumption.

  day_cluster_ci     a statistic with three ranges: items resampled (what the studies print today), items and days
                     resampled together (a two-way "pigeonhole" bootstrap, Owen 2007; cautious by design), and a
                     t-interval on the per-day estimates (days as the only unit)
  mean_stat, slope_stat
                     the two statistics the studies use, written for weighted rows: a mean, and a slope through the
                     origin of variables already centred within house and day
  t_ppf              Student's t quantile for whole degrees of freedom (no scipy: Abramowitz & Stegun 26.7.3-4)
  days_needed        from the per-day estimates so far: how wide the range is now, the smallest effect the days could
                     show, and how many days until the range excludes zero or is no wider than asked
  sequential_verdict an anytime-valid reading of per-day scores (betting e-values, lab.stats.betting_e): it may be
                     looked at every day without paying for the looks. Report only.

With two days the t-interval uses one degree of freedom (t = 6.31 for 90%): wide, and honestly so. The day spread
behind it is itself one difference, so every "days needed" here is a rough guide, not a promise.
"""

from __future__ import annotations

import math
from typing import Callable

import numpy as np

Stat = Callable[[np.ndarray], np.ndarray]


# ------------------------------------------------------------------ Student's t without scipy
def t_cdf(x: float, df: int) -> float:
    """P(T <= x) for Student's t with a whole number of degrees of freedom (A&S 26.7.3 and 26.7.4, exact)."""
    df = int(df)
    if df < 1:
        raise ValueError("df must be 1 or more")
    if df > 400:
        return 0.5 * (1 + math.erf(x / math.sqrt(2)))
    th = math.atan(abs(x) / math.sqrt(df))
    s, c = math.sin(th), math.cos(th)
    if df % 2 == 1:
        a, term, acc = th, 0.0, 0.0
        if df > 1:
            term = c
            acc = c
            for k in range(3, df - 1, 2):       # c * (1 + 2/3 c^2 + (2*4)/(3*5) c^4 + ...)
                term *= c * c * (k - 1) / k
                acc += term
            a += s * acc
        a *= 2 / math.pi
    else:
        term = acc = 1.0
        for k in range(2, df - 1, 2):           # 1 + 1/2 c^2 + (1*3)/(2*4) c^4 + ...
            term *= c * c * (k - 1) / k
            acc += term
        a = s * acc
    a = min(max(a, 0.0), 1.0)
    return 0.5 + 0.5 * a if x >= 0 else 0.5 - 0.5 * a


def t_ppf(p: float, df: int) -> float:
    """The p quantile of Student's t (bisection on t_cdf)."""
    if not 0 < p < 1:
        raise ValueError("p must be inside (0, 1)")
    if p == 0.5:
        return 0.0
    if p < 0.5:
        return -t_ppf(1 - p, df)
    lo, hi = 0.0, 1.0
    while t_cdf(hi, df) < p:
        hi *= 2
        if hi > 1e7:
            return float("inf")
    for _ in range(100):
        mid = (lo + hi) / 2
        if t_cdf(mid, df) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# ------------------------------------------------------------------ statistics on weighted rows
def mean_stat(v) -> Stat:
    """The weighted mean of v. The returned function takes a (draws x rows) weight matrix."""
    v = np.asarray(v, dtype=float)

    def f(W: np.ndarray) -> np.ndarray:
        return (W @ v) / W.sum(axis=1)
    return f


def slope_stat(x, y) -> Stat:
    """The weighted slope of y on x through the origin: sum(w x y) / sum(w x x). The studies centre x and y within
    house and day first (their `_design`), so this is their slope."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)

    def f(W: np.ndarray) -> np.ndarray:
        with np.errstate(divide="ignore", invalid="ignore"):
            return (W @ (x * y)) / (W @ (x * x))
    return f


def _range(v: np.ndarray, level: float) -> list[float] | None:
    v = v[np.isfinite(v)]
    if not len(v):
        return None
    a = (1 - level) / 2 * 100
    return [float(x) for x in np.percentile(v, [a, 100 - a])]


def day_cluster_ci(item, day, stat: Stat, reps: int = 600, level: float = 0.9, seed: int = 11) -> dict:
    """A statistic of rows that belong to items and days, with three ranges at `level`.

    item_range     whole items resampled, the days held fixed: what the studies print today
    two_way_range  items and days resampled at once, each row weighted by its item's draw times its day's draw
                   (Owen 2007). It counts the day-to-day spread and errs wide
    t_range        mean of the per-day estimates +- t * their spread / sqrt(days): days as the only unit
                   (None with one day)

    `stat` takes a (draws x rows) weight matrix and returns one value per draw (mean_stat, slope_stat).
    """
    item, day = np.asarray(item), np.asarray(day)
    ic, _ = _codes(item)
    dc, days = _codes(day)
    G, D = int(ic.max()) + 1, len(days)
    rng = np.random.default_rng(seed)
    est = float(stat(np.ones((1, len(ic))))[0])
    wi = rng.multinomial(G, np.full(G, 1 / G), size=reps).astype(float)
    wd = rng.multinomial(D, np.full(D, 1 / D), size=reps).astype(float)
    item_draws = stat(wi[:, ic])
    two_way = stat(wi[:, ic] * wd[:, dc])
    per_day = [float(stat((dc == k).astype(float)[None, :])[0]) for k in range(D)]
    out = {"estimate": est, "items": G, "days": D, "per_day": dict(zip([str(d) for d in days], per_day)),
           "item_range": _range(item_draws, level), "two_way_range": _range(two_way, level), "t_range": None}
    pd_ = np.array([v for v in per_day if np.isfinite(v)])
    if len(pd_) >= 2:
        q = t_ppf(0.5 + level / 2, len(pd_) - 1)
        hw = q * float(pd_.std(ddof=1)) / math.sqrt(len(pd_))
        out["t_range"] = [float(pd_.mean() - hw), float(pd_.mean() + hw)]
    return out


def _codes(a: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    uniq, codes = np.unique(a, return_inverse=True)
    return codes.ravel(), uniq


# ------------------------------------------------------------------ how many days a reading needs
def mde(sd: float, n: int, level: float = 0.9, power: float = 0.8) -> float:
    """The smallest true per-day mean that a two-sided test at `level` on n days finds with probability `power`,
    when the days scatter by sd (one-sample t, the usual approximation)."""
    if n < 2:
        return float("inf")
    return (t_ppf(0.5 + level / 2, n - 1) + t_ppf(power, n - 1)) * sd / math.sqrt(n)


def days_needed(per_day, level: float = 0.9, power: float = 0.8, width: float | None = None,
                max_days: int = 365) -> dict | None:
    """From the per-day estimates so far, assuming the next days scatter as these did around the same mean:
    the range now, the smallest effect the days could show, and the days until (a) the range excludes zero,
    (b) a test at `level` finds the current mean with probability `power`, and (c) the range is no wider than
    `width`. None where max_days is not enough or the days do not scatter at all."""
    x = np.asarray([v for v in per_day if v is not None and np.isfinite(v)], dtype=float)
    n = len(x)
    if n < 2:
        return None
    m, sd = float(x.mean()), float(x.std(ddof=1))
    q = t_ppf(0.5 + level / 2, n - 1)
    out = {"days": n, "mean": m, "sd": sd, "range_now": [m - q * sd / math.sqrt(n), m + q * sd / math.sqrt(n)],
           "mde_now": mde(sd, n, level, power), "to_exclude_zero": None, "for_power": None, "to_width": None}
    if sd == 0:
        return out

    def first(cond) -> int | None:
        return next((k for k in range(2, max_days + 1) if cond(k)), None)

    out["to_exclude_zero"] = first(lambda k: t_ppf(0.5 + level / 2, k - 1) * sd / math.sqrt(k) < abs(m))
    out["for_power"] = first(lambda k: mde(sd, k, level, power) <= abs(m))
    if width:
        out["to_width"] = first(lambda k: 2 * t_ppf(0.5 + level / 2, k - 1) * sd / math.sqrt(k) <= width)
    return out


# ------------------------------------------------------------------ looking every day without paying for it
def sequential_verdict(per_day, scale: float, alpha: float = 0.1, sign: int = 1, lam_max: float = 0.5) -> dict:
    """Per-day scores turned into bets against "no effect" (lab.stats.betting_e): each day's score x becomes
    u = sign * x / scale, which must lie in [-1, 1]. Under the null (the mean of sign * x is at most zero, day after
    day) the bettor's wealth ever reaching 1/alpha has a chance of at most alpha, however often it is read.

    `scale` and `sign` belong to the test's statement and are fixed before the first day is seen. A score beyond
    scale is clipped, and clipping can lift a null's mean above zero, so a clipped day voids the verdict. The stake
    is set from earlier days only, so the first two days never move the wealth. Report only: an "edge" here is a
    reason to look, not a result under the bars."""
    from wowgold.lab.stats import betting_e

    if scale <= 0:
        raise ValueError("scale must be positive")
    raw = [None if v is None or not np.isfinite(v) else sign * float(v) / scale for v in per_day]
    clipped = sum(1 for u in raw if u is not None and abs(u) > 1)
    path = betting_e(raw, lam_max=lam_max)
    top = max(path) if path else 1.0
    if clipped:
        verdict = "void: a day fell outside the stated scale"
    elif top >= 1 / alpha:
        verdict = "edge"
    else:
        verdict = "not yet"
    return {"days": sum(1 for u in raw if u is not None), "e": path[-1] if path else 1.0, "e_max": top,
            "threshold": 1 / alpha, "clipped": clipped, "verdict": verdict, "path": path}
