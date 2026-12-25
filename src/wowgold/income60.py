"""Income at level 60: what each hour pays, a week's plan, and the epic mount's date range (config/income60.yaml).

Owner, Dec 13-14: at 60 he will raid casually, run dungeons, maybe battlegrounds; gathering is boring, and the game
should stay a fun side game. The question this answers is "what do I do with my next hour at 60, and when does that
buy the epic mount". The coach page shows it (coach.py, "Income at 60"); research/studies/2026-12-14-income-at-60.md
is the write-up with every source.

Method (stated so the page can be read without this file):
- Every source in the config is a three-case range [low, mid, high]. Gold written in the config is fixed (coin, vendor
  items, quest gold); every item named is priced on the primary house's last full market day (the daily median of the
  hourly lowest listing, coach.Prices) less the 5% cut, or at its vendor price when that is higher. A disenchanting
  basket is the expected output of one item on the Classic table.
- Gold an hour of a source is its value per unit over the unit's minutes. A cooldown also has a cap (one cast every
  `hours_between`), a weekly quest one a week, a pool of leftover quests a number of hours used once.
- A week at 60 (`week_plan`): the raid nights, the weekly quest, the Mooncloth casts once he is a tailor, the weekly
  sources, then every hour left goes to the best fun hourly source (dungeons); `farm=True` fills with the best
  source of all instead (the answer to "the date matters more than fun").
- The mount date (`simulate`): from his gold today, saving at his own pace (coach.saving_pace) until the day he reaches
  60 at his own level pace, then the week's plan a day at a time; the raid kit is paid every raid Tuesday from the
  shopping list's date once he is 60; the Tailoring switch is paid the first day he has its gold and its level, and
  the Mooncloth casts start then. The quest pool is added once at 60 (what its hours pay over the dungeon rate).
  low / mid / high take the low / mid / high value of every number, his 21 / 7 / 7-day saving pace, and the day he
  reaches 60: counted in XP at the fewest / middle / most of his stated hours a week (`capital.goals.leveling.
  hours_week`, wowgold.xp) when those are there, else his 21 / 7 / 3-day level pace.
- His own log replaces the estimates (`measured`): once his loot log holds `min_runs` level-60 runs in a dungeon zone
  (runs split at `run_gap_minutes`), the dungeon's mid becomes his own gold an hour (coin plus every looted item at
  the same prices), and low and high keep their ratio to the mid. His quest log's gold a quest at 60 is shown beside
  the pool's estimate.

Nothing here is sent anywhere or written to the data branch.
"""

from __future__ import annotations

import math
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pandas as pd

from .config import load_yaml

C = 10_000
CUT = 0.05
CASES = ("low", "mid", "high")
RAID_WEEKDAY = 1                  # Tuesday
HORIZON_DAYS = 3 * 365
KINDS = {"hourly", "weekly", "cooldown", "raid", "pool"}


def load(path: Path | str) -> dict:
    return load_yaml(Path(path), {}) or {}


