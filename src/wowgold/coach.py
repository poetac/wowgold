"""The coach page: one plain-English markdown page for the owner's long goals (horizons of 3 to 12 months).

Owner, Dec 13-14: the project becomes a long-term coach and play caller, with only big, decision-changing callouts.
`wowgold coach [--out FILE] [--as-of DATE]` writes the page from the data branch and the config only. Nothing here is
sent to Discord, scheduled, or written to the data branch.

Sections:
  1. Goals: gold now, saving pace (7 and 21 days), level and level pace, professions at the latest sync, the epic
     mount date under three income cases (with and without a weekly raid kit; the at-60 income counts only from the
     level-60 date), and the Tailoring trigger date.
  1b. Character (character.py): from the addon sync, gear and the upgrades config/gear.yaml lists for his level,
     talents, Undercity and supply-faction standing, Merchant's Favor, the next profession rank to train, and the
     one step to update the addon when the synced copy is older than the repository's.
  1c. Income at 60 (income60.py, config/income60.yaml): every income source priced on the house, ranked by gold an
     hour, a mid week's plan, and the epic mount's date range under three cases and three weekly hours.
  2. Raid kit: the shopping list's first list priced on the primary house, its range over the seven houses, its
     30-day median and its share of a week's income.
  2b. Healing gear (gear.py, config/gear.yaml, the gear research of Dec 14): the auction house pieces he can wear at
     his synced level priced today against their 7-day median, what opens in the next five levels, and the healing
     enchants' reagents priced today against his Enchanting rank.
  2c. Raid readiness (raid_ready.py, config/raid_ready.yaml): each raid's gate against his sync: level 60, The
     Watchers' standing and the raid weeks to Honored, the Drakefire Amulet chain's next step from his turn-ins.
  3. Profession signals: the Mooncloth cooldown's value and its 14-day trend; enchanting endgame against leveling
     materials over 14 days.
  4. Prediction cards: every frozen card, its decision line, score date and status (verdict once scored).
  3b. Trade factions: what a Merchant's Favor and a point of Durotar Supply reputation cost today (favor.py), the
     road to Honored, the Favor his recipes need, Undercity's cloth donations.
  5. Sell or hold: the goods he gathers (hold_sell.py, the hold-or-sell study of Dec 14 kept live): the call per
     good on the last valid days of the seven Normal houses, at most ten lines.
  5b. How these calls have done (call_record.py): the sell-or-hold calls and the kit's evening rule replayed on the
     archive and scored; a call type whose recent hit range lies below one half is flagged (with hysteresis),
     and a flagged sell-or-hold call is not made.
  6. The next 90 days of the calendar.
  7. Callouts: at most three, only what changes a decision now.

Every number comes from the data; a missing input prints "unknown".

Methods (stated, so the page can be read without this file):
- Saving pace: the day-to-day changes of state/gold_history.json inside the window, summed and divided by the days
  the window's points span. A single change that drops BIG_SPEND_G or more on the day a reserve goal was bought
  (config `done_on`, `gold`) counts as the change plus the goal's price, so the rest of that day's income is kept
  (riding on Dec 12, 2026: -58.4g read as +31.6g); any other drop that large counts as 0; smaller drops (repairs,
  training) count. (Until Dec 14 the goal's day counted 0, which dropped that day's income: study
  research/studies/2026-12-14-gold-per-minute.md.)
- The epic mount cases: the 21-day and 7-day paces carried forward, and the measured pace until the level-60 date
  (7-day level pace, else 21-day) followed by AT60_INCOME_G from that date. (Until Dec 14 the at-60 income was
  counted from today, at level 45, which put the mount weeks early.)
- Prices: the daily `min_med` (the median of the day's hourly lowest listings) on a full market day, one whose
  coverage (snapshots, capped by hours covered) reaches FULL_DAY_HOURS. A good with several ids takes the one with
  the most units listed that day.
- Trends: the median price over the last TREND_SPAN_DAYS full days against the same span TREND_DAYS earlier.
"""

from __future__ import annotations

import json
import math
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd
import yaml

from . import call_record, character, datahealth, favor, gear, hold_sell, income60, raid_ready, rates, shopping
from . import xp as xp_mod
from .calendar import Calendar
from .config import Paths, Settings
from .store import Store
from .universe import Universe, norm

C = 10_000   # copper per gold

# ------------------------------------------------------------------------------------------ goals (owner, Dec 13-14)
# One source for each goal number: config/settings.yaml. The epic mount is capital.reserve_goals `riding60` (gold:
# what he pays, 900g at Honored with Undercity; list_gold: 1,000g before the discount), the Tailoring switch is
# capital.goals.tailoring_switch (gold, to_skill). The constants below are only the fallbacks for a settings file that
# lacks them, and the page says when it used one (Dec 14 consistency review, docs/notes/consistency-2026-12-14.md).
EPIC_GOAL_ID = "riding60"
TAILORING_GOAL_ID = "tailoring230"
EPIC_MOUNT_GOLD = 1000            # fallback: Journeyman Riding with the first epic mount, list price (Forever)
EPIC_MOUNT_HONORED_GOLD = 900     # fallback: the same at Honored with Undercity
TAILORING_TRIGGER_G = 40          # fallback: gold in hand before the switch (research/tailoring-2026-12-14, PR 87)
TAILORING_TO_SKILL = 230          # fallback: Mooncloth is learned at Tailoring 230 on Forever
LEVEL_CAP = 60
# Assumed income once at 60 (farming plus a cooldown or enchanting income): an assumption, never a measurement.
AT60_INCOME_G = 20.0
RAID_START_FALLBACK = date(2027, 1, 12)   # the first raid week, when the shopping list has no date
RAID_WEEKDAY = 1                          # Tuesday: the weekly reset, when a week's kit is bought
HORIZON_DAYS = 3 * 365                    # an ETA further than this reads "not within 3 years"

# ------------------------------------------------------------------------------------------------- methods
BIG_SPEND_G = 20          # a one-day drop this large is a goal bought (riding), not a fall in income
PACE_WINDOWS = (7, 21)
MIN_PACE_DAYS = 3         # a pace needs points spanning at least this many days
FULL_DAY_HOURS = 12       # a market day counts when its coverage reaches this many hours (the 12-hour rule)
TREND_DAYS = 14
TREND_SPAN_DAYS = 3       # each end of a trend is the median of this many full days
KIT_MEDIAN_DAYS = 30
KIT_MEDIAN_MIN_DAYS = 10  # a 30-day median needs at least this many priced days
MARKET_DAY_HOUR = 10       # a market day starts 10:00 UTC
MOONCLOTH_CUT = 0.95      # Mooncloth sold on the auction house keeps 95% (the 5% faction cut)
FELCLOTH_PER_CD = 2
MOONCLOTH = "Mooncloth"
FELCLOTH = "Felcloth"
ENCHANT_ENDGAME = ["Large Brilliant Shard", "Greater Eternal Essence", "Illusion Dust", "Nexus Crystal"]
ENCHANT_LEVELING = ["Strange Dust", "Soul Dust", "Vision Dust", "Dream Dust", "Lesser Mystic Essence",
                    "Greater Mystic Essence", "Lesser Nether Essence", "Greater Nether Essence",
                    "Small Glimmering Shard", "Large Glimmering Shard", "Small Glowing Shard", "Large Glowing Shard",
                    "Small Radiant Shard"]
