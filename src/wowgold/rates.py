"""His gold an hour and XP an hour by activity, measured: questing, dungeons by name, auction sales, merchant sales,
disenchanting; and the dates they give for his gold goals and level 60.

Coordinator's pick, Dec 15, 2026 (after the owner's "keep going"): the first Tailoring trip's date and the epic mount
forecast rested on a guess for the gold he makes while questing. This module measures it from his own records and
feeds it into those dates, with a range and a plain note when a rate stands on too few hours.

Where each line comes from (one basis a line, said on the page):
- **live**: his synced logs, from Dec 14, 2026 on. Accountant Classic (synced beside WowGold.lua since this change;
  `ledger.ingest_accountant`) gives gold in and out by kind and the minutes he was online in every hour of a day;
  Goblin Ledger's XP samples give the XP of a day; Dungeon Journal runs (`ledger/runs/`, addon 0.9.0) give dungeons.
  A live line replaces its history line once it has `live_min_hours` logged-in hours over `live_min_days` days.
- **history**: `config/measured_rates.yaml`, written once from RestedXP, Dungeon Journal, his gold history and his
  auction log (research/studies/activity_rates.py, Dec 15).

Definitions:
- Questing gold = quest rewards + looted coin + merchant sales - merchant purchases - repairs - flights - training:
  what a day of leveling pays besides the auction house, NET of what leveling costs. Hours are LOGGED-IN hours, AFK
  included, the same unit as `capital.goals.leveling.hours_week`. A questing day: online 30 minutes or more, XP
  gained, and no more than half its minutes in dungeon runs.
- Dungeon gold = coin + the merchant value of his loot, per minute of the run (first pull to end): focused minutes,
  without forming the group or the trip.
- Disenchanting = what the blues he wins would give disenchanted (`disenchant_blue`, Classic's table assumed) over
  their merchant value, priced on the day; greens are not counted until his loot log holds them.
- Auction sales = his sales net of the cut over the last AUCTION_DAYS days (`sold` in the auction log). Purchases are
  not taken off: they are spending, not an activity.
- Ranges: a live line's low and high are its slowest and fastest day (two days or more); the history line's are
  stated in the yaml (the hours RestedXP can bound, his slowest and fastest level).

Nothing here acts in the game or changes a setting.
"""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd

from . import xp as xp_mod
from .config import load_yaml

C = 10_000
QUEST_IN = ("QUEST", "LOOT", "MERCH")
QUEST_OUT = ("MERCH", "REPAIRS", "TAXI", "TRAIN")
MIN_DAY_MINUTES = 30
AUCTION_DAYS = 14
MIN_RUN_KILLS = 5
SHOW_DUNGEONS = 4          # the dungeons he ran last (by name) are listed
UNKNOWN = "unknown"


def load(path: Path | str) -> dict:
    p = Path(path)
    return (load_yaml(p) or {}) if p.is_file() else {}


def _num(v) -> float | None:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _short(v) -> str:
    return str(v or "").split("|")[-1].split("-")[0]


def _tri(v) -> list[float] | None:
    """[low, mid, high] from a yaml list; None when it is not one."""
    if isinstance(v, (list, tuple)) and len(v) == 3 and all(_num(x) is not None for x in v):
        return [float(x) for x in v]
    return None


# ------------------------------------------------------------------------------------------------- live inputs
def xp_by_day(samples: list[dict], tz: ZoneInfo) -> dict[str, float]:
    """XP gained on each local day, from the addon's XP samples (one character, any order): the rise between two
    samples goes to the later one's day, across level-ups too."""
    pts = []
    for r in samples or []:
        t, lv, x = _num(r.get("t")), _num(r.get("lvl")), _num(r.get("xp"))
        if t is not None and lv is not None and x is not None and r.get("k", "xp") == "xp":
            pts.append((t, xp_mod.position(int(lv), x, r.get("max"))))
    pts.sort()
    out: dict[str, float] = {}
    for (_t0, a), (t1, b) in zip(pts, pts[1:]):
        if b > a:
            day = datetime.fromtimestamp(t1, tz).date().isoformat()
            out[day] = out.get(day, 0.0) + (b - a)
    return out