def _tri(v: Any, default: float = 0.0) -> list[float]:
    """[low, mid, high] from a list of three numbers, a single number (all three) or nothing (default)."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return [float(v)] * 3
    if isinstance(v, (list, tuple)) and len(v) == 3 and all(isinstance(x, (int, float)) for x in v):
        return [float(x) for x in v]
    return [default] * 3


def problems(cfg: dict) -> list[str]:
    """What config/income60.yaml gets wrong (configcheck)."""
    out = []
    if not isinstance(cfg, dict):
        return ["not a mapping"]
    baskets = cfg.get("baskets") or {}
    ids = set()
    for i, s in enumerate(cfg.get("sources") or []):
        if not isinstance(s, dict) or not s.get("id"):
            out.append(f"sources[{i}]: needs an id")
            continue
        sid = s["id"]
        if sid in ids:
            out.append(f"sources {sid}: id used twice")
        ids.add(sid)
        if s.get("kind") not in KINDS:
            out.append(f"sources {sid}: kind must be one of {sorted(KINDS)}")
        for k in ("minutes", "gold", "costs", "lottery", "pool_hours", "gold_per_hour", "price_factor",
                  "decay_per_week", "floor_gold"):
            v = s.get(k)
            if v is not None and _tri(v, math.nan)[0] != _tri(v, math.nan)[0]:
                out.append(f"sources {sid}: {k} must be a number or [low, mid, high]")
        for b in (s.get("baskets") or {}):
            if b not in baskets:
                out.append(f"sources {sid}: basket {b} is not defined under baskets")
        if s.get("kind") in ("hourly",) and min(_tri(s.get("minutes"), 0)) <= 0:
            out.append(f"sources {sid}: an hourly source needs minutes > 0")
        if s.get("kind") == "cooldown" and not (s.get("hours_between") or 0) > 0:
            out.append(f"sources {sid}: a cooldown needs hours_between")
    for st in cfg.get("setup") or []:
        if isinstance(st, dict) and st.get("unlocks") and st["unlocks"] not in ids:
            out.append(f"setup {st.get('id')}: unlocks unknown source {st['unlocks']}")
    return out


# ------------------------------------------------------------------------------------------------- prices
class Pricer:
    """Copper a unit, net: the AH price less the cut on `day`, or the vendor price when higher; None when neither."""

    def __init__(self, prices, meta: dict[int, dict], house: int, day: str | None):
        self.px, self.meta, self.house, self.day = prices, meta or {}, house, day
        self.missing: set[str] = set()

    def value(self, name: str) -> float | None:
        ah = self.px.price(self.house, name, self.day) if (self.px is not None and self.day) else None
        i = self.px.item(self.house, name) if self.px is not None else None
        sell = (self.meta.get(i) or {}).get("sell") if i is not None else None
        sell = float(sell) if isinstance(sell, (int, float)) and sell > 1 else None
        vals = [v for v in ((1 - CUT) * ah if ah is not None else None, sell) if v is not None]
        if not vals:
            self.missing.add(name)
            return None
        return max(vals)

    def value_id(self, item: int) -> float:
        m = self.meta.get(int(item)) or {}
        name = m.get("name")
        v = self.value(name) if name else None
        if v is None:
            sell = m.get("sell")
            v = float(sell) if isinstance(sell, (int, float)) and sell > 1 else 0.0
        return v


def basket_value(basket: dict, pricer: Pricer) -> float:
    return sum(float(q) * (pricer.value(n) or 0.0) for n, q in (basket or {}).items())


def _cast_parts(s: dict, pricer: Pricer) -> tuple[float, float]:
    """A cooldown's (made, took): what its product sells for today, net, and what its reagents cost (copper)."""
    made = sum(float(q) * (pricer.value(n) or 0.0) for n, q in (s.get("makes") or {}).items())
    took = sum(float(q) * ((pricer.px.price(pricer.house, n, pricer.day) if pricer.px is not None and pricer.day
                            else None) or pricer.value(n) or 0.0) for n, q in (s.get("takes") or {}).items())
    return made, took


def cast_value(row: dict, k: int, weeks: float = 0.0) -> float:
    """Copper one cast pays in case k, `weeks` after the prices' day: the product's price times `price_factor`,
    falling `decay_per_week` (log) a week down to `floor_gold` (net of the cut), less the reagents; never below 0
    (he stops casting)."""
    c = row.get("cast") or {}
    made = c.get("made", 0.0) * c["factor"][k] * math.exp(-c["decay"][k] * max(weeks, 0.0))
    if c["floor"][k] > 0:
        made = max(made, min(c.get("made", 0.0) * c["factor"][k], (1 - CUT) * c["floor"][k] * C))
    return max(0.0, made - c.get("took", 0.0))


def _unit_value(s: dict, k: int, pricer: Pricer, baskets: dict) -> float:
    """Copper one unit of a source pays in case k (a run, a week, a raid night, a cast)."""
    if s.get("kind") == "cooldown":
        made, took = _cast_parts(s, pricer)
        return _tri(s.get("price_factor"), 1.0)[k] * made - took
    v = _tri(s.get("gold"))[k] * C - _tri(s.get("costs"))[k] * C + _tri(s.get("lottery"))[k] * C
    for n, q in (s.get("items") or {}).items():
        v += _tri(q)[k] * (pricer.value(n) or 0.0)
    for b, q in (s.get("baskets") or {}).items():
        v += _tri(q)[k] * basket_value(baskets.get(b) or {}, pricer)
    return v