CALENDAR_DAYS = 90
DECISION_CHARS = 110

# ------------------------------------------------------------------------------------------------- callouts
MAX_CALLOUTS = 3
KIT_CHEAP_DROP = 0.25     # the raid kit this far under its 30-day median: buy two weeks
MOONCLOTH_FLOOR_G = 15    # a cooldown worth less than this no longer pays for the Tailoring switch
NO_CALLS = "No big calls this month."

UNKNOWN = "unknown"


# ------------------------------------------------------------------------------------------------- goal numbers
def goal_numbers(settings: Settings) -> dict:
    """The epic mount and the Tailoring switch as config/settings.yaml states them (the one source), with the
    module's fallbacks where a key is missing. Read by the coach page and the Discord coach alike."""
    goals = {str(x.get("id")): x for x in settings.get("capital.reserve_goals", []) or [] if isinstance(x, dict)}
    epic = goals.get(EPIC_GOAL_ID) or {}
    sw = settings.get("capital.goals.tailoring_switch", {}) or {}
    gold = epic.get("gold")
    return {"epic_gold": int(gold) if isinstance(gold, (int, float)) else EPIC_MOUNT_HONORED_GOLD,
            "epic_list_gold": int(epic.get("list_gold") or EPIC_MOUNT_GOLD),
            "epic_from_settings": isinstance(gold, (int, float)),
            "trigger_gold": int(sw.get("gold") or TAILORING_TRIGGER_G),
            # the first Tailoring trip (tailoring230's first_trip_gold): the gold of the first batch of materials
            "trip_gold": _num((goals.get(TAILORING_GOAL_ID) or {}).get("first_trip_gold")),
            # the switch is behind him (the goal is marked done): no date for it is forecast any more
            "tailoring_done": bool((goals.get(TAILORING_GOAL_ID) or {}).get("done")),
            "trigger_skill": int(sw.get("to_skill") or TAILORING_TO_SKILL)}


def _num(v: Any) -> float | None:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None


def epic_words(r: dict) -> str:
    """'1,000g before the Honored discount' when the list price differs, else 'list price'."""
    lst = r.get("epic_list_gold", EPIC_MOUNT_GOLD)
    return f"{lst:,}g before the Honored discount" if lst != r.get("epic_gold") else "list price"


# ------------------------------------------------------------------------------------------------- small helpers
def _day(v: Any) -> date | None:
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v).strip()[:10])
    except (TypeError, ValueError):
        return None


def _points(raw: Any, as_of: date) -> list[tuple[date, float]]:
    """state/*_history.json -> sorted (day, value) pairs up to as_of, the last value of a day winning."""
    pts = (raw or {}).get("points") if isinstance(raw, dict) else None
    out: dict[date, float] = {}
    for p in pts if isinstance(pts, list) else []:
        if not isinstance(p, (list, tuple)) or len(p) != 2:
            continue
        d = _day(p[0])
        try:
            v = float(p[1])
        except (TypeError, ValueError):
            continue
        if d is not None and d <= as_of and math.isfinite(v):
            out[d] = v
    return sorted(out.items())


def g(c: float | None, nd: int = 1) -> str:
    """Copper as gold with one decimal ("13.4g"); unknown when missing."""
    if c is None or (isinstance(c, float) and not math.isfinite(c)):
        return UNKNOWN
    return f"{c / C:,.{nd}f}g"


def pct(x: float | None) -> str:
    return UNKNOWN if x is None or not math.isfinite(x) else f"{x * 100:+.0f}%"


def say(d: date | None) -> str:
    return UNKNOWN if d is None else f"{d:%b} {d.day}, {d.year}"


def say_short(d: date | None) -> str:
    return UNKNOWN if d is None else f"{d:%b} {d.day}"


# ------------------------------------------------------------------------------------------------- 1. goals
def saving_pace(points: list[tuple[date, float]], days: int, purchases: dict[date, float] | None = None,
                since: date | None = None) -> dict | None:
    """Copper a day over the last `days` (module docstring), from `since` at the earliest. A drop of BIG_SPEND_G or more
    on the day a goal was bought (`purchases`: done_on -> the goal's copper) counts as that day's change plus the
    goal's price: what he earned that day besides the purchase is income. Any other drop that large counts as 0."""
    if len(points) < 2:
        return None
    end = points[-1][0]
    start = end - timedelta(days=days)
    if since is not None and since > start:
        start = since
    pts = [p for p in points if p[0] >= start]
    if len(pts) < 2:
        return None
    span = (pts[-1][0] - pts[0][0]).days
    if span < MIN_PACE_DAYS:
        return None
    total, skipped, added = 0.0, 0.0, 0.0
    for (_, a), (d, b) in zip(pts, pts[1:]):
        if b - a <= -BIG_SPEND_G * C:
            cost = (purchases or {}).get(d)
            if cost and b - a + cost >= 0:
                total += b - a + cost
                added += cost
                continue
            skipped += b - a
            continue
        total += b - a
    return {"per_day": total / span, "span": span, "skipped": skipped, "added_back": added}


def goal_purchases(goals: list) -> dict[date, float]:
    """done_on -> copper of every reserve goal marked done with a day and a price (config capital.reserve_goals)."""
    out: dict[date, float] = {}
    for x in goals or []:
        if not isinstance(x, dict) or not x.get("done"):
            continue
        d, gold = _day(x.get("done_on")), x.get("gold")
        try:
            gold = float(gold)
        except (TypeError, ValueError):
            continue
        if d is not None and math.isfinite(gold) and gold > 0:
            out[d] = out.get(d, 0.0) + gold * C
    return out


def level_pace(points: list[tuple[date, float]], days: int) -> dict | None:
    if len(points) < 2:
        return None
    end = points[-1][0]
    pts = [p for p in points if p[0] >= end - timedelta(days=days)]
    span = (pts[-1][0] - pts[0][0]).days if len(pts) >= 2 else 0
    if span < MIN_PACE_DAYS:
        return None
    xp_day = (xp_mod.total(int(pts[-1][1]), 0.5) - xp_mod.total(int(pts[0][1]), 0.5)) / span
    return {"per_day": (pts[-1][1] - pts[0][1]) / span, "span": span, "gained": pts[-1][1] - pts[0][1],
            "xp_day": xp_day}


def reach_day(start: date, have: float, goal: float, per_day: float | None, kit: float | None = None,
              raid_start: date | None = None, then: tuple[date, float] | None = None) -> date | None | str:
    """The first day the gold reaches `goal`, saving `per_day` (copper) and paying `kit` every raid Tuesday from
    raid_start; with `then` = (day, copper), saving that from the day on instead (the income at 60 from the day he
    reaches it). Already there: start. "never" when it is not reached within HORIZON_DAYS; None when unknown."""
    if have is None or per_day is None:
        return None
    if have >= goal:
        return start
    gold = have
    for i in range(1, HORIZON_DAYS + 1):
        d = start + timedelta(days=i)
        gold += then[1] if then and d >= then[0] else per_day
        if kit and raid_start and d >= raid_start and d.weekday() == RAID_WEEKDAY:
            gold -= kit
        if gold >= goal:
            return d
    return "never"


