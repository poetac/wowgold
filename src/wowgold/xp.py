"""Experience: how much XP the levels ahead take, and how many hours of play that is.

Forever keeps Classic's experience table: the published "XP to 60" is 4,084,700 (wowforeverinfo.com and LFCarry,
checked Dec 14, 2026), which is exactly Classic's sum. A level in the 50s takes up to 2.3 times the XP of level 40,
so a pace measured in levels a day overstates how fast the last levels come; the level meter counts XP instead.

Hours come from his own XP samples once the addon syncs them (`WowGoldDB.progress`, a sample every 15 minutes while
he plays), and until then from a stated prior per bracket (`goals.leveling.xp_hour`).
"""

from __future__ import annotations

# XP from level L to L+1, L = 1..59 (Classic Era's table, unchanged in Forever)
TO_NEXT = {
    1: 400, 2: 900, 3: 1400, 4: 2100, 5: 2800, 6: 3600, 7: 4500, 8: 5400, 9: 6500, 10: 7600,
    11: 8800, 12: 10100, 13: 11400, 14: 12900, 15: 14400, 16: 16000, 17: 17700, 18: 19400, 19: 21300, 20: 23200,
    21: 25200, 22: 27300, 23: 29400, 24: 31700, 25: 34000, 26: 36400, 27: 38900, 28: 41400, 29: 44300, 30: 47400,
    31: 50800, 32: 54500, 33: 58600, 34: 62800, 35: 67100, 36: 71600, 37: 76100, 38: 80800, 39: 85700, 40: 90700,
    41: 95800, 42: 101000, 43: 106300, 44: 111800, 45: 117500, 46: 123200, 47: 129100, 48: 135100, 49: 141200,
    50: 147500, 51: 153900, 52: 160400, 53: 167100, 54: 173900, 55: 180800, 56: 187900, 57: 195000, 58: 202300,
    59: 209800,
}
CAP = 60

# Until his own samples come: XP an hour by bracket (level floor -> XP an hour). From LFCarry's Forever table
# (40 to 50 in 29 hours, 50 to 60 in 35, a quest-led route with one run of each dungeon), inside the 100-150 hours
# for 1-60 that guides give a practised player. A boosting service's numbers: a prior, replaced by his own.
PRIOR_XP_HOUR = {1: 20000, 30: 32000, 40: 40000, 50: 51000}


def total(level: int, frac: float = 0.0) -> float:
    """XP from level 1 to `frac` of the way through `level`."""
    level = max(1, min(int(level), CAP))
    base = sum(TO_NEXT[lv] for lv in range(1, level))
    return base + (max(0.0, min(float(frac), 1.0)) * TO_NEXT[level] if level < CAP else 0.0)


def sample_level(level, xp_max=None) -> int:
    """The level an XP sample's XP belongs to. At a level-up the addon writes the new level (PLAYER_LEVEL_UP's
    argument) beside the old XP and the old level's XP bar (UnitXP and UnitXPMax have not turned over yet): Dec 20,
    "48, 123,231 of 129,100" came between "47, 110,253" and "48, 19,572". Read as level 48 it added a whole level of
    XP that was never earned (twice that day: his XP an hour read 60k instead of 40k). A bar that is the level
    below's (and not this level's) puts the sample back on that level."""
    lv = int(level)
    try:
        m = int(float(xp_max)) if xp_max is not None else 0
    except (TypeError, ValueError):
        m = 0
    if m > 0 and lv > 1 and TO_NEXT.get(lv) != m and TO_NEXT.get(lv - 1) == m:
        return lv - 1
    return lv


def position(level, xp, xp_max=None) -> float:
    """Total XP of a sample (level, XP into it, that level's bar), with `sample_level`'s level-up fix."""
    return total(sample_level(level, xp_max)) + float(xp)


def left(level: int, frac: float, target: int = CAP) -> float:
    """XP from `frac` of the way through `level` to the start of `target`."""
    return max(0.0, total(target) - total(level, frac))


def rate_for(level: int, table: dict | None = None) -> float:
    """XP an hour at `level` from a bracket table {level floor: XP an hour}."""
    t = {int(k): float(v) for k, v in (table or PRIOR_XP_HOUR).items()}
    floors = [k for k in sorted(t) if k <= level] or [min(t)]
    return t[floors[-1]]


def hours_left(level: int, frac: float, target: int = CAP, table: dict | None = None,
               xp_hour: float | None = None) -> float:
    """Hours of play to `target`: at one measured rate (`xp_hour`), or level by level at the bracket table's rates."""
    if level >= target:
        return 0.0
    if xp_hour:
        return left(level, frac, target) / float(xp_hour)
    hours = 0.0
    for lv in range(int(level), int(target)):
        need = TO_NEXT[lv] * ((1.0 - frac) if lv == int(level) else 1.0)
        hours += need / rate_for(lv, table)
    return hours