def price_sources(cfg: dict, pricer: Pricer, measured: dict | None = None) -> list[dict]:
    """Each source priced: per unit and per hour of play (copper, [low, mid, high]), a week's cap, its flags."""
    baskets = cfg.get("baskets") or {}
    out = []
    for s in cfg.get("sources") or []:
        if not isinstance(s, dict) or s.get("kind") not in KINDS:
            continue
        kind = s["kind"]
        mins = _tri(s.get("minutes"), 0.0)
        unit = [_unit_value(s, k, pricer, baskets) for k in range(3)]
        if kind == "pool":
            per_hour = [x * C for x in _tri(s.get("gold_per_hour"))]
            unit = per_hour
        elif kind == "raid":
            per_hour = [u / (cfg.get("week", {}).get("raid_night_hours") or 3) for u in unit]
        else:
            per_hour = [u / m * 60 if m > 0 else None for u, m in zip(unit, mins)]
        row = {"id": s["id"], "name": s.get("name") or s["id"], "kind": kind, "fun": bool(s.get("fun", True)),
               "unit": s.get("unit") or {"weekly": "week", "cooldown": "cast", "raid": "night", "pool": "hour"}.get(kind),
               "minutes": mins, "per_unit": unit, "per_hour": per_hour, "grade": s.get("grade") or "D",
               "needs": s.get("needs") or {}, "note": s.get("note"), "measured": None}
        if kind == "cooldown":
            row["per_week_units"] = 168 / float(s["hours_between"])
            made, took = _cast_parts(s, pricer)
            row["cast"] = {"made": made, "took": took, "factor": _tri(s.get("price_factor"), 1.0),
                           "decay": _tri(s.get("decay_per_week")), "floor": _tri(s.get("floor_gold"))}
        elif kind == "weekly":
            row["per_week_units"] = float(s.get("per_week") or 1)
        if kind == "pool":
            row["pool_hours"] = _tri(s.get("pool_hours"))
        row["needs_runs"] = int(s.get("needs_runs") or 0)
        m = (measured or {}).get(s["id"])
        if m and m.get("per_hour") is not None and row["per_hour"][1]:
            mid = float(m["per_hour"])
            ratio = [(x / row["per_hour"][1]) if x is not None else 1.0 for x in row["per_hour"]]
            row["per_hour"] = [mid * r for r in ratio]
            if kind == "hourly" and mins[1] > 0:
                row["per_unit"] = [ph * mm / 60 for ph, mm in zip(row["per_hour"], mins)]
            row["measured"] = m
        out.append(row)
    dungeon = next((x for x in out if x["id"] == "dungeon"), None)
    for row in out:            # a weekly quest done in runs: an hour of those runs pays the run and its share of it
        if row["kind"] == "weekly" and row["needs_runs"] and dungeon:
            hrs = [row["needs_runs"] * dm / 60 + m / 60 for dm, m in zip(dungeon["minutes"], row["minutes"])]
            row["per_run"] = [u / row["needs_runs"] for u in row["per_unit"]]
            row["per_hour"] = [(dph or 0.0) + u / h if h > 0 else None
                               for dph, u, h in zip(dungeon["per_hour"], row["per_unit"], hrs)]
    return out


def ranked(sources: list[dict]) -> list[dict]:
    """Sources by their mid gold an hour, highest first (unknown last)."""
    return sorted(sources, key=lambda s: -(s["per_hour"][1] if s["per_hour"][1] is not None else -1e18))