def _eta(v) -> str:
    if v == "never":
        return "not within 3 years"
    return say(v) if isinstance(v, date) or v is None else str(v)


def professions(inv: dict) -> list[dict]:
    """Each synced character, highest level first: {level, profs: [(name, rank, max)]}. The highest is the main."""
    out = []
    for ch in ((inv or {}).get("chars") or {}).values():
        if not isinstance(ch, dict):
            continue
        profs = ch.get("professions") or []
        if isinstance(profs, dict):
            profs = list(profs.values())
        rows = [(str(p.get("name")), p.get("rank"), p.get("max")) for p in profs if isinstance(p, dict) and p.get("name")]
        try:
            lvl = int(ch.get("level"))
        except (TypeError, ValueError):
            lvl = None
        out.append({"level": lvl, "profs": rows})
    return sorted(out, key=lambda c: -(c["level"] or 0))


# ------------------------------------------------------------------------------------------------- prices
class Prices:
    """Daily min_med of full market days, per house, read once."""

    def __init__(self, store: Store, meta: dict[int, dict], as_of: date):
        self.store, self.as_of, self.meta = store, as_of, meta or {}
        self.by_name: dict[str, list[int]] = {}
        for i, m in (meta or {}).items():
            if (m or {}).get("name") and not m.get("missing"):
                self.by_name.setdefault(norm(m["name"]), []).append(int(i))
        self._houses: dict[int, pd.DataFrame] = {}

    def house(self, h: int) -> pd.DataFrame:
        """{day x item} of min_med on full days up to as_of (empty when the house has none)."""
        if h not in self._houses:
            d = self.store.load_daily(h, months=3)
            if d.empty:
                self._houses[h] = pd.DataFrame()
            else:
                d = d[d["day"] <= self.as_of.isoformat()]
                cov = d.groupby("day").agg(obs=("obs", "max"), hc=("hours_covered", "max"))
                cov = cov["obs"].astype(float).clip(upper=cov["hc"].fillna(0).astype(float)).clip(upper=24)
                full = set(cov[cov >= FULL_DAY_HOURS].index)
                d = d[d["day"].isin(full)]
                px = pd.to_numeric(d["min_med"], errors="coerce")
                d = d.assign(px=px.where(px > 0), q=pd.to_numeric(d["qty_avg"], errors="coerce").fillna(0))
                self._houses[h] = d
        return self._houses[h]

    def days(self, h: int) -> list[str]:
        d = self.house(h)
        return sorted(d["day"].unique()) if not d.empty else []

    def item(self, h: int, name: str) -> int | None:
        ids = self.by_name.get(norm(name)) or []
        if not ids:
            return None
        d = self.house(h)
        if not d.empty:
            on = d[d["item"].isin(ids)].groupby("item")["q"].sum()
            if len(on):
                return int(on.idxmax())
        return min(ids)

    def price(self, h: int, name: str, day: str) -> float | None:
        i, d = self.item(h, name), self.house(h)
        if i is None or d.empty:
            return None
        r = d[(d["item"] == i) & (d["day"] == day)]["px"].dropna()
        return float(r.iloc[0]) if len(r) else None

    def span_median(self, h: int, name: str, end: str, n: int = TREND_SPAN_DAYS) -> float | None:
        """Median price over the last n full days at or before `end` (each within n + 2 calendar days of it)."""
        i, d = self.item(h, name), self.house(h)
        if i is None or d.empty:
            return None
        lo = (date.fromisoformat(end) - timedelta(days=n + 2)).isoformat()
        r = d[(d["item"] == i) & (d["day"] <= end) & (d["day"] > lo)].sort_values("day")["px"].dropna().tail(n)
        return float(r.median()) if len(r) else None

    def change(self, h: int, name: str, day: str, back: int = TREND_DAYS) -> float | None:
        a = self.span_median(h, name, (date.fromisoformat(day) - timedelta(days=back)).isoformat())
        b = self.span_median(h, name, day)
        return math.log(b / a) if a and b else None


def kit_cost(px: Prices, h: int, lines: list[dict], day: str) -> tuple[float | None, list[str]]:
    """Sum of qty x price for lines on day; (None, missing names) when any line is unpriced."""
    total, missing = 0.0, []
    for ln in lines:
        p = px.price(h, ln["name"], day)
        if p is None:
            missing.append(ln["name"])
        else:
            total += p * ln["qty"]
    return (None if missing else total), missing


# ------------------------------------------------------------------------------------------------- build
def kit_shift(cal_path: Path, start: str, day: str) -> dict | None:
    """{from (the first market day after it), what}: the latest supply change on the calendar (type respawn_change)
    inside the kit median's window, start..day (market days, ISO); None without one or without a calendar."""
    try:
        cal = Calendar.load(cal_path)
    except (OSError, KeyError, ValueError, TypeError, yaml.YAMLError):
        return None
    best = None
    for ev in cal.events:
        if ev.type != "respawn_change" or ev.recurring:
            continue
        md = (ev.start - timedelta(hours=MARKET_DAY_HOUR)).date()     # the market day it fell in
        first = (md + timedelta(days=1)).isoformat()
        if start < first <= day and (best is None or first > best["from"]):
            best = {"from": first, "what": ev.short or ev.name}
    return best