def load_runs(store) -> list[dict]:
    """Dungeon Journal runs synced by the addon (`ledger/runs/`, 0.9.0: t, t1, dg, kxp, oxp, coin, iv, kills), the
    latest copy of each run (an open run is uploaded again as it grows). Empty before 0.9.0."""
    d = Path(store.root) / "ledger" / "runs"
    if not d.is_dir():
        return []
    best: dict[tuple, dict] = {}
    for f in sorted(d.glob("*.jsonl")):
        for r in store.read_jsonl(f.relative_to(store.root).as_posix()):
            t0 = _num(r.get("t")) if isinstance(r, dict) else None
            if t0 is None:
                continue
            k = (_short(r.get("c")), r.get("id"), int(t0))
            if k not in best or (_num(r.get("t1")) or t0) >= (_num(best[k].get("t1")) or t0):
                best[k] = r
    return sorted(best.values(), key=lambda r: _num(r.get("t")) or 0)


def _range(rates: list[float], pooled: float) -> list[float]:
    """[low, mid, high]: the slowest and fastest day around the pooled rate; one day gives no range."""
    if len(rates) >= 2:
        return [min(rates), pooled, max(rates)]
    return [pooled, pooled, pooled]


def _side(kinds: dict, kind: str, i: int) -> float:
    """Copper in (i=0) or out (i=1) of one kind on an Accountant Classic day."""
    v = kinds.get(kind)
    return float(v[i]) if isinstance(v, (list, tuple)) and len(v) == 2 and _num(v[i]) is not None else 0.0


def live_questing(days: dict[str, dict], xp_day: dict[str, float], run_min: dict[str, float]) -> dict | None:
    """Questing from Accountant Classic's days (one character: {day: {min, kinds}}) and the XP of each day."""
    rows = []
    for day, d in sorted((days or {}).items()):
        mins = _num((d or {}).get("min")) or 0.0
        xp = xp_day.get(day, 0.0)
        if mins < MIN_DAY_MINUTES or xp <= 0 or run_min.get(day, 0.0) > mins / 2:
            continue
        k = d.get("kinds") or {}
        gold = sum(_side(k, x, 0) for x in QUEST_IN) - sum(_side(k, x, 1) for x in QUEST_OUT)
        rows.append({"day": day, "hours": mins / 60, "gold": gold, "xp": xp,
                     "quest": _side(k, "QUEST", 0), "loot": _side(k, "LOOT", 0), "merch": _side(k, "MERCH", 0)})
    if not rows:
        return None
    h = sum(r["hours"] for r in rows)
    gold, xp = sum(r["gold"] for r in rows), sum(r["xp"] for r in rows)
    return {"days": len(rows), "hours": round(h, 1), "gold_c": int(gold), "xp": int(xp),
            "gold_hour_c": _range([r["gold"] / r["hours"] for r in rows], gold / h),
            "xp_hour": _range([r["xp"] / r["hours"] for r in rows], xp / h),
            "from": rows[0]["day"], "to": rows[-1]["day"],
            "parts_c": {k: int(sum(r[k] for r in rows)) for k in ("quest", "loot", "merch")}}


def run_minutes_by_day(runs: list[dict], tz: ZoneInfo) -> dict[str, float]:
    out: dict[str, float] = {}
    for r in runs:
        t0, t1 = _num(r.get("t")), _num(r.get("t1"))
        if t0 is not None and t1 is not None and t1 > t0:
            day = datetime.fromtimestamp(t0, tz).date().isoformat()
            out[day] = out.get(day, 0.0) + (t1 - t0) / 60
    return out