# ------------------------------------------------------------------------------------------------- his own log
def measure(cfg: dict, loot: pd.DataFrame | None, quests: pd.DataFrame | None, pricer: Pricer) -> dict:
    """{source id: {per_hour, runs, minutes}} from his level-60 rows (module docstring); `quests60` carries gold a
    quest only (its time is not logged). Empty when the logs hold too little."""
    m = cfg.get("measured") or {}
    zones = {str(z).lower() for z in m.get("dungeon_zones") or []}
    out: dict[str, dict] = {}
    if loot is not None and not loot.empty and {"t", "zone"} <= set(loot.columns):
        lv = pd.to_numeric(loot.get("lvl"), errors="coerce") if "lvl" in loot else pd.Series(math.nan, index=loot.index)
        rows = loot[(lv >= 60) & loot["zone"].astype(str).str.lower().isin(zones)].sort_values("t")
        gap = float(m.get("run_gap_minutes") or 20) * 60
        runs: list[dict] = []
        for r in rows.itertuples(index=False):
            t = float(r.t)
            cur = runs[-1] if runs else None
            if cur is None or t - cur["last"] > gap or str(r.zone) != cur["zone"]:
                cur = {"zone": str(r.zone), "first": t, "last": t, "value": 0.0, "n": 0}
                runs.append(cur)
            cur["last"], cur["n"] = t, cur["n"] + 1
            coin = getattr(r, "coin", None)
            cur["value"] += float(coin) if isinstance(coin, (int, float)) and not pd.isna(coin) and coin > 0 else 0.0
            for x in getattr(r, "items", None) or []:
                if isinstance(x, dict) and x.get("i") is not None:
                    cur["value"] += int(x.get("q") or 1) * pricer.value_id(int(x["i"]))
        timed = [x for x in runs if x["n"] >= 2 and x["last"] > x["first"]]
        minutes = sum((x["last"] - x["first"]) * x["n"] / (x["n"] - 1) / 60 for x in timed)
        if len(timed) >= int(m.get("min_runs") or 5) and minutes > 0:
            out["dungeon"] = {"per_hour": sum(x["value"] for x in timed) / minutes * 60, "runs": len(timed),
                              "minutes": round(minutes, 1)}
    if quests is not None and not quests.empty and "money" in quests:
        lv = pd.to_numeric(quests.get("lvl"), errors="coerce") if "lvl" in quests else pd.Series(math.nan, index=quests.index)
        q = pd.to_numeric(quests.loc[lv >= 60, "money"], errors="coerce").dropna()
        if len(q) >= int(m.get("min_quests") or 20):
            out["quests60"] = {"per_quest": float(q.mean()), "quests": int(len(q))}
    return out


# ------------------------------------------------------------------------------------------------- a week
def week_plan(sources: list[dict], cfg: dict, k: int, hours: float, tailor: bool, farm: bool = False) -> dict:
    """A week at 60 in case k with `hours` of play: lines [(id, hours, copper)] and the total (copper, no kit)."""
    by = {s["id"]: s for s in sources}
    wk = cfg.get("week") or {}
    left = float(hours)
    lines = []

    def take(sid: str, h: float, gold: float) -> None:
        nonlocal left
        lines.append({"id": sid, "name": by[sid]["name"] if sid in by else sid, "hours": h, "gold": gold})
        left -= h

    raid = next((s for s in sources if s["kind"] == "raid"), None)
    if raid:
        nights = min(float(wk.get("raid_nights") or 0), left / float(wk.get("raid_night_hours") or 3))
        if nights > 0:
            take(raid["id"], nights * float(wk.get("raid_night_hours") or 3), nights * raid["per_unit"][k])
    for s in sources:
        if s["kind"] == "cooldown" and tailor and left > 0:
            n = s["per_week_units"]
            h = min(left, n * s["minutes"][k] / 60)
            take(s["id"], h, (h / (n * s["minutes"][k] / 60) if s["minutes"][k] else 1.0) * n * s["per_unit"][k])
    hourly = [s for s in sources if s["kind"] == "hourly" and s["per_hour"][k] is not None and (farm or s["fun"])]
    fill = max(hourly, key=lambda s: s["per_hour"][k], default=None)
    for s in sources:
        if s["kind"] != "weekly" or left < 0:
            continue
        if s["needs_runs"]:
            dungeon = by.get("dungeon")
            run_h = (dungeon["minutes"][k] / 60) if dungeon else 1.0
            if left < s["needs_runs"] * run_h + s["minutes"][k] / 60:
                continue
        h = min(left, s["per_week_units"] * s["minutes"][k] / 60)
        take(s["id"], h, s["per_week_units"] * s["per_unit"][k])
    if fill and left > 0:
        take(fill["id"], left, left * fill["per_hour"][k])
    return {"lines": lines, "total": sum(x["gold"] for x in lines), "hours": hours, "fill": fill["id"] if fill else None}