def build(store: Store, settings: Settings, config_dir: Path, pred_dir: Path, as_of: date) -> dict:
    """Everything the page says, as numbers (copper, dates) and short texts; None where an input is missing."""
    primary = settings.primary_house
    houses = [primary] + [h for h in settings.hourly_houses if h != primary]
    r: dict[str, Any] = {"as_of": as_of, "house": primary}

    # 1. goals ------------------------------------------------------------------------------------------------
    gold = _points(store.read_json("state/gold_history.json", {}), as_of)
    lvl = _points(store.read_json("state/level_history.json", {}), as_of)
    r["gold"] = gold[-1][1] if gold else None
    r["gold_day"] = gold[-1][0] if gold else None
    goal_list = [x for x in settings.get("capital.reserve_goals", []) or [] if isinstance(x, dict)]
    # the week's pace counts from the last goal bought, as the plan's gold scoreboard does (plan.gold_status), so the
    # page and the brief read one number: Dec 17, "+5.7g a day this week" here (Dec 10-11's saving for riding and the
    # day he bought it) beside "+2g 1s since Dec 12, about 40s a day" in the brief. The 21 days stay the long view.
    bought = goal_purchases(goal_list)
    r["pace"] = {w: saving_pace(gold, w, bought, since=max(bought) if bought and w == PACE_WINDOWS[0] else None)
                 for w in PACE_WINDOWS}
    r["level"] = int(lvl[-1][1]) if lvl else None
    r["level_pace"] = {w: level_pace(lvl, w) for w in PACE_WINDOWS}
    r["level_eta"] = {}
    for w, p in r["level_pace"].items():
        if r["level"] is not None and r["level"] >= LEVEL_CAP:
            r["level_eta"][w] = lvl[-1][0]
        elif p and p["per_day"] > 0 and r["level"] is not None:
            # counted in XP (wowgold.xp): the levels ahead are bigger than the ones the pace was measured on
            r["level_eta"][w] = lvl[-1][0] + timedelta(days=math.ceil(
                xp_mod.left(r["level"], 0.5, LEVEL_CAP) / p["xp_day"]))
        else:
            r["level_eta"][w] = None
    inv = store.read_json("ledger/inventory.json", {}) or {}
    # the leveling bar's own count (plan.leveling_status): XP left at the hours a week he plays, his recent pace
    # beside it, so the page, Discord and the bar say the same date
    from . import ledger as ledger_mod
    from . import plan as plan_mod
    lv_cfg = settings.get("capital.goals.leveling", {}) or {}
    name, char = plan_mod.leveling_char(inv)
    try:
        samples = plan_mod.xp_samples(ledger_mod.load_income(store, "progress"), name)
    except Exception:  # noqa: BLE001  a damaged log only loses his own rate, never the page
        samples = []
    # the run's own clock on the day it is built (Dec 20: noon UTC is 5 am in Phoenix, so the day's later play counted
    # against five hours of it: 17.9 hours a week here, 16.5 on the plan's bar); noon of a past day otherwise
    lv_now = min(datetime.now(timezone.utc),
                 datetime.combine(as_of, datetime.min.time(), timezone.utc) + timedelta(days=1))
    if lv_now.date() < as_of:
        lv_now = datetime.combine(as_of, datetime.min.time(), timezone.utc) + timedelta(hours=12)
    tz = ZoneInfo(str(settings.get("time.timezone", "America/Phoenix") or "America/Phoenix"))
    r["played"] = plan_mod.played_week(plan_mod.played_days(store, name), lv_now, tz=tz)
    r["leveling"] = plan_mod.leveling_status([[d.isoformat(), v] for d, v in lvl], lv_now,
                                             lv_cfg if isinstance(lv_cfg, dict) else {}, char, samples,
                                             r["played"]) if lvl else None
    # dungeons against questing (sessions.py): Dungeon Journal's runs beside his XP samples, the last two weeks
    try:
        from . import sessions as sessions_mod
        r["sessions"] = sessions_mod.build(
            ledger_mod.load_income(store, "runs"), ledger_mod.load_income(store, "progress"),
            ledger_mod.load_income(store, "quests"), ledger_mod.load_income(store, "money"),
            ledger_mod.load_income(store, "loot"), store.load_items_meta(), char, name,
            [[d.isoformat(), v] for d, v in lvl], datetime.combine(as_of, datetime.min.time(), timezone.utc)
            + timedelta(days=1))
    except Exception:  # noqa: BLE001  a damaged log only loses this section, never the page
        r["sessions"] = None
    r["chars"] = professions(inv)
    r["character"] = character.build(inv, Path(config_dir).parent, Path(config_dir), settings)
    # the day the game last saved his character (logout or /reload), not the day it was uploaded: the upload of an
    # old save is still an old save (datahealth.save_time; Dec 14, Enchanting 120 on the page at 150 in game)
    saved = datahealth.save_time(inv) if isinstance(inv, dict) else None
    r["synced"] = saved.date() if saved else None
    r.update(goal_numbers(settings))

    # 2. raid kit ---------------------------------------------------------------------------------------------
    lists = shopping.load(Path(config_dir) / "shopping.yaml")
    kit = lists[0] if lists else None
    r["kit_name"] = kit["name"] if kit else None
    r["raid_start"] = kit["need_by"] if kit else RAID_START_FALLBACK
    core = [ln for ln in (kit or {}).get("lines", []) if ln["group"] == "core" and ln["qty"] and not ln["need_by"]]
    extra = [ln for ln in (kit or {}).get("lines", []) if ln["group"] == "extra" and ln["qty"] and not ln["need_by"]]
    px = Prices(store, store.load_items_meta(), as_of)
    days = px.days(primary)
    day = days[-1] if days else None
    r["price_day"] = day
    r["kit_core"] = r["kit_extra"] = r["kit_median"] = None
    r["kit_missing"], r["kit_range"], r["kit_median_days"] = [], None, 0
    if day and core:
        r["kit_core"], miss = kit_cost(px, primary, core, day)
        r["kit_extra"], miss2 = kit_cost(px, primary, extra, day) if extra else (0.0, [])
        r["kit_missing"] = miss + miss2
        per_house = {}
        for h in houses:
            hd = px.days(h)
            hday = day if day in hd else (hd[-1] if hd else None)
            if hday:
                v, _ = kit_cost(px, h, core, hday)
                if v is not None:
                    per_house[h] = v
        if len(per_house) >= 2:
            lo, hi = min(per_house, key=per_house.get), max(per_house, key=per_house.get)
            r["kit_range"] = {"lo": per_house[lo], "lo_h": lo, "hi": per_house[hi], "hi_h": hi, "n": len(per_house)}
        start = (date.fromisoformat(day) - timedelta(days=KIT_MEDIAN_DAYS - 1)).isoformat()
        # a change to supply on the calendar (respawn_change: Dec 17, every herb node gives twice the herbs) moves the
        # kit's level for good, so its median counts only the market days after it: the core sat 35% under a 30-day
        # median made of pre-hotfix days and the page said "cheap, buy two weeks" every day of the new normal
        shift = kit_shift(Path(config_dir) / "calendar.yaml", start, day)
        if shift:
            start, r["kit_median_from"] = shift["from"], shift
        hist = [v for d in days if d >= start for v in [kit_cost(px, primary, core, d)[0]] if v is not None]
        r["kit_median_days"] = len(hist)
        if len(hist) >= KIT_MEDIAN_MIN_DAYS:
            r["kit_median"] = float(pd.Series(hist).median())
    full_kit = None if r["kit_core"] is None or r["kit_extra"] is None else r["kit_core"] + r["kit_extra"]
    r["kit_full"] = full_kit

    # 2b. healing gear --------------------------------------------------------------------------------------------
    r["gear"] = gear_section(px, primary, day, Path(config_dir), r["chars"][0] if r["chars"] else None, r["level"])

    # epic mount and Tailoring trigger (after the kit: the ETA pays a kit each raid week) ------------------------
    p21, p7 = (r["pace"][w]["per_day"] if r["pace"][w] else None for w in (21, 7))
    # the income plan at 60 (income60.py, config/income60.yaml): priced sources, a week's plan, the mount range
    r["income60"] = None
    inc_path = Path(config_dir) / "income60.yaml"
    if inc_path.exists():
        r["income60"] = income60.build(income60.load(inc_path), px, store.load_items_meta(), primary, day, r,
                                       store=store, as_of=as_of, lvl_points=lvl, settings=settings)
    at60_name, at60_per = (("the income plan at 60 (mid week)", r["income60"]["plan_mid"]["total"] / 7)
                           if r["income60"] else ("assumed at 60", AT60_INCOME_G * C))
    # the income at 60 starts the day he reaches 60 (the 7-day level pace's date, else the 21-day one), and until
    # then he saves at his measured pace (the 7-day one, else the 21-day one): never the level-60 income at level 45
    bar = r.get("leveling") or {}
    at60_day = ((date.fromisoformat(bar["eta"]) if bar.get("eta") and bar.get("basis") == "hours" else None)
                or r["level_eta"].get(7) or r["level_eta"].get(21))
    pre60 = p7 if p7 is not None else p21
    r["cases"] = [
        {"name": "his 21-day pace", "per_day": p21},
        {"name": "his 7-day pace", "per_day": p7},
        {"name": f"his pace, then {at60_name}", "per_day": pre60 if at60_day else None,
         "then": (at60_day, at60_per) if at60_day else None},
    ]
    # his measured gold an hour by activity (rates.py): questing gold at the hours a week he plays, then the income
    # plan at 60 from the level-60 date those rates give; and the dates they give for every gold goal
    try:
        r["rates"] = rates.build(store, settings, Path(config_dir),
                                 datetime.combine(as_of, datetime.min.time(), timezone.utc) + timedelta(hours=12), inv,
                                 income60.Pricer(px, store.load_items_meta(), primary, day))
        bar60 = (r.get("leveling") or {}).get("eta") if (r.get("leveling") or {}).get("basis") == "hours" else None
        r["rates_fc"] = rates.forecasts(r["rates"], as_of, r["gold"], settings, goal_numbers(settings), char, at60_per,
                                        date.fromisoformat(bar60) if bar60 else None)
    except Exception:  # noqa: BLE001  a damaged log loses this section, never the page
        r["rates"] = r["rates_fc"] = None
    mfc = (r.get("rates_fc") or {})
    q_rate = ((r.get("rates") or {}).get("questing") or {}).get("gold_hour_c")
    if q_rate and mfc.get("level60"):
        hw = mfc["hours_week"]
        r["cases"].append({"name": "his questing gold an hour (measured), then " + at60_name,
                           "per_day": q_rate[1] * sum(hw) / 2 / 7, "then": (mfc["level60"]["mid"], at60_per),
                           "measured": True})
    # 2c. raid readiness (raid_ready.py): each raid's gate against his sync, the Drakefire chain from his turn-ins
    r["raid_ready"] = raid_ready_section(store, Path(config_dir), inv, name, char, r["level"],
                                         (mfc.get("level60") or {}).get("mid") or at60_day)
    start = r["gold_day"] or as_of
    for cs in r["cases"]:
        th = cs.get("then")
        cs["no_raid"] = reach_day(start, r["gold"], r["epic_gold"] * C, cs["per_day"], then=th)
        cs["raid"] = (reach_day(start, r["gold"], r["epic_gold"] * C, cs["per_day"], full_kit, r["raid_start"], then=th)
                      if full_kit is not None else None)
    main = r["chars"][0] if r["chars"] else None
    r["main_tailor"] = bool(main and any(n == "Tailoring" for n, _, _ in main["profs"]))
    r["trigger"] = {w: (reach_day(start, r["gold"], r["trigger_gold"] * C, pv),
                        reach_day(start, r["gold"], r["trigger_gold"] * C, pv, full_kit, r["raid_start"])
                        if full_kit is not None else None)
                    for w, pv in ((21, p21), (7, p7))}

    # 3. profession signals -------------------------------------------------------------------------------------
    r["moon"] = r["moon_trend"] = r["moon_then"] = None
    if day:
        m, f = px.price(primary, MOONCLOTH, day), px.price(primary, FELCLOTH, day)
        if m is not None and f is not None:
            r["moon"] = MOONCLOTH_CUT * m - FELCLOTH_PER_CD * f
            r["moon_price"], r["felcloth_price"] = m, f
        then = (date.fromisoformat(day) - timedelta(days=TREND_DAYS)).isoformat()
        vals = []
        for d in (then, day):
            mm, ff = px.span_median(primary, MOONCLOTH, d), px.span_median(primary, FELCLOTH, d)
            vals.append(None if mm is None or ff is None else MOONCLOTH_CUT * mm - FELCLOTH_PER_CD * ff)
        if all(v is not None and v > 0 for v in vals):
            r["moon_then"], r["moon_trend"] = vals[0], vals[1] / vals[0] - 1
    r["enchant"] = {}
    for grp, names in (("endgame", ENCHANT_ENDGAME), ("leveling", ENCHANT_LEVELING)):
        ch = [c for c in (px.change(primary, n, day) for n in names) if c is not None] if day else []
        r["enchant"][grp] = {"change": math.expm1(float(pd.Series(ch).median())) if len(ch) * 2 >= len(names) else None,
                             "n": len(ch), "of": len(names)}

    # 3b. trade factions and Merchant's Favor (favor.py, config/trade_factions.yaml) ------------------------------
    r["favor"] = None
    fpath = Path(config_dir) / "trade_factions.yaml"
    if day and fpath.is_file():
        try:
            fcfg = favor.load(fpath)
            r["favor"] = favor.assess(fcfg, lambda n: px.span_median(primary, n, day), px.meta, inv)
        except (OSError, KeyError, ValueError, TypeError, yaml.YAMLError):
            r["favor"] = None

    # 4. prediction cards ---------------------------------------------------------------------------------------
    r["cards"], r["unfrozen"] = read_cards(Path(pred_dir), as_of)

    # 6. calendar -----------------------------------------------------------------------------------------------
    now = datetime(as_of.year, as_of.month, as_of.day, tzinfo=timezone.utc)
    try:
        cal = Calendar.load(Path(config_dir) / "calendar.yaml")
        r["events"] = cal.upcoming(now, days=CALENDAR_DAYS, include_recurring=False)
    except (OSError, KeyError, ValueError, TypeError, yaml.YAMLError):
        cal, r["events"] = None, None

    # 5. sell or hold (after the calendar: the study's exception reads its raid openings) ---------------------------
    profs = [n for c in r.get("chars") or [] for n, *_ in c["profs"]] or None
    if profs:       # a profession he is dropping (settings owner.leaving) gathers nothing to sell or hold
        from .farming import leaving
        profs = [n for n in profs if n not in leaving(settings)]
    r["hold_sell"] = sell_or_hold(store, Path(config_dir), primary, as_of, cal.events if cal else [], profs)
    # 5b. how these calls have done (call_record.py): replayed from the archive; an unreliable call type is not made
    r["call_record"] = call_record.build(store, Path(config_dir), primary, as_of, cal.events if cal else [],
                                         core + extra, px)
    r["hold_sell"] = call_record.demote(r["hold_sell"], r["call_record"])

    # a shock of the last day on a good he uses or sells (shocks.py): 25%+ on most of the 7 Normal houses only
    try:
        r["shocks"] = shock_watch(store, settings, Path(config_dir), [ln["name"] for ln in core + extra], as_of, cal)
    except Exception:  # noqa: BLE001 (a callout that cannot be measured is simply not made)
        r["shocks"] = []

    r["callouts"] = callouts(r)
    return r