# ------------------------------------------------------------------------------------------------- dungeons
def dungeon_rows(snapshot: list[dict], runs: list[dict], since: date | None, tz: ZoneInfo) -> list[dict]:
    """One row a dungeon name: the history's runs plus the synced runs after the history's date."""
    by: dict[str, dict] = {}
    for d in snapshot or []:
        if isinstance(d, dict) and d.get("name"):
            by[str(d["name"])] = {**d, "basis": "history"}
    for r in runs:
        t0, t1 = _num(r.get("t")), _num(r.get("t1"))
        if t0 is None or t1 is None or t1 - t0 < 300 or (_num(r.get("kills")) or 0) < MIN_RUN_KILLS:
            continue
        day = datetime.fromtimestamp(t0, tz).date()
        if since and day <= since:
            continue
        name = str(r.get("dg") or "?")
        d = by.setdefault(name, {"name": name, "runs": 0, "minutes": 0, "kill_xp": 0, "coin_c": 0, "vendor_c": 0,
                                 "blues_won": 0, "levels": None, "last": None})
        d["runs"] += 1
        d["minutes"] += (t1 - t0) / 60
        d["kill_xp"] += (_num(r.get("kxp")) or 0) + (_num(r.get("oxp")) or 0)
        d["coin_c"] += _num(r.get("coin")) or 0
        d["vendor_c"] += _num(r.get("iv")) or 0
        d["last"] = day.isoformat()
        d["basis"] = "live" if d.get("basis") != "history" else "history + live"
    out = []
    for d in by.values():
        m = float(d.get("minutes") or 0)
        if m <= 0 or not d.get("runs"):
            continue
        out.append({**d, "minutes": round(m), "per_run_min": round(m / d["runs"]),
                    "gold_hour_c": (float(d.get("coin_c") or 0) + float(d.get("vendor_c") or 0)) / m * 60,
                    "xp_hour": float(d.get("kill_xp") or 0) / m * 60,
                    "blues_run": float(d.get("blues_won") or 0) / d["runs"]})
    return sorted(out, key=lambda d: str(d.get("last") or ""))


def blue_value(cfg: dict, level: int | None, pricer) -> float | None:
    """Copper disenchanting one blue of this level gives over selling it to a merchant; None unpriced."""
    if pricer is None or level is None:
        return None
    for row in cfg.get("disenchant_blue") or []:
        lo, hi = (row.get("levels") or [0, 0])[:2]
        if lo <= level <= hi:
            vals = [(pricer.value(n), q) for n, q in (row.get("gives") or {}).items()]
            if any(v is None for v, _ in vals):
                return None
            return max(0.0, sum(v * float(q) for v, q in vals) - float(cfg.get("blue_vendor_c") or 0))
    return None


# ------------------------------------------------------------------------------------------------- auction
def auction_sales(events: pd.DataFrame | None, name: str | None, now: datetime, days: int = AUCTION_DAYS) -> dict | None:
    """His auction sales net of the cut over the last `days` days: {gold_c, per_day_c, n}."""
    if events is None or getattr(events, "empty", True) or "e" not in events:
        return None
    t = pd.to_numeric(events.get("t"), errors="coerce")
    sel = (events["e"] == "sold") & (t >= (now - timedelta(days=days)).timestamp()) & (t <= now.timestamp())
    if name and "c" in events:
        sel &= events["c"].astype(str).str.split("-").str[0] == _short(name)
    net = pd.to_numeric(events.loc[sel, "net"], errors="coerce").fillna(0) if "net" in events else pd.Series(dtype=float)
    if net.empty:
        return {"gold_c": 0, "per_day_c": 0.0, "n": 0, "days": days}
    return {"gold_c": int(net.sum()), "per_day_c": float(net.sum()) / days, "n": int(len(net)), "days": days}