def measured_rate(rows, gap_minutes: float = 20.0, min_hours: float = 2.0) -> dict | None:
    """{xp_hour, hours, xp, days (UTC days with counted play), since}: XP an hour logged in, from the addon's XP samples (rows with t, lvl, xp, max, k="xp",
    oldest first, one character). Two samples count toward play time when they are at most `gap_minutes` apart (the
    addon samples every 15 minutes while you play, and at each login and level-up); a longer gap is time away. None
    with less than `min_hours` of play seen."""
    pts = []
    for r in rows or []:
        try:
            if r.get("k", "xp") != "xp":
                continue
            pts.append((float(r["t"]), sample_level(r["lvl"], r.get("max")), float(r["xp"]), float(r.get("max") or 0)))
        except (KeyError, TypeError, ValueError):
            continue
    pts.sort()
    secs = gained = 0.0
    days: set[int] = set()
    for (t0, l0, x0, _m0), (t1, l1, x1, _m1) in zip(pts, pts[1:]):
        dt = t1 - t0
        if dt <= 0 or dt > gap_minutes * 60 or l1 < l0:
            continue
        g = (total(l1) + x1) - (total(l0) + x0)       # across level-ups too
        if g < 0:
            continue
        secs += dt
        gained += g
        days.add(int(t1 // 86400))
    hours = secs / 3600.0
    if hours < min_hours or gained <= 0:
        return None
    return {"xp_hour": gained / hours, "hours": round(hours, 1), "xp": int(gained), "days": len(days),
            "since": int(pts[0][0]) if pts else None}


def logged_rate(rows, start_ts, hours, min_hours: float = 2.0) -> dict | None:
    """{xp_hour, xp, hours}: XP an hour logged in, AFK included: the XP his samples (one character) rose by since
    `start_ts` (epoch seconds, the window Accountant Classic's `hours` cover) over those hours. The unit of the
    logged-in hours a week the level date multiplies it by. None without a window, `min_hours` of it, or two samples
    in it."""
    try:
        start, hrs = float(start_ts), float(hours)
    except (TypeError, ValueError):
        return None
    if hrs < min_hours:
        return None
    pts = []
    for r in rows or []:
        try:
            if r.get("k", "xp") != "xp" or float(r["t"]) < start:
                continue
            pts.append((float(r["t"]), position(r["lvl"], r["xp"], r.get("max"))))
        except (KeyError, TypeError, ValueError):
            continue
    pts.sort()
    if len(pts) < 2:
        return None
    gained = sum(max(0.0, b - a) for (_t0, a), (_t1, b) in zip(pts, pts[1:]))
    if gained <= 0:
        return None
    return {"xp_hour": gained / hrs, "xp": int(gained), "hours": hrs}


# Rested XP stops growing at 1.5 levels of the current level's XP, plus 4% for each rank of the Legacy perk Well Rested
# (measured Dec 25: the mage sat flat at exactly 1.56 and then 1.74 levels; tooltip of spell 1225478; the priest holds
# 5 ranks, so his cap is 1.8: research/priest/leveling-xp-rules.md section 4). The perk raises the fill rate the same way.
REST_CAP = 1.8


def rested_use(rows, gap_minutes: float = 20.0, days: float = 7.0) -> dict | None:
    """How his rested XP fills and how much of it his play spends, from the addon's XP samples (rows with t, lvl, xp,
    max, rest; one character), over the last `days` days of samples.

    Rested XP doubles the XP of kills (not quest turn-ins) until it is spent, and grows while he is away: in an inn or
    a city, 5% of the level every 8 hours (6% with his five ranks of Well Rested, measured), four times slower out in
    the world. Both are measured here
    instead of assumed: two samples more than `gap_minutes` apart with the same level and XP are time away, and the
    rest they gained, as a share of the level, is the fill rate; two samples closer than that are play, and the rest
    lost between them is what kills spent (XP earned between two samples a few hours apart counts as play too).

    {day_frac (rest a day away, as a share of the level; None under 6 hours away), away_hours, spent (rest spent
    while playing), gained (XP earned while playing), play_hours} or None without samples that carry the rest."""
    pts = []
    for r in rows or []:
        try:
            if r.get("k", "xp") != "xp" or r.get("rest") is None:
                continue
            rest = float(r["rest"])
            if rest != rest:          # NaN: a sample from before the addon carried the rest
                continue
            pts.append((float(r["t"]), sample_level(r["lvl"], r.get("max")), float(r["xp"]), float(r.get("max") or 0),
                        rest))
        except (KeyError, TypeError, ValueError):
            continue
    if len(pts) < 2:
        return None
    pts.sort()
    start = pts[-1][0] - days * 86400
    pts = [p for p in pts if p[0] >= start]
    away_s = away_frac = play_s = spent = gained = 0.0
    for (t0, l0, x0, m0, r0), (t1, l1, x1, m1, r1) in zip(pts, pts[1:]):
        dt = t1 - t0
        if dt <= 0 or l1 < l0:
            continue
        # play: samples close together, or XP earned between them within a few hours (the addon samples every 15
        # minutes while he plays, but a session's samples can sit further apart)
        if dt > 3 * 3600 or (dt > gap_minutes * 60 and l1 == l0 and x1 == x0):
            # away: the same level and XP, rest grew and is not at the cap (a capped bar would read as no growth)
            if l1 == l0 and x1 == x0 and m0 > 0 and r1 > r0 and r1 < REST_CAP * m0 * 0.99:
                away_s += dt
                away_frac += (r1 - r0) / m0
            continue
        play_s += dt
        spent += max(0.0, r0 - r1)
        gained += max(0.0, (total(l1) + x1) - (total(l0) + x0))
    away_h = away_s / 3600.0
    return {"day_frac": (away_frac / away_s * 86400) if away_h >= 6 else None, "away_hours": round(away_h, 1),
            "spent": int(spent), "gained": int(gained), "play_hours": round(play_s / 3600.0, 1)}