# ------------------------------------------------------------------------------------------------- the mount date
def _at(v, d: date) -> float:
    """A weekly amount that may change with the day (a function of the day) or not (a number)."""
    return float(v(d)) if callable(v) else float(v)


def simulate(start: date, gold: float, level: float, eta60: date | None, save_per_day: float | None,
             week_tailor: float, week_plain: float, tailor: bool, setup: dict | None, kit: float | None,
             raid_start: date | None, goal: float, mooncloth_week=0.0, pool_bonus: float = 0.0,
             ) -> dict:
    """The day the gold first reaches `goal` once he is 60 (module docstring), and the day the Tailoring switch is
    paid. date: the day; "never" past HORIZON_DAYS; None when an input is missing. `week_tailor` and
    `mooncloth_week` may be functions of the day (the Mooncloth price falling)."""
    if gold is None or eta60 is None or save_per_day is None:
        return {"mount": None, "switch": None}
    g, switch = float(gold), None
    lvl_rate = (60 - level) / max((eta60 - start).days, 1) if level < 60 else 0.0
    for i in range(0, HORIZON_DAYS + 1):
        d = start + timedelta(days=i)
        at60 = d >= eta60
        lvl = 60 if at60 else level + lvl_rate * i
        if i:
            if at60:
                g += (_at(week_tailor, d) if tailor else week_plain) / 7
            else:
                g += save_per_day + (_at(mooncloth_week, d) / 7 if tailor else 0.0)
            if d == eta60:
                g += pool_bonus
            if kit and raid_start and at60 and d >= raid_start and d.weekday() == RAID_WEEKDAY:
                g -= kit
        if not tailor and setup and g >= setup["gold"] * C and lvl >= float(setup.get("min_level") or 0):
            g -= float(setup.get("cost", setup["gold"])) * C
            tailor, switch = True, d
        if at60 and g >= goal:
            return {"mount": d, "switch": switch}
    return {"mount": "never", "switch": switch}


def _has(chars: list[dict], need: dict) -> bool:
    main = chars[0] if chars else None
    if not main or not need:
        return False
    have = {n: rk for n, rk, _ in main["profs"]}
    return all(isinstance(have.get(p), (int, float)) and have[p] >= v for p, v in need.items())


def xp_eta(level: int | None, frac: float, start: date | None, hours_week, table: dict | None = None) -> dict | None:
    """{low, mid, high}: the days he reaches 60 playing the fewest, the middle and the most of his stated hours a
    week, counted in XP (wowgold.xp, the level meter's own count). None when xp.py or the hours are missing."""
    try:
        from . import xp
    except ImportError:
        return None
    hw = [float(x) for x in (hours_week if isinstance(hours_week, (list, tuple)) else [hours_week])
          if isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0]
    if level is None or start is None or not hw:
        return None
    hours = xp.hours_left(int(level), frac, table=table)
    lo, hi = min(hw), max(hw)
    when = {name: start + timedelta(days=math.ceil(hours / (h / 7))) for name, h in
            (("low", lo), ("mid", (lo + hi) / 2), ("high", hi))}
    return {**when, "hours": hours, "hours_week": [lo, hi]}