# ------------------------------------------------------------------------------------------------- build
def build(store, settings, config_dir: Path, now: datetime, inv: dict | None = None, pricer=None,
          events: pd.DataFrame | None = None) -> dict:
    """Every activity's rates and the questing line the forecasts use (module docstring)."""
    from . import ledger as ledger_mod
    from . import plan as plan_mod

    cfg = load(Path(config_dir) / "measured_rates.yaml")
    tz = ZoneInfo(str(settings.get("time.timezone", "America/Phoenix") or "America/Phoenix"))
    inv = inv if inv is not None else (store.read_json("ledger/inventory.json", {}) or {})
    name, char = plan_mod.leveling_char(inv)
    min_h, min_d = float(cfg.get("live_min_hours") or 8), int(cfg.get("live_min_days") or 3)
    out: dict[str, Any] = {"char": _short(name) if name else None, "level": int((char or {}).get("level") or 0) or None,
                           "min_hours": min_h, "min_days": min_d}

    # questing: live (Accountant + XP samples) beside the history line
    try:
        samples = plan_mod.xp_samples(ledger_mod.load_income(store, "progress"), name)
    except Exception:  # noqa: BLE001  a damaged log loses only the live line
        samples = []
    acct = store.read_json(ledger_mod.ACCOUNTANT_DAYS, {}) or {}
    days = (acct.get(_short(name)) if isinstance(acct, dict) and name else None) or {}
    # the hours a week he is logged in on this character (plan.played_week): the forecasts' hours once measured
    out["played"] = plan_mod.played_week(days, now, tz=tz)
    runs = load_runs(store)
    runs_me = [r for r in runs if not name or _short(r.get("c")) == _short(name)]
    live = live_questing(days, xp_by_day(samples, tz), run_minutes_by_day(runs_me, tz))
    q = cfg.get("questing") or {}
    hist = None
    if _tri(q.get("gold_hour_c")):
        hist = {"gold_hour_c": _tri(q["gold_hour_c"]), "xp_hour": _tri(q.get("xp_hour")),
                "hours": (_tri(q.get("hours")) or [None, None, None])[1], "levels": q.get("levels"),
                "window": q.get("window"), "gold_c": q.get("gold_c")}
    use_live = bool(live and live["hours"] >= min_h and live["days"] >= min_d)
    out["questing"] = {"live": live, "history": hist, "basis": "live" if use_live else ("history" if hist else None)}
    pick = live if use_live else hist
    out["questing"]["gold_hour_c"] = pick["gold_hour_c"] if pick else None
    out["questing"]["xp_hour"] = pick.get("xp_hour") if pick else None
    out["questing"]["thin"] = not use_live

    # merchant sales (inside the questing gold): Accountant's MERCH in over his online hours
    mins = sum(_num((d or {}).get("min")) or 0 for d in days.values())
    merch = sum(_side((d or {}).get("kinds") or {}, "MERCH", 0) for d in days.values())
    out["vendor"] = {"gold_hour_c": merch / (mins / 60), "hours": round(mins / 60, 1), "days": len(days)} \
        if mins >= MIN_DAY_MINUTES else None

    # dungeons by name, and what disenchanting the blues would add
    since = None
    try:
        since = date.fromisoformat(str(cfg.get("as_of"))[:10]) if cfg.get("as_of") else None
    except ValueError:
        since = None
    rows = dungeon_rows(cfg.get("dungeons") or [], runs_me, since, tz)
    for d in rows:
        lv = (d.get("levels") or [None, None])[-1] or out["level"]
        v = blue_value(cfg, int(lv) if lv else None, pricer)
        d["disenchant_run_c"] = v * d["blues_run"] if v is not None else None
        d["disenchant_hour_c"] = (v * float(d.get("blues_won") or 0) / d["minutes"] * 60) if v is not None and d["minutes"] else None
    out["dungeons"] = rows[-SHOW_DUNGEONS:]
    v_now = blue_value(cfg, out["level"], pricer)
    out["disenchant"] = {"blue_c": v_now, "level": out["level"]} if v_now is not None else None

    # auction sales
    if events is None:
        try:
            events = ledger_mod.load_events(store, months=2)
        except Exception:  # noqa: BLE001
            events = None
    out["auction"] = auction_sales(events, name, now)
    return out