def raid_ready_section(store: Store, config_dir: Path, inv: dict, name: str | None, char: dict | None,
                       level: int | None, level60: date | None) -> dict | None:
    """raid_ready.assess for the main: his synced reputations and level, and the quest ids in his turn-in log."""
    path = config_dir / "raid_ready.yaml"
    if not path.is_file():
        return None
    plan, chain, problems = raid_ready.load(path)
    from . import ledger as ledger_mod
    try:
        done = raid_ready.done_quests(ledger_mod.load_income(store, "quests"), name)
    except Exception:  # noqa: BLE001  a damaged log only loses the chain's progress, never the page
        done = set()
    ch = char or {}
    lvl = ch.get("level") if isinstance(ch.get("level"), int) else level
    out = raid_ready.assess(plan, chain, lvl, ch.get("reps") if isinstance(ch.get("reps"), dict) else None, done,
                            level60, synced=bool(ch.get("reps")))
    out["problems"] = problems
    return out


def gear_section(px: Prices, h: int, day: str | None, config_dir: Path, main: dict | None,
                 level: int | None) -> dict:
    """gear.assess for the main: his synced level (the level history when the sync has none) and Enchanting rank."""
    items, enchants, problems = gear.load(config_dir / "gear.yaml")
    lvl = (main or {}).get("level") or level
    rank = next((rk for n, rk, _ in (main or {}).get("profs", []) if n == "Enchanting"), None)
    try:
        rank = int(rank) if rank is not None else None
    except (TypeError, ValueError):
        rank = None
    if day:
        def price(n):
            return px.price(h, n, day)

        def usual(n):
            return px.span_median(h, n, day, gear.USUAL_DAYS)
    else:
        def price(n):
            return None
        usual = price
    tailor = any(n == "Tailoring" for n, _, _ in (main or {}).get("profs", []))
    out = gear.assess(items, enchants, lvl, rank, price, usual, tailor=tailor)
    out["problems"], out["day"], out["house"] = problems, day, h
    out["planned"] = bool(items)
    return out