def build(cfg: dict, prices, meta: dict, house: int, day: str | None, coach_r: dict, store=None,
          as_of: date | None = None, lvl_points: list | None = None, settings=None) -> dict:
    """Everything the page's "Income at 60" section says. `coach_r` is coach.build's result (gold, paces, level, kit)."""
    from . import coach

    pricer = Pricer(prices, meta, house, day)
    loot = quests = None
    if store is not None:
        from .ledger import load_income
        loot, quests = load_income(store, "loot"), load_income(store, "quests")
    meas = measure(cfg, loot, quests, pricer)
    sources = price_sources(cfg, pricer, meas)
    wk = cfg.get("week") or {}
    hours = _tri(wk.get("hours"), 20.0)
    setup = next((s for s in cfg.get("setup") or [] if isinstance(s, dict) and s.get("unlocks")), None)
    if setup is not None:
        # the gold to have saved is settings' capital.goals.tailoring_switch (via coach.goal_numbers, the one source);
        # what the switch costs once the crafts are sold back is the setup's own `cost_gold`
        setup = dict(setup)
        if coach_r.get("trigger_gold") is not None:
            setup["gold"] = coach_r["trigger_gold"]
        setup["cost"] = float(setup.get("cost_gold") or setup.get("gold") or 0)
    chars = coach_r.get("chars") or []
    tailor_now = bool(setup and _has(chars, setup.get("done_when") or {}))
    if setup and setup.get("unlocks"):
        unlocked = next((s for s in sources if s["id"] == setup["unlocks"]), None)
    else:
        unlocked = None
    # the mount's price is settings' riding60 (coach.goal_numbers); income60.yaml's mount_gold only for old callers
    goal = float(coach_r.get("epic_gold") or cfg.get("mount_gold") or coach.EPIC_MOUNT_HONORED_GOLD) * C
    r: dict[str, Any] = {"day": day, "house": house, "sources": ranked(sources), "measured": meas,
                         "unpriced": sorted(pricer.missing), "hours": hours, "tailor": tailor_now,
                         "setup": setup, "goal": goal, "kit": coach_r.get("kit_full")}
    pts = lvl_points or []
    lp = {w: (coach_r.get("level_pace") or {}).get(w) for w in (21, 7)}
    lp[3] = coach.level_pace(pts, 3) if pts else None
    level, start = coach_r.get("level"), coach_r.get("gold_day") or as_of
    etas = {}
    for w, p in lp.items():
        if level is not None and level >= 60:
            etas[w] = start
        elif p and p["per_day"] > 0 and level is not None and start:
            etas[w] = start + timedelta(days=math.ceil((60 - level) / p["per_day"]))
        else:
            etas[w] = None
    r["eta60"] = {"low": etas[21], "mid": etas[7], "high": etas[3] or etas[7]}
    r["eta60_from"] = "his level pace (21, 7 and 3 days)"
    lv = settings.get("capital.goals.leveling", {}) if settings is not None else {}
    lv = lv if isinstance(lv, dict) else {}
    pw = coach_r.get("played") or {}
    measured = bool(pw.get("hours_week") and str(lv.get("hours_from") or "played") != "stated")
    hw = [pw["hours_week"], pw["hours_week"]] if measured else lv.get("hours_week")
    by_xp = xp_eta(level, 0.5 if (level or 0) < 60 else 0.0, as_of or start, hw, lv.get("xp_hour"))
    # the level bar's own count when it has one (plan.leveling_status: his XP left at his own XP a logged-in hour),
    # so the page's level date, this section and the bar say one date (Dec 20: Jan 15 here at the /played table's
    # rate, Jan 2 on the bar)
    bar = coach_r.get("leveling") or {}
    bh = bar.get("hours") or {}
    if measured and bar.get("eta") and bar.get("basis") == "hours" and bh.get("left") and (level or 0) < 60:
        d = date.fromisoformat(bar["eta"])
        by_xp = {"low": d, "mid": d, "high": d, "hours": float(bh["left"]), "hours_week": [pw["hours_week"]] * 2}
    if by_xp and (level or 0) < 60:
        r["eta60"] = {k: by_xp[k] for k in CASES}
        r["eta60_from"] = ((f"the {by_xp['hours_week'][0]:g} hours a week he was logged in (measured), "
                            if measured else
                            f"his stated {by_xp['hours_week'][0]:.0f}-{by_xp['hours_week'][1]:.0f} hours a week, ")
                           + f"about {by_xp['hours']:.0f} hours of XP left")
    pace = coach_r.get("pace") or {}
    saves = {"low": (pace.get(21) or {}).get("per_day"), "mid": (pace.get(7) or {}).get("per_day"),
             "high": (pace.get(7) or {}).get("per_day")}
    pool = next((s for s in sources if s["kind"] == "pool"), None)
    dungeon = next((s for s in sources if s["id"] == "dungeon"), None)

    def plans(k: int, h: float, farm: bool = False) -> tuple[dict, dict]:
        return (week_plan(sources, cfg, k, h, True, farm), week_plan(sources, cfg, k, h, False, farm))

    def run(k: int, h: float, farm: bool = False, no_tailoring: bool = False) -> dict:
        wt, wp = plans(k, h, farm)
        bonus = 0.0
        if pool and dungeon and pool["per_hour"][k] is not None and dungeon["per_hour"][k] is not None:
            bonus = max(0.0, pool["pool_hours"][k] * (pool["per_hour"][k] - dungeon["per_hour"][k]))
        price_day = date.fromisoformat(day) if day else start

        def moon_wk(d: date, k: int = k) -> float:
            if not unlocked:
                return 0.0
            return unlocked["per_week_units"] * cast_value(unlocked, k, ((d - price_day).days if price_day else 0) / 7)

        moon_today = next((x["gold"] for x in wt["lines"] if unlocked and x["id"] == unlocked["id"]), 0.0)

        def week_t(d: date) -> float:      # the tailor's week with this day's Mooncloth price in place of today's
            return wt["total"] - moon_today + (moon_wk(d) * (moon_today / (unlocked["per_week_units"]
                                               * unlocked["per_unit"][k])) if moon_today and unlocked["per_unit"][k]
                                               else 0.0)
        name = CASES[k]
        res = simulate(start, coach_r.get("gold"), float(level) if level is not None else 0.0, r["eta60"][name],
                       saves[name], week_t, wp["total"], tailor_now, None if no_tailoring else setup,
                       coach_r.get("kit_full"), coach_r.get("raid_start"), goal, moon_wk, bonus)
        return {**res, "week": wt if (tailor_now or (res["switch"] and not no_tailoring)) else wp,
                "week_tailor": wt["total"], "week_plain": wp["total"]}

    r["grid"] = {CASES[k]: {h: run(k, h)["mount"] for h in hours} for k in range(3)}
    r["case"] = {CASES[k]: run(k, hours[1]) for k in range(3)}
    r["no_tailoring"] = run(1, hours[1], no_tailoring=True)
    r["farm"] = run(1, hours[1], farm=True)
    r["plan_mid"] = week_plan(sources, cfg, 1, hours[1], True)
    return r