# ------------------------------------------------------------------------------------------------- forecasts
def reach(today: date, have_c: float, goal_c: float, gold_hour_c: float | None, hours_week: float) -> date | None:
    """The day his gold reaches the goal at this rate and these hours a week; today when it already has."""
    if have_c is None or gold_hour_c is None:
        return None
    if have_c >= goal_c:
        return today
    per_day = gold_hour_c * hours_week / 7
    if per_day <= 0:
        return None
    days = math.ceil((goal_c - have_c) / per_day)
    return today + timedelta(days=days) if days <= 3 * 365 else None


def gold_dates(today: date, have_c: float | None, goal_c: float, rate: list[float] | None,
               hours_week: tuple[float, float]) -> dict | None:
    """{early, mid, late, hours: [low, mid, high]}: the fastest rate at the most hours, the middle at the middle, the
    slowest at the fewest. Hours of play to go at the middle rate in `hours`."""
    if not rate or have_c is None:
        return None
    lo_h, hi_h = hours_week
    mid_h = (lo_h + hi_h) / 2
    left = max(0.0, goal_c - have_c)
    return {"early": reach(today, have_c, goal_c, rate[2], hi_h), "mid": reach(today, have_c, goal_c, rate[1], mid_h),
            "late": reach(today, have_c, goal_c, rate[0], lo_h),
            "hours": [left / rate[2] if rate[2] > 0 else None, left / rate[1] if rate[1] > 0 else None,
                      left / rate[0] if rate[0] > 0 else None]}


def level_dates(today: date, level: int | None, frac: float, rate: list[float] | None, hours_week: tuple[float, float],
                target: int = 60, scale_50: float = 28700 / 22500) -> dict | None:
    """Level `target` at his questing XP an hour (the 50s scaled by `scale_50`, settings' own ratio): {early, mid,
    late, hours [fast, mid, slow]}."""
    if not rate or not level or level >= target:
        return None
    hrs = [xp_mod.hours_left(level, frac, target, table={40: r, 50: r * scale_50}) for r in (rate[2], rate[1], rate[0])]
    lo_h, hi_h = hours_week
    mid_h = (lo_h + hi_h) / 2

    def day(h: float, per_week: float) -> date:
        return today + timedelta(days=math.ceil(h / per_week * 7))
    return {"early": day(hrs[0], hi_h), "mid": day(hrs[1], mid_h), "late": day(hrs[2], lo_h), "hours": hrs}


def epic_dates(today: date, have_c: float | None, goal_c: float, rate: list[float] | None,
               hours_week: tuple[float, float], at60: tuple[dict | None, float | None]) -> dict | None:
    """The epic mount at his questing gold an hour until level 60 (the level dates), then `at60[1]` copper a day:
    {early, mid, late}. The income at 60 is the plan's (income60.py), not a measurement."""
    lvl, per60 = at60
    if not rate or have_c is None or per60 is None or not lvl:
        return None
    out = {}
    for key, r, h in (("early", rate[2], hours_week[1]), ("mid", rate[1], sum(hours_week) / 2),
                      ("late", rate[0], hours_week[0])):
        d60, gold, d = lvl[key], float(have_c), today
        while gold < goal_c and (d - today).days < 3 * 365:
            d += timedelta(days=1)
            gold += per60 if d >= d60 else r * h / 7
        out[key] = d if gold >= goal_c else None
    return out


# ------------------------------------------------------------------------------------------------- words
def _g(c: float | None, nd: int = 1) -> str:
    return UNKNOWN if c is None else f"{c / C:,.{nd}f}g"


def _k(x: float | None) -> str:
    return UNKNOWN if x is None else f"{x / 1000:.1f}k"


def _d(v: date | None) -> str:
    return UNKNOWN if v is None else f"{v:%b} {v.day}"