SHOCK_TAGS = {"enchanting_mat": "enchanting", "farm_leather": "leather", "farm_cloth": "cloth"}


def shock_watch(store: Store, settings: Settings, config_dir: Path, kit_names: list[str], as_of: date,
                cal: Calendar | None = None) -> list[dict]:
    """The raid kit's goods, enchanting materials, leather and cloth that moved 25%+ at the same hour on most of the
    7 Normal houses in the 24 hours before the end of `as_of` (shocks.recent)."""
    from . import shocks

    meta = store.load_items_meta()
    by_name: dict[str, list[int]] = {}
    for i, m in meta.items():
        if (m or {}).get("name"):
            by_name.setdefault(norm(m["name"]), []).append(int(i))
    watch = {i: "raid kit" for n in kit_names for i in by_name.get(norm(n), [])}
    uni = Universe.load(config_dir / "universe.yaml")
    uni.resolve(meta)
    for i, m in meta.items():
        if m.get("stackable"):
            for t in uni.tags_for(int(i), meta) & set(SHOCK_TAGS):
                watch.setdefault(int(i), SHOCK_TAGS[t])
    end = min(datetime.now(timezone.utc), datetime(as_of.year, as_of.month, as_of.day, tzinfo=timezone.utc)
              + timedelta(days=1))
    events = cal.occurrences(end - timedelta(days=3), end + timedelta(days=1)) if cal is not None else []
    out, names = [], set()
    for x in shocks.recent(store, settings.hourly_houses, end, watch, allow=shocks.commodities(meta) or None,
                           events=events):
        x["name"] = (meta.get(x["item"]) or {}).get("name") or f"item {x['item']}"
        if x["name"] not in names:      # one line a good, whichever of its ids moved most
            names.add(x["name"])
            out.append(x)
    return out


def sell_or_hold(store: Store, config_dir: Path, primary: int, as_of: date, events: list,
                 profs: list[str] | None = None) -> dict:
    """hold_sell.assess on the seven Normal houses, the raid goods read from the universe tags (RAID_TAGS), for the
    groups a profession of his still gathers (profs: the synced professions; None keeps every group)."""
    goods, dropped = hold_sell.goods_for(profs)
    meta = store.load_items_meta()
    raid: set[int] = set()
    try:
        uni = Universe.load(config_dir / "universe.yaml")
        uni.resolve(meta)
        found, _ = hold_sell.name_ids(meta)
        raid = {i for _, _, i in found if hold_sell.RAID_TAGS & uni.tags_for(i, meta)}
    except (OSError, KeyError, ValueError, TypeError, yaml.YAMLError):
        pass
    houses = [primary] + [h for h in hold_sell.HOUSES if h != primary]
    daily = {h: store.load_daily(h, months=3) for h in houses}
    return {**hold_sell.assess(daily, meta, as_of, primary, events, raid, goods=goods), "dropped": dropped}


def read_cards(pdir: Path, as_of: date) -> tuple[list[dict], int]:
    """Frozen cards (a `frozen:` block and a line in freeze.sha256), with their status; and the count of the rest."""
    if not pdir.is_dir():
        return [], 0
    hashed = set()
    fp = pdir / "freeze.sha256"
    if fp.exists():
        for ln in fp.read_text(encoding="utf-8").splitlines():
            parts = ln.split()
            if len(parts) >= 2:
                hashed.add(parts[-1].lstrip("*"))
    out, unfrozen = [], 0
    for p in sorted(pdir.glob("P*.yaml")):
        try:
            c = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            unfrozen += 1
            continue
        if not isinstance(c, dict) or not c.get("frozen") or p.name not in hashed:
            unfrozen += 1
            continue
        cid = str(c.get("id") or p.stem)
        dec = re.sub(r"\s+", " ", str(c.get("decision") or "")).strip()
        first = re.split(r"(?<=[.!?])\s", dec, maxsplit=1)[0]
        if len(first) > DECISION_CHARS:
            first = first[:DECISION_CHARS - 3].rsplit(" ", 1)[0] + "..."
        sp = pdir / "scores" / f"{cid}.json"
        score_on = _day(c.get("score_on"))
        if sp.exists():
            try:
                s = json.loads(sp.read_text(encoding="utf-8"))
                status = f"scored: {s.get('line') or s.get('verdict') or UNKNOWN}"
            except (OSError, ValueError):
                status = "scored: unreadable"
        elif score_on and as_of >= score_on:
            status = "due to score"
        else:
            status = "open"
        out.append({"id": cid, "decision": first or UNKNOWN, "score_on": score_on, "status": status})
    return out, unfrozen