# ------------------------------------------------------------------------------------------------- render
def _g(c: float | None, nd: int = 1) -> str:
    return "unknown" if c is None or (isinstance(c, float) and not math.isfinite(c)) else f"{c / C:,.{nd}f}g"


def _d(v) -> str:
    if v == "never":
        return "not within 3 years"
    if isinstance(v, date):
        return f"{v:%b} {v.day}, {v.year}"
    return "unknown"


def lines(r: dict) -> list[str]:
    L: list[str] = []
    a = L.append
    goal = r["goal"] / C
    a(f"## Income at 60 (house {r['house']}, prices of {r['day'] or 'unknown'})")
    lo, mid, hi = (r["case"][c]["mount"] for c in CASES)
    h = r["hours"]
    dm = "his own runs" if (r.get("measured") or {}).get("dungeon") else "an estimate, not measured yet"
    a(f"- **Epic mount ({goal:,.0f}g): {_d(mid)}** at the mid case, {_d(hi)} (high) to {_d(lo)} (low). The date "
      f"rests mostly on what an hour of dungeons pays at 60 ({dm}) and on Mooncloth falling. All at "
      f"{h[1]:.0f} hours a week at 60 (the grid below has {h[0]:.0f} and {h[2]:.0f}). "
      f"60 by {_d(r['eta60']['mid'])}"
      + (f" ({_d(r['eta60']['high'])} to {_d(r['eta60']['low'])})" if r['eta60']['high'] != r['eta60']['low'] else "")
      + f", from {r.get('eta60_from') or 'his level pace'}.")
    sw = r["case"]["mid"].get("switch")
    if r["tailor"]:
        a("- Tailoring is on the main: the Mooncloth casts are in every week.")
    elif r["setup"]:
        cost = r["setup"].get("cost", r["setup"]["gold"])
        a(f"- The Tailoring switch (once {r['setup']['gold']}g is saved; about {cost:,.0f}g once its crafts are sold "
          f"back) is paid {_d(sw)} in the mid case. Without it the mount "
          f"comes {_d(r['no_tailoring']['mount'])}; farming solo instead of dungeons (the date over fun) "
          f"{_d(r['farm']['mount'])}.")
    a("")
    a("| what | gold an hour (low-mid-high) | a week can hold | fun | grade |")
    a("|---|---|---|---|---|")
    for s in r["sources"]:
        ph = s["per_hour"]
        rate = ("no time of its own" if ph[1] is None else
                f"**{_g(ph[1])}** ({_g(ph[0])}-{_g(ph[2])})")
        if s["kind"] == "cooldown":
            feb = ""
            if s.get("cast") and r.get("day"):
                d0 = date.fromisoformat(r["day"])
                later = date(d0.year + (d0.month >= 2), 2, 1)
                feb = f", {_g(cast_value(s, 1, (later - d0).days / 7))} by {later:%b} {later.day} (falling)"
            cap = f"{s['per_week_units']:.2f} casts, {_g(s['per_unit'][1])} each today{feb}"
        elif s["kind"] == "weekly" and s.get("per_run"):
            cap = f"once, {_g(s['per_unit'][1])} (+{_g(s['per_run'][1])} on each of its {s['needs_runs']} runs)"
        elif s["kind"] == "weekly":
            cap = f"once, {_g(s['per_unit'][1])}" if s["per_unit"][1] else "once, no gold"
        elif s["kind"] == "pool":
            cap = f"{s['pool_hours'][1]:.0f} hours once"
        elif s["kind"] == "raid":
            cap = f"two nights, {_g(s['per_unit'][1])} each"
        else:
            cap = (f"any hours ({_g(s['per_unit'][1])} a {s['unit']})" if s["unit"] != "hour" else "any hours")
        mark = f" (his own: {s['measured']['runs']} runs)" if s.get("measured") and s["measured"].get("runs") else ""
        a(f"| {s['name']}{mark} | {rate} | {cap} | {'yes' if s['fun'] else 'no (farming)'} | {s['grade']} |")
    a("")
    pm = r["plan_mid"]
    kit = r["kit"]
    parts = "; ".join(f"{x['name'].split(' (')[0]} {x['hours']:.1f} h {_g(x['gold'])}" for x in pm["lines"])
    net = pm["total"] - (kit or 0)
    moon = next((x for x in r["sources"] if x.get("cast")), None)
    later = ""
    if moon and r.get("day") and any(x["id"] == moon["id"] for x in pm["lines"]):
        d0 = date.fromisoformat(r["day"])
        feb = date(d0.year + (d0.month >= 2), 2, 1)
        today_wk = next(x["gold"] for x in pm["lines"] if x["id"] == moon["id"])
        feb_wk = moon["per_week_units"] * cast_value(moon, 1, (feb - d0).days / 7)
        later = (f" At {feb:%b} {feb.day}'s expected Mooncloth price the week is {_g(pm['total'] - today_wk + feb_wk)}"
                 f" ({_g(pm['total'] - today_wk + feb_wk - (kit or 0))} net); the mount date counts the fall.")
    a(f"- A mid week ({pm['hours']:.0f} h, as a tailor, today's prices): {parts}. **{_g(pm['total'])}** before the "
      f"raid kit ({_g(kit)}), **{_g(net)} net**.{later}")
    a("")
    a(f"| mount date | {' | '.join(f'{x:.0f} h a week' for x in h)} |")
    a(f"|---|{'---|' * len(h)}")
    for c in CASES:
        a(f"| {c} | {' | '.join(_d(r['grid'][c][x]) for x in h)} |")
    q = r["measured"].get("quests60")
    if q:
        a(f"- His own quests at 60: {_g(q['per_quest'], 2)} a quest over {q['quests']} quests.")
    if not r["measured"]:
        a("- Not measured yet: every rate above is an estimate until his addon's loot log holds level-60 runs.")
    if r["unpriced"]:
        a(f"- Not priced today: {', '.join(r['unpriced'])}.")
    return L