def lines(r: dict | None, fc: dict | None = None) -> list[str]:
    """The coach page's section: the rates table, then the dates they give (`fc`: forecasts())."""
    if not r:
        return []
    q = r.get("questing") or {}
    live, hist = q.get("live"), q.get("history")
    if not (live or hist or r.get("dungeons")):
        return []               # nothing measured: no section (the goals keep their paces)
    L = ["## Gold and XP an hour, by activity (measured)"]
    a = L.append
    a("")
    a("| activity | gold an hour | XP an hour | measured over | basis |")
    a("|---|---|---|---|---|")
    if hist:
        lv = hist.get("levels") or ["?", "?"]
        gr, xr = hist["gold_hour_c"], hist.get("xp_hour")
        a(f"| Questing, levels {lv[0]}-{lv[1]} | **{_g(gr[1])}** ({_g(gr[0])}-{_g(gr[2])}) | "
          f"**{_k(xr[1]) if xr else UNKNOWN}** ({_k(xr[0]) if xr else UNKNOWN}-{_k(xr[2]) if xr else UNKNOWN}) | "
          f"{hist.get('hours') or UNKNOWN:g} logged-in hours, {(hist.get('window') or ['?'])[0]} to "
          f"{(hist.get('window') or ['?', '?'])[-1]} | history (gold history, RestedXP) |")
    if live:
        gr, xr = live["gold_hour_c"], live["xp_hour"]
        thin = "" if q.get("basis") == "live" else f"; **too few hours** (needs {r['min_hours']:g} over {r['min_days']} days)"
        a(f"| Questing, live | {_g(gr[1])} ({_g(gr[0])}-{_g(gr[2])}) | {_k(xr[1])} ({_k(xr[0])}-{_k(xr[2])}) | "
          f"{live['hours']:g} hours on {live['days']} day(s) | Accountant Classic + XP samples{thin} |")
    else:
        a("| Questing, live | not yet | not yet | 0 hours | Accountant Classic + XP samples: no questing day synced "
          "yet |")
    v = r.get("vendor")
    if v:
        few = "; too few hours" if v["hours"] < r["min_hours"] else ""
        a(f"| Merchant sales (part of questing) | {_g(v['gold_hour_c'], 2)} | | {v['hours']:g} hours on "
          f"{v['days']} day(s) | Accountant Classic{few} |")
    for d in r.get("dungeons") or []:
        lv = d.get("levels") or [None, None]
        at = f" at {lv[0]}" + (f"-{lv[1]}" if lv[1] and lv[1] != lv[0] else "") if lv[0] else ""
        de = f"; disenchanting its blues +{_g(d['disenchant_hour_c'])}" if d.get("disenchant_hour_c") else ""
        a(f"| {d['name']}{at} | {_g(d['gold_hour_c'])}{de} | {_k(d['xp_hour'])} (kills) | {d['runs']} run(s), "
          f"{d['per_run_min']} min each | Dungeon Journal ({d.get('basis', 'history')}) |")
    au = r.get("auction")
    if au:
        a(f"| Auction sales | {_g(au['per_day_c'])} a day | | {au['n']} sales in {au['days']} days | his auction log |")
    a("")
    a("- Questing gold is what a day of leveling pays besides the auction house, net of training, repairs and flights; "
      "hours are logged-in hours, AFK included, the unit of the hours a week the dates use. Dungeon minutes are "
      "focused minutes (first pull to end), without forming the group or the trip there.")
    if q.get("thin"):
        a(f"- **The questing line rests on {hist.get('hours') if hist else 0:g} hours of one stretch (Dec 11-13)**"
          f" until Accountant Classic has {r['min_hours']:g} hours over {r['min_days']} questing days: read the dates "
          "below as a range, not a promise." if hist else "- No questing rate yet: the dates below are unknown.")
    dz = r.get("disenchant")
    if dz:
        a(f"- Disenchanting a blue at {dz['level']} gives about {_g(dz['blue_c'], 2)} over its merchant price "
          "(Classic's table, assumed on Forever). Greens are not counted until his loot log holds questing days.")
    if fc:
        a("")
        hw = fc.get("hours_week") or (0, 0)
        if fc.get("hours_from") == "played":
            pw = fc.get("played") or {}
            at = (f"at the {hw[0]:g} logged-in hours a week Accountant Classic measured on this character since "
                  f"{_d(date.fromisoformat(pw['since'])) if pw.get('since') else '?'}")
        else:
            at = f"at {hw[0]:g}-{hw[1]:g} logged-in hours a week"
        a(f"**What these rates say** ({at}, questing gold only; auction sales come on top):")
        for key, label in (("trip", "First Tailoring trip"), ("switch", "Tailoring switch"), ("epic", "Epic mount"),
                           ("level60", "Level 60")):
            x = fc.get(key)
            if not x:
                continue
            what = x.get("what", "")
            if x.get("done"):
                a(f"- {label} ({what}): already in hand.")
                continue
            if not x.get("mid"):
                continue
            hrs = x.get("hours")
            hh = f", about {hrs[1]:.0f} hours of play ({hrs[0]:.0f}-{hrs[2]:.0f})" if hrs and None not in hrs else ""
            a(f"- {label} ({what}): **{_d(x.get('mid'))}** ({_d(x.get('early'))} to {_d(x.get('late'))}){hh}.")
    return L