def callouts(r: dict) -> list[str]:
    """At most MAX_CALLOUTS lines, only what changes a decision now, most important first."""
    out = []
    gold = r.get("gold")
    epic = r.get("epic_gold", EPIC_MOUNT_HONORED_GOLD)
    if gold is not None and gold >= epic * C and (r.get("level") or 0) >= LEVEL_CAP:
        out.append(f"Epic mount affordable: {g(gold)} saved ({epic:,}g, {epic_words(r)}).")
    if r.get("level") is not None and r["level"] >= LEVEL_CAP:
        out.append("Level 60 reached: train the healing ranks, then pick your second spec.")
    trig = r.get("trigger_gold", TAILORING_TRIGGER_G)
    if gold is not None and gold >= trig * C and not r.get("main_tailor"):
        out.append(f"Tailoring trigger reached: {g(gold)} saved (trigger {trig}g). "
                   f"Drop Skinning and level Tailoring to {r.get('trigger_skill', TAILORING_TO_SKILL)} for Mooncloth "
                   "(research/tailoring-2026-12-14).")
    moved = r.get("shocks") or []
    if moved:
        top = moved[:3]
        who = ", ".join(f"{x['name']} {x['change']:+.0%}" for x in top) + (f" and {len(moved) - 3} more"
                                                                           if len(moved) > 3 else "")
        out.append(f"Market shock in the last day: {who} at the same hour on most Normal houses "
                   f"({', '.join(sorted({x['why'] for x in top}))}), with no calendar event behind it: most often a "
                   "stealth hotfix or a drop or vendor change, not noise. Check the patch notes before you buy or sell.")
    unreliable = call_record.callout(r.get("call_record"))
    if unreliable:
        out.append(unreliable)
    fall = call_record.falling(r)
    if fall:
        names = [x["good"] for x in fall]
        who = ", ".join(names[:3]) + (f" and {len(names) - 3} more" if len(names) > 3 else "")
        out.append(f"{who} {'falls' if len(names) == 1 else 'fall'} {hold_sell.FALL_ALARM:.0%}+ a week on "
                   f"{hold_sell.FALL_ALARM_HOUSES}+ of the 7 Normal houses: sell {'it' if len(names) == 1 else 'them'} "
                   "each day you log in, never hold.")
    core, med = r.get("kit_core"), r.get("kit_median")
    if core is not None and med and core <= (1 - KIT_CHEAP_DROP) * med:
        out.append(f"Raid kit is {1 - core / med:.0%} under its 30-day median ({g(core)} vs {g(med)}): "
                   "buy two weeks.")
    moon = r.get("moon")
    if moon is not None and moon < MOONCLOTH_FLOOR_G * C and not r.get("main_tailor"):
        out.append(f"Mooncloth cooldown worth only {g(moon)} (floor {MOONCLOTH_FLOOR_G}g): "
                   "rethink the Tailoring switch before dropping Skinning.")
    return out[:MAX_CALLOUTS]