def forecasts(r: dict | None, today: date, gold_c: float | None, settings, goals: dict, char: dict | None,
              at60_per_day_c: float | None, level60: date | None = None) -> dict | None:
    """The dates the questing rates give: the first Tailoring trip, the Tailoring switch, level 60, the epic mount.
    `level60`, the level bar's own date (plan.leveling_status), replaces the questing rate's when given, so the raid
    readiness line, the gold cases and the bar say one date (Dec 20: Jan 10 here, Jan 20 on the bar)."""
    if not r:
        return None
    q = r.get("questing") or {}
    lv_cfg = settings.get("capital.goals.leveling", {}) or {}
    hw = lv_cfg.get("hours_week") if isinstance(lv_cfg, dict) else None
    hw = (float(hw[0]), float(hw[-1])) if isinstance(hw, (list, tuple)) and hw else (30.0, 40.0)
    hw_from = "stated"
    pw = r.get("played") or {}
    if pw.get("hours_week") and str((lv_cfg or {}).get("hours_from") or "played") != "stated":
        hw, hw_from = (float(pw["hours_week"]), float(pw["hours_week"])), "played"     # Dec 18: measured, not stated
    out: dict[str, Any] = {"hours_week": hw, "hours_from": hw_from, "played": pw or None}
    rate = q.get("gold_hour_c")
    # a Tailoring switch that is done has no date left to forecast (Dec 25: the page still dated "First Tailoring
    # trip (21g): Dec 26" for a tailor at 231)
    behind = bool(goals.get("tailoring_done"))
    trip = goals.get("trip_gold")
    if trip and not behind:
        out["trip"] = {"what": f"{trip:g}g", **(gold_dates(today, gold_c, trip * C, rate, hw) or {}),
                       "done": gold_c is not None and gold_c >= trip * C}
    sw = goals.get("trigger_gold")
    if sw and not behind:
        out["switch"] = {"what": f"{sw:g}g", **(gold_dates(today, gold_c, sw * C, rate, hw) or {}),
                         "done": gold_c is not None and gold_c >= sw * C}
    level = r.get("level")
    frac = 0.5
    if char and float(char.get("xpMax") or 0) > 0:
        frac = max(0.0, min(0.99, float(char.get("xp") or 0) / float(char["xpMax"])))
    xp_hour = q.get("xp_hour")
    if not xp_hour:
        lv = (r.get("questing") or {}).get("history") or {}
        xp_hour = lv.get("xp_hour")
    l60 = level_dates(today, level, frac, xp_hour, hw) if level else None
    if level60 is not None and level and level < 60:
        l60 = {"early": level60, "mid": level60, "late": level60, "hours": (l60 or {}).get("hours")}
    if l60:
        out["level60"] = {"what": f"from {level}", **l60}
    elif level and level >= 60:
        l60 = {"early": today, "mid": today, "late": today}
    epic = goals.get("epic_gold")
    if epic:
        e = epic_dates(today, gold_c, epic * C, rate, hw, (l60, at60_per_day_c))
        if e:
            out["epic"] = {"what": f"{epic:,}g, the income plan at 60 from the level-60 date", **e}
    return out