# ------------------------------------------------------------------------------------------------- render
def render(r: dict) -> str:
    L: list[str] = []
    a = L.append
    a(f"# Coach, {say(r['as_of'])}")
    a("")
    dh = r.get("data_health") or {}
    if dh.get("line"):
        a(("**Check the data first.** " if dh.get("status") == "warn" else "") + f"_{dh['line']}_")
        a("")
    a("## Calls")
    for c in r["callouts"] or [NO_CALLS]:
        a(f"- {c}")
    a("")
    a("## Goals")
    gd = f" ({say_short(r['gold_day'])})" if r["gold_day"] else ""
    paces = []
    for w in PACE_WINDOWS:
        p = r["pace"][w]
        paces.append(f"{w} days {g(p['per_day']) + '/day' if p else UNKNOWN}"
                     + (f" ({p['span']} days of data)" if p and p["span"] < w else ""))
    a(f"- Gold: **{g(r['gold'])}**{gd}. Saving pace: {'; '.join(paces)}.")
    skipped = [r["pace"][w]["skipped"] for w in PACE_WINDOWS if r["pace"][w] and r["pace"][w]["skipped"]]
    if skipped:
        a(f"  (A one-day drop of {g(-min(skipped))} counts as a purchase, not lost income.)")
    added = [r["pace"][w].get("added_back") for w in PACE_WINDOWS if r["pace"][w] and r["pace"][w].get("added_back")]
    if added:
        a(f"  (A goal bought for {g(max(added))} is added back on its day: the rest of that day's change is income.)")
    lp = [f"{w} days {r['level_pace'][w]['per_day']:.2f}/day" if r["level_pace"][w] else f"{w} days {UNKNOWN}"
          for w in PACE_WINDOWS]
    eta = r["level_eta"]
    lv = r.get("leveling") or {}
    hrs = lv.get("hours")
    if hrs and lv.get("eta") and lv.get("basis") == "hours":
        late, mid, early = (date.fromisoformat(x) for x in hrs["dates"])
        lo, _m, hi = hrs["week"]
        src = (hrs.get("rate_from") or "").replace("your ", "his ")
        rate = ("his own, a logged-in hour, AFK included" if hrs["rate"] == "logged"
                else "his own" if hrs["rate"] == "measured" else f"his own, from {src or 'his /played history'}"
                if hrs["rate"] == "played" else "a guide's, until his XP samples sync")
        if hrs.get("week_from") == "played":
            need = hrs.get("need_week")
            when = (f" at the {lo:g} hours a week he was logged in on this character (Accountant Classic, since "
                    f"{say_short(date.fromisoformat(lv['played']['since']))}"
                    + (f"; the raid week needs {need:g}" if need else "") + ")")
        else:
            when = f" at {(lo + hi) / 2:g} hours a week ({say_short(early)} at {hi:g}, {say_short(late)} at {lo:g})"
        a(f"- Level: **{r['level']}**. 60 about **{say_short(mid)}**{when}: about {hrs['left']:.0f} hours of play, "
          f"{lv['xp_left'] / 1e6:.1f}M XP at {hrs['xp_hour'] / 1000:.0f}k an hour ({rate}). At his own pace instead: "
          + (f"{say_short(date.fromisoformat(lv['history']['eta']))} ({lv['history']['window']} days), "
             if (lv.get("history") or {}).get("eta") else "")
          + f"{say_short(eta.get(7))} (7 days) to {say_short(eta.get(21))} (21 days), counted in XP.")
    else:
        a(f"- Level: **{r['level'] if r['level'] is not None else UNKNOWN}**. Pace {'; '.join(lp)}. "
          f"60 by {say_short(eta.get(7))} (7-day pace) to {say_short(eta.get(21))} (21-day), counted in XP.")
    if r["chars"]:
        for i, ch in enumerate(r["chars"][:2]):
            who = "Main" if i == 0 else "Alt"
            ps = ", ".join(f"{n} {rk}/{mx}" for n, rk, mx in ch["profs"]) or UNKNOWN
            a(f"- {who} (level {ch['level'] if ch['level'] is not None else UNKNOWN}): {ps}.")
        a(f"  (as of his last save in game, {say_short(r['synced'])}: the game writes it at logout or /reload)")
    else:
        a(f"- Professions: {UNKNOWN} (no sync).")
    flag = "" if r["epic_from_settings"] else f" (settings `{EPIC_GOAL_ID}` has no gold: the fallback is used.)"
    kit = r["kit_full"]
    a(f"- **Epic mount** ({r['epic_gold']:,}g, {epic_words(r)}).{flag}")
    a("")
    a(f"| income | no raid | raid kit {g(kit, 0) if kit is not None else UNKNOWN}/week from "
      f"{say_short(r['raid_start'])}{'' if (r.get('raid_ready') or {}).get('raid_start') else ' (assumed)'} |")
    a("|---|---|---|")
    for cs in r["cases"]:
        rate = f"{g(cs['per_day'])}/day" if cs["per_day"] is not None else UNKNOWN
        if cs.get("then"):
            rate += f" to {say_short(cs['then'][0])}, then {g(cs['then'][1])}/day"
        a(f"| {cs['name']} ({rate}) | {_eta(cs['no_raid'])} | {_eta(cs['raid'])} |")
    a("")
    if r["main_tailor"]:
        a("- Tailoring trigger: Tailoring is already on the main.")
    else:
        t21, t7 = r["trigger"][21], r["trigger"][7]
        sw = (r.get("rates_fc") or {}).get("switch") or {}
        at_rate = (f" At his measured questing gold an hour: {_eta(sw.get('mid'))} ({_eta(sw.get('early'))} to "
                   f"{_eta(sw.get('late'))})." if sw.get("mid") else "")
        a(f"- **Tailoring trigger ({r['trigger_gold']}g, to {r['trigger_skill']})**: {_eta(t7[0])} at the 7-day pace "
          f"({_eta(t7[1])} with the raid kit), {_eta(t21[0])} at the 21-day pace ({_eta(t21[1])} with the kit)."
          + at_rate)
    a("")
    for ln in rates.lines(r.get("rates"), r.get("rates_fc")):
        a(ln)
    if r.get("rates"):
        a("")
    if r.get("sessions"):
        from . import sessions as sessions_mod
        a("## Dungeons vs questing")
        for ln in sessions_mod.lines(r["sessions"]):
            a(ln)
        a("")
    if r.get("character") is not None:
        a("## Character")
        for ln in character.lines(r["character"]):
            a(ln)
        a("")
    if r.get("income60"):
        for ln in income60.lines(r["income60"]):
            a(ln)
        a("")
    a(f"## Raid kit ({r['kit_name'] or UNKNOWN}), house {r['house']}, {r['price_day'] or UNKNOWN}")
    core, ext = r["kit_core"], r["kit_extra"]
    a(f"- Core **{g(core)}**, extras {g(ext)}, full kit {g(kit)}."
      + (f" Not listed: {', '.join(r['kit_missing'])}." if r["kit_missing"] else ""))
    kr = r["kit_range"]
    a(f"- Core on {kr['n']} houses: {g(kr['lo'])} ({kr['lo_h']}) to {g(kr['hi'])} ({kr['hi_h']})." if kr
      else f"- Core on the seven houses: {UNKNOWN}.")
    med = r["kit_median"]
    sh = r.get("kit_median_from")
    a((f"- Median of the core since {sh['what']} ({say_short(date.fromisoformat(sh['from']))} on): "
       if sh else "- 30-day median of the core: ")
      + (f"{g(med)} (today {pct(core / med - 1)})." if med and core else
         f"{g(med) if med else 'not yet'} ({r['kit_median_days']} priced days; {KIT_MEDIAN_MIN_DAYS} needed)."))
    shares = []
    for w in PACE_WINDOWS:
        p = r["pace"][w]
        if p and p["per_day"] > 0 and core is not None:
            shares.append(f"{core / (7 * p['per_day']):.0%} core / "
                          + (f"{kit / (7 * p['per_day']):.0%} full" if kit is not None else UNKNOWN)
                          + f" at the {w}-day pace")
    a(f"- Share of a week's income: {'; '.join(shares) if shares else UNKNOWN}.")
    a("")
    gr = r.get("gear") or {}
    if gr.get("planned"):
        a(f"## Healing gear (level {gr['level'] if gr.get('level') is not None else UNKNOWN}), "
          f"house {gr['house']}, {gr['day'] or UNKNOWN}")
        for ln in gear.lines(gr):
            a(ln)
        for pb in gr.get("problems") or []:
            a(f"- config/gear.yaml: {pb}")
        a("")
    rr = r.get("raid_ready")
    if rr:
        a("## Raid readiness")
        for ln in raid_ready.lines(rr):
            a(ln)
        for pb in rr.get("problems") or []:
            a(f"- config/raid_ready.yaml: {pb}")
        a("")
    a("## Profession signals")
    if r["moon"] is not None:
        a(f"- Mooncloth cooldown: **{g(r['moon'])}** today (Mooncloth {g(r['moon_price'], 2)} less 5%, "
          f"2 Felcloth {g(r['felcloth_price'], 2)} each); "
          f"14 days ago {g(r['moon_then'])} ({pct(r['moon_trend'])}).")
    else:
        a(f"- Mooncloth cooldown: {UNKNOWN}.")
    en = r["enchant"]
    a(f"- Enchanting materials over 14 days: endgame {pct(en['endgame']['change'])} "
      f"({en['endgame']['n']} of {en['endgame']['of']} goods), leveling {pct(en['leveling']['change'])} "
      f"({en['leveling']['n']} of {en['leveling']['of']}).")
    a("")
    a("## Trade factions and Merchant's Favor")
    if r.get("favor"):
        for ln in favor.lines(r["favor"], n_writs=3):
            a(ln)
        a("- Full tables: `wowgold favor`.")
    else:
        a(f"- {UNKNOWN} (no prices, or config/trade_factions.yaml missing).")
    a("")
    a("## Prediction cards")
    if r["cards"]:
        for c in r["cards"]:
            a(f"- {c['id']} ({c['status']}, scores {say_short(c['score_on'])}): {c['decision']}")
    else:
        more = f" ({r['unfrozen']} not frozen)" if r["unfrozen"] else ""
        a(f"- No frozen cards{more}.")
    a("")
    hs = r.get("hold_sell") or {}
    a(hold_sell.heading(hs))
    for ln in call_record.sell_lines(hs, r.get("call_record")):
        a(ln)
    a("")
    if r.get("call_record"):
        L.extend(call_record.lines(r["call_record"]))
        a("")
    a(f"## Next {CALENDAR_DAYS} days")
    if r["events"] is None:
        a(f"- Calendar {UNKNOWN}.")
    elif not r["events"]:
        a("- Nothing on the calendar.")
    for e in r["events"] or []:
        name = e.name.split(" - ")[0]
        end = f" to {say_short(e.end.date())}" if e.end else ""
        # an event whose day is not set (window_days) says so: "around Jan 20, +-45 days", never a bare date
        when = f"around {say_short(e.start.date())} (date not set, +-{e.window_days} days)" if e.window_days \
            else f"{say_short(e.start.date())}{end}"
        a(f"- {when}: {name} ({e.confidence})")
    a("")
    a("_Prices: daily median of the hourly lowest listing on full market days (sell or hold: on valid days, 18+ hours, "
      "the price to list at to sell first, not a sale price). Paces from his synced gold and level._")
    return "\n".join(L) + "\n"


def main(out: str | None = None, as_of: str | None = None) -> int:
    day = _day(as_of) if as_of else datetime.now(timezone.utc).date()
    if day is None:
        print(f"--as-of: not a date: {as_of}")
        return 2
    paths = Paths()
    store = Store(paths.data, paths.cache)
    r = build(store, Settings.load(paths), paths.config, paths.research / "predictions", day)
    text = render(r)
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(text, encoding="utf-8")
        print(f"wrote {out} ({len(text.splitlines())} lines)")
    else:
        print(text, end="")
    return 0
